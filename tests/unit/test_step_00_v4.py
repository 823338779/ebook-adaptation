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
from tests.helpers.v4_fixtures import build_v4_step_zero_fixture  # noqa: E402


class StepZeroV4Tests(unittest.TestCase):
    def test_accepts_public_brief_and_internal_control_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_zero_fixture(root)
            self.assertEqual([], validate_step(root, 0).errors)

    def test_rejects_incomplete_consolidated_brief(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_zero_fixture(root)
            (root / "project-brief.md").write_text("# 项目简报\n", encoding="utf-8")
            self.assertIn("missing project brief section: 已识别", validate_step(root, 0).errors)


if __name__ == "__main__":
    unittest.main()
