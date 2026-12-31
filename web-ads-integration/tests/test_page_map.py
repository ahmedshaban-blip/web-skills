"""The page map script: one pass, deterministic, and it skips what it should."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "page_map.py"


def write(root, rel, body):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")


def next_project(root):
    write(root, "package.json", '{"dependencies": {"next": "x", "react": "x"}}')
    write(root, "app/page.tsx", "// home\n" * 40)
    write(root, "app/(marketing)/about/page.tsx", "// about\n")
    write(root, "app/blog/[slug]/page.tsx", "// post\n")
    write(root, "app/login/page.tsx", "// login\n")
    write(root, "app/404/page.tsx", "// not found\n")
    write(root, "app/api/feed/route.ts", "// api\n")
    write(root, "node_modules/pkg/app/page.tsx", "// vendored\n")
    write(root, "tests/page.tsx", "// test\n")


def react_project(root):
    write(root, "package.json", '{"dependencies": {"react": "x", "react-dom": "x"}}')
    write(root, "src/App.jsx", "import HomePage from './pages/HomePage';\n"
                               "import SettingsPage from './pages/SettingsPage';\n"
                               "export default () => (<Routes>\n"
                               "  <Route path=\"/\" element={<HomePage />} />\n"
                               "  <Route path=\"/settings\" element={<SettingsPage />} />\n"
                               "</Routes>);\n")
    write(root, "src/pages/HomePage.jsx", "// home\n" * 30)
    write(root, "src/pages/SettingsPage.jsx", "// settings\n")
    write(root, "src/pages/OrphanPage.jsx", "// not routed\n")
    write(root, "dist/pages/HomePage.jsx", "// built\n")


def html_project(root):
    write(root, "index.html", "<html></html>")
    write(root, "about.html", "<html></html>")
    write(root, "checkout.html", "<html></html>")
    write(root, "dist/about.html", "<html></html>")


def run(root, *extra):
    out = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root)] + list(extra),
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


class Base(unittest.TestCase):
    builder = staticmethod(html_project)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.builder(self.root)
        self.data = run(self.root)
        self.pages = {p["page"]: p for p in self.data["pages"]}

    def tearDown(self):
        self.tmp.cleanup()


class NextTest(Base):
    builder = staticmethod(next_project)

    def test_framework_router_routes_and_skips(self):
        self.assertEqual(self.data["framework"], "next")
        self.assertEqual(self.data["router"], "app")
        self.assertEqual({p["route"] for p in self.data["pages"]},
                         {"/", "/about", "/blog/[slug]", "/login", "/404"})

    def test_line_count_and_candidates(self):
        self.assertEqual(self.pages["home"]["lines"], 40)
        self.assertTrue(self.pages["home"]["candidate"])
        self.assertEqual(self.pages["about"]["kind"], "content")
        self.assertEqual(self.pages["login"]["kind"], "auth")
        self.assertFalse(self.pages["login"]["candidate"])
        self.assertEqual(self.pages["404"]["kind"], "no-content")

    def test_it_writes_the_file_when_asked(self):
        out = self.root / ".ads" / "page_map.json"
        run(self.root, "--out", str(out))
        self.assertEqual(len(json.loads(out.read_text())["pages"]), 5)


class ReactTest(Base):
    builder = staticmethod(react_project)

    def test_routes_come_from_the_router_file(self):
        self.assertEqual(self.data["framework"], "react")
        self.assertEqual(self.pages["HomePage"]["route"], "/")
        self.assertEqual(self.pages["SettingsPage"]["route"], "/settings")

    def test_an_unrouted_page_is_kept_and_the_build_folder_is_skipped(self):
        self.assertEqual(self.pages["OrphanPage"]["route"], "")
        self.assertFalse(any(p["file"].startswith("dist/") for p in self.data["pages"]))


class HtmlTest(Base):
    def test_routes_come_from_the_files(self):
        self.assertEqual(self.data["framework"], "html")
        self.assertEqual(self.pages["index"]["route"], "/")
        self.assertEqual(self.pages["about"]["route"], "/about")

    def test_a_checkout_page_is_never_a_candidate(self):
        self.assertEqual(self.pages["checkout"]["kind"], "data-entry")
        self.assertFalse(self.pages["checkout"]["candidate"])

    def test_the_build_folder_is_skipped(self):
        self.assertEqual(len(self.data["pages"]), 3)


class ErrorTest(unittest.TestCase):
    def test_a_missing_root_is_an_error_not_a_crash(self):
        out = subprocess.run([sys.executable, str(SCRIPT), "--root", "/nonexistent/root"],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 1)
        self.assertIn("error", out.stdout)

    def test_an_empty_folder_is_not_a_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(run(tmp)["pages"], [])


if __name__ == "__main__":
    unittest.main()


class ClientRenderedApp(unittest.TestCase):
    def test_the_root_component_is_the_page_and_artifacts_are_not(self):
        root = Path(tempfile.mkdtemp(prefix="ads-map-"))
        write(root, "package.json", '{"dependencies": {"react": "19"}}')
        write(root, "index.html", '<div id="root"></div><script type="module" src="/src/main.jsx"></script>')
        write(root, "src/main.jsx", "import { createRoot } from 'react-dom/client';\n"
                                    "import App from './App.jsx';\n"
                                    "createRoot(document.getElementById('root')).render(<App />);\n")
        write(root, "src/App.jsx", "export default function App() { return <main>Today</main> }\n")
        write(root, ".agent/motion-preview.html", "<html><body><h1>preview</h1></body></html>")
        report = run(root)
        files = [page["file"] for page in report["pages"]]
        self.assertEqual(files, ["src/App.jsx"])
        self.assertEqual(report["pages"][0]["candidate"], True)
