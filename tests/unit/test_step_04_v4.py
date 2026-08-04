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
from tests.helpers.v4_fixtures import append_text, build_v4_step_four_fixture  # noqa: E402


class StepFourV4Tests(unittest.TestCase):
    def test_accepts_screenplay_with_context_scenes_dialogue_actions_and_handoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_four_fixture(root)
            self.assertEqual([], validate_step(root, 4).errors)

    def test_rejects_dialogue_only_present_in_internal_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_four_fixture(root)
            screenplay = root / "04-screenplay/chapters/CH-0001/chapter-screenplay.md"
            screenplay.write_text(
                screenplay.read_text(encoding="utf-8").replace(
                    "### DIALOGUE-0001", "### 缺失对白"
                ),
                encoding="utf-8",
            )
            self.assertIn("indexed dialogue missing from Markdown", validate_step(root, 4).errors)

    def test_rejects_camera_or_prompt_fields_in_screenplay(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_four_fixture(root)
            append_text(
                root / "04-screenplay/chapters/CH-0001/chapter-screenplay.md",
                "\n镜头运动：推镜\n",
            )
            self.assertIn("production field forbidden in screenplay", validate_step(root, 4).errors)

    def test_rejects_action_claim_without_one_observable_action(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_four_fixture(root)
            screenplay = root / "04-screenplay/chapters/CH-0001/chapter-screenplay.md"
            screenplay.write_text(
                screenplay.read_text(encoding="utf-8").replace("- 动作数量：1", "- 动作数量：2"),
                encoding="utf-8",
            )
            self.assertIn("semantic claim requires one main action CLAIM-0001", validate_step(root, 4).errors)


if __name__ == "__main__":
    unittest.main()
