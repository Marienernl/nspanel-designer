"""Prepare verified installation files locally. Never contact Homey or the NSPanel."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from design_bundle import ROOT, MAX_ZIP, _verified_bundle, json_bytes, load_json, sha

MAX_CATALOG = 8 * 1024 * 1024


def bounded_read(path, limit):
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if not 0 < len(raw) <= limit:
        raise ValueError("Invalid input size: " + path.name)
    return raw


def validate_catalog(manifest, catalog):
    """Check targets before compilation as well as when inspecting a built ZIP."""
    runtime = shutil.which("bun") or shutil.which("node")
    if not runtime:
        raise ValueError("Install Bun or Node.js")
    payload = json_bytes({"manifest": manifest, "catalog": catalog})
    if len(payload) > MAX_CATALOG + 256 * 1024:
        raise ValueError("Catalog too large")
    check = subprocess.run([runtime, str(Path(__file__).with_name("validate_install.cjs"))],
                           input=payload, capture_output=True, timeout=15, cwd=ROOT)
    if check.returncode:
        raise ValueError(check.stderr.decode("utf-8", errors="replace").strip())
    return load_json(check.stdout)


def update_plan(manifest, previous, display_sha, installed_sha=None):
    """Compare actual build bytes against a user-identified installed-file backup.
    A supplied hash is not hardware evidence; absent backup means unknown.
    """
    if installed_sha is not None and (not isinstance(installed_sha, str)
                                      or not re.fullmatch(r"[a-f0-9]{64}", installed_sha)):
        raise ValueError("Invalid installed display fingerprint")
    settings_changed = manifest != previous
    climate_changed = bool(manifest.get("climate")) != bool((previous or {}).get("climate"))
    display_changed = None if installed_sha is None else installed_sha != display_sha
    if display_changed is None:
        action = "unknown"
    elif display_changed:
        action = "display-and-settings" if settings_changed else "display-only"
    else:
        action = "settings-only" if settings_changed else "no-change"
    return {"action": action, "displayChanged": display_changed,
            "settingsChanged": settings_changed,
            "climateVariantChanged": climate_changed,
            "settingsMethod": ("after-confirmed-transfer" if display_changed is True
                               else "manual" if climate_changed or display_changed is None
                               else "direct") if settings_changed else "none",
            "installedDisplaySha256": installed_sha,
            "hardwareVerified": False}


def preflight(bundle, catalog, reference, installed_display_sha=None):
    result, files = _verified_bundle(bundle)
    if result["metadata"]["baseTftSha256"] != sha(reference):
        raise ValueError("Bundle reference TFT does not match this repository")
    checked = validate_catalog(result["manifest"], catalog)
    previous = checked.pop("previous")
    report = {
        "format": "nspanel-install-preflight", "version": 1,
        **checked, "variant": result["metadata"]["variant"],
        "displaySha256": result["metadata"]["files"]["display.tft"]["sha256"],
        "sourceSha256": result["metadata"]["sourceSha256"],
        "referenceSha256": sha(reference),
        "previousManifestPresent": previous is not None,
        "offlineOnly": True,
        "hardwareVerified": False,
        "updatePlan": update_plan(result["manifest"], previous, result["metadata"]["files"]["display.tft"]["sha256"], installed_display_sha),
        "warnings": [
            "Catalog freshness and installed app/firmware versions are not verified.",
            "Only use a trusted self-built bundle; hashes do not authenticate TFT content.",
            "Update plan compares a user-identified backup, not the actual installed display.",
            "Back up the currently installed TFT and full Homey configuration separately.",
            "The reference TFT is not necessarily the currently installed TFT.",
            "Complete hardware baseline tests before flashing; no automatic installation."
        ]
    }
    output = {"display.tft": files["display.tft"],
              "manifest.json": json_bytes(result["manifest"]),
              "reference-original.tft": reference,
              "preflight.json": json_bytes(report)}
    if previous is not None:
        output["previous-manifest.json"] = json_bytes(previous)
    return report, output


def build_installation(designer, manifest, catalog, installed_display_sha=None):
    """Reject invalid targets before the expensive TFT compilation."""
    import io
    import zipfile
    from design_bundle import build_bundle, validate_manifest
    from server import FIRMWARE
    manifest = validate_manifest(manifest)
    validate_catalog(manifest, catalog)
    raw = build_bundle(designer, manifest)
    report, files = preflight(raw, catalog, FIRMWARE.read_bytes(), installed_display_sha)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return out.getvalue()


def prepare(bundle_path, catalog_path, output_path):
    from server import FIRMWARE
    output = output_path.resolve()
    if output.exists() or output.is_relative_to(ROOT / "tft") or any(p in {"source", "artwork"} for p in output.parts):
        raise ValueError("Choose a new output directory outside source, artwork and original TFT directories")
    if not output.parent.is_dir():
        raise ValueError("Output parent directory must already exist")
    report, files = preflight(bounded_read(bundle_path, MAX_ZIP),
                              load_json(bounded_read(catalog_path, MAX_CATALOG)),
                              FIRMWARE.read_bytes())
    # Stage all files before publication. No paths from the archive are extracted.
    with tempfile.TemporaryDirectory(prefix=".preflight-", dir=output.parent) as temp:
        stage = Path(temp) / "prepared"
        stage.mkdir()
        for name, data in files.items():
            (stage / name).write_bytes(data)
        if output.exists():
            raise ValueError("Output already exists")
        stage.rename(output)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(prepare(args.bundle, args.catalog, args.output), indent=2, ensure_ascii=False))
    print("Prepared local files only. Nothing installed.")


if __name__ == "__main__":
    main()
