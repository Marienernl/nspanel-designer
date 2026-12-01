import tempfile
import io
import zipfile
import unittest
from pathlib import Path
from unittest.mock import patch

from design_bundle import _pack, sha, json_bytes
from install_preflight import preflight, prepare, build_installation
from test_design_bundle import manifest
from server import FIRMWARE
from tft_upload import inspect_installation, local_ip


def catalog():
    return {"format": "nspanel-design-catalog", "version": 1, "panelId": "panel-test",
            "slots": [{"type": "locked", "label": "Legacy"}] + [None] * 7,
            "design": manifest(), "flows": [],
            "devices": [{"id": "lamp", "name": "Lamp", "capabilities": ["dim"],
                         "capabilitiesObj": {"dim": {"type": "number", "setable": True,
                             "getable": True, "min": 0, "max": 1, "step": 0.05}}}]}


def design():
    m = manifest()
    m["version"] = 3
    m["components"] = [{"slot": 1, "label": "Dim", "icon": "", "display": {"kind": "label"},
                        "action": {"kind": "capability", "deviceId": "lamp", "capability": "dim",
                                   "mode": "set", "value": 0.5}}]
    return m


class InstallPreflightTests(unittest.TestCase):
    def setUp(self):
        self.ref = b"reference TFT for unit tests"
        self.bundle = _pack(design(), b"test display", "a" * 64, sha(self.ref))

    def test_preflight_returns_only_expected_files(self):
        c = catalog()
        c["token"] = "private-token"
        report, files = preflight(self.bundle, c, self.ref)
        self.assertEqual(report["occupied"], [1])
        self.assertEqual(report["manifestVersion"], 3)
        self.assertEqual(report["variant"], "standard")
        self.assertTrue(report["offlineOnly"])
        self.assertFalse(report["hardwareVerified"])
        self.assertEqual(files["display.tft"], b"test display")
        self.assertEqual(files["reference-original.tft"], self.ref)
        self.assertEqual(set(files), {"display.tft", "manifest.json", "reference-original.tft",
                                     "previous-manifest.json", "preflight.json"})
        self.assertNotIn(b"private-token", b"".join(files.values()))
        c["design"] = None
        self.assertNotIn("previous-manifest.json", preflight(self.bundle, c, self.ref)[1])

    def test_update_plan_requires_confirmed_backup_and_distinguishes_changes(self):
        same = sha(b"test display")
        other = sha(b"old display")
        c = catalog()
        for old, digest, expected in (
            (c["design"], None, "unknown"),
            (c["design"], same, "settings-only"),
            (c["design"], other, "display-and-settings"),
            (design(), same, "no-change"),
            (design(), other, "display-only"),
        ):
            with self.subTest(expected=expected):
                report, files = preflight(self.bundle, {**c, "design": old}, self.ref, digest)
                plan = report["updatePlan"]
                self.assertEqual(plan["action"], expected)
                self.assertFalse(plan["hardwareVerified"])
                self.assertEqual(plan["installedDisplaySha256"], digest)
                self.assertEqual(plan["settingsChanged"], old != design())
                self.assertIn(expected.encode(), files["preflight.json"])
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            preflight(self.bundle, c, self.ref, "not-a-hash")

    def test_screen_change_report_and_legacy_catalog(self):
        m = design()
        m["version"] = 4
        m["pages"].append("screensaver")
        m["screen"] = {"screensaverMinutes": 5, "screensaverBrightness": 0}
        raw = _pack(m, b"display", "a" * 64, sha(self.ref))
        c = catalog()
        c["screen"] = {"screensaverMinutes": 15, "screensaverBrightness": 25}
        report, _ = preflight(raw, c, self.ref)
        self.assertEqual(report["screenChange"], {"before": c["screen"], "after": m["screen"], "override": True})
        c["design"] = m
        report, _ = preflight(self.bundle, c, self.ref)
        self.assertEqual(report["screenChange"], {"before": m["screen"], "after": c["screen"], "override": False})
        del c["screen"]
        c["design"] = None
        report, _ = preflight(raw, c, self.ref)
        self.assertIsNone(report["screenChange"]["before"])

    def test_wrong_panel_stale_devices_readonly_and_wrong_reference_refused(self):
        for c in ({**catalog(), "panelId": "other"}, {**catalog(), "devices": []},
                  {**catalog(), "panelId": "demo"}, {**catalog(), "version": 2}):
            with self.subTest(c=c), self.assertRaises(ValueError):
                preflight(self.bundle, c, self.ref)
        c = catalog()
        c["devices"][0]["capabilitiesObj"]["dim"]["setable"] = False
        with self.assertRaises(ValueError):
            preflight(self.bundle, c, self.ref)
        with self.assertRaisesRegex(ValueError, "reference TFT"):
            preflight(self.bundle, catalog(), b"another TFT")

    def test_invalid_targets_do_not_start_compilation(self):
        with patch("design_bundle.build_bundle") as build:
            with self.assertRaises(ValueError):
                build_installation(None, design(), {**catalog(), "panelId": "other"})
            build.assert_not_called()

    def test_verified_uploader_never_accepts_wrong_panel_or_changed_payload(self):
        def pack(files):
            out = io.BytesIO()
            with zipfile.ZipFile(out, "w") as archive:
                for name, data in files.items():
                    archive.writestr(name, data)
            return out.getvalue()
        backup = b"installed display"
        report, files = preflight(self.bundle, catalog(), self.ref, sha(backup))
        plan, display = inspect_installation(pack(files), "panel-test", backup, self.ref)
        self.assertEqual(display, b"test display")
        self.assertTrue(plan["displayChanged"])
        for panel, saved, modified in (
            ("other", backup, files),
            ("panel-test", b"wrong backup", files),
            ("panel-test", backup, {**files, "display.tft": b"tampered"}),
            ("panel-test", backup, {**files, "../evil": b"extra"}),
        ):
            with self.subTest(panel=panel, saved=saved), self.assertRaises(ValueError):
                inspect_installation(pack(modified), panel, saved, self.ref)
        _, same_files = preflight(self.bundle, catalog(), self.ref, sha(b"test display"))
        same, _ = inspect_installation(pack(same_files), "panel-test", b"test display", self.ref)
        self.assertFalse(same["displayChanged"])
        self.assertEqual(local_ip("192.168.1.10"), "192.168.1.10")
        for value in ("127.0.0.1", "8.8.8.8", "https://192.168.1.1", "::1"):
            with self.assertRaises(ValueError):
                local_ip(value)

    def test_prepare_atomic_new_directory_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bundle = root / "design.zip"
            bundle.write_bytes(_pack(design(), b"display", "a" * 64, sha(FIRMWARE.read_bytes())))
            cat = root / "catalog.json"
            cat.write_bytes(json_bytes(catalog()))
            output = root / "install"
            report = prepare(bundle, cat, output)
            self.assertEqual(report["occupied"], [1])
            self.assertEqual((output / "display.tft").read_bytes(), b"display")
            with self.assertRaisesRegex(ValueError, "new output"):
                prepare(bundle, cat, output)
            self.assertEqual((output / "display.tft").read_bytes(), b"display")
            cat.write_bytes(json_bytes({**catalog(), "devices": []}))
            failed = root / "failed"
            with self.assertRaises(ValueError):
                prepare(bundle, cat, failed)
            self.assertFalse(failed.exists())
            self.assertEqual(set(p.name for p in root.iterdir()), {"design.zip", "catalog.json", "install"})


if __name__ == "__main__":
    unittest.main()
