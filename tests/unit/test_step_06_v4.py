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
    build_v4_step_six_fixture,
    read_json,
    write_json,
)


class StepSixV4Tests(unittest.TestCase):
    def test_noncanonical_screenplay_decision_id_survives_through_step_six(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(
                root,
                screenplay_decision_id="DEC-SCREENPLAY-REV1",
            )
            self.assertEqual([], validate_step(root, 6).errors)

    def test_rejects_workflow_only_screenplay_artifact_rebinding(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(
                root,
                screenplay_decision_id="DEC-SCREENPLAY-REV1",
            )
            state_path = root / "00-control/internal/workflow-state.json"
            state = read_json(state_path)
            entity_index = read_json(
                root / "00-control/internal/indices/step-05.json"
            )
            forged_artifact = entity_index["review"]
            decision = next(
                item for item in state["pending_decisions"]
                if item.get("review_item") == "screenplay"
            )
            decision["artifact"] = forged_artifact
            approved = next(
                item for item in state["approved_artifacts"]
                if item.get("decision_id") == "DEC-SCREENPLAY-REV1"
            )
            approved.update(forged_artifact)
            write_json(state_path, state)
            errors = validate_step(root, 6).errors
            self.assertIn("step 6 screenplay decision artifact mismatch", errors)
            self.assertIn("step 6 screenplay approved artifact mismatch", errors)

    def test_chapter_storyboard_contains_complete_shot_design(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            self.assertEqual([], validate_step(root, 6).errors)

    def test_step_six_generates_no_node_or_compiled_task_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            self.assertFalse((root / "00-control/internal/compiled-tasks").exists())
            self.assertFalse((root / "06-video-package/nodes").exists())
            storyboard = (root / "06-video-package/chapters/CH-0001/chapter-storyboard.md").read_text(encoding="utf-8")
            self.assertIn("### SHOT-000001", storyboard)
            self.assertIn("- 动作时间线：", storyboard)
            self.assertIn("- 声音与对白：", storyboard)
            for field in (
                "- 即梦参考素材职责：",
                "- 即梦生成模式建议：",
                "- 片段衔接类型：",
                "- 前镜衔接依据：",
                "- 即梦提交提示词：",
                "- 下一镜交接锚点：",
                "- 已完成动作与后续保留：",
            ):
                self.assertIn(field, storyboard)

    def test_rejects_first_shot_marked_as_same_scene_continuation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            storyboard_path = root / "06-video-package/chapters/CH-0001/chapter-storyboard.md"
            storyboard_path.write_text(
                storyboard_path.read_text(encoding="utf-8").replace(
                    "片段衔接类型：首镜建立",
                    "片段衔接类型：同场景连续",
                ),
                encoding="utf-8",
            )
            self.assertIn("first shot continuity corpus invalid SHOT-000001", validate_step(root, 6).errors)

    def test_rejects_dreamina_prompt_that_omits_main_action(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            storyboard_path = root / "06-video-package/chapters/CH-0001/chapter-storyboard.md"
            storyboard_path.write_text(
                storyboard_path.read_text(encoding="utf-8").replace(
                    "，主角拾起无署名信，6–8 秒",
                    "，主角保持停顿，6–8 秒",
                ),
                encoding="utf-8",
            )
            self.assertIn("Dreamina prompt omits main action SHOT-000001", validate_step(root, 6).errors)

    def test_rejects_storyboard_entity_snapshot_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            storyboard_path = root / "06-video-package/chapters/CH-0001/chapter-storyboard.md"
            storyboard_path.write_text(
                storyboard_path.read_text(encoding="utf-8").replace("深色短发", "银色长发"),
                encoding="utf-8",
            )
            self.assertIn("storyboard global entity snapshot drift", validate_step(root, 6).errors)


if __name__ == "__main__":
    unittest.main()
