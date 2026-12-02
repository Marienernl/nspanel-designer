"""Artwork layer editing using Tim's renderer and the actual Nextion resources."""
from __future__ import annotations

import copy
import hashlib
import io
import json
import shutil
import subprocess
from pathlib import Path

from PIL import Image

# Explicit bindings, not inferred from overlapping rectangles. Existing event
# names, IDs and action code stay intact. A layer with no links is decorative.
LINKS = {
    "home": {"card:0": ["in_lbl", "in_cur", "in_tgt", "go_climate"],
             "card:1": ["nx_lbl", "nx1_t", "nx1", "nx2", "go_cal"],
             "button:0": ["nav_moods"], "button:1": ["nav_climate"],
             "button:2": ["nav_med"], "button:3": ["nav_timer"], "button:4": ["nav_cal"]},
    "moods": {"button:0": ["go_home"], **{f"card:{i-1}": [f"i{i:02}", f"l{i:02}"] for i in range(1,9)}},
    "climate": {"card:0": ["room_lbl", "room", "info"], "button:0": ["go_home"],
                "button:1": ["minus"], "button:2": ["plus"]},
    "calendar": {"button:0": ["go_home"]},
    "notification": {"card:0": ["heading", "body"], "card:1": ["close_lbl", "close"]},
    "media": {"card:0": ["player"], "button:0": ["go_home"], "button:1": ["prev_b"],
              "button:2": ["pp"], "button:3": ["next_b"], "button:4": ["vol_dn"], "button:5": ["vol_up"]},
    "timer": {"button:0": ["go_home"], "card:0": ["add1"], "card:1": ["add5"],
              "card:2": ["add10"], "card:3": ["act_lbl"], "card:4": ["rst_lbl"]},
}
CHILDREN = {"notification": {"card:0": ["card:1"]},
            "timer": {f"card:{i}": [f"label:{i}"] for i in range(3)}}
GEOMETRY = ("x", "y", "w", "h")
ROOT = Path(__file__).resolve().parents[1]


def checksum(data):
    return hashlib.sha256(data).hexdigest()


def bun(command, data=None):
    executable = shutil.which("bun")
    if not executable:
        raise ValueError("Install Bun to edit artwork: https://bun.sh")
    run = subprocess.run([executable, str(ROOT / "designer/artwork_render.ts"), command],
                         input=json.dumps(data, ensure_ascii=False) if data is not None else None,
                         capture_output=True, encoding="utf-8", errors="replace", timeout=60, cwd=ROOT)
    if run.returncode:
        raise ValueError(run.stderr or "Artwork renderer failed")
    return run.stdout


def rect(layer):
    return {k: layer[k] for k in GEOMETRY}


def transformed(box, old, new):
    # Transform both edges so proportional resizing does not accumulate a
    # separate rounding error in the width or height.
    result = {}
    for axis, span in (("x", "w"), ("y", "h")):
        start = round(new[axis] + (box[axis] - old[axis]) * new[span] / old[span])
        end = round(new[axis] + (box[axis] + box[span] - old[axis]) * new[span] / old[span])
        result[axis], result[span] = start, end - start
    return result


def validate_rect(layer):
    if any(type(layer.get(k)) is not int for k in GEOMETRY):
        raise ValueError("Geometry must use whole pixels")
    x, y, w, h = (layer[k] for k in GEOMETRY)
    if min(x, y) < 0 or min(w, h) < 4 or x+w > 454 or y+h > 320:
        raise ValueError("Artwork must stay inside the visible 454 x 320 area")
    if layer["kind"] == "button" and w != h:
        raise ValueError("Round buttons must stay square")


def mood_tile(layer):
    return layer["id"] in {f"card:{i}" for i in range(8)} and layer["kind"] == "card"


def hidden_mood_names(layers):
    return [name for layer in layers if mood_tile(layer) and layer.get("hidden")
            for name in LINKS["moods"][layer["id"]]]


def visibility_commands(layers):
    return [cmd for name in hidden_mood_names(layers)
            for cmd in (f"tsw {name},0", f"vis {name},0")]


