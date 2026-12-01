"""Prepare or launch the upstream TFT uploader with explicit local safeguards.

This helper does not flash ESPHome, disable Homey, publish a manifest, or
assert that the screen was updated. Run only on a physically tested panel.
"""
from __future__ import annotations

import argparse
import io
import ipaddress
import json
import shutil
import stat
import subprocess
import tempfile
import zipfile
from pathlib import Path

from design_bundle import ROOT, LIMITS, load_json, sha, validate_manifest
from install_preflight import bounded_read, update_plan

MEMBER_LIMITS = {"display.tft": LIMITS["display.tft"],
                 "reference-original.tft": LIMITS["display.tft"],
                 "manifest.json": LIMITS["manifest.json"],
                 "previous-manifest.json": LIMITS["manifest.json"],
                 "preflight.json": 256 * 1024}
REQUIRED = set(MEMBER_LIMITS) - {"previous-manifest.json"}
MAX_PACKAGE = sum(MEMBER_LIMITS.values()) + 64 * 1024
LAN = tuple(ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))


def local_ip(value):
    try:
        addr = ipaddress.IPv4Address(value)
    except ValueError:
        raise ValueError("Provide a local IPv4 address, not a URL or hostname.") from None
    if not any(addr in net for net in LAN):
        raise ValueError("Only private LAN IPv4 addresses are supported.")
    return str(addr)


def inspect_installation(raw, panel_id, backup, reference):
    """Treat the ZIP as untrusted data; never extract supplied paths."""
    if not 0 < len(raw) <= MAX_PACKAGE or not 0 < len(backup) <= LIMITS["display.tft"]:
        raise ValueError("Invalid package or backup size")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        names = {i.filename for i in infos}
        if len(infos) != len(names) or not REQUIRED <= names <= set(MEMBER_LIMITS):
            raise ValueError("Unexpected or duplicate installation package members")
        files = {}
        for info in infos:
            if (info.is_dir() or stat.S_ISLNK(info.external_attr >> 16) or info.flag_bits & 1
                    or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                    or not 0 < info.file_size <= MEMBER_LIMITS[info.filename]):
                raise ValueError("Invalid package member: " + info.filename)
            with archive.open(info) as stream:
                data = stream.read(MEMBER_LIMITS[info.filename] + 1)
            if len(data) != info.file_size:
                raise ValueError("Invalid package member length")
            files[info.filename] = data
    report = load_json(files["preflight.json"])
    manifest = validate_manifest(load_json(files["manifest.json"]))
    previous = validate_manifest(load_json(files["previous-manifest.json"])) if "previous-manifest.json" in files else None
    if not panel_id or panel_id != manifest["panelId"] or (previous and previous["panelId"] != panel_id):
        raise ValueError("Selected panel does not match installation package")
    if (not isinstance(report, dict) or report.get("format") != "nspanel-install-preflight"
            or report.get("version") != 1 or report.get("panelId") != panel_id
            or report.get("manifestVersion") != manifest["version"]
            or report.get("variant") != ("rooms" if manifest.get("climate") else "standard")
            or report.get("previousManifestPresent") != (previous is not None)
            or report.get("displaySha256") != sha(files["display.tft"])
            or report.get("referenceSha256") != sha(reference)
            or files["reference-original.tft"] != reference):
        raise ValueError("Installation package does not match its preflight report or reference")
    backup_sha = sha(backup)
    prior_plan = report.get("updatePlan")
    if prior_plan is not None:
        if not isinstance(prior_plan, dict):
            raise ValueError("Invalid update plan")
        recorded = prior_plan.get("installedDisplaySha256")
        if recorded is not None and recorded != backup_sha:
            raise ValueError("Backup differs from the one selected during preparation")
    plan = update_plan(manifest, previous, sha(files["display.tft"]), backup_sha)
    return plan, files["display.tft"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--panel-id", required=True, help="Homey panel ID printed in preflight.json")
    parser.add_argument("--panel-ip", required=True)
    parser.add_argument("--host-ip", required=True, help="Local computer IP reachable by the selected panel")
    parser.add_argument("--backup", required=True, type=Path, help="File actually installed on the selected panel")
    parser.add_argument("--execute", action="store_true", help="Launch uploader only after interactive confirmation")
    args = parser.parse_args()
    panel, host = local_ip(args.panel_ip), local_ip(args.host_ip)
    if panel == host:
        raise ValueError("Computer and panel must have different IP addresses")
    from server import FIRMWARE
    plan, display = inspect_installation(bounded_read(args.package, MAX_PACKAGE), args.panel_id,
                                        bounded_read(args.backup, LIMITS["display.tft"]), FIRMWARE.read_bytes())
    print(json.dumps({"panelId": args.panel_id, "panelIp": panel, "hostIp": host,
                      "updatePlan": plan}, indent=2))
    if not plan["displayChanged"]:
        print("No TFT difference from the supplied backup. No upload started.")
        return
    if not args.execute:
        print("Dry run only. No connection or upload started.")
        return
    bun = shutil.which("bun")
    if not bun or not (ROOT / "firmware" / "secrets.yaml").is_file():
        raise ValueError("Install Bun and configure the existing firmware/secrets.yaml first")
    print("Only proceed if physical tests A/B/C passed, the backup really belongs to this panel,")
    print("the Homey NSPanel app is disabled, and the panel has been running for at least 60 seconds.")
    print("Keep the computer, panel and network powered until the upload finishes. Do not retry automatically.")
    if input("Type the selected panel IP to confirm: ").strip() != panel:
        print("Cancelled. No upload started.")
        return
    with tempfile.TemporaryDirectory(prefix="nspanel-verified-upload-") as directory:
        path = Path(directory) / "display.tft"
        path.write_bytes(display)
        result = subprocess.run([bun, str(ROOT / "scripts" / "upload-tft.ts"),
                                 "--panel", panel, "--host", host, "--file", str(path)], cwd=ROOT)
    print("Uploader exited with code", result.returncode)
    print("The exit code is not proof of installation. Check the physical display and ESPHome logs.")
    print("Only activate the matching Homey settings after the display has been verified.")
    if result.returncode:
        raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
