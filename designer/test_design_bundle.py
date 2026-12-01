import io
import json
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path
from unittest.mock import patch

from design_bundle import (LIMITS, _pack, build_bundle, inspect_bundle, json_bytes,
                           sha, source_digest, validate_manifest)
from server import Designer, FIRMWARE, ORIGINAL


def manifest(version=1):
    m = {"format": "nspanel-design", "version": version, "template": "soft-dark-eu-v1",
         "panelId": "panel-test", "name": "Test", "pages": ["moods"], "components": []}
    if version == 2:
        m["pages"].append("climate")
        m["climate"] = {"rooms": [{"deviceId": "thermostat-test", "label": "Kamer", "heatDemand": None}]}
    return m


def members(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def archive(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name, value in files:
            z.writestr(name, value)
    return out.getvalue()


class BundleContractTest(unittest.TestCase):
    def setUp(self):
        self.raw = _pack(manifest(), b"fake TFT for archive tests", "a" * 64, "b" * 64)

    def test_roundtrip(self):
        for v in (1, 2):
            raw = _pack(manifest(v), b"test display", "a" * 64, "b" * 64)
            result = inspect_bundle(raw)
            self.assertEqual(result["manifest"], manifest(v))
            self.assertEqual(result["metadata"]["variant"], "standard" if v == 1 else "rooms")
            self.assertEqual(result["metadata"]["files"]["display.tft"]["sha256"], sha(b"test display"))

    def test_v3_variant_depends_on_climate_not_version(self):
        for v in (1, 2):
            m = manifest(v)
            m["version"] = 3
            m["components"] = [{"slot": 1, "label": "Dim", "icon": "", "display": {"kind": "label"},
                                "action": {"kind": "capability", "deviceId": "lamp",
                                           "capability": "dim", "mode": "set", "value": 0.5}}]
            result = inspect_bundle(_pack(m, b"display", "a" * 64, "b" * 64))
            self.assertEqual(result["manifest"], m)
            self.assertEqual(result["metadata"]["variant"], "rooms" if v == 2 else "standard")

    def test_screen_variant_depends_only_on_climate(self):
        for v in (1, 2):
            m = manifest(v)
            m["version"] = 4
            m["pages"].append("screensaver")
            m["screen"] = {"screensaverMinutes": 5, "screensaverBrightness": 0}
            result = inspect_bundle(_pack(m, b"display", "a" * 64, "b" * 64))
            self.assertEqual(result["manifest"], m)
            self.assertEqual(result["metadata"]["variant"], "rooms" if v == 2 else "standard")

    def test_invalid_manifest(self):
        for override in ({"template": "unknown"}, {"version": 3}, {"script": "malicious"}, {"panelId": "demo"}):
            with self.subTest(override=override), self.assertRaises(ValueError):
                validate_manifest({**manifest(), **override})

    def test_corruption_and_wrong_variant(self):
        files = members(self.raw)
        files["display.tft"] += b"modified"
        with self.assertRaisesRegex(ValueError, "checksum"):
            inspect_bundle(archive(files.items()))
        files = members(self.raw)
        meta = json.loads(files["bundle.json"])
        for override in ({"variant": "rooms"}, {"template": "other"}):
            files["bundle.json"] = json_bytes({**meta, **override})
            with self.assertRaisesRegex(ValueError, "Incompatible"):
                inspect_bundle(archive(files.items()))

    def test_unsafe_members(self):
        files = members(self.raw)
        for extra in ("../outside", "/absolute", "script.js", "nested/display.tft"):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                inspect_bundle(archive([*files.items(), (extra, b"bad")]))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            duplicate = archive([*files.items(), ("manifest.json", files["manifest.json"])])
        with self.assertRaises(ValueError):
            inspect_bundle(duplicate)
        files["manifest.json"] = b"x" * (LIMITS["manifest.json"] + 1)
        with self.assertRaisesRegex(ValueError, "Unsupported ZIP member"):
            inspect_bundle(archive(files.items()))

    def test_duplicate_json_and_symlink(self):
        files = members(self.raw)
        files["bundle.json"] = b'{"version":1,"version":2}'
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            inspect_bundle(archive(files.items()))
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as z:
            for name, value in members(self.raw).items():
                info = zipfile.ZipInfo(name)
                if name == "display.tft":
                    info.create_system = 3
                    info.external_attr = 0o120777 << 16
                z.writestr(info, value)
        with self.assertRaisesRegex(ValueError, "Unsupported ZIP member"):
            inspect_bundle(out.getvalue())


class BundleBuildTest(unittest.TestCase):
    def test_real_variants_and_unchanged_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Designer(Path(tmp) / "work")
            before = source_digest(d.source)
            originals = [sha(p.read_bytes()) for p in (ORIGINAL, FIRMWARE)]
            digests = []
            for v in (1, 2):
                result = inspect_bundle(build_bundle(d, manifest(v)))
                meta = result["metadata"]
                self.assertEqual(meta["sourceSha256"], before)
                self.assertEqual(meta["baseTftSha256"], originals[1])
                self.assertEqual(result["manifest"], manifest(v))
                self.assertGreater(meta["files"]["display.tft"]["size"], 1000000)
                digests.append(meta["files"]["display.tft"]["sha256"])
            self.assertNotEqual(*digests)
            self.assertEqual(source_digest(d.source), before)
            self.assertEqual([sha(p.read_bytes()) for p in (ORIGINAL, FIRMWARE)], originals)
            self.assertFalse((d.work / "build").exists())

    def test_stale_and_failed_build_do_not_reuse_old_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Designer(Path(tmp) / "work")
            old = d.work / "build"
            old.mkdir()
            (old / FIRMWARE.name).write_bytes(b"old")
            with patch.object(Designer, "build", side_effect=ValueError("compile failed")):
                with self.assertRaisesRegex(ValueError, "compile failed"):
                    build_bundle(d, manifest())
            self.assertEqual((old / FIRMWARE.name).read_bytes(), b"old")

            def stale(snapshot):
                out = snapshot.work / "build"
                out.mkdir()
                (out / FIRMWARE.name).write_bytes(b"new")
                (d.source / "changed.txt").write_text("external edit")
            with patch.object(Designer, "build", stale):
                with self.assertRaisesRegex(ValueError, "changed during build"):
                    build_bundle(d, manifest())
            self.assertEqual((old / FIRMWARE.name).read_bytes(), b"old")


if __name__ == "__main__":
    unittest.main()
