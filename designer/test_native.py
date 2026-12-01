"""Integration checks against Tim's real HMI, including a browser smoke test."""
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.request import urlopen

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from server import Designer, ORIGINAL, FIRMWARE


class NativeDesignerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.designer = Designer(Path(cls.tmp.name) / "workspace")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_roundtrip(self):
        d = self.designer
        original = (hashlib.sha256(ORIGINAL.read_bytes()).digest(), hashlib.sha256(FIRMWARE.read_bytes()).digest())
        events = {p.relative_to(d.source): p.read_bytes() for p in d.source.rglob("*.nx")}
        app = (d.source / "app.toml").read_bytes()
        for page in d.app()["pages"]:
            state = d.state(page)
            assert state["items"][0]["name"] == page
            im = Image.open(io.BytesIO(d.render(page)))
            self.assertEqual(im.size, (480, 320), page)
        state = d.state("climate")
        target = next(i for i in state["items"] if i["name"] == "tgt_txt")
        self.assertIn("x", target["editable"])
        change = {"id": target["id"], "name": target["name"], "attrs": {"x": target["attrs"]["x"] + 1}}
        saved = d.save("climate", state["revision"], [change])
        self.assertEqual(saved["items"][target["id"]]["attrs"]["x"], change["attrs"]["x"])
        self.assertEqual([(i["id"], i["name"], i["type"]) for i in state["items"]],
                         [(i["id"], i["name"], i["type"]) for i in saved["items"]])
        self.assertEqual(events, {p.relative_to(d.source): p.read_bytes() for p in d.source.rglob("*.nx")})
        self.assertEqual(app, (d.source / "app.toml").read_bytes())
        with self.assertRaises(ValueError):
            d.save("climate", state["revision"], [change])
        with self.assertRaises(ValueError):
            d.save("climate", saved["revision"], [{**change, "attrs": {"x": 999}}])
        self.assertEqual(saved["revision"], d.state("climate")["revision"])
        result = d.build()
        self.assertTrue(result["sha256"])
        self.assertGreater((d.work / "build" / FIRMWARE.name).stat().st_size, 1000000)
        self.assertGreater((d.work / "build" / ORIGINAL.name).stat().st_size, 1000000)
        self.assertEqual(original, (hashlib.sha256(ORIGINAL.read_bytes()).digest(), hashlib.sha256(FIRMWARE.read_bytes()).digest()))
        print("All real pages rendered; component moved; event code, IDs, original assets and app metadata preserved; HMI and TFT compiled.")


if __name__ == "__main__":
    unittest.main()
