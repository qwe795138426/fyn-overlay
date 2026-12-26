"""Exercise the selector CLI against real commit pairs."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SELECT = Path(__file__).with_name("changed-ebuilds.py").resolve()


class Selection(unittest.TestCase):
    def test_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def git(*args):
                return subprocess.check_output(["git", *args], cwd=root).strip()

            def put(name, value):
                p = root / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(value)

            def commit():
                git("add", "-A")
                git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                    "commit", "-qm", "fixture")
                return git("rev-parse", "HEAD").decode()

            git("init", "-q")
            a = "app/sample/"
            b = "app/other/"
            old, new, other = a+"sample-1.ebuild", a+"sample-2.ebuild", b+"other-1.ebuild"
            manifest, support = a+"Manifest", a+"files/sample.initd"
            for p in (old, other, manifest, support):
                put(p, p)
            base = commit()
            def check(label, expected):
                nonlocal base
                head = commit()
                with self.subTest(label):
                    out = subprocess.check_output([sys.executable, SELECT, base], cwd=root)
                    self.assertEqual(json.loads(out), sorted(expected))
                base = head

            put(new, "2")
            put(manifest, "new digest")
            check("routine bump and Manifest", [new])
            put(manifest, "corrected digest")
            check("Manifest alone", [old, new])
            put(support, "changed")
            put(new, "edited as well")
            check("shared file plus direct edit", [old, new])
            target = root / (b+"files/subdir/moved.initd")
            target.parent.mkdir(parents=True)
            (root / support).rename(target)
            check("move across packages", [old, new, other])
            target.unlink()
            check("remove support file", [other])
            put("README.md", "documentation only")
            check("no recipes", [])
            (root / old).unlink()
            check("no deleted recipe in matrix", [])


if __name__ == "__main__":
    unittest.main()
