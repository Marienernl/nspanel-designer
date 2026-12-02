"""Local native Nextion designer. Never writes the upstream HMI/TFT or event code."""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import re
import secrets
import subprocess
import sys
import tempfile
import tomllib
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import tomli_w
from PIL import Image
from nxwright.drawing.screen_pictures import paint_drawing
from nxwright.project.screen_colours import nearest_screen_colour
from nxwright.source.page_source import attribute_value, component_properties, page_toml_path
from nxwright.source.source_folder import folder_reader, read_page_toml, picture_file
from nxwright.testing.preview import Previews

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "tft/nextion/nspanel_soft_dark.HMI"
FIRMWARE = ROOT / "tft/nextion/nspanel_soft_dark.tft"
EDITABLE = frozenset(("x", "y", "w", "h", "txt", "font", "pco", "bco", "xcen", "ycen", "pic", "picc"))
MAX_BODY = 12 * 1024 * 1024


def digest(data):
    return hashlib.sha256(data).hexdigest()


def cli(*args):
    command = [sys.executable, "-c", "from nxwright.cli import main; raise SystemExit(main())", *map(str, args)]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    log = result.stdout + result.stderr
    if result.returncode:
        raise ValueError(f"nxwright exited {result.returncode}:\n{log}")
    return log


def atomic(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        out.write(content)
        temp = Path(out.name)
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


class Designer:
    def __init__(self, work):
        self.work = Path(work).resolve()
        self.source = self.work / "source"
        self.work.mkdir(parents=True, exist_ok=True)
        if not (self.source / "app.toml").is_file():
            cli("extract", ORIGINAL, self.source)
        self.preview = Previews()

    def app(self):
        return tomllib.loads((self.source / "app.toml").read_text(encoding="utf-8"))

    def page_path(self, page):
        if page not in self.app()["pages"]:
            raise ValueError("Unknown page")
        return self.source / page_toml_path(page)

    def state(self, page):
        path = self.page_path(page)
        data = path.read_bytes()
        raw = tomllib.loads(data.decode("utf-8"))
        ctx = read_page_toml(folder_reader(self.source), page)
        items = []
        for i, table in enumerate([raw["page"], *raw.get("component", [])]):
            kind, _, props = component_properties(table, i, ctx.names, ctx.defaults, ctx.encoding, f"{page}.{table['name']}")
            attrs = {p.attribute: p.value for p in props}
            items.append({"id": i, "name": table["name"], "type": kind, "attrs": attrs,
                          "editable": [k for k in EDITABLE if k in attrs and isinstance(attrs[k], (str, int))]})
        app = self.app()
        return {"page": page, "revision": digest(data), "items": items, "pages": app["pages"],
                "fonts": app.get("fonts", []), "pictures": app.get("pictures", []),
                "source": str(path), "safeRight": 454}

    def patch(self, page, revision, changes):
        path = self.page_path(page)
        data = path.read_bytes()
        if revision != digest(data):
            raise ValueError("Page changed on disk; reload before saving.")
        raw = tomllib.loads(data.decode("utf-8"))
        ctx = read_page_toml(folder_reader(self.source), page)
        tables = [raw["page"], *raw.get("component", [])]
        for edit in changes:
            index = edit["id"]
            if type(index) is not int or not 0 < index < len(tables):
                raise ValueError("Invalid component ID; page and component identities are protected.")
            table = tables[index]
            if edit["name"] != table["name"]:
                raise ValueError("Component name mismatch")
            kind, _, props = component_properties(table, index, ctx.names, ctx.defaults, ctx.encoding, f"{page}.{table['name']}")
            allowed = {p.attribute for p in props if isinstance(p.value, (str, int))}
            for key, value in edit["attrs"].items():
                if key not in EDITABLE or key not in allowed:
                    raise ValueError(f"Not an editable attribute: {key}")
                if key in ("x", "y", "w", "h", "xcen", "ycen") and type(value) is not int:
                    raise ValueError(f"{key} must be an integer")
                if key in ("pco", "bco"):
                    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
                        raise ValueError("Invalid colour")
                    value = nearest_screen_colour(value)
                table[key] = attribute_value(kind, key, str(value), ctx.names, ctx.encoding, f"{page}.{table['name']}")
            if all(isinstance(table.get(k), int) for k in ("x", "y", "w", "h")):
                x, y, w, h = (table[k] for k in ("x", "y", "w", "h"))
                if min(x, y) < 0 or min(w, h) < 1 or x + w > 480 or y + h > 320:
                    raise ValueError(f"{table['name']} falls outside the 480 x 320 display")
        return path, data, tomli_w.dumps(raw).encode("utf-8")

    def save(self, page, revision, changes):
        if not changes:
            return self.state(page)
        path, before, after = self.patch(page, revision, changes)
        atomic(path, after)
        try:
            cli("check", self.source)
        except Exception:
            atomic(path, before)
            raise
        self.preview = Previews()
        return self.state(page)

    def picture_path(self, name):
        if name not in self.app().get("pictures", []):
            raise ValueError("Unknown picture")
        path = self.source / picture_file(name, lambda p: (self.source / p).is_file())
        if not path.resolve().is_relative_to(self.source):
            raise ValueError("Invalid picture path")
        return path

    def replace_picture(self, name, encoded):
        path = self.picture_path(name)
        if path.suffix.lower() not in (".png", ".jpg", ".jpeg", ".bmp"):
            raise ValueError("Only existing PNG, JPEG or BMP resources can be replaced.")
        before = path.read_bytes()
        with Image.open(io.BytesIO(before)) as original:
            size, format = original.size, original.format
        with Image.open(io.BytesIO(base64.b64decode(encoded, validate=True))) as incoming:
            if incoming.size != size:
                raise ValueError(f"Image must be {size[0]} x {size[1]} pixels to preserve crop geometry.")
            output = io.BytesIO()
            incoming.convert("RGB").save(output, format=format)
        # Keep the resource name, format and ID; remove an obsolete resize source if present.
        old_sources = [(p, p.read_bytes()) for p in path.parent.glob(path.stem + ".source.*") if p.is_file()]
        atomic(path, output.getvalue())
        for p, _ in old_sources:
            p.unlink()
        try:
            cli("check", self.source)
        except Exception:
            atomic(path, before)
            for p, content in old_sources:
                atomic(p, content)
            raise
        self.preview = Previews()

    def render(self, page):
        self.page_path(page)
        drawing = self.preview.drawing(self.source, page_toml_path(page), folder_reader(self.source))
        if not drawing or "error" in drawing:
            raise ValueError(str(drawing))
        result = io.BytesIO()
        paint_drawing(drawing).save(result, "PNG")
        return result.getvalue()

    def build(self):
        out = self.work / "build"
        out.mkdir(exist_ok=True)
        log = cli("check", self.source)
        # Build into a fresh temporary directory so a failed run cannot publish a stale TFT.
        with tempfile.TemporaryDirectory(dir=self.work) as tmp:
            hmi, tft = Path(tmp) / "nspanel_soft_dark.HMI", Path(tmp) / "nspanel_soft_dark.tft"
            log += cli("build", self.source, hmi)
            log += cli("compile", self.source, tft, "--firmware", FIRMWARE)
            for p in (hmi, tft):
                atomic(out / p.name, p.read_bytes())
        return {"log": log, "sha256": digest((out / FIRMWARE.name).read_bytes()),
                "hmi": "/download/" + ORIGINAL.name, "tft": "/download/" + FIRMWARE.name}


def serve(designer, port, open_studio=False, open_personal=False):
    token = secrets.token_urlsafe(24)
    artwork = None
    base_work = designer.work
    project_root = base_work / "projects"
    from studio_upload import StudioUpload
    uploader = StudioUpload(base_work)
    from firmware_setup import FirmwareBuild
    firmware_build = FirmwareBuild(base_work)

    def get_artwork():
        nonlocal artwork
        if artwork is None:
            from artwork import Artwork
            artwork = Artwork(designer)
        return artwork

    class Handler(BaseHTTPRequestHandler):
        def reply(self, body, mime="application/json", status=200, filename=None, update_action=None, upload_stage=None):
            if mime == "application/json":
                body = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            embedded = (urlsplit(self.path).path in ("/", "/artwork", "/runtime")
                        and parse_qs(urlsplit(self.path).query).get("studio") == ["1"])
            self.send_header("X-Frame-Options", "SAMEORIGIN" if embedded else "DENY")
            self.send_header("Content-Security-Policy", "frame-ancestors 'self'" if embedded else "frame-ancestors 'none'")
            if update_action is not None:
                self.send_header("X-Designer-Update-Action", update_action)
            if upload_stage is not None:
                self.send_header("X-Designer-Upload-Stage", upload_stage)
            if filename:
                self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            try:
                url = urlsplit(self.path)
                q = parse_qs(url.query)
                if url.path == "/personal":
                    return self.reply((Path(__file__).parent / "personal.html").read_bytes(), "text/html; charset=utf-8")
                if url.path == "/personal-panel.js":
                    return self.reply((ROOT / "settings/personalPanel.js").read_bytes(), "text/javascript; charset=utf-8")
                if url.path == "/studio":
                    html = (Path(__file__).parent / "studio.html").read_text(encoding="utf-8")
                    from setup_check import VERSION
                    return self.reply(html.replace("__LOCAL_TOKEN__", token).replace("__DESIGNER_VERSION__", VERSION).encode(), "text/html; charset=utf-8")
                if url.path == "/firmware-setup.js":
                    return self.reply((Path(__file__).parent / "firmware-setup.js").read_bytes(), "text/javascript; charset=utf-8")
                if url.path == "/guide/firmware":
                    return self.reply((ROOT / "firmware" / "README.md").read_bytes(), "text/plain; charset=utf-8")
                if url.path == "/api/setup/check":
                    from setup_check import report
                    return self.reply(report())
                if url.path == "/api/setup/test-report":
                    from hardware_checks import template
                    return self.reply(template(), filename="nspanel-hardware-test.json")
                if url.path == "/setup.js":
                    return self.reply((Path(__file__).parent / "setup.js").read_bytes(), "text/javascript; charset=utf-8")
                if url.path == "/setup.css":
                    return self.reply((Path(__file__).parent / "setup.css").read_bytes(), "text/css; charset=utf-8")
                if url.path in ("/guide/hardware", "/guide/preflight", "/guide/setup"):
                    guides = {"/guide/hardware": "hardware-test-nl.md",
                              "/guide/preflight": "install-preflight-nl.md",
                              "/guide/setup": "setup-assistant-nl.md"}
                    return self.reply((ROOT / "docs" / guides[url.path]).read_bytes(), "text/plain; charset=utf-8")
                if url.path == "/studio-theme.css":
                    return self.reply((Path(__file__).parent / "studio-theme.css").read_bytes(), "text/css; charset=utf-8")
                if url.path == "/studio-icons.json":
                    return self.reply(json.loads((ROOT / "lib/homeyIcons.json").read_text(encoding="utf-8")))
                if url.path == "/studio-icons.woff2":
                    return self.reply((ROOT / "settings/homey-icons.woff2").read_bytes(), "font/woff2")
                if url.path == "/studio.js":
                    return self.reply((Path(__file__).parent / "studio.js").read_bytes(), "text/javascript; charset=utf-8")
                if url.path == "/":
                    html = (Path(__file__).parent / "index.html").read_text(encoding="utf-8")
                    return self.reply(html.replace("__LOCAL_TOKEN__", token).encode(), "text/html; charset=utf-8")
                if url.path == "/runtime":
                    html = (Path(__file__).parent / "runtime.html").read_text(encoding="utf-8")
                    return self.reply(html.replace("__LOCAL_TOKEN__", token).encode(), "text/html; charset=utf-8")
                if url.path == "/design-manifest.js":
                    return self.reply((ROOT / "settings/designManifest.js").read_bytes(), "text/javascript; charset=utf-8")
                if url.path == "/bindings":
                    html = (Path(__file__).parent / "bindings.html").read_bytes()
                    return self.reply(html, "text/html; charset=utf-8")
                if url.path == "/component-library.js":
                    return self.reply((ROOT / "settings/componentLibrary.js").read_bytes(), "text/javascript; charset=utf-8")
                if url.path == "/artwork":
                    html = (Path(__file__).parent / "artwork.html").read_text(encoding="utf-8")
                    return self.reply(html.replace("__LOCAL_TOKEN__", token).encode(), "text/html; charset=utf-8")
                if url.path == "/api/artwork":
                    return self.reply(get_artwork().state(q.get("page", ["climate"])[0]))
                if url.path.startswith("/artwork-font/"):
                    name = url.path.split("/")[-1]
                    if name in ("materialdesignicons-webfont.ttf", "Inter-Regular.ttf", "Inter-ExtraLight.ttf", "Inter-Light.ttf", "Inter-Medium.ttf"):
                        return self.reply((ROOT / "design/fonts" / name).read_bytes(), "font/ttf")
                if url.path == "/api/projects":
                    from projects import list_projects
                    return self.reply({"active": "base" if designer.work == base_work else designer.work.name,
                                       "projects": list_projects(project_root)})
                if url.path == "/api/project/manifest":
                    from projects import load_project_manifest, project_revision
                    return self.reply({"manifest": load_project_manifest(designer.work),
                                       "revision": project_revision(designer.work)})
                if url.path == "/api/state":
                    return self.reply(designer.state(q.get("page", ["home"])[0]))
                if url.path == "/api/preview":
                    return self.reply(designer.render(q["page"][0]), "image/png")
                if url.path == "/api/picture":
                    p = designer.picture_path(q["name"][0])
                    with Image.open(p) as im:
                        out = io.BytesIO()
                        im.convert("RGB").save(out, "PNG")
                    return self.reply(out.getvalue(), "image/png")
                if url.path.startswith("/download/"):
                    name = url.path.split("/")[-1]
                    if name in (ORIGINAL.name, FIRMWARE.name):
                        return self.reply((designer.work / "build" / name).read_bytes(), "application/octet-stream", filename=name)
                self.reply({"error": "Not found"}, status=404)
            except Exception as e:
                self.reply({"error": str(e)}, status=400)

        def do_POST(self):
            nonlocal designer, artwork, token
            try:
                if self.headers.get("X-Designer-Token") != token:
                    return self.reply({"error": "Invalid local session"}, status=403)
                if not 0 < int(self.headers.get("Content-Length", "0")) <= MAX_BODY:
                    raise ValueError("Invalid request size")
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path in ("/api/firmware/discover", "/api/firmware/probe"):
                    if uploader.active() or uploader.pending() or firmware_build.status()["state"] in ("compiling", "installing", "interrupted", "verify_firmware", "recovery_required"):
                        raise ValueError("Rond eerst de lopende firmware- of TFT-bewerking af.")
                    from panel_discovery import discover, probe
                    return self.reply(discover() if self.path.endswith("/discover") else probe(body.get("address")))
                if self.path == "/api/firmware/api-key":
                    from firmware_setup import reveal_api_key
                    return self.reply(reveal_api_key(body))
                if self.path == "/api/firmware/configure":
                    if uploader.active() or uploader.pending() or firmware_build.status()["state"] in ("compiling", "installing", "interrupted", "verify_firmware", "recovery_required"):
                        raise ValueError("Rond eerst de lopende firmware- of TFT-bewerking af.")
                    from firmware_setup import create_configuration
                    return self.reply(create_configuration(body))
                if self.path == "/api/firmware/check":
                    from firmware_setup import report
                    return self.reply(report())
                if self.path == "/api/firmware/build/status":
                    return self.reply(firmware_build.status())
                if self.path == "/api/firmware/build/acknowledge":
                    if body.get("confirmed") is not True:
                        raise ValueError("Bevestig dat het eerdere compileerproces is gestopt.")
                    return self.reply(firmware_build.acknowledge_interrupted(body.get("recoveryConfirmed")))
                if self.path == "/api/firmware/build/start":
                    if uploader.active() or uploader.pending():
                        raise ValueError("Rond eerst de TFT-overdracht af.")
                    return self.reply(firmware_build.start())
                if self.path == "/api/firmware/install":
                    if uploader.active() or uploader.pending():
                        raise ValueError("Rond eerst de TFT-overdracht af.")
                    return self.reply(firmware_build.install(body))
                if self.path == "/api/firmware/install/acknowledge":
                    return self.reply(firmware_build.acknowledge_install(body.get("outcome")))
                if self.path == "/api/tft/status":
                    return self.reply(uploader.status())
                if self.path == "/api/tft/acknowledge":
                    return self.reply(uploader.acknowledge(body.get("outcome")))
                if uploader.active():
                    raise ValueError("TFT-overdracht bezig. Wacht tot het proces is gestopt.")
                if self.path == "/api/tft/start":
                    if firmware_build.status()["state"] in ("compiling", "interrupted", "installing", "verify_firmware", "recovery_required"):
                        raise ValueError("Rond eerst de firmwarebuild af.")
                    return self.reply(uploader.start(body, designer.source))
                if self.path == "/api/homey/publish" and firmware_build.status()["state"] in ("installing", "verify_firmware", "recovery_required", "interrupted"):
                    raise ValueError("Rond eerst de firmware-installatie en fysieke controle af.")
                if self.path == "/api/homey/publish" and uploader.blocks_publication(body.get("panelId")):
                    raise ValueError("Controleer eerst het fysieke scherm; publiceer niet na een onzekere TFT-overdracht.")
                if self.path in ("/api/homey/panels", "/api/homey/catalog", "/api/homey/publish"):
                    from homey_connection import HomeyClient
                    client = HomeyClient(body.get("address"), body.get("key"))
                    if self.path == "/api/homey/panels":
                        return self.reply({"panels": client.panels(client.devices())})
                    if self.path == "/api/homey/publish":
                        from design_bundle import validate_manifest
                        manifest = validate_manifest(body.get("manifest"))
                        confirmed = uploader.confirmed_variant(manifest, designer.source)
                        return self.reply(client.publish(body.get("panelId"), manifest, body.get("revision"), confirmed))
                    return self.reply(client.catalog(body.get("panelId")))
                if self.path == "/api/artwork/preview":
                    return self.reply(get_artwork().preview(body["page"], body["revision"], body["operations"], body["variant"]), "image/png")
                if self.path == "/api/artwork/save":
                    return self.reply(get_artwork().save(body["page"], body["revision"], body["operations"], body.get("overwrite", False)))
                if self.path == "/api/save":
                    return self.reply(designer.save(body["page"], body["revision"], body["changes"]))
                if self.path == "/api/replace-picture":
                    designer.replace_picture(body["name"], body["data"])
                    return self.reply({"ok": True})
                if self.path == "/api/build":
                    return self.reply(designer.build())
                if self.path == "/api/project/open":
                    from projects import project_path, load_project_manifest, fingerprint
                    project_id = body["id"]
                    target = base_work if project_id == "base" else project_path(project_root, project_id)
                    if project_id != "base":
                        load_project_manifest(target)
                        fingerprint(target)
                    next_designer = Designer(target)
                    next_designer.app()
                    uploader.discard()
                    designer = next_designer
                    artwork = None
                    token = secrets.token_urlsafe(24)
                    return self.reply({"ok": True})
                if self.path == "/api/install/prepare":
                    from install_preflight import build_installation
                    import zipfile
                    uploader.discard()
                    raw = build_installation(designer, body["manifest"], body["catalog"], body.get("installedDisplaySha256"))
                    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                        action = json.loads(archive.read("preflight.json"))["updatePlan"]["action"]
                    stage = uploader.prepare(raw, designer.source)
                    return self.reply(raw, "application/zip", filename="nspanel-install.zip", update_action=action, upload_stage=stage)
                if self.path == "/api/project/save":
                    from projects import save_project
                    return self.reply(save_project(designer, body["manifest"], project_root))
                if self.path == "/api/project/update":
                    from projects import update_project
                    if designer.work == base_work:
                        raise ValueError("Open eerst een opgeslagen project")
                    return self.reply(update_project(designer.work, project_root, body["manifest"], body["expectedRevision"]))
                if self.path == "/api/design-bundle":
                    from design_bundle import build_bundle
                    return self.reply(build_bundle(designer, body["manifest"]), "application/zip",
                                      filename="nspanel-design.zip")
                self.reply({"error": "Not found"}, status=404)
            except Exception as e:
                self.reply({"error": str(e)}, status=400)

    server = HTTPServer(("127.0.0.1", port), Handler)
    print(f"NSPanel Designer: http://127.0.0.1:{port} | source: {designer.source}", flush=True)
    if open_studio or open_personal:
        import webbrowser
        page = "personal" if open_personal else "studio"
        webbrowser.open(f"http://127.0.0.1:{port}/{page}")
    server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", type=Path, default=ROOT / ".designer")
    parser.add_argument("--port", type=int, default=8765)
    launch = parser.add_mutually_exclusive_group()
    launch.add_argument("--studio", action="store_true", help="Open Studio in the default browser")
    launch.add_argument("--personal", action="store_true", help="Open the personal panel concept in the default browser")
    args = parser.parse_args()
    serve(Designer(args.work), args.port, args.studio, args.personal)