def patch_mood_visibility(original, before, after):
    """Update only the managed tail of the original page-load event.

    Native IDs and action event blocks are preserved. Visibility and touch are
    disabled each time the page loads, including after a screen wake.
    """
    from nxwright.source.nx_files import event_blocks
    blocks = event_blocks(original, "moods.nx")
    loads = [(k, b) for k, b in blocks.items() if k[0] == "moods"
             and any(line.strip() == "sendme" for _, line in b.code_lines())]
    if len(loads) != 1:
        raise ValueError("Cannot identify original moods page-load event")
    key, block = loads[0]
    lines = [line for _, line in block.code_lines()]
    if not lines or lines[-1].strip() != "sendme":
        raise ValueError("Original moods page-load event changed")
    old_commands = visibility_commands(before)
    start = len(lines) - 1 - len(old_commands)
    if start < 0 or [line.strip() for line in lines[start:-1]] != old_commands:
        raise ValueError("Managed mood visibility commands changed outside the editor")
    updated = [*lines[:start], *visibility_commands(after), lines[-1]]
    rendered = f"on {key[0]}.{key[1]}:\n" + "\n".join("  " + line for line in updated) + "\n"
    return "\n".join(rendered if k == key else b.text() for k, b in blocks.items()) + "\n"


def layers_of(page):
    out = []
    for kind, plural in (("card", "cards"), ("button", "buttons"), ("label", "labels")):
        for i, obj in enumerate(page.get(plural, [])):
            layer = {**obj, "id": f"{kind}:{i}", "kind": kind}
            if kind == "button":
                layer["w"] = layer["h"] = layer.pop("d")
            out.append(layer)
    return out


