"""Exercise the local upload state machine without starting real hardware."""
import tempfile
import unittest
import io
import zipfile
import json
from pathlib import Path
from unittest.mock import patch, Mock

from design_bundle import _pack, sha, source_digest
from install_preflight import preflight
from studio_upload import StudioUpload
from test_install_preflight import catalog, design


class StudioUploadTests(unittest.TestCase):
    def test_stage_start_poll_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "file").write_text("graphics")
            ref, backup, display = b"reference", b"backup", b"new TFT"
            bundle = _pack(design(), display, source_digest(source), sha(ref))
            report, files = preflight(bundle, catalog(), ref, sha(backup))
            out = io.BytesIO()
            with zipfile.ZipFile(out, "w") as archive:
                for name, data in files.items():
                    archive.writestr(name, data)
            manager = StudioUpload(root)
            stage = manager.prepare(out.getvalue(), source)
            self.assertTrue(stage)
            payload = {"stageId": stage, "manifest": design(), "backupSha256": sha(backup),
                       "panelIp": "192.168.1.152", "hostIp": "192.168.1.100",
                       "confirmIp": "192.168.1.152", "checks": dict.fromkeys(("hardware", "backups", "paused", "uptime"), True)}
            self.assertEqual(manager.status()["state"], "idle")
            for bad in ({"stageId": "wrong"}, {"confirmIp": "wrong"}, {"checks": {}},
                        {"backupSha256": sha(b"other")}, {"panelIp": "8.8.8.8"}, {"manifest": {}}):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    manager.start({**payload, **bad}, source)
            (source / "file").write_text("changed")
            with self.assertRaisesRegex(ValueError, "gewijzigd"):
                manager.start(payload, source)
            (source / "file").write_text("graphics")
            fake = Mock()
            fake.poll.return_value = None
            with patch("studio_upload.which", return_value="/fake/bun"), \
                 patch("studio_upload.ROOT", root), \
                 patch("studio_upload.Popen", return_value=fake) as launch:
                (root / "firmware").mkdir()
                (root / "firmware" / "secrets.yaml").write_text("fake")
                self.assertTrue(manager.start(payload, source)["active"])
                launch.assert_called_once()
                self.assertEqual((manager.folder / "display.tft").read_bytes(), display)
                restarted = StudioUpload(root)
                self.assertTrue(restarted.pending())
                self.assertTrue(restarted.blocks_publication("panel-test"))
                self.assertFalse(restarted.blocks_publication("other-panel"))
                self.assertTrue(restarted.status()["restartUncertain"])
                self.assertEqual(restarted.status()["state"], "recovery_required")
                with self.assertRaises(ValueError):
                    restarted.start(payload, source)
                with self.assertRaises(ValueError):
                    restarted.acknowledge("display_checked")
                self.assertFalse(manager.status()["hardwareVerified"])
                with self.assertRaises(ValueError):
                    manager.start(payload, source)
                with self.assertRaises(ValueError):
                    manager.acknowledge("display_checked")
                (manager.folder / "progress.jsonl").write_text(json.dumps({"event": "request", "offset": 4, "size": len(display)}) + "\n")
                self.assertEqual(manager.status()["requestedOffset"], 4)
                self.assertEqual(manager.status()["state"], "transferring")
                fake.poll.return_value = 1
                fake.returncode = 1
                self.assertEqual(manager.status()["state"], "recovery_required")
                with self.assertRaises(ValueError):
                    manager.acknowledge("display_checked")
                self.assertEqual(manager.acknowledge("recovery_checked")["state"], "closed")
                self.assertFalse(restarted.pending())
                self.assertTrue(restarted.blocks_publication("panel-test"))
                self.assertFalse(restarted.blocks_publication("other-panel"))
                self.assertTrue(StudioUpload(root).blocks_publication("panel-test"))
                with self.assertRaises(ValueError):
                    manager.acknowledge("display_checked")
                self.assertFalse(manager.status()["hardwareVerified"])
                with self.assertRaises(ValueError):
                    manager.start(payload, source)
                self.assertIsNone(manager.confirmed_variant(design(), source))
                stage = manager.prepare(out.getvalue(), source)
                second = Mock()
                second.poll.return_value = None
                second.returncode = None
                launch.return_value = second
                manager.start({**payload, "stageId": stage}, source)
                self.assertIsNone(manager.confirmed_variant(design(), source))
                second.poll.return_value = 0
                second.returncode = 0
                manager.acknowledge("display_checked")
                self.assertEqual(manager.confirmed_variant(design(), source),
                                 {"variant": "standard", "sha256": sha(display), "userChecked": True})
                self.assertIsNone(manager.confirmed_variant({**design(), "name": "Changed"}, source))
                (source / "file").write_text("different")
                self.assertIsNone(manager.confirmed_variant(design(), source))
                self.assertIsNone(StudioUpload(root).confirmed_variant(design(), source))


if __name__ == "__main__":
    unittest.main()
