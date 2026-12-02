"""Read-only local ESPHome readiness and serial-device enumeration."""
import importlib.metadata
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def version(package):
    try:
        return importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError:
        return None


def report():
    ports = []
    serial_error = False
    try:
        from serial.tools.list_ports import comports
        ports = [{"device": str(p.device), "description": str(p.description)[:160],
                  "usb": p.vid is not None and p.pid is not None}
                 for p in comports() if p.device]
        ports.sort(key=lambda p: p["device"])
    except (ImportError, OSError):
        serial_error = True
    folder = ROOT / "firmware"
    return {"esphome": version("esphome"), "esphomeCommand": bool(shutil.which("esphome")),
            "serialAvailable": not serial_error, "ports": ports,
            "configurationPresent": (folder / "secrets.yaml").is_file(),
            "sourcePresent": all((folder / name).is_file() for name in ("nspanel.yaml", "nspanel_ui.h")),
            "model": "Sonoff NSPanel EU (original)", "hardwareVerified": False,
            "note": "Detected ports do not identify a connected panel. No serial port was opened."}
