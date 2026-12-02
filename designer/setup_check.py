"""Local prerequisite report, runnable before the designer dependencies exist.

No network, package installation, Homey API, firmware commands or secret reads.
Browser check only detects the locally installed executable, not launch success.
"""
from __future__ import annotations

import argparse
import importlib.metadata
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = (Path(__file__).with_name("VERSION")).read_text(encoding="utf-8").strip()


def package_version(name):
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def command_version(name):
    path = shutil.which(name)
    if not path:
        return None
    try:
        result = subprocess.run([path, "--version"], capture_output=True, text=True,
                                timeout=5, errors="replace", cwd=ROOT)
        return result.stdout.strip()[:120] if result.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def chromium_present():
    if not package_version("playwright"):
        return False
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            return Path(pw.chromium.executable_path).is_file()
    except Exception:
        return False


def report():
    checks = []
    def add(key, ok, detail, required=True):
        checks.append({"id": key, "ok": bool(ok), "detail": detail, "required": required})

    add("python", sys.version_info >= (3, 11), ".".join(map(str, sys.version_info[:3])))
    for name in ("nxwright", "Pillow", "tomli_w", "playwright"):
        version = package_version(name)
        add(name.lower(), version is not None, version or "Niet geïnstalleerd")
    for name in ("zeroconf", "esphome", "pyserial"):
        version = package_version(name)
        add(name, version is not None, version or "Niet geïnstalleerd; alleen nodig voor de betreffende installatie- of netwerkfunctie", False)
    add("chromium", chromium_present(), "Lokaal browserbestand aanwezig indien groen")
    bun = command_version("bun")
    add("bun", bun is not None, bun or "Niet gevonden in PATH")
    git = command_version("git")
    add("git", git is not None, git or "Niet gevonden in PATH", False)
    add("homey_dependencies", (ROOT / "node_modules/homey-api/package.json").is_file(),
        "Homey-projectafhankelijkheden aanwezig indien groen", False)
    add("original_assets", all((ROOT / "tft/nextion" / name).is_file()
        for name in ("nspanel_soft_dark.HMI", "nspanel_soft_dark.tft")),
        "Oorspronkelijke HMI en TFT aanwezig indien groen")
    return {"designerVersion": VERSION, "checks": checks, "studioPrerequisitesPresent": all(c["ok"] for c in checks if c["required"]),
            "hardwareVerified": False, "homeyConnected": False,
            "note": "Lokale aanwezigheid, geen compatibiliteitsbewijs. Geen hardware of Homey benaderd."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args()
    result = report()
    if args.json:
        print(json.dumps(result, ensure_ascii=True, indent=2))
    else:
        print("NSPanel Designer " + VERSION)
        for c in result["checks"]:
            status = "OK" if c["ok"] else "ONTBREEKT" if c["required"] else "OPTIONEEL"
            print(f"{status:10} {c['id']}: {c['detail']}")
        print(result["note"])
    return 0 if result["studioPrerequisitesPresent"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
