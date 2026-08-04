from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skills" / "ebook-adaptation" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from markdown_contract import (  # noqa: E402
    parse_stable_blocks,
    render_required_sections,
    validate_self_contained_document,
)
from tests.helpers.v4_fixtures import write_complete_foundation, write_markdown  # noqa: E402


class MarkdownContractTests(unittest.TestCase):
    def test_foundation_requires_all_local_semantic_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "chapter-foundation.md"
            write_markdown(
                path,
                "# CH-0001\n\n## 完整节拍序列\n\n### BEAT-0001\n\n- 内容：抵达车站\n",
            )
            report = validate_self_contained_document(path, "chapter_foundation")
            self.assertIn("missing section: 连续故事底稿", report.errors)
            self.assertIn("missing section: 向下一章的交接", report.errors)

    def test_stable_ids_have_readable_labels_and_meaning(self):
        text = (
            "## 因果事件与故事原子\n\n"
            "### ATOM-SRC-0001\n\n"
            "- 事件：主角发现信件\n"
            "- 结果：决定离开\n"
        )
        blocks = parse_stable_blocks(text)
        self.assertEqual("主角发现信件", blocks["ATOM-SRC-0001"]["事件"])

    def test_rejects_semantics_delegated_to_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "chapter-foundation.md"
            write_complete_foundation(path, extra="\n节拍详情见 beats.json。\n")
            report = validate_self_contained_document(path, "chapter_foundation")
            self.assertIn("semantic content delegated to machine file", report.errors)

    def test_render_requires_every_declared_section(self):
        with self.assertRaisesRegex(ValueError, "missing required sections"):
            render_required_sections("chapter_source", {"原文版本": "v1"})

    def test_global_version_must_be_expanded_in_document(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "chapter-foundation.md"
            write_complete_foundation(path)
            report = validate_self_contained_document(
                path,
                "chapter_foundation",
                global_version="CANON-v3",
            )
            self.assertIn("missing global version: CANON-v3", report.errors)


if __name__ == "__main__":
    unittest.main()
