"""The detection pass: one call, deterministic, and it skips what it should.

The script is the only thing the skill runs against a project, so it is tested
the way a project would use it: a real directory in, compact JSON out.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "perf_map.py"


def write(root, rel, body):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")


def run(root, *extra):
    out = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root)] + list(extra),
                         capture_output=True, text=True)
    return out


def next_project(root):
    write(root, "package.json", '{"dependencies": {"next": "15.1.0", "react": "19.0.0"}}')
    write(root, "next.config.js", "module.exports = { productionBrowserSourceMaps: true }\n")
    write(root, "app/page.tsx", '"use client";\nimport moment from "moment";\n'
                                "export default function P() { return <div>{moment().format()}</div> }\n")
    write(root, "app/blog/page.tsx", "export default function B() { return <ul>{(globalThis as any)"
                                     ".x.map((i: any) => <li key={i}>{i}</li>)}</ul> }\n")
    write(root, "app/api/feed/route.ts", "export async function GET() { return new Response('x') }\n")
    write(root, "components/Thing.tsx",
          'import { useEffect } from "react";\n'
          "export function Thing() {\n"
          "  useEffect(() => {\n"
          '    fetch("/api/x")\n'
          "    setInterval(() => {}, 1000)\n"
          '    window.addEventListener("scroll", () => {})\n'
          "  }, [])\n"
          '  return <img src="/a.jpg" />\n'
          "}\n")
    write(root, "node_modules/pkg/app/page.tsx", "// vendored\n")
    write(root, "public/sw.js", "self.addEventListener('fetch', () => {})\n")
    write(root, "vercel.json", '{"headers": []}\n')


class NextTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        next_project(self.root)
        self.data = json.loads(run(self.root).stdout)

    def test_framework_and_versions_come_from_the_project(self):
        self.assertEqual(self.data["framework"], "next")
        self.assertEqual(self.data["router"], "app")
        self.assertEqual(self.data["versions"]["next"], "15.1.0")

    def test_routes_are_found_and_api_routes_are_not_pages(self):
        routes = sorted(page["route"] for page in self.data["pages"])
        self.assertEqual(routes, ["/", "/blog"])

    def test_the_rendering_strategy_is_read_per_page(self):
        by_route = {page["route"]: page for page in self.data["pages"]}
        self.assertEqual(by_route["/"]["strategy"], "client")
        self.assertEqual(by_route["/blog"]["strategy"], "server")

    def test_vendored_and_generated_folders_are_skipped(self):
        files = {signal["file"] for signal in self.data["signals"]}
        self.assertFalse([f for f in files if f.startswith("node_modules")])

    def test_the_signals_name_a_case_a_file_and_a_line(self):
        by_case = {(signal["case"], signal["file"]): signal for signal in self.data["signals"]}
        self.assertIn(("M2", "components/Thing.tsx"), by_case)
        self.assertGreater(by_case[("M2", "components/Thing.tsx")]["line"], 0)
        self.assertIn(("J6", "app/page.tsx"), by_case)
        self.assertIn(("A8", "components/Thing.tsx"), by_case)
        self.assertIn(("R10", "app/blog/page.tsx"), by_case)

    def test_site_files_are_found(self):
        self.assertEqual(self.data["site"]["service_worker"], "public/sw.js")
        self.assertIn("vercel.json", self.data["site"]["header_files"])
        self.assertTrue(self.data["site"]["source_maps"])

    def test_the_same_project_gives_the_same_json(self):
        self.assertEqual(run(self.root).stdout, run(self.root).stdout)

    def test_out_writes_the_same_json_it_prints(self):
        target = self.root / ".perf" / "map.json"
        printed = run(self.root, "--out", str(target)).stdout
        self.assertEqual(target.read_text(encoding="utf-8").strip(), printed.strip())


class OtherProjectsTest(unittest.TestCase):
    def test_a_plain_site_maps_its_html_and_its_third_parties(self):
        root = Path(tempfile.mkdtemp())
        write(root, "index.html", '<html><head><script src="https://cdn.example.com/a.js"></script>'
                                  '</head><body><img src="/a.jpg"></body></html>\n')
        write(root, "about.html", "<html><body>about</body></html>\n")
        data = json.loads(run(root).stdout)
        self.assertEqual(data["framework"], "html")
        self.assertEqual(sorted(page["route"] for page in data["pages"]), ["/", "/about"])
        self.assertIn("cdn.example.com", data["site"]["third_party_hosts"])
        self.assertIn("I3", {signal["case"] for signal in data["signals"]})

    def test_a_react_app_finds_its_page_files(self):
        root = Path(tempfile.mkdtemp())
        write(root, "package.json", '{"dependencies": {"react": "19.0.0"}}')
        write(root, "src/pages/HomePage.jsx", "export default function H() { return null }\n")
        data = json.loads(run(root).stdout)
        self.assertEqual(data["framework"], "react")
        self.assertEqual([page["file"] for page in data["pages"]], ["src/pages/HomePage.jsx"])

    def test_an_empty_project_is_an_answer_not_a_crash(self):
        root = Path(tempfile.mkdtemp())
        out = run(root)
        self.assertEqual(out.returncode, 0, out.stderr)
        data = json.loads(out.stdout)
        self.assertEqual(data["pages"], [])
        self.assertEqual(data["framework"], "unknown")

    def test_a_missing_root_is_an_error_and_not_a_traceback(self):
        out = run("/tmp/definitely-not-a-project-here")
        self.assertEqual(out.returncode, 1)
        self.assertIn("error", json.loads(out.stdout))
        self.assertNotIn("Traceback", out.stderr)


if __name__ == "__main__":
    unittest.main()


class ClientRenderedApp(unittest.TestCase):
    """A Vite or CRA app has no route files, and its page is the root component."""

    def build(self, root):
        write(root, "package.json", json.dumps({"dependencies": {"react": "^19.0.0"}}))
        write(root, "index.html", '<div id="root"></div><script type="module" src="/src/main.jsx"></script>')
        write(root, "src/main.jsx", "import { createRoot } from 'react-dom/client';\n"
                                    "import App from './App.jsx';\n"
                                    "createRoot(document.getElementById('root')).render(<App />);\n")
        write(root, "src/App.jsx", "export default function App() { return <main>Today</main>; }\n")

    def test_the_root_component_is_the_page(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.build(root)
            report = json.loads(run(root).stdout)
            self.assertEqual([page["file"] for page in report["pages"]], ["src/App.jsx"])
            self.assertEqual(report["pages"][0]["route"], "/")

    def test_a_tool_artifact_is_not_the_page(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.build(root)
            write(root, ".agent/motion-preview.html", "<html><body><h1>preview</h1></body></html>")
            report = json.loads(run(root).stdout)
            files = [page["file"] for page in report["pages"]]
            self.assertEqual(files, ["src/App.jsx"])
            self.assertFalse(any(".agent" in signal["file"] for signal in report["signals"]))


class PageNamesAreWords(unittest.TestCase):
    """Review and Overview are components, not pages; ProductPage is a page."""

    def test_only_whole_words_name_a_page(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write(root, "package.json", json.dumps({"dependencies": {"react": "^19.0.0"}}))
            write(root, "src/Review.tsx", "export const Review = () => <p>review</p>;\n")
            write(root, "src/Overview.tsx", "export const Overview = () => <p>overview</p>;\n")
            write(root, "src/ProductPage.tsx", "export const ProductPage = () => <p>page</p>;\n")
            report = json.loads(run(root).stdout)
            files = sorted(page["file"] for page in report["pages"])
            self.assertEqual(files, ["src/ProductPage.tsx"])
