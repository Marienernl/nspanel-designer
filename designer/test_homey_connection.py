"""Local Homey connection checks without a physical Homey."""
import unittest
from unittest.mock import patch
from homey_connection import HomeyClient, HomeyNotFound


class HomeyConnectionTests(unittest.TestCase):
    def test_address_and_key_validation(self):
        for address in ("127.0.0.1", "8.8.8.8", "169.254.169.254", "https://192.168.1.1", "192.168.1.1:80", "::1", None):
            with self.subTest(address=address), self.assertRaises(ValueError):
                HomeyClient(address, "key")
        for key in ("", "bad\r\nheader", "has space", None):
            with self.subTest(key=key), self.assertRaises(ValueError):
                HomeyClient("192.168.1.1", key)
        self.assertEqual(HomeyClient("192.168.1.20", "key").host, "192-168-1-20.homey.homeylocal.com")

    def test_select_panel_and_strip_unrelated_config(self):
        client = HomeyClient("192.168.1.20", "key")
        devices = {"p": {"id": "p", "name": "Panel", "driverId": "nspanel"},
                   "l": {"id": "l", "name": "Lamp", "driverId": "light"}}
        config = {"moods": [None] * 8, "design": None,
                  "screen": {"screensaverMinutes": 0, "screensaverBrightness": 10},
                  "calendar": {"url": "secret-calendar"}}
        with patch.object(client, "_get", side_effect=[devices, config, []]) as get:
            result = client.catalog("p")
            self.assertEqual(result["panelId"], "p")
            self.assertNotIn("calendar", result)
            self.assertEqual([c.args[0] for c in get.call_args_list], ["/devices", "/design/p", "/flows"])
        with patch.object(client, "_get", return_value=devices) as get:
            with self.assertRaises(ValueError):
                client.catalog("l")
            get.assert_called_once_with("/devices")

    def test_old_app_can_read_but_not_publish(self):
        client = HomeyClient("192.168.1.20", "key")
        devices = {"p": {"id": "p", "driverId": "nspanel"}}
        config = {"moods": [None] * 8, "design": None}
        with patch.object(client, "_get", side_effect=[devices, HomeyNotFound(), config, []]) as get:
            result = client.catalog("p")
            self.assertIsNone(result["revision"])
            self.assertEqual([c.args[0] for c in get.call_args_list], ["/devices", "/design/p", "/config/p", "/flows"])

    def test_publish_requires_revision_and_matching_panel(self):
        client = HomeyClient("192.168.1.20", "key")
        manifest = {"panelId": "p"}
        revision = "a" * 64
        with patch.object(client, "_request", return_value={"revision": "b" * 64, "design": manifest}) as request:
            self.assertEqual(client.publish("p", manifest, revision)["revision"], "b" * 64)
            request.assert_called_once_with("PUT", "/design/p", {"design": manifest, "expectedRevision": revision})
        evidence = {"variant": "rooms", "sha256": "c" * 64, "userChecked": True}
        with patch.object(client, "_request", return_value={"revision": "b" * 64, "design": manifest}) as request:
            client.publish("p", manifest, revision, evidence)
            request.assert_called_once_with("PUT", "/design/p", {"design": manifest, "expectedRevision": revision, "confirmedDisplay": evidence})
        with patch.object(client, "_request") as request:
            for panel, expected in (("other", revision), ("p", None), ("p", "bad")):
                with self.assertRaises(ValueError):
                    client.publish(panel, manifest, expected)
            request.assert_not_called()
        with patch.object(client, "_request", return_value={"revision": "b" * 64, "design": None}):
            with self.assertRaisesRegex(ValueError, "bevestigt"):
                client.publish("p", manifest, revision)

    def test_network_failure_does_not_leak_key(self):
        client = HomeyClient("192.168.1.20", "secret")
        with patch("homey_connection.socket.create_connection", side_effect=OSError("secret")):
            with self.assertRaisesRegex(ValueError, "Homey niet bereikbaar") as error:
                client.devices()
            self.assertNotIn("secret", str(error.exception))


if __name__ == "__main__":
    unittest.main()
