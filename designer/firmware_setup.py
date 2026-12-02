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


class FirmwareBuild:
    """Compile the existing firmware locally, never upload or expose compiler logs."""
    def __init__(self, base_work):
        self.base_work = Path(base_work)
        self.process = None
        self.fingerprint = None
        self.marker = self.base_work / "firmware-build-pending"

    def active(self):
        return self.process is not None and self.process.poll() is None

    def source_fingerprint(self):
        import hashlib
        digest = hashlib.sha256()
        for name in ("nspanel.yaml", "nspanel_ui.h", "secrets.yaml"):
            path = ROOT / "firmware" / name
            if not path.is_file() or path.stat().st_size > 2 * 1024 * 1024:
                raise ValueError("Firmwarebron of lokale configuratie ontbreekt of is te groot.")
            digest.update(name.encode())
            digest.update(path.read_bytes())
        return digest.digest()

    def start(self):
        import subprocess
        import sys
        if self.active() or self.marker.exists():
            raise ValueError("Er loopt al een build of een eerdere build is onderbroken.")
        if not version("esphome"):
            raise ValueError("Installeer ESPHome eerst in dezelfde Python-omgeving als Studio.")
        self.fingerprint = self.source_fingerprint()
        self.base_work.mkdir(parents=True, exist_ok=True)
        with self.marker.open("x", encoding="utf-8") as marker:
            marker.write("pending")
        try:
            self.process = subprocess.Popen(
                [sys.executable, "-m", "esphome", "compile", "nspanel.yaml"],
                cwd=ROOT / "firmware", stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            self.marker.unlink(missing_ok=True)
            raise ValueError("ESPHome kon niet worden gestart.") from None
        return self.status()

    def status(self):
        state = "idle"
        if self.process is not None:
            code = self.process.poll()
            if code is None:
                state = "compiling"
            else:
                self.marker.unlink(missing_ok=True)
                if code != 0:
                    state = "failed"
                else:
                    try:
                        state = "compiled" if self.fingerprint == self.source_fingerprint() else "source_changed"
                    except (ValueError, OSError):
                        state = "source_changed"
        elif self.marker.exists():
            state = "interrupted"
        return {"state": state, "active": state == "compiling", "hardwareVerified": False}

    def acknowledge_interrupted(self):
        if self.process is not None or not self.marker.exists():
            raise ValueError("Er is geen onderbroken build om te bevestigen.")
        self.marker.unlink()
        return self.status()
