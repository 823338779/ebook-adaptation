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
from markdown_contract import parse_sections  # noqa: E402
from tests.helpers.v4_fixtures import (  # noqa: E402
    build_v4_step_one_fixture,
    read_json,
    replace_section,
    sha256_file,
    write_json,
    write_v4_integrity_audits,
)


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

    def test_repeated_text_elsewhere_cannot_replace_authoritative_interval(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_one_fixture(root, chapter_count=2)
            first = root / "01-source/chapters/CH-0001/chapter-source.md"
            second = root / "01-source/chapters/CH-0002/chapter-source.md"
            repeated_text = parse_sections(first.read_text(encoding="utf-8"))["完整章节文本"]
            replace_section(second, "完整章节文本", repeated_text)

            internal = root / "00-control/internal"
            index_path = internal / "indices/step-01.json"
            index = read_json(index_path)
            index["coverage"][1]["chapter_sha256"] = sha256_file(second)
            write_json(index_path, index)
            manifest_path = internal / "package-manifest.json"
            manifest = read_json(manifest_path)
            for row in manifest["step_outputs"]["step_01"]:
                if row["path"].endswith("CH-0002/chapter-source.md"):
                    row["sha256"] = sha256_file(second)
            write_json(manifest_path, manifest)
            write_v4_integrity_audits(root, 1)

            cache = (internal / "source/source-cache.txt").read_text(encoding="utf-8")
            self.assertEqual(index["coverage"][0]["start_ordinal"], cache.find(repeated_text))
            self.assertNotEqual(index["coverage"][1]["start_ordinal"], cache.find(repeated_text))
            self.assertIn(
                "chapter source is not reversible CH-0002",
                validate_step(root, 1).errors,
            )


if __name__ == "__main__":
    unittest.main()