class Artwork:
    def __init__(self, designer):
        self.designer = designer
        self.layout = json.loads(bun("layout"))
        self.dir = designer.work / "artwork"
        self.dir.mkdir(exist_ok=True)

    def base_page(self, page):
        if page == "boot":
            raise ValueError("The original boot page is protected")
        for p in self.layout["pages"]:
            if p["name"] == page:
                return p
        raise ValueError("Unknown artwork page")

    def record_path(self, page):
        self.base_page(page)
        return self.dir / (page + ".json")

    def picture_names(self, page, native):
        pictures = native["pictures"]
        # Tim's layout.PICTURES is the verified import order, starting at ID
        # 48. Cross-check the base image against the actual page.pic before
        # touching any image. Variants remain at their original IDs.
        keys = [page] + [page + "-" + v["suffix"] for v in self.base_page(page).get("variants", [])]
        ids = {key: 48 + self.layout["pictures"].index(key) for key in keys}
        names = {key: pictures[index] for key, index in ids.items()}
        pic = native["items"][0]["attrs"].get("pic")
        if pic != names[page] and pic != ids[page]:
            raise ValueError("This page uses a different background resource; refusing to overwrite it")
        return names

    def state(self, page):
        native = self.designer.state(page)
        names = self.picture_names(page, native)
        record_path = self.record_path(page)
        record = json.loads(record_path.read_text(encoding="utf-8")) if record_path.exists() else None
        layers = record["layers"] if record else layers_of(self.base_page(page))
        hashes = {key: checksum(self.designer.picture_path(name).read_bytes()) for key, name in names.items()}
        event_hash = None
        if page == "moods":
            from nxwright.source.page_source import page_nx_path
            event_hash = checksum((self.designer.source / page_nx_path(page)).read_bytes())
        revision = checksum(json.dumps([native["revision"], layers, hashes, event_hash], sort_keys=True).encode())
        return {"page": page, "pages": [p["name"] for p in self.layout["pages"] if p["name"] != "boot"],
                "layers": layers, "links": LINKS.get(page, {}), "children": CHILDREN.get(page, {}),
                "items": native["items"], "revision": revision, "nativeRevision": native["revision"],
                "pictures": names, "hashes": hashes, "colors": self.layout["colors"], "fonts": self.layout["fonts"],
                "samples": {c["name"]: c for c in self.base_page(page)["components"]},
                "icons": {l["icon"]: self.layout["mdi"].get(l["icon"]) for l in layers if l["kind"] == "button"},
                "externalChange": bool(record and record.get("hashes") != hashes)}

    def operations(self, state, operations):
        layers = copy.deepcopy(state["layers"])
        native = {i["name"]: copy.deepcopy(i) for i in state["items"][1:]}
        original = copy.deepcopy(native)
        by_id = {l["id"]: l for l in layers}
        links, children = state["links"], state["children"]

        def update_geometry(layer, new):
            old = rect(layer)
            if old == new:
                return
            layer.update(new)
            validate_rect(layer)
            for name in links.get(layer["id"], []):
                if name not in native:
                    raise ValueError("Original bound component is missing: " + name)
                item = native[name]
                item["attrs"].update(transformed(item["attrs"], old, new))
            for child_id in children.get(layer["id"], []):
                child = by_id[child_id]
                update_geometry(child, transformed(child, old, new))

        if not isinstance(operations, list) or len(operations) > 200:
            raise ValueError("Invalid number of artwork changes")
        for op in operations:
            if op.get("action") == "duplicate":
                source = by_id.get(op.get("source"))
                new_id = op.get("id")
                if (len(layers) >= 80 or not source or not source["id"].startswith("new:")
                        or source["kind"] not in ("card", "label")
                        or not isinstance(new_id, str) or not new_id.startswith("new:")
                        or new_id in by_id):
                    raise ValueError("Only decorative additions can be duplicated")
                layer = copy.deepcopy(source)
                layer.update(id=new_id, x=min(454-layer["w"], layer["x"]+12),
                             y=min(320-layer["h"], layer["y"]+12))
                validate_rect(layer)
                layers.append(layer)
                by_id[new_id] = layer
                continue
            if op.get("action") == "add":
                if len(layers) >= 80 or op["kind"] not in ("card", "label"):
                    raise ValueError("Only decorative cards and labels can be added")
                layer = {"kind": op["kind"], "id": op["id"], "x": 20, "y": 20, "w": 120, "h": 40}
                if not isinstance(layer["id"], str) or not layer["id"].startswith("new:") or layer["id"] in by_id:
                    raise ValueError("Invalid new layer ID")
                if layer["kind"] == "card":
                    layer["r"] = 12
                else:
                    layer.update(text="Text", px=17, color="text")
                layers.append(layer)
                by_id[layer["id"]] = layer
                continue
            layer = by_id.get(op.get("id"))
            if layer is None:
                raise ValueError("Unknown artwork layer")
            if op.get("action") == "remove":
                if not layer["id"].startswith("new:"):
                    raise ValueError("Original layers are protected; only decorative additions can be removed")
                layers.remove(layer)
                del by_id[layer["id"]]
                continue
            if op.get("action") == "visibility":
                if state["page"] != "moods" or not mood_tile(layer) or type(op.get("hidden")) is not bool:
                    raise ValueError("Only existing functional mood tiles can be hidden or restored")
                if op["hidden"]:
                    layer["hidden"] = True
                else:
                    layer.pop("hidden", None)
                continue
            if op.get("action") != "edit":
                raise ValueError("Unknown artwork operation")
            values = op["values"]
            allowed = set(GEOMETRY) | ({"r", "tint"} if layer["kind"] == "card" else
                                       {"tint"} if layer["kind"] == "button" else {"text", "px", "color"})
            if set(values) - allowed:
                raise ValueError("Unsupported artwork property")
            update_geometry(layer, {**rect(layer), **{k: v for k,v in values.items() if k in GEOMETRY}})
            for key, value in values.items():
                if key in GEOMETRY:
                    continue
                if key == "tint":
                    if value not in ("amber", None):
                        raise ValueError("Unsupported tint")
                    if value is None:
                        layer.pop(key, None)
                    else:
                        layer[key] = value
                    continue
                if key == "r" and (type(value) is not int or not 0 <= value <= 160):
                    raise ValueError("Invalid radius")
                if key == "px" and (type(value) is not int or not 8 <= value <= 64):
                    raise ValueError("Invalid font size")
                if key == "color" and value not in state["colors"]:
                    raise ValueError("Unknown theme colour")
                if key == "text" and (not isinstance(value, str) or len(value) > 100 or any(ord(c) < 32 for c in value)):
                    raise ValueError("Invalid label")
                layer[key] = value
        changes = []
        for name, item in native.items():
            attrs = {k: item["attrs"][k] for k in GEOMETRY
                     if k in item["attrs"] and item["attrs"][k] != original[name]["attrs"].get(k)}
            if attrs:
                a = item["attrs"]
                if min(a["x"], a["y"]) < 0 or min(a["w"], a["h"]) < 1 or a["x"]+a["w"] > 454 or a["y"]+a["h"] > 320:
                    raise ValueError("Linked component would leave the visible area: " + name)
                changes.append({"id": item["id"], "name": name, "attrs": attrs})
        return layers, changes

    def render_images(self, page, layers, names):
        from playwright.sync_api import sync_playwright
        model = copy.deepcopy(self.base_page(page))
        for kind, plural in (("card", "cards"), ("button", "buttons"), ("label", "labels")):
            model[plural] = []
            for layer in layers:
                if layer["kind"] != kind or (page == "moods" and mood_tile(layer) and layer.get("hidden")):
                    continue
                entry = {k: v for k,v in layer.items() if k not in ("id", "kind", "hidden")}
                if kind == "button":
                    entry["d"] = entry.pop("w")
                    entry.pop("h")
                model[plural].append(entry)
        variants = {page: None, **{page+"-"+v["suffix"]: v for v in model.get("variants", [])}}
        result = {}
        # Serve the original font files through Playwright's in-memory routes.
        # No file-origin restrictions, external server or fallback fonts.
        origin = "https://artwork.invalid"
        font_files = {
            "/design/fonts/" + name: ROOT / "design/fonts" / name
            for name in ("Inter-ExtraLight.ttf", "Inter-Light.ttf", "Inter-Regular.ttf",
                         "Inter-Medium.ttf", "materialdesignicons-webfont.ttf")
        }
        font_files["/tft/fonts/NSPanelHomeyGlyphs.ttf"] = ROOT / "tft/fonts/NSPanelHomeyGlyphs.ttf"
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            try:
                tab = browser.new_page(viewport={"width":480,"height":320}, device_scale_factor=1)
                html = ""
                def route_asset(route):
                    from urllib.parse import urlsplit
                    path = urlsplit(route.request.url).path
                    if path == "/page":
                        route.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)
                    elif path in font_files:
                        route.fulfill(status=200, content_type="font/ttf", path=font_files[path])
                    else:
                        route.abort()
                tab.route(origin + "/**", route_asset)
                for key in names:
                    html = bun("render", {"page": model, "variant": variants[key],
                                          "fontBase": origin + "/design/fonts"})
                    tab.goto(origin + "/page", wait_until="load")
                    # An unused font is not necessarily loaded by fonts.ready.
                    # Explicitly load every declared face and fail with its name
                    # if the real font file cannot be decoded.
                    tab.evaluate("""async () => {
                        await Promise.all([...document.fonts].map(async face => {
                            try { await face.load(); }
                            catch (error) { throw new Error('Font ' + face.family + ': ' + error); }
                            if (face.status !== 'loaded') throw new Error('Font not loaded: ' + face.family);
                        }));
                        await document.fonts.ready;
                    }""")
                    png = tab.locator(".pg").screenshot(animations="disabled")
                    if Image.open(io.BytesIO(png)).size != (480,320):
                        raise ValueError("Unexpected artwork dimensions")
                    result[key] = png
            finally:
                browser.close()
        return result

    def preview(self, page, revision, operations, variant):
        """Render the current draft without writing source files or artwork metadata."""
        state = self.state(page)
        if revision != state["revision"]:
            raise ValueError("Source or artwork changed; reload before previewing")
        if not isinstance(variant, str) or variant not in state["pictures"]:
            raise ValueError("Unknown artwork variant")
        layers, _ = self.operations(state, operations)
        return self.render_images(page, layers, [variant])[variant]

    def save(self, page, revision, operations, overwrite=False):
        from server import atomic, cli, Previews
        state = self.state(page)
        if revision != state["revision"]:
            raise ValueError("Source or artwork changed; reload before saving")
        if not operations:
            return state
        if state["externalChange"] and not overwrite:
            raise ValueError("An artwork resource was modified outside this editor; reload and explicitly confirm replacement")
        layers, changes = self.operations(state, operations)
        if layers == state["layers"] and not changes:
            return state
        pictures = self.render_images(page, layers, state["pictures"])
        d = self.designer
        replacements = {}
        if page == "moods" and hidden_mood_names(layers) != hidden_mood_names(state["layers"]):
            from nxwright.source.page_source import page_nx_path
            path = d.source / page_nx_path(page)
            replacements[path] = patch_mood_visibility(path.read_text(encoding="utf-8"),
                                                      state["layers"], layers).encode("utf-8")
        if changes:
            path, before, after = d.patch(page, state["nativeRevision"], changes)
            replacements[path] = after
        for key, name in state["pictures"].items():
            path = d.picture_path(name)
            with Image.open(path) as old:
                if old.size != (480,320) or old.format not in ("PNG","JPEG","BMP"):
                    raise ValueError("Original resource does not match expected artwork format")
                fmt = old.format
            with Image.open(io.BytesIO(pictures[key])) as rendered:
                out = io.BytesIO()
                rendered.convert("RGB").save(out, format=fmt)
                replacements[path] = out.getvalue()
            for old_source in path.parent.glob(path.stem + ".source.*"):
                replacements[old_source] = None
        metadata = self.record_path(page)
        new_hashes = {key: checksum(replacements[d.picture_path(name)]) for key,name in state["pictures"].items()}
        replacements[metadata] = json.dumps({"layers": layers, "hashes": new_hashes}, ensure_ascii=False, indent=2).encode()
        before = {path: path.read_bytes() if path.exists() else None for path in replacements}
        try:
            for path, data in replacements.items():
                if data is None:
                    path.unlink(missing_ok=True)
                else:
                    atomic(path, data)
            cli("check", d.source)
        except Exception:
            for path, data in before.items():
                if data is None:
                    path.unlink(missing_ok=True)
                else:
                    atomic(path, data)
            raise
        d.preview = Previews()
        return self.state(page)
