import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from design_bundle import source_digest
from projects import fingerprint, load_project_manifest, project_revision, save_project, update_project, MANIFEST, list_projects, project_path
from server import Designer
from test_design_bundle import manifest


class ProjectTests(unittest.TestCase):
    def test_editable_snapshot_and_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Designer(Path(tmp) / "work")
            artwork = d.work / "artwork"
            artwork.mkdir()
            (artwork / "test.json").write_text('{"layers":[]}', encoding="utf-8")
            (d.work / "build").mkdir()
            (d.work / "build" / "old.tft").write_bytes(b"old")
            (d.work / "catalog.json").write_text('{"token":"private"}', encoding="utf-8")
            before = fingerprint(d.work)
            first = Path(save_project(d, manifest(2))["path"])
            second = Path(save_project(d, manifest(2))["path"])
            self.assertNotEqual(first, second)
            root = d.work / 'projects'
            self.assertEqual({p['id'] for p in list_projects(root)}, {first.name, second.name})
            self.assertEqual(project_path(root, first.name), first)
            for invalid in ('../source', '/absolute', 'project-unknown'):
                with self.assertRaises(ValueError):
                    project_path(root, invalid)
            self.assertEqual(fingerprint(first), before)
            self.assertEqual(fingerprint(second), before)
            self.assertEqual(fingerprint(d.work), before)
            self.assertEqual(load_project_manifest(first), manifest(2))
            self.assertEqual(set(p.name for p in first.iterdir()), {"source", "artwork", "project.json", MANIFEST})
            reopened = Designer(first)
            self.assertEqual(reopened.app(), d.app())
            (reopened.source / "local-test.txt").write_text("edited")
            self.assertNotEqual(source_digest(reopened.source), source_digest(d.source))
            self.assertEqual(load_project_manifest(first), manifest(2))
            self.assertEqual(fingerprint(second), before)
            self.assertEqual(fingerprint(d.work), before)

    def test_refuse_demo_corruption_and_incomplete_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Designer(Path(tmp) / "work")
            with self.assertRaises(ValueError):
                save_project(d, {**manifest(), "panelId": "demo"})
            with self.assertRaises(ValueError):
                load_project_manifest(d.work)
            first = Path(save_project(d, manifest())["path"])
            (first / MANIFEST).write_text("{}")
            with self.assertRaisesRegex(ValueError, "checksum"):
                load_project_manifest(first)
            before = list((d.work / "projects").iterdir())
            with patch("projects.shutil.copytree", side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    save_project(d, manifest())
            self.assertEqual(list((d.work / "projects").iterdir()), before)

    def test_update_active_manifest_with_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Designer(Path(tmp) / "work")
            root = d.work / "projects"
            project = Path(save_project(d, manifest(2))["path"])
            initial = project_revision(project)
            changed = {**manifest(2), "name": "Bijgewerkt"}
            result = update_project(project, root, changed, initial)
            self.assertEqual(result["revision"], project_revision(project))
            self.assertEqual(load_project_manifest(project)["name"], "Bijgewerkt")
            self.assertEqual(len(list_projects(root)), 1)
            self.assertEqual(list_projects(root)[0]["name"], "Bijgewerkt")
            with self.assertRaisesRegex(ValueError, "andere sessie"):
                update_project(project, root, manifest(2), initial)
            self.assertEqual(load_project_manifest(project)["name"], "Bijgewerkt")
            self.assertTrue((project / MANIFEST).is_file())


if __name__ == "__main__":
    unittest.main()
