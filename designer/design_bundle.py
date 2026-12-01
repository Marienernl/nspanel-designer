"""Versioned, offline design packages. Never flash or change Homey settings."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import shutil
import stat
import subprocess
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORMAT = "nspanel-design-bundle"
LIMITS = {"bundle.json": 16 * 1024, "manifest.json": 128 * 1024,
          "display.tft": 64 * 1024 * 1024}
MAX_ZIP = sum(LIMITS.values()) + 64 * 1024


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def load_json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate JSON field")
            result[key] = value
        return result

    def reject_constant(value):
        raise ValueError("Invalid JSON constant: " + value)

    return json.loads(data.decode("utf-8"), object_pairs_hook=pairs, parse_constant=reject_constant)


def validate_manifest(raw):
    data = json_bytes(raw)
    if len(data) > LIMITS["manifest.json"]:
        raise ValueError("Manifest too large")
    runtime = shutil.which("bun") or shutil.which("node")
    if not runtime:
        raise ValueError("Install Bun or Node.js to validate the shared Homey manifest.")
    result = subprocess.run([runtime, str(Path(__file__).with_name("validate_manifest.cjs"))],
                            input=data, capture_output=True, timeout=15, cwd=ROOT)
    if result.returncode:
        raise ValueError(result.stderr.decode("utf-8", errors="replace").strip())
    return load_json(result.stdout)


def variant(manifest):
    return "rooms" if manifest.get("climate") else "standard"


def source_digest(source):
    h = hashlib.sha256()
    for path in sorted(source.rglob("*"), key=lambda p: p.relative_to(source).as_posix()):
        if path.is_symlink() or (not path.is_dir() and not path.is_file()):
            raise ValueError("Unsupported source entry")
        if path.is_file():
            h.update(json_bytes(path.relative_to(source).as_posix()))
            with path.open("rb") as stream:
                h.update(hashlib.file_digest(stream, "sha256").digest())
    return h.hexdigest()


def _pack(manifest, display, source_sha, base_sha):
    files = {"manifest.json": json_bytes(manifest), "display.tft": display}
    meta = {"format": FORMAT, "version": 1, "template": manifest["template"],
            "variant": variant(manifest), "sourceSha256": source_sha,
            "baseTftSha256": base_sha,
            "files": {name: {"sha256": sha(data), "size": len(data)}
                      for name, data in files.items()}}
    files["bundle.json"] = json_bytes(meta)
    for name, data in files.items():
        if not 0 < len(data) <= LIMITS[name]:
            raise ValueError("Invalid bundle member size: " + name)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return out.getvalue()


def _verified_bundle(raw):
    """Validate integrity and schema only, not provenance or physical display compatibility.
    Never extract archive paths or execute any content.
    """
    if not 0 < len(raw) <= MAX_ZIP:
        raise ValueError("Invalid ZIP size")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        if len(infos) != len(LIMITS) or {i.filename for i in infos} != set(LIMITS):
            raise ValueError("Unexpected, missing or duplicate ZIP members")
        files = {}
        for info in infos:
            mode = info.external_attr >> 16
            if (info.is_dir() or stat.S_ISLNK(mode) or info.flag_bits & 1
                    or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                    or not 0 < info.file_size <= LIMITS[info.filename]):
                raise ValueError("Unsupported ZIP member: " + info.filename)
            with archive.open(info) as stream:
                data = stream.read(LIMITS[info.filename] + 1)
            if len(data) != info.file_size:
                raise ValueError("Invalid ZIP member length")
            files[info.filename] = data
    meta = load_json(files["bundle.json"])
    manifest = validate_manifest(load_json(files["manifest.json"]))
    if not isinstance(meta, dict) or set(meta) != {
            "format", "version", "template", "variant", "sourceSha256", "baseTftSha256", "files"}:
        raise ValueError("Invalid bundle metadata")
    if (meta["format"] != FORMAT or type(meta["version"]) is not int or meta["version"] != 1
            or meta["template"] != manifest["template"] or meta["variant"] != variant(manifest)):
        raise ValueError("Incompatible bundle format, template or display variant")
    for key in ("sourceSha256", "baseTftSha256"):
        if not isinstance(meta[key], str) or not re.fullmatch(r"[a-f0-9]{64}", meta[key]):
            raise ValueError("Invalid source fingerprint")
    expected = {name: {"sha256": sha(files[name]), "size": len(files[name])}
                for name in ("manifest.json", "display.tft")}
    if meta["files"] != expected:
        raise ValueError("Bundle checksum or size mismatch")
    return {"metadata": meta, "manifest": manifest}, files


def inspect_bundle(raw):
    return _verified_bundle(raw)[0]


def build_bundle(designer, raw_manifest):
    """Compile the selected workspace snapshot; never reuse an old build."""
    from server import Designer, FIRMWARE
    from build_rooms import build_rooms

    manifest = validate_manifest(raw_manifest)
    before = source_digest(designer.source)
    base_sha = sha(FIRMWARE.read_bytes())
    with tempfile.TemporaryDirectory(prefix="nspanel-bundle-") as tmp:
        work = Path(tmp) / "workspace"
        shutil.copytree(designer.source, work / "source")
        if source_digest(work / "source") != before:
            raise ValueError("Source changed during snapshot; build again.")
        if variant(manifest) == "rooms":
            out = Path(tmp) / "rooms"
            build_rooms(work, out)
            display = out / "nspanel_rooms.tft"
        else:
            snapshot = Designer(work)
            snapshot.build()
            display = work / "build" / FIRMWARE.name
        if source_digest(designer.source) != before or sha(FIRMWARE.read_bytes()) != base_sha:
            raise ValueError("Source or reference TFT changed during build; build again.")
        if not 0 < display.stat().st_size <= LIMITS["display.tft"]:
            raise ValueError("Invalid compiled display size")
        raw = _pack(manifest, display.read_bytes(), before, base_sha)
        inspect_bundle(raw)
        return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("manifest", type=Path)
    build.add_argument("output", type=Path)
    build.add_argument("--work", type=Path, default=ROOT / ".designer")
    check = sub.add_parser("inspect")
    check.add_argument("bundle", type=Path)
    args = parser.parse_args()
    if args.command == "inspect":
        with args.bundle.open("rb") as stream:
            print(json.dumps(inspect_bundle(stream.read(MAX_ZIP + 1)), indent=2, ensure_ascii=False))
        return
    from server import Designer, atomic
    output = args.output.resolve()
    if (output.suffix.lower() != ".zip" or output.exists()
            or output.is_relative_to(args.work.resolve() / "source")
            or output.is_relative_to(ROOT / "tft")):
        raise ValueError("Choose a new ZIP file outside original and editable source directories.")
    with args.manifest.open("rb") as stream:
        manifest = stream.read(LIMITS["manifest.json"] + 1)
    if len(manifest) > LIMITS["manifest.json"]:
        raise ValueError("Manifest too large")
    raw = build_bundle(Designer(args.work), load_json(manifest))
    if output.exists():
        raise ValueError("Output already exists.")
    atomic(output, raw)
    print(output)


if __name__ == "__main__":
    main()
