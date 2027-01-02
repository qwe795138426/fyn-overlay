#!/usr/bin/env python3
"""Select existing Gentoo recipes affected by a Git commit range."""

import argparse
import json
import re
import subprocess
import sys

# Keep this compatible with the recipe-path check in test-ebuild.sh.
RECIPE = re.compile(r"[a-z0-9+-]+/[a-zA-Z0-9+_-]+/[a-zA-Z0-9._+-]+\.ebuild")
MANIFEST = re.compile(r"[a-z0-9+-]+/[a-zA-Z0-9+_-]+/Manifest")
SHARED = frozenset({
    ".github/test-ebuild.sh",
    ".github/select-ebuilds.py",
    ".github/test-select-ebuilds.py",
    ".github/workflows/gentoo.yml",
})
SMOKE_PACKAGE = "dev-python/packageurl-python"


def git(*args):
    return subprocess.check_output(("git", *args))


def commit(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()


def entries(head):
    """Use the committed tree, not untracked or modified worktree files."""
    recipes = set()
    for entry in git("ls-tree", "-r", "-z", "--full-tree", head).split(b"\0"):
        if not entry:
            continue
        header, path = entry.split(b"\t", 1)
        mode, kind, _ = header.decode().split()
        path = path.decode("utf-8", "surrogateescape")
        parts = path.split("/")
        if len(parts) != 3 or not path.endswith(".ebuild"):
            continue
        if (not RECIPE.fullmatch(path) or mode not in {"100644", "100755"}
                or kind != "blob" or not parts[-1].startswith(parts[-2] + "-")):
            raise ValueError(f"Invalid recipe in target tree: {path!r}")
        recipes.add(path)
    return recipes


def changed_paths(base, head):
    # Treat renames as delete+add. NUL termination avoids filename quoting and
    # accidental record splitting; only paths supported by the runner are emitted.
    raw = git("diff", "--name-status", "--no-renames", "--diff-filter=AMDT",
              "-z", base, head, "--").split(b"\0")
    if raw[-1] != b"" or len(raw) % 2 != 1:
        raise ValueError("Unexpected git diff --name-status output")
    return {
        raw[i + 1].decode("utf-8", "surrogateescape")
        for i in range(0, len(raw) - 1, 2)
    }


def manifest_records(revision, path):
    """Return parsed DIST records, {} when absent, or None if ambiguous."""
    entry = git("ls-tree", "-z", "--full-tree", revision, "--", path)
    if not entry:
        return {}
    header, name = entry.rstrip(b"\0").split(b"\t", 1)
    mode, kind, _ = header.decode().split()
    if kind != "blob" or mode not in {"100644", "100755"} or name.decode() != path:
        return None
    # Compare the complete size/hash record for each DIST name, not just the
    # set of filenames. Treat unfamiliar or malformed records conservatively.
    records = {}
    for line in git("show", f"{revision}:{path}").splitlines():
        if not line.strip():
            continue
        fields = line.split()
        if (len(fields) < 5 or (len(fields) - 3) % 2 or fields[0] != b"DIST"
                or not fields[2].isdigit()):
            return None
        _, name, size, *hashes = fields
        if name in records or b"/" in name or name in {b".", b".."}:
            return None
        pairs = list(zip(hashes[::2], hashes[1::2]))
        if any(not re.fullmatch(rb"[A-Z0-9][A-Z0-9_-]*", alg)
               or not re.fullmatch(rb"[0-9a-fA-F]+", digest) or len(digest) % 2
               for alg, digest in pairs):
            return None
        if len({alg for alg, _ in pairs}) != len(pairs):
            return None
        records[name] = (size, tuple(sorted(pairs)))
    return records


def select(base, head="HEAD"):
    head = commit(head)
    if not base or re.fullmatch(r"0+", base):
        base = head + "^"
    base = commit(base)
    recipes = entries(head)
    paths = changed_paths(base, head)
    selected = recipes & paths

    # A thin Manifest is shared by every version in a package. Changing or
    # removing an existing DIST can affect unchanged siblings even when a new
    # or edited recipe is already selected. Do not guess expanded SRC_URI:
    # cover surviving siblings for such changes and ambiguous manifests.
    # A normal version bump that only adds DIST entries and has an explicit
    # changed recipe does not require testing all historical versions.
    for path in sorted(paths):
        if not MANIFEST.fullmatch(path):
            continue
        package = path.rsplit("/", 1)[0]
        siblings = {r for r in recipes if r.rsplit("/", 1)[0] == package}
        before, after = manifest_records(base, path), manifest_records(head, path)
        existing_changed = (before is None or after is None
                            or any(after.get(k) != v for k, v in before.items()))
        if existing_changed or not (siblings & selected):
            selected.update(siblings)

    # An edit to the common runner or CI selector must exercise at least one
    # small real recipe even if no ebuild changed. Keep the matrix bounded.
    if paths & SHARED:
        smoke = sorted(path for path in recipes if path.rsplit("/", 1)[0] == SMOKE_PACKAGE)
        if not smoke:
            raise ValueError(f"No recipe available for shared-runner smoke package {SMOKE_PACKAGE}")
        selected.add(smoke[0])

    return sorted(selected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="")
    parser.add_argument("--head", default="HEAD")
    args = parser.parse_args()
    try:
        print(json.dumps(select(args.base, args.head), separators=(",", ":")))
    except (ValueError, subprocess.CalledProcessError) as exc:
        print(f"Recipe selection failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
