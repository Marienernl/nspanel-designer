"""Firmware state regression tests. No real ESPHome process or hardware."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
import firmware_setup as fw

class FirmwareTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        folder = self.root / "firmware"
        folder.mkdir()
        for name in ("nspanel.yaml", "nspanel_ui.h", "secrets.yaml"):
            (folder / name).write_text("test", encoding="utf-8")
        for p in (patch.object(fw, "ROOT", self.root), patch.object(fw, "version", return_value="test"), patch.object(fw, "report", return_value={"ports":[{"device":"COM7","usb":True},{"device":"COM8","usb":False}]})):
            p.start()
            self.addCleanup(p.stop)
        self.launch = patch("subprocess.Popen")
        self.popen = self.launch.start()
        self.addCleanup(self.launch.stop)
        self.process = Mock()
        self.process.poll.return_value = None
        self.popen.return_value = self.process
        self.job = fw.FirmwareBuild(self.root / "work")
        self.body = {"route":"new","target":"COM7","confirmTarget":"COM7","checks":dict.fromkeys(("model","safe","backup","paused"), True)}

    def compiled(self):
        self.assertEqual(self.job.start()["state"], "compiling")
        self.process.poll.return_value = 0
        self.assertEqual(self.job.status()["state"], "compiled")

    def test_compile_and_serial(self):
        self.compiled()
        self.assertIn("compile", self.popen.call_args.args[0])
        self.process.poll.return_value = None
        # The completed compile must retain its exit status independently of upload.
        build = self.job.process
        build.poll.return_value = 0
        upload = Mock()
        upload.poll.return_value = None
        self.popen.return_value = upload
        self.assertEqual(self.job.install(self.body)["state"], "installing")
        self.assertEqual(self.popen.call_args.args[0][-2:], ["--device","COM7"])
        with self.assertRaises(ValueError):
            self.job.acknowledge_install("checked")
        upload.poll.return_value = 0
        self.assertEqual(self.job.status()["state"], "verify_firmware")
        self.assertTrue(self.job.marker.exists())
        self.assertEqual(self.job.acknowledge_install("checked")["state"], "verified")
        self.assertFalse(self.job.marker.exists())

    def test_refusals(self):
        with self.assertRaises(ValueError):
            self.job.install(self.body)
        self.compiled()
        for extra in ({"confirmTarget":"COM8"}, {"target":"COM8","confirmTarget":"COM8"}, {"checks":{}}, {"route":"existing","target":"8.8.8.8","confirmTarget":"8.8.8.8"}):
            with self.assertRaises(ValueError):
                self.job.install(dict(self.body, **extra))
        (self.root / "firmware/secrets.yaml").write_text("changed")
        self.assertEqual(self.job.status()["state"], "source_changed")
        with self.assertRaises(ValueError):
            self.job.install(self.body)
        self.assertEqual(self.popen.call_count, 1)

    def test_ota_failure_and_restart(self):
        self.compiled()
        upload = Mock()
        upload.poll.return_value = 1
        self.popen.return_value = upload
        body = dict(self.body, route="existing", target="192.168.1.12", confirmTarget="192.168.1.12")
        self.assertEqual(self.job.install(body)["state"], "recovery_required")
        self.assertEqual(self.popen.call_args.args[0][-1], "192.168.1.12")
        with self.assertRaises(ValueError):
            self.job.acknowledge_install("checked")
        restarted = fw.FirmwareBuild(self.root / "work")
        self.assertTrue(restarted.status()["interruptedUpload"])
        with self.assertRaises(ValueError):
            restarted.acknowledge_interrupted()
        self.assertEqual(restarted.acknowledge_interrupted(True)["state"], "idle")
        self.assertEqual(self.job.acknowledge_install("recovered")["state"], "recovered")

    def test_failed_compile(self):
        self.job.start()
        self.process.poll.return_value = 1
        self.assertEqual(self.job.status()["state"], "failed")
        self.assertFalse(self.job.marker.exists())
        with self.assertRaises(ValueError):
            self.job.install(self.body)

    def test_create_configuration(self):
        import base64
        import json
        path = self.root / "firmware/secrets.yaml"
        path.unlink()
        body = {"route":"new","confirmed":True,"ssid":"Test: wifi #1","password":"a\\b\"cdefgh"}
        result = fw.create_configuration(body)
        self.assertEqual(result, {"created":True,"configurationPresent":True})
        data = dict(line.split(": ",1) for line in path.read_text().splitlines())
        self.assertEqual(json.loads(data["wifi_ssid"]),body["ssid"])
        self.assertEqual(json.loads(data["wifi_password"]),body["password"])
        self.assertEqual(len(base64.b64decode(json.loads(data["api_encryption_key"]))),32)
        self.assertEqual(len(json.loads(data["ota_password"])),48)
        original = path.read_bytes()
        with self.assertRaises(ValueError):
            fw.create_configuration(body)
        self.assertEqual(path.read_bytes(),original)

    def test_configuration_refusals(self):
        path = self.root / "firmware/secrets.yaml"
        path.unlink()
        body = {"route":"new","confirmed":True,"ssid":"Test","password":"testpassword"}
        for changes in ({"route":"existing"},{"confirmed":False},{"ssid":""},{"ssid":"é"*17},{"password":"short"},{"ssid":"bad\nname"},{"password":"x"*64}):
            with self.assertRaises(ValueError):
                fw.create_configuration(dict(body,**changes))
            self.assertFalse(path.exists())

    def test_api_key_reveal(self):
        import base64
        import json
        import sys
        from types import SimpleNamespace
        key = base64.b64encode(bytes(range(32))).decode("ascii")
        path = self.root / "firmware/secrets.yaml"
        path.write_text(json.dumps({"api_encryption_key":key,"wifi_password":"private","ota_password":"private"}))
        # Test the endpoint contract independent of whether ESPHome is installed.
        with patch.dict(sys.modules, {"yaml":SimpleNamespace(safe_load=json.loads)}):
            with self.assertRaises(ValueError):
                fw.reveal_api_key({"confirmed":False})
            self.assertEqual(fw.reveal_api_key({"confirmed":True}),{"apiKey":key})
            path.write_text(json.dumps({"api_encryption_key":"invalid"}))
            with self.assertRaises(ValueError):
                fw.reveal_api_key({"confirmed":True})

    def test_discovery_filters_candidates(self):
        import socket
        from types import SimpleNamespace
        from panel_discovery import candidates, SERVICE
        def record(name, addresses, port=6053):
            return SimpleNamespace(name=name+"."+SERVICE, port=port,
                                   addresses=[socket.inet_pton(socket.AF_INET6 if ":" in ip else socket.AF_INET, ip) for ip in addresses])
        result = candidates([None, record("panel", ["192.168.1.24","8.8.8.8","::1"]),
                             record("duplicate", ["192.168.1.24"]), record("other", ["10.0.0.2"], 80)])
        self.assertEqual(result,[{"name":"panel","address":"192.168.1.24","port":6053}])

    def test_discovery_probe(self):
        from panel_discovery import probe
        with patch("panel_discovery.socket.create_connection") as connect:
            self.assertEqual(probe("192.168.1.24"),{"address":"192.168.1.24","reachable":True,"identityVerified":False})
            connect.assert_called_once_with(("192.168.1.24",6053),timeout=1.5)
            connect.side_effect = OSError()
            self.assertFalse(probe("192.168.1.24")["reachable"])
            with self.assertRaises(ValueError):
                probe("8.8.8.8")
            self.assertEqual(connect.call_count,2)

if __name__ == "__main__":
    unittest.main()
