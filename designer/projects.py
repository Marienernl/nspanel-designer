"""Local, non-deployable snapshots of a saved editor workspace."""
from __future__ import annotations

import re
import shutil
import tempfile
import uuid
from pathlib import Path

from design_bundle import json_bytes, load_json, sha, source_digest, validate_manifest

MANIFEST = "project-manifest.json"
METADATA = "project.json"
MAX_MANIFEST = 128 * 1024


def fingerprint(work):
    source = work / "source"
    artwork = work / "artwork"
    if not (source / "app.toml").is_file() or source.is_symlink() or artwork.is_symlink():
        raise ValueError("Invalid saved workspace")
    return {"source": source_digest(source),
            "artwork": source_digest(artwork) if artwork.is_dir() else None}


def save_project(designer, raw_manifest, root=None):
    """Create a new independent workspace, never overwrite the existing one."""
    manifest = validate_manifest(raw_manifest)
    before = fingerprint(designer.work)
    root = Path(root) if root is not None else designer.work / "projects"
    if root.is_symlink():
        raise ValueError("Project directory must not be a symlink")
    root.mkdir(exist_ok=True)
    target = root / ("project-" + uuid.uuid4().hex)
    with tempfile.TemporaryDirectory(prefix=".saving-", dir=root) as temp:
        snapshot = Path(temp) / "workspace"
        snapshot.mkdir()
        shutil.copytree(designer.source, snapshot / "source")
        if before["artwork"] is not None:
            shutil.copytree(designer.work / "artwork", snapshot / "artwork")
        if fingerprint(snapshot) != before or fingerprint(designer.work) != before:
            raise ValueError("Saved source changed during copy; try again")
        data = json_bytes(manifest)
        (snapshot / MANIFEST).write_bytes(data)
        (snapshot / METADATA).write_bytes(json_bytes({
            "format": "nspanel-editor-project", "version": 1,
            "manifestSha256": sha(data), "savedGraphics": before
        }))
        # A new directory is published only after the complete copy succeeds.
        snapshot.rename(target)
    return {"path": str(target), "name": manifest["name"]}


def load_project_manifest(work):
    """Read the saved bindings only; current graphics may have since been edited."""
    meta_path = work / METADATA
    if not meta_path.is_file():
        raise ValueError("No saved project in this workspace. Open a project copy using the existing --work option.")
    if meta_path.is_symlink():
        raise ValueError("Invalid project metadata")
    if meta_path.stat().st_size > 8192:
        raise ValueError("Project metadata too large")
    meta = load_json(meta_path.read_bytes())
    name = meta.get("manifestFile", MANIFEST) if isinstance(meta, dict) else None
    if name != MANIFEST and (not isinstance(name, str) or not re.fullmatch(r"project-manifest-[a-f0-9]{32}\.json", name)):
        raise ValueError("Invalid project manifest name")
    path = work / name
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_MANIFEST:
        raise ValueError("Invalid project manifest")
    data = path.read_bytes()
    if not isinstance(meta, dict) or meta.get("format") != "nspanel-editor-project" or type(meta.get("version")) is not int or meta["version"] != 1 or meta.get("manifestSha256") != sha(data):
        raise ValueError("Invalid project metadata or manifest checksum")
    return validate_manifest(load_json(data))


def project_revision(work):
    """Revision of the validated active manifest for optimistic writes."""
    load_project_manifest(work)
    meta = load_json((work / METADATA).read_bytes())
    return meta["manifestSha256"]


def update_project(work, root, raw_manifest, expected_sha):
    """Atomically publish a new manifest pointer; keep older data for recovery."""
    original = Path(work)
    work = project_path(root, original.name)
    if original.resolve() != work.resolve():
        raise ValueError("Invalid active project")
    current = load_project_manifest(work)
    if not isinstance(expected_sha, str) or expected_sha != project_revision(work):
        raise ValueError("Project is in een andere sessie gewijzigd. Laad de opgeslagen koppelingen opnieuw.")
    manifest = validate_manifest(raw_manifest)
    if manifest["panelId"] != current["panelId"]:
        raise ValueError("Project hoort bij een ander Homey-paneel")
    before = fingerprint(work)
    data = json_bytes(manifest)
    name = "project-manifest-" + uuid.uuid4().hex + ".json"
    path = work / name
    with path.open("xb") as output:
        output.write(data)
    if fingerprint(work) != before or project_revision(work) != expected_sha:
        path.unlink()
        raise ValueError("Project is tijdens opslaan gewijzigd")
    metadata = {"format": "nspanel-editor-project", "version": 1,
                "manifestFile": name, "manifestSha256": sha(data), "savedGraphics": before}
    with tempfile.NamedTemporaryFile(prefix=".project-", dir=work, delete=False) as tmp:
        tmp.write(json_bytes(metadata))
        temp = Path(tmp.name)
    try:
        temp.replace(work / METADATA)
    finally:
        temp.unlink(missing_ok=True)
    return {"name": manifest["name"], "revision": sha(data)}


def project_path(root, project_id):
    """Only direct generated project IDs, never a browser-supplied path."""
    root = Path(root)
    if root.is_symlink() or not isinstance(project_id, str) or not re.fullmatch(r"project-[a-f0-9]{32}", project_id):
        raise ValueError("Invalid project ID")
    path = root / project_id
    if path.is_symlink() or not path.is_dir() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("Project not found")
    if (path / "source").is_symlink() or not (path / "source" / "app.toml").is_file() or (path / "artwork").is_symlink():
        raise ValueError("Invalid project source")
    return path


def list_projects(root):
    root = Path(root)
    if root.is_symlink():
        raise ValueError("Invalid project directory")
    if not root.is_dir():
        return []
    found = []
    for path in sorted(root.iterdir(), key=lambda p: p.name):
        if len(found) >= 500:
            break
        try:
            path = project_path(root, path.name)
            raw = load_project_manifest(path)
            name = raw.get("name")
            if not isinstance(name, str) or len(name) > 80:
                continue
            found.append({"id": path.name, "name": name, "manifestVersion": raw.get("version")})
        except (ValueError, OSError, AttributeError):
            continue
    return found
