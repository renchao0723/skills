"""Compare local skill bundles with this checkout. Only --apply writes files."""

import argparse
from dataclasses import dataclass
from hashlib import sha256
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

import yaml


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TARGET = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "skills"


def skill_name(directory):
    text = (directory / "SKILL.md").read_text(encoding="utf-8")
    header = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    data = yaml.safe_load(header[1]) if header else None
    name = data.get("name") if isinstance(data, dict) else None
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise ValueError(f"Invalid skill name in {directory}")
    return name


def reject_link(path):
    if path.is_symlink() or path.is_junction():
        raise ValueError(f"Refusing linked path: {path}")


def manifest(directory):
    """Hash relative paths and bytes. An omitted file also counts as a change."""
    reject_link(directory)
    files = {}
    for parent, dirs, names in directory.walk(on_error=raise_error):
        for name in dirs + names:
            reject_link(parent / name)
        for name in names:
            path = parent / name
            if not path.is_file():
                raise ValueError(f"Expected regular file: {path}")
            files[path.relative_to(directory)] = sha256(path.read_bytes()).digest()
    return files


def raise_error(error):
    raise error


@dataclass
class Change:
    source: Path
    target: Path
    before: dict | None
    after: dict


def compare(root, target):
    reject_link(target)
    target = target.resolve()
    if target == root or target in root.parents or root in target.parents:
        raise ValueError("Source and destination must not overlap")
    sources = sorted(p.parent for p in root.glob("*/SKILL.md"))
    if not sources:
        raise ValueError(f"No skills found in {root}")
    changes = []
    seen = set()
    for source in sources:
        after = manifest(source)
        name = skill_name(source)
        if name in seen:
            raise ValueError(f"Duplicate skill name: {name}")
        seen.add(name)
        # Older manual installs used the directory name instead of the skill name.
        candidates = {target / source.name, target / name}
        if name == "all-code-reviews-kills":
            candidates.add(target / "all-code-reviews")
        for path in candidates:
            reject_link(path)
        installed = [path for path in candidates if path.exists()]
        if len(installed) > 1:
            raise ValueError(f"Duplicate installation: {name}")
        dest = installed[0] if installed else target / source.name
        before = None
        if installed:
            before = manifest(dest)
            if skill_name(dest) != name:
                raise ValueError(f"Different skill at {dest}")
        if before != after:
            changes.append(Change(source, dest, before, after))
    return len(sources), changes


def install(target, changes):
    """Prepare and verify the full batch before changing any installed skill."""
    if not changes:
        return None
    target = target.resolve()
    target.mkdir(parents=True, exist_ok=True)
    backup = None
    if any(item.before is not None for item in changes):
        backup = Path(tempfile.mkdtemp(prefix="skill-backup-", dir=target.parent))
        print(f"Backup: {backup}")
    with tempfile.TemporaryDirectory(prefix="skill-stage-", dir=target.parent) as tmp:
        stage = Path(tmp)
        for item in changes:
            if item.target.resolve().parent != target:
                raise ValueError(f"Invalid destination: {item.target}")
            copy = stage / item.target.name
            shutil.copytree(item.source, copy, symlinks=True)
            if manifest(copy) != item.after:
                raise ValueError(f"Source changed during copy: {item.source}")

        # Keep old directories outside skill discovery, including retired resources.
        applied = []
        try:
            for item in changes:
                dest = item.target
                reject_link(dest)
                current = manifest(dest) if dest.exists() else None
                if current != item.before:
                    raise ValueError(f"Installation changed during sync: {dest}")
                if current is not None:
                    dest.rename(backup / dest.name)
                applied.append(item)
                (stage / dest.name).rename(dest)
                if manifest(dest) != item.after:
                    raise ValueError(f"Verification failed: {dest}")
        except BaseException:
            for item in reversed(applied):
                dest = item.target
                if not (stage / dest.name).exists():
                    dest.rename(stage / dest.name)
                if item.before is not None:
                    (backup / dest.name).rename(dest)
            raise
    return backup


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="report differences (default)")
    mode.add_argument("--apply", action="store_true", help="back up and replace differing skills")
    parser.add_argument("--target", type=Path, default=DEFAULT_TARGET)
    args = parser.parse_args()
    target = args.target.expanduser()
    print(f"Target: {target.resolve()}")
    total, changes = compare(ROOT, target)
    for item in changes:
        print(f"{'Install' if item.before is None else 'Update'} {item.target.name}")
        before = item.before or {}
        for path in sorted(before.keys() | item.after.keys()):
            if before.get(path) != item.after.get(path):
                action = "+" if path not in before else "-" if path not in item.after else "~"
                print(f"  {action} {path}")
    if args.apply and changes:
        install(target, changes)
        total, changes = compare(ROOT, target)
    print(f"{total - len(changes)}/{total} skills match")
    return int(bool(changes))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(exc, file=sys.stderr)
        sys.exit(2)
