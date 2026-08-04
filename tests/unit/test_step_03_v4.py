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
from tests.helpers.v4_fixtures import build_v4_step_three_fixture, replace_section  # noqa: E402


class StepThreeV4Tests(unittest.TestCase):
    def test_accepts_foundation_with_arc_atoms_decisions_beats_and_handoffs_together(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_three_fixture(root)
            self.assertEqual([], validate_step(root, 3).errors)

    def test_rejects_beats_that_exist_only_in_internal_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_three_fixture(root)
            foundation = root / "03-foundation/chapters/CH-0001/chapter-foundation.md"
            foundation.write_text(
                foundation.read_text(encoding="utf-8").replace(
                    "### BEAT-0001", "### 缺失节拍"
                ),
                encoding="utf-8",
            )
            self.assertIn("indexed beat missing from Markdown", validate_step(root, 3).errors)

    def test_rejects_cross_chapter_handoff_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_three_fixture(root, chapter_count=2)
            replace_section(
                root / "03-foundation/chapters/CH-0002/chapter-foundation.md",
                "进入本章前的连续状态",
                "地点：错误地点",
            )
            self.assertIn(
                "chapter handoff mismatch CH-0001 -> CH-0002",
                validate_step(root, 3).errors,
            )

    def test_rejects_foundation_without_expanded_global_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_three_fixture(root)
            foundation = root / "03-foundation/chapters/CH-0001/chapter-foundation.md"
            foundation.write_text(
                foundation.read_text(encoding="utf-8").replace("CANON-v1", "未标版本"),
                encoding="utf-8",
            )
            self.assertIn("missing global version: CANON-v1", validate_step(root, 3).errors)


if __name__ == "__main__":
    unittest.main()
