"""Prerequisite reporting must never install software or claim live verification."""
import unittest
from unittest.mock import patch
from setup_check import report, command_version

class SetupCheckTests(unittest.TestCase):
    @patch("setup_check.chromium_present", return_value=True)
    @patch("setup_check.command_version", return_value="1.0")
    @patch("setup_check.package_version", return_value="1.0")
    def test_present(self, *_):
        r = report()
        self.assertEqual(r["designerVersion"], "0.1.0-alpha")
        self.assertTrue(r["studioPrerequisitesPresent"])
        self.assertFalse(r["hardwareVerified"])
        self.assertFalse(r["homeyConnected"])
        self.assertTrue(all(c["ok"] for c in r["checks"] if c["required"]))

    @patch("setup_check.chromium_present", return_value=False)
    @patch("setup_check.command_version", return_value=None)
    @patch("setup_check.package_version", return_value=None)
    def test_missing(self, *_):
        r = report()
        self.assertFalse(r["studioPrerequisitesPresent"])
        self.assertFalse(r["hardwareVerified"])
        self.assertFalse(r["homeyConnected"])
        self.assertFalse(next(c for c in r["checks"] if c["id"] == "bun")["ok"])

    @patch("setup_check.shutil.which", return_value=None)
    @patch("setup_check.subprocess.run")
    def test_missing_executable_does_not_run(self, run, _):
        self.assertIsNone(command_version("bun"))
        run.assert_not_called()

if __name__ == "__main__":
    unittest.main()
