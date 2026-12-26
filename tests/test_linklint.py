from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from linklint import check


class LinkLintTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()

    def write(self, name, content):
        (self.root / name).write_text(content, encoding="utf-8")

    def test_missing_targets_and_anchors_report_lines(self):
        self.write("guide.md", "# Setup\n")
        self.write("index.md", "[File](lost.md)\n[Section](guide.md#lost)\n")
        self.assertEqual(check(self.root), (2, [
            "index.md:1: missing target: lost.md",
            "index.md:2: missing heading: guide.md#lost",
        ]))

    def test_duplicate_heading_and_encoded_path(self):
        self.write("my guide.md", "# Setup\n## Setup\n")
        self.write("index.md", "[Guide](my%20guide.md#setup-1)\n")
        self.assertEqual(check(self.root), (2, []))

    def test_ignored_content(self):
        self.write("index.md", "\n".join([
            "```md", "[fenced](absent.md)", "```", "`[inline](absent.md)`",
            "<!-- [comment](absent.md) -->", "[external](https://example.com)",
            "![image](absent.png)", "[root](/root.md)",
        ]))
        self.assertEqual(check(self.root), (1, []))

    def test_local_anchor_and_outside_path(self):
        self.write("index.md", "# Start\n[Within](#start)\n[Outside](../guide.md)\n")
        self.assertEqual(check(self.root), (1, [
            "index.md:3: target outside scan root: ../guide.md",
        ]))

    def test_comment_preserves_line_number(self):
        self.write("index.md", "<!--\na\n-->\n[Broken](missing.md)\n")
        self.assertEqual(check(self.root), (1, ["index.md:4: missing target: missing.md"]))
