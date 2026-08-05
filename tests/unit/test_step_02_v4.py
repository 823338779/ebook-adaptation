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
from tests.helpers.v4_fixtures import (  # noqa: E402
    build_v4_step_two_fixture,
    read_json,
    write_json,
)


class StepTwoV4Tests(unittest.TestCase):
    def test_accepts_self_contained_chapter_stories_and_global_canon(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_two_fixture(root)
            self.assertEqual([], validate_step(root, 2).errors)

    def test_rejects_atom_present_only_in_internal_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_two_fixture(root)
            story = root / "02-story/chapters/CH-0001/chapter-story.md"
            story.write_text(
                story.read_text(encoding="utf-8").replace(
                    "### ATOM-SRC-0001", "### 删除的原子"
                ),
                encoding="utf-8",
            )
            self.assertIn("indexed story atom missing from Markdown", validate_step(root, 2).errors)

    def test_rejects_global_arc_or_climax_not_explained_in_global_markdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_two_fixture(root)
            canon = root / "02-story/global-story-canon.md"
            canon.write_text("# 全局故事权威\n", encoding="utf-8")
            self.assertIn("global climax missing from Markdown", validate_step(root, 2).errors)

    def test_rejects_descriptive_prose_in_internal_story_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_two_fixture(root)
            index_path = root / "00-control/internal/indices/step-02.json"
            import json

            index = json.loads(index_path.read_text(encoding="utf-8"))
            index["chapters"][0]["atoms"][0]["description"] = "不应藏在内部的情节"
            index_path.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
            self.assertIn("step 2 index contains semantic prose", validate_step(root, 2).errors)

    def test_rejects_source_region_gap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_two_fixture(root)
            index_path = root / "00-control/internal/indices/step-02.json"
            index = read_json(index_path)
            index["chapters"][0]["source_regions"][0]["source_anchor"]["start_offset"] += 1
            write_json(index_path, index)
            errors = validate_step(root, 2).errors
            self.assertTrue(any("source region coverage gap or overlap" in error for error in errors))

    def test_rejects_story_bearing_region_without_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_two_fixture(root)
            index_path = root / "00-control/internal/indices/step-02.json"
            index = read_json(index_path)
            index["chapters"][0]["source_regions"][0]["target_ids"] = []
            write_json(index_path, index)
            errors = validate_step(root, 2).errors
            self.assertTrue(any("story-bearing source region has no target" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
