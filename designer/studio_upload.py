"""Single local Studio upload job. No claim of successful physical installation."""
from __future__ import annotations

import io
import json
import secrets
import shutil
import subprocess
from subprocess import Popen
from shutil import which
import tempfile
import zipfile
from pathlib import Path

from design_bundle import ROOT, sha, source_digest, validate_manifest
from tft_upload import local_ip


class StudioUpload:
    def __init__(self, base_work):
        self.base_work = Path(base_work)
        self.stage = None
        self.process = None
        self.folder = None
        self.outcome = None
        self.transfer_id = None
        self.confirmed_display = None
        self.transfer_target = None
        self.marker = self.base_work / "tft-transfer-pending.json"

    def pending(self):
        return self.marker.exists()

    def recovery_path(self, panel_id):
        import hashlib
        return self.base_work / ("tft-unverified-" + hashlib.sha256(panel_id.encode("utf-8")).hexdigest())

    def blocks_publication(self, panel_id):
        if (self.base_work / "tft-unverified-unknown").exists():
            return True
        if isinstance(panel_id, str) and self.recovery_path(panel_id).exists():
            return True
        if not self.pending():
            return False
        try:
            record = json.loads(self.marker.read_text(encoding="utf-8"))
            target = record["panelId"]
            return not isinstance(target, str) or not target or target == panel_id
        except (OSError, ValueError, KeyError, TypeError):
            return True  # Unknown target: fail closed until recovery is confirmed.

    def active(self):
        return self.process is not None and self.process.poll() is None

    def discard(self):
        if self.active():
            raise ValueError("Een TFT-overdracht is bezig.")
        self.stage = None
        self.confirmed_display = None

    def prepare(self, raw, source):
        self.discard()
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            report = json.loads(archive.read("preflight.json"))
            manifest = validate_manifest(json.loads(archive.read("manifest.json")))
            plan = report["updatePlan"]
            if plan["displayChanged"] is not True or not plan["installedDisplaySha256"]:
                return None
            display = archive.read("display.tft")
        if sha(display) != report["displaySha256"] or manifest["panelId"] != report["panelId"]:
            raise ValueError("Installatiepakket komt niet overeen met de controle.")
        fingerprint = source_digest(source)
        if report.get("sourceSha256") != fingerprint:
            raise ValueError("Grafische bron gewijzigd sinds de build; bouw opnieuw.")
        self.stage = {"id": secrets.token_urlsafe(24), "manifest": manifest, "display": display,
                      "backup": plan["installedDisplaySha256"], "source": fingerprint}
        return self.stage["id"]

    def start(self, body, source):
        if self.active():
            raise ValueError("Er loopt al een TFT-overdracht.")
        if self.pending() or (self.process is not None and self.outcome is None):
            raise ValueError("Controleer eerst de vorige overdracht op het fysieke scherm.")
        stage = self.stage
        if not stage or body.get("stageId") != stage["id"]:
            raise ValueError("Maak eerst een nieuw gecontroleerd installatiepakket.")
        if (validate_manifest(body.get("manifest")) != stage["manifest"]
                or source_digest(source) != stage["source"]
                or body.get("backupSha256") != stage["backup"]):
            raise ValueError("Ontwerp of back-up is gewijzigd; bouw opnieuw.")
        if not isinstance(body.get("panelIp"), str) or not isinstance(body.get("hostIp"), str):
            raise ValueError("Vul lokale IPv4-adressen in.")
        panel, host = local_ip(body["panelIp"]), local_ip(body["hostIp"])
        if panel == host or body.get("confirmIp") != panel:
            raise ValueError("Controleer en bevestig het IP-adres van het paneel.")
        checks = body.get("checks")
        if not isinstance(checks, dict) or set(checks) != {"hardware", "backups", "paused", "uptime"} or any(v is not True for v in checks.values()):
            raise ValueError("Bevestig alle fysieke voorbereidingen.")
        bun = which("bun")
        if not bun or not (ROOT / "firmware" / "secrets.yaml").is_file():
            raise ValueError("Bun en de lokale firmware/secrets.yaml zijn vereist.")
        # Keep the stage on disk while the child is alive, even if Studio closes.
        self.base_work.mkdir(parents=True, exist_ok=True)
        folder = Path(tempfile.mkdtemp(prefix="studio-tft-", dir=self.base_work))
        try:
            display = folder / "display.tft"
            display.write_bytes(stage["display"])
            # Reserve before launching: a server restart must not silently permit another transfer.
            with self.marker.open("x", encoding="utf-8") as marker:
                json.dump({"panelIp": panel, "panelId": stage["manifest"]["panelId"], "folder": folder.name}, marker)
            with (folder / "progress.jsonl").open("wb") as log:
                process = Popen([bun, str(ROOT / "designer" / "tft_transport.ts"), panel, host, str(display)],
                                           cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        except FileExistsError:
            shutil.rmtree(folder, ignore_errors=True)
            raise ValueError("Er bestaat al een openstaande TFT-overdracht.") from None
        except Exception:
            # Keep the marker if launch was attempted. Require manual recovery.
            shutil.rmtree(folder, ignore_errors=True)
            raise
        self.folder, self.process, self.outcome = folder, process, None
        self.transfer_id = stage["id"]
        self.confirmed_display = None
        self.transfer_target = {k: stage[k] for k in ("manifest", "source")}
        self.transfer_target["sha256"] = sha(stage["display"])
        self.stage = None  # one-shot; no retry
        return self.status()

    def confirmed_variant(self, manifest, source):
        """Only a successful, explicitly checked transfer of this exact draft authorizes a variant change."""
        checked = self.confirmed_display
        if not checked or self.blocks_publication(manifest.get("panelId")):
            return None
        if checked["manifest"] != manifest or checked["source"] != source_digest(source):
            return None
        return {"variant": "rooms" if manifest.get("climate") else "standard",
                "sha256": checked["sha256"], "userChecked": True}

    def status(self):
        if self.process is None:
            return {"state": "recovery_required" if self.pending() else "idle", "active": False,
                    "hardwareVerified": False, "requestedOffset": 0, "restartUncertain": self.pending()}
        code = self.process.poll()
        offset, size, last = 0, 0, "connecting"
        with (self.folder / "progress.jsonl").open("rb") as log:
            log.seek(max(0, log.seek(0, 2) - 65536))
            for line in log:
                try:
                    event = json.loads(line)
                    if not isinstance(event, dict):
                        continue
                    kind = event.get("event")
                    if kind == "request":
                        n, total = event.get("offset"), event.get("size")
                        if type(n) is int and type(total) is int and 0 <= n < total <= 64 * 1024 * 1024:
                            offset, size = max(offset, n), total
                    if kind in {"connecting", "command_sent", "request", "connection_failed", "no_requests",
                                "verify_display", "command_uncertain", "setup_failed"}:
                        if kind != "command_sent" or last != "request":
                            last = kind
                except (ValueError, UnicodeError):
                    continue
        return {"state": ("transferring" if last == "request" else last) if code is None else
                ("closed" if self.outcome else "verify_display" if code == 0 else "recovery_required"),
                "active": code is None, "hardwareVerified": False, "requestedOffset": offset, "size": size,
                "lastEvent": last, "exitCode": code, "outcome": self.outcome, "transferId": self.transfer_id}

    def record_verification(self, outcome):
        try:
            record = json.loads(self.marker.read_text(encoding="utf-8"))
            target = record["panelId"]
            if not isinstance(target, str) or not target:
                raise ValueError("Invalid panel")
            path = self.recovery_path(target)
        except (OSError, ValueError, KeyError, TypeError):
            path = self.base_work / "tft-unverified-unknown"
        if outcome == "recovery_checked":
            path.touch()
        elif path.name == "tft-unverified-unknown":
            raise ValueError("Onbekend paneel: controleer de herstelgegevens handmatig.")
        else:
            path.unlink(missing_ok=True)

    def acknowledge(self, outcome):
        if self.active() or outcome not in ("display_checked", "recovery_checked"):
            raise ValueError("Controleer eerst het gestopte proces en het fysieke scherm.")
        if self.process is None:
            if not self.pending() or outcome != "recovery_checked":
                raise ValueError("Controleer na een herstart eerst dat de oude uploader is gestopt en het paneel veilig is.")
            self.record_verification(outcome)
            self.marker.unlink()
            self.outcome = outcome
            return {"state": "closed", "active": False, "hardwareVerified": False, "requestedOffset": 0, "outcome": outcome}
        if self.process.returncode != 0 and outcome != "recovery_checked":
            raise ValueError("Volg eerst de herstelprocedure.")
        if not self.pending():
            raise ValueError("Deze overdracht is al afgesloten.")
        self.record_verification(outcome)
        self.outcome = outcome
        self.confirmed_display = self.transfer_target if outcome == "display_checked" else None
        self.marker.unlink(missing_ok=True)
        return self.status()
