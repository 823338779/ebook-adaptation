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

    def test_video_node_markdown_is_standalone_and_matches_global_entities(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            self.assertEqual([], validate_step(root, 6).errors)

    def test_compiled_json_is_internal_and_public_node_remains_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            self.assertTrue((root / "00-control/internal/compiled-tasks/NODE-000001.json").exists())
            self.assertFalse((root / "06-video-package/nodes/NODE-000001/compiled-task.json").exists())
            node = (root / "06-video-package/nodes/NODE-000001/video-node-task.md").read_text(encoding="utf-8")
            self.assertIn("## 角色地点与道具", node)
            self.assertIn("## 全局画面约束", node)

    def test_rejects_node_entity_snapshot_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            node_path = root / "06-video-package/nodes/NODE-000001/video-node-task.md"
            node_path.write_text(
                node_path.read_text(encoding="utf-8").replace("深色短发", "银色长发"),
                encoding="utf-8",
            )
            self.assertIn("node global entity snapshot drift", validate_step(root, 6).errors)


if __name__ == "__main__":
    unittest.main()
