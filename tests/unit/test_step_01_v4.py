from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skills" / "ebook-adaptation" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from validate_step import validate_step  # noqa: E402
from tests.helpers.v4_fixtures import build_v4_step_one_fixture, write_json  # noqa: E402


class StepOneV4Tests(unittest.TestCase):
    def test_accepts_complete_chapter_source_markdown_and_internal_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_one_fixture(root)
            self.assertEqual([], validate_step(root, 1).errors)

    def test_rejects_chapter_text_that_exists_only_in_internal_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_one_fixture(root)
            chapter = root / "01-source/chapters/CH-0001/chapter-source.md"
            chapter.write_text("# CH-0001\n\n## 原文版本\n\nSRC-001\n", encoding="utf-8")
            self.assertIn("missing section: 完整章节文本", validate_step(root, 1).errors)

    def test_rejects_public_json_anywhere_in_content_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_one_fixture(root)
            write_json(root / "01-source/chapters/CH-0001/manifest.json", {})
            self.assertIn("machine file outside internal root", validate_step(root, 1).errors)

    def test_rejects_non_reversible_chapter_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_one_fixture(root)
            chapter = root / "01-source/chapters/CH-0001/chapter-source.md"
            chapter.write_text(
                chapter.read_text(encoding="utf-8").replace("没有署名", "署名清晰"),
                encoding="utf-8",
            )
            self.assertIn("chapter source is not reversible CH-0001", validate_step(root, 1).errors)


if __name__ == "__main__":
    unittest.main()
