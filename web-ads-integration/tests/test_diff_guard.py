"""The diff guard: ad code plus one connection point, and nothing else."""

import subprocess
import unittest

from test_preflight import run, site


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), "-c", "user.email=a@b.c", "-c", "user.name=t", *args],
                          capture_output=True, text=True, check=True)


def head(root):
    return subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()


class DiffGuardTest(unittest.TestCase):
    def repo(self):
        root = site()
        (root / "src" / "App.jsx").write_text("export const a = 1;\nexport const b = 2;\n")
        git(root, "init", "-q")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "base")
        return root

    def test_ad_code_plus_one_connection_point_passes(self):
        root = self.repo()
        base = head(root)
        (root / "src" / "ads" / "extra.js").write_text("export const x = 1;\n")
        (root / "src" / "App.jsx").write_text("export const a = 1;\nexport const b = 2;\nexport const c = 3;\n")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "wire the ads")
        code, stdout = run(root, "--diff-guard", base)
        self.assertEqual(code, 0, stdout)
        self.assertIn("L3 | PASS", stdout)

    def test_a_deletion_outside_the_surface_fails(self):
        root = self.repo()
        base = head(root)
        app = root / "src" / "App.jsx"
        app.write_text("export const a = 1;\n")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "two")
        code, stdout = run(root, "--diff-guard", base)
        self.assertEqual(code, 1, stdout)
        self.assertIn("outside the ad surface", stdout)

    def test_two_files_outside_the_surface_fail(self):
        root = self.repo()
        base = head(root)
        (root / "src" / "App.jsx").write_text("import './ads/page.jsx';\n")
        (root / "src" / "routes.jsx").write_text("export const routes = [];\n")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "two places")
        code, stdout = run(root, "--diff-guard", base)
        self.assertEqual(code, 1, stdout)
        self.assertIn("more than one file outside the ad surface", stdout)


if __name__ == "__main__":
    unittest.main()
