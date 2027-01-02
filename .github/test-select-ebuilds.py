#!/usr/bin/env python3
"""Exercise recipe selection against real temporary Git commit ranges."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SELECTOR = Path(__file__).resolve().with_name("select-ebuilds.py")
P1 = "dev-python/example/example-1.ebuild"
P2 = "dev-python/example/example-2.ebuild"
P3 = "dev-python/example/example-3.ebuild"
MANIFEST = "dev-python/example/Manifest"
SMOKE = "dev-python/packageurl-python/packageurl-python-0.17.6.ebuild"
OTHER = "app-editors/other/other-1.ebuild"


class SelectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.git("init", "-q")
        for p in (P1, P2, SMOKE, OTHER):
            self.write(p, "EAPI=8\n")
        # Both versions intentionally use the same DIST in this test fixture.
        for p in (P1, P2):
            self.write(p, 'EAPI=8\nSRC_URI="https://example.invalid/shared.tar.gz"\n')
        self.write(MANIFEST, "DIST shared.tar.gz 1 BLAKE2B aa SHA512 bb\n")
        for p in (".github/test-ebuild.sh", ".github/select-ebuilds.py",
                  ".github/test-select-ebuilds.py", ".github/workflows/gentoo.yml"):
            self.write(p, "old\n")
        self.base = self.commit("fixture baseline")

    def git(self, *args):
        return subprocess.check_output(("git", *args), cwd=self.root, text=True).strip()

    def write(self, path, content):
        f = self.root / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(content, encoding="utf-8")

    def remove(self, path):
        (self.root / path).unlink()

    def commit(self, message):
        self.git("add", "-A")
        self.git("-c", "user.name=Selector fixture", "-c", "user.email=fixture@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def run_selector(self, base=None, head="HEAD", success=True):
        invocation = subprocess.run((sys.executable, str(SELECTOR), "--base",
                                     self.base if base is None else base, "--head", head),
                                    cwd=self.root, text=True, capture_output=True)
        if not success:
            self.assertNotEqual(invocation.returncode, 0)
            return invocation.stderr
        self.assertEqual(invocation.returncode, 0, invocation.stderr)
        return json.loads(invocation.stdout)

    def expect(self, *paths):
        self.assertEqual(self.run_selector(), sorted(paths))

    def test_no_change(self):
        self.expect()

    def test_ebuild_only(self):
        self.write(P1, "EAPI=8\n# changed\n")
        self.commit("recipe only")
        self.expect(P1)

    def test_new_recipe_and_shared_manifest_change(self):
        self.write(P3, 'EAPI=8\nSRC_URI="https://example.invalid/shared.tar.gz"\n')
        self.write(MANIFEST, "DIST shared.tar.gz 2 BLAKE2B cc SHA512 dd\n")
        self.commit("new recipe and shared DIST changed")
        self.expect(P1, P2, P3)

    def test_modified_recipe_and_shared_manifest_change(self):
        self.write(P1, 'EAPI=8\nSRC_URI="https://example.invalid/shared.tar.gz"\n# changed\n')
        self.write(MANIFEST, "DIST shared.tar.gz 2 BLAKE2B cc SHA512 dd\n")
        self.commit("mixed recipe and shared DIST")
        self.expect(P1, P2)

    def test_additive_manifest_change_with_new_recipe_stays_narrow(self):
        self.write(P3, "EAPI=8\n")
        self.write(MANIFEST, "DIST shared.tar.gz 1 BLAKE2B aa SHA512 bb\n"
                   "DIST new.tar.gz 2 BLAKE2B cc SHA512 dd\n")
        self.commit("new DIST and recipe")
        self.expect(P3)

    def test_manifest_only(self):
        self.write(MANIFEST, "DIST shared.tar.gz 2 BLAKE2B cc SHA512 dd\n")
        self.commit("manifest only")
        self.expect(P1, P2)

    def test_manifest_only_addition_selects_siblings(self):
        self.write(MANIFEST, "DIST shared.tar.gz 1 BLAKE2B aa SHA512 bb\n"
                   "DIST added.tar.gz 2 BLAKE2B cc SHA512 dd\n")
        self.commit("manifest-only addition")
        self.expect(P1, P2)

    def test_existing_dist_removed_with_new_recipe(self):
        self.write(P3, "EAPI=8\n")
        self.write(MANIFEST, "DIST added.tar.gz 2 BLAKE2B cc SHA512 dd\n")
        self.commit("existing DIST deleted in mixed change")
        self.expect(P1, P2, P3)

    def test_deleted_manifest_selects_surviving_recipes(self):
        self.remove(MANIFEST)
        self.commit("delete manifest")
        self.expect(P1, P2)

    def test_malformed_manifest_with_changed_recipe_is_conservative(self):
        self.write(P1, "EAPI=8\n# changed\n")
        self.write(MANIFEST, "DIST shared.tar.gz 1 BROKEN\n")
        self.commit("malformed manifest")
        self.expect(P1, P2)

    def test_duplicate_dist_with_changed_recipe_is_conservative(self):
        self.write(P1, "EAPI=8\n# changed\n")
        self.write(MANIFEST, "DIST shared.tar.gz 1 BLAKE2B aa SHA512 bb\n"
                   "DIST shared.tar.gz 1 BLAKE2B aa SHA512 bb\n")
        self.commit("duplicate DIST")
        self.expect(P1, P2)

    def test_only_hash_field_change_with_new_recipe(self):
        self.write(P3, "EAPI=8\n")
        self.write(MANIFEST, "DIST shared.tar.gz 1 BLAKE2B aa SHA512 cc\n")
        self.commit("same filename and size but changed SHA512")
        self.expect(P1, P2, P3)

    def test_deleted_recipe_not_selected(self):
        self.remove(P1)
        self.write(MANIFEST, "DIST shared.tar.gz 2 BLAKE2B cc SHA512 dd\n")
        self.commit("manifest and recipe deletion")
        self.expect(P2)

    def test_entire_package_deleted(self):
        for p in (P1, P2, MANIFEST):
            self.remove(p)
        self.commit("remove package")
        self.expect()

    def test_rename_selects_new_recipe(self):
        (self.root / P1).rename(self.root / P3)
        self.commit("rename recipe")
        self.expect(P3)

    def test_shared_runner_only(self):
        self.write(".github/test-ebuild.sh", "new runner\n")
        self.commit("shared runner only")
        self.expect(SMOKE)

    def test_selector_and_workflow_only(self):
        self.write(".github/select-ebuilds.py", "new selector\n")
        self.write(".github/workflows/gentoo.yml", "new workflow\n")
        self.commit("CI code only")
        self.expect(SMOKE)

    def test_shared_runner_and_recipe_deduplication(self):
        self.write(".github/test-ebuild.sh", "new runner\n")
        self.write(SMOKE, "EAPI=8\n# updated\n")
        self.write(OTHER, "EAPI=8\n# updated\n")
        self.commit("mixed runner and recipes")
        self.expect(SMOKE, OTHER)

    def test_missing_smoke_is_explicit_failure(self):
        self.remove(SMOKE)
        self.write(".github/test-ebuild.sh", "new runner\n")
        self.commit("missing smoke recipe")
        self.assertIn("No recipe available", self.run_selector(success=False))

    def test_zero_base_falls_back_to_parent(self):
        self.write(P1, "EAPI=8\n# changed\n")
        self.commit("parent fallback")
        self.assertEqual(self.run_selector(base="0" * 40), [P1])

    def test_ignore_uncommitted_recipe(self):
        self.write(P1, "EAPI=8\n# uncommitted\n")
        self.expect()

    def test_invalid_recipe_fails_closed(self):
        self.write("dev-python/example/example-4\nbad.ebuild", "EAPI=8\n")
        self.commit("invalid path")
        self.assertIn("Invalid recipe", self.run_selector(success=False))


if __name__ == "__main__":
    unittest.main()
