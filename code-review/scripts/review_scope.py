"""Read-only inventory of Git changes. Run inside the target worktree."""

import argparse
import json
import os
import subprocess
import sys


def git(*args):
    return subprocess.check_output(["git", "--no-optional-locks", *args])


def paths(*args):
    return [os.fsdecode(p) for p in git(*args).split(b"\0") if p]


def review_scope(base=None):
    """Keep the index, worktree and new paths distinct, including partial edits."""
    root = os.fsdecode(git("rev-parse", "--show-toplevel").removesuffix(b"\n"))
    scope = {
        "root": root,
        "staged": paths("diff", "--cached", "--name-only", "-z", "--"),
        "unstaged": paths("diff", "--name-only", "-z", "--"),
        "untracked": paths("ls-files", "--others", "--exclude-standard", "--full-name", "-z", "--", ":/"),
    }
    if base:
        commit = git("rev-parse", "--verify", "--end-of-options", base + "^{commit}").decode().strip()
        scope["base"] = commit
        scope["committed"] = paths("diff", "--name-only", "-z", commit + "...HEAD", "--")
    return scope


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="also list branch changes from this verified Git revision")
    args = parser.parse_args()
    try:
        print(json.dumps(review_scope(args.base), indent=2))
    except (OSError, subprocess.CalledProcessError) as error:
        print(error, file=sys.stderr)
        sys.exit(2)
