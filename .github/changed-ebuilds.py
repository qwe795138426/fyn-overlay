"""Print the install matrix as JSON, with HEAD checked out in a clean worktree."""
import json
import os
from pathlib import PurePosixPath
import subprocess
import sys


def paths(*args):
    raw = subprocess.check_output(["git", *args])
    return {PurePosixPath(os.fsdecode(p)) for p in raw.split(b"\0") if p}


def select(base):
    # --no-renames exposes both affected packages when a file moves.
    changed = paths("diff", "--no-renames", "--name-only", "-z", base, "HEAD", "--")
    recipes = {p for p in paths("ls-files", "-z", "--", "*/*/*.ebuild")
               if len(p.parts) == 3}
    direct = recipes & changed
    manifests = {p.parent for p in changed if len(p.parts) == 3 and p.name == "Manifest"}
    support = {PurePosixPath(*p.parts[:2]) for p in changed
               if len(p.parts) >= 4 and p.parts[2] == "files"}
    # Bumps normally update the Manifest alongside the recipe. Do not build
    # all historical versions for those; shared files can affect every version.
    expand = support | (manifests - {p.parent for p in direct})
    return sorted(str(p) for p in direct | {p for p in recipes if p.parent in expand})


if __name__ == "__main__":
    print(json.dumps(select(sys.argv[1]), separators=(",", ":")))
