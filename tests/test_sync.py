"""Exercise comparison, update, backup and recovery in isolated directories."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import sync_skills as sync


def write_skill(parent, directory, name, version):
    skill = parent / directory
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: Example\n---\n{version}\n", encoding="utf-8"
    )
    return skill


class SyncTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        temp = Path(workspace.name).resolve()
        self.root = temp / "source"
        self.target = temp / "user" / "skills"
        write_skill(self.root, "audit", "audit-name", "new")
        write_skill(self.root, "workflow", "workflow", "new")

    def test_cli_preview_is_read_only_then_installs_all_and_rechecks(self):
        cmd = [sys.executable, "-B", str(sync.ROOT / "scripts/sync_skills.py"),
               "--target", str(self.target)]
        preview = subprocess.run(cmd, capture_output=True)
        self.assertEqual(preview.returncode, 1, preview.stderr)
        self.assertFalse(self.target.parent.exists())
        subprocess.run(cmd + ["--apply"], check=True, capture_output=True)
        result = subprocess.run(cmd + ["--check"], check=True, capture_output=True)
        expected = {path.parent.name for path in sync.ROOT.glob("*/SKILL.md")}
        installed = {path.parent.name for path in self.target.glob("*/SKILL.md")}
        self.assertEqual(installed, expected)
        self.assertIn(f"{len(expected)}/{len(expected)} skills match".encode(), result.stdout)

    def test_legacy_alias_backup_and_idempotence(self):
        old = write_skill(self.target, "audit-name", "audit-name", "old")
        (old / "retired.txt").write_bytes(b"user edits")
        other = write_skill(self.target, "other", "other", "untouched")
        before = sync.manifest(old)
        unrelated = sync.manifest(other)
        count, changes = sync.compare(self.root, self.target)
        self.assertEqual(count, 2)
        backup = sync.install(self.target, changes)
        self.assertEqual(sync.manifest(backup / old.name), before)
        self.assertFalse((self.target / "audit").exists())
        self.assertEqual(sync.manifest(old), sync.manifest(self.root / "audit"))
        self.assertEqual(sync.manifest(other), unrelated)
        self.assertEqual(sync.compare(self.root, self.target)[1], [])
        self.assertIsNone(sync.install(self.target, []))

    def test_audit_directory_rename_updates_legacy_install_in_place(self):
        name = "all-code-reviews-kills"
        source = write_skill(self.root, name, name, "new")
        old = write_skill(self.target, "all-code-reviews", name, "old")
        _, changes = sync.compare(self.root, self.target)
        sync.install(self.target, changes)
        self.assertEqual(sync.manifest(old), sync.manifest(source))
        self.assertFalse((self.target / name).exists())
        self.assertEqual(sync.compare(self.root, self.target)[1], [])
        write_skill(self.target, name, name, "duplicate")
        with self.assertRaisesRegex(ValueError, "Duplicate installation"):
            sync.compare(self.root, self.target)

    def test_refuses_duplicate_installations_and_wrong_names(self):
        write_skill(self.target, "audit-name", "audit-name", "old")
        write_skill(self.target, "audit", "audit-name", "old")
        with self.assertRaisesRegex(ValueError, "Duplicate installation"):
            sync.compare(self.root, self.target)
        write_skill(self.target.parent, "other", "wrong", "old")
        alternate = self.target.parent / "alternate"
        write_skill(alternate, "audit", "wrong", "old")
        with self.assertRaisesRegex(ValueError, "Different skill"):
            sync.compare(self.root, alternate)

    def test_rejects_overlapping_installation(self):
        for path in (self.root, self.root / "skills", self.root.parent):
            with self.assertRaises(ValueError):
                sync.compare(self.root, path)

    def test_preserves_user_edits_made_after_preview(self):
        custom = write_skill(self.target, "workflow", "workflow", "old")
        _, changes = sync.compare(self.root, self.target)
        (custom / "new.txt").write_bytes(b"concurrent change")
        with self.assertRaisesRegex(ValueError, "Installation changed"):
            sync.install(self.target, changes)
        self.assertEqual((custom / "new.txt").read_bytes(), b"concurrent change")
        self.assertFalse((self.target / "audit").exists())

    def test_rolls_back_replaced_skills_on_interrupted_update(self):
        write_skill(self.target, "audit", "audit-name", "old")
        write_skill(self.target, "workflow", "workflow", "old")
        before = sync.manifest(self.target)
        _, changes = sync.compare(self.root, self.target)
        rename = Path.rename

        def interrupt(path, destination):
            if path.parent.name.startswith("skill-stage-") and path.name == "workflow":
                raise OSError("interrupted")
            return rename(path, destination)

        with patch.object(Path, "rename", interrupt):
            with self.assertRaisesRegex(OSError, "interrupted"):
                sync.install(self.target, changes)
        self.assertEqual(sync.manifest(self.target), before)
