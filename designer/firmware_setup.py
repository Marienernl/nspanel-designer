"""Local ESPHome readiness, compile and explicitly confirmed installation."""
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
    """Compile and upload locally; never expose compiler logs or credentials."""
    def __init__(self, base_work):
        self.base_work = Path(base_work)
        self.process = None
        self.fingerprint = None
        self.operation = "compile"
        self.outcome = None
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
        self.status()
        if self.active() or self.marker.exists():
            raise ValueError("Er loopt al een build of een eerdere build is onderbroken.")
        if not version("esphome"):
            raise ValueError("Installeer ESPHome eerst in dezelfde Python-omgeving als Studio.")
        self.fingerprint = self.source_fingerprint()
        self.operation = "compile"
        self.outcome = None
        self.base_work.mkdir(parents=True, exist_ok=True)
        with self.marker.open("x", encoding="utf-8") as marker:
            marker.write("pending")
        try:
            self.process = subprocess.Popen(
                [sys.executable, "-m", "esphome", "compile", "nspanel.yaml"],
                cwd=ROOT / "firmware", stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            self.process = None
            self.marker.unlink(missing_ok=True)
            raise ValueError("ESPHome kon niet worden gestart.") from None
        return self.status()

    def status(self):
        state = "idle"
        if self.process is not None:
            code = self.process.poll()
            if code is None:
                state = "installing" if self.operation == "upload" else "compiling"
            else:
                if self.operation == "upload":
                    return {"state": self.outcome or ("verify_firmware" if code == 0 else "recovery_required"), "active": False, "hardwareVerified": False}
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
            return {"state": state, "active": False, "hardwareVerified": False,
                    "interruptedUpload": self.marker.read_text(encoding="utf-8") != "pending"}
        return {"state": state, "active": state in ("compiling", "installing"), "hardwareVerified": False}

    def acknowledge_interrupted(self, recovery_confirmed=False):
        if self.process is not None or not self.marker.exists():
            raise ValueError("Er is geen onderbroken build om te bevestigen.")
        if self.marker.read_text(encoding="utf-8") != "pending" and recovery_confirmed is not True:
            raise ValueError("Bevestig ook dat het paneel veilig is hersteld.")
        self.marker.unlink()
        return self.status()


    def install(self, body):
        import subprocess
        import sys
        from tft_upload import local_ip
        if self.status()["state"] != "compiled" or self.marker.exists():
            raise ValueError("Compileer eerst de actuele firmware.")
        route = body.get("route")
        target = body.get("target")
        if not isinstance(target, str) or body.get("confirmTarget") != target:
            raise ValueError("Bevestig het exacte installatieadres of de seriële poort.")
        checks = body.get("checks")
        if not isinstance(checks, dict) or set(checks) != {"model", "safe", "backup", "paused"} or any(v is not True for v in checks.values()):
            raise ValueError("Bevestig alle veiligheids- en herstelvoorwaarden.")
        if route == "new":
            if target not in {p["device"] for p in report()["ports"] if p["usb"]}:
                raise ValueError("Selecteer een actuele USB-seriële poort.")
        elif route == "existing":
            target = local_ip(target)
        else:
            raise ValueError("Onbekende installatieroute.")
        if target.startswith("-"):
            raise ValueError("Ongeldige installatiebestemming.")
        if self.source_fingerprint() != self.fingerprint:
            raise ValueError("Configuratie gewijzigd. Compileer opnieuw.")
        with self.marker.open("x", encoding="utf-8") as marker:
            marker.write("upload")
        self.operation = "upload"
        self.outcome = None
        self.process = None
        try:
            self.process = subprocess.Popen(
                [sys.executable, "-m", "esphome", "upload", "nspanel.yaml", "--device", target],
                cwd=ROOT / "firmware", stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            raise ValueError("Upload kon niet worden gestart. Controleer het paneel en het proces.") from None
        return self.status()

    def acknowledge_install(self, outcome):
        state = self.status()["state"]
        if state not in ("verify_firmware", "recovery_required") or outcome not in ("checked", "recovered"):
            raise ValueError("Controleer eerst de gestopte installatie en het fysieke paneel.")
        if state == "recovery_required" and outcome != "recovered":
            raise ValueError("Volg eerst de herstelprocedure.")
        self.outcome = "verified" if outcome == "checked" else "recovered"
        self.marker.unlink(missing_ok=True)
        return self.status()


def create_configuration(body):
    """Create a new secrets file exclusively; never read or replace existing credentials."""
    import base64
    import json
    import os
    import secrets
    if not isinstance(body, dict) or body.get("route") != "new":
        raise ValueError("Gebruik voor bestaande panelen de oorspronkelijke configuratie.")
    if body.get("confirmed") is not True:
        raise ValueError("Bevestig het aanmaken van een nieuwe configuratie.")
    ssid, password = body.get("ssid"), body.get("password")
    if not isinstance(ssid, str) or not 1 <= len(ssid.encode("utf-8")) <= 32 or any(ord(c) < 32 or ord(c) == 127 for c in ssid):
        raise ValueError("Vul een geldige wifi-netwerknaam in (1 tot 32 bytes).")
    if not isinstance(password, str) or not 8 <= len(password.encode("utf-8")) <= 63 or any(ord(c) < 32 or ord(c) == 127 for c in password):
        raise ValueError("Vul een wifi-wachtwoord van 8 tot 63 bytes in.")
    path = ROOT / "firmware" / "secrets.yaml"
    values = {"wifi_ssid": ssid, "wifi_password": password,
              "api_encryption_key": base64.b64encode(secrets.token_bytes(32)).decode("ascii"),
              "ota_password": secrets.token_hex(24)}
    data = "".join(key + ": " + json.dumps(value, ensure_ascii=False) + "\n" for key, value in values.items())
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        raise ValueError("Er bestaat al een lokale configuratie. Deze blijft ongewijzigd.") from None
    except OSError:
        raise ValueError("De lokale configuratie kon niet worden aangemaakt.") from None
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
    except OSError:
        raise ValueError("Opslaan mislukt. Controleer het lokale secrets.yaml voordat je verdergaat.") from None
    return {"configurationPresent": True, "created": True}


def reveal_api_key(body):
    """Read only the API encryption key after explicit local confirmation."""
    import base64
    if not isinstance(body, dict) or body.get("confirmed") is not True:
        raise ValueError("Bevestig dat je de lokale API-sleutel wilt tonen.")
    path = ROOT / "firmware" / "secrets.yaml"
    try:
        import yaml
        if not path.is_file() or path.stat().st_size > 65536:
            raise ValueError()
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        key = data.get("api_encryption_key") if isinstance(data, dict) else None
        if not isinstance(key, str) or len(base64.b64decode(key, validate=True)) != 32:
            raise ValueError()
    except Exception:
        raise ValueError("Geen geldige lokale API-sleutel gevonden. Controleer secrets.yaml en de ESPHome-installatie.") from None
    return {"apiKey": key}
