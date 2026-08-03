import json
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from validate_step import validate_step
from tests.helpers.v3_fixtures import build_v3_video_package_fixture, write_json, write_jsonl


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


class StepSixVideoPackageTests(unittest.TestCase):
    def test_video_package_has_one_action_per_shot_and_default_one_shot_nodes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_video_package_fixture(root)
            report = validate_step(root, 6)
            self.assertFalse(report.errors, report.errors)
            shots = load_jsonl(root / "06-video-task-package/data/shot-index.jsonl")
            nodes = load_jsonl(root / "06-video-task-package/data/node-index.jsonl")
            self.assertTrue(all(row["action_count"] == 1 for row in shots))
            self.assertTrue(all(len(row["shot_ids"]) == 1 for row in nodes))
            state = load_json(root / "workflow-state.json")
            self.assertEqual(state["steps"]["step_06"]["status"], "needs_review")

    def test_rejects_prompt_added_action_dialogue_or_prop(self):
        for field, value in (
            ("dynamic_motion", "她发现字迹并点燃火把"),
            ("static_first_frame", "她站在旧站；新增一把原文不存在的剑"),
        ):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                build_v3_video_package_fixture(root)
                path = root / "06-video-task-package/nodes/NODE-000002/compiled-task.json"
                task = load_json(path)
                task[field] = value
                write_json(path, task)
                self.assertTrue(any("compiled node output mismatch" in error for error in validate_step(root, 6).errors))

    def test_rejects_temporary_entity_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_video_package_fixture(root)
            path = root / "06-video-task-package/data/shot-index.jsonl"
            rows = load_jsonl(path)
            rows[0]["entity_ids"] = ["PROV-CHAR-001"]
            write_jsonl(path, rows)
            self.assertIn("shot uses unknown or temporary entity SHOT-000001", validate_step(root, 6).errors)

    def test_rejects_unapproved_screenplay_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_video_package_fixture(root)
            path = root / "workflow-state.json"
            state = load_json(path)
            screenplay = next(item for item in state["approved_artifacts"] if item.get("review_item") == "screenplay")
            screenplay["sha256"] = "0" * 64
            write_json(path, state)
            self.assertIn("screenplay approval evidence mismatch", validate_step(root, 6).errors)

    def test_rejects_missing_node_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_video_package_fixture(root)
            node = root / "06-video-task-package/nodes/NODE-000003"
            for child in node.iterdir():
                child.unlink()
            node.rmdir()
            self.assertIn("missing node artifacts NODE-000003", validate_step(root, 6).errors)

    def test_rejects_duplicated_shot_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_video_package_fixture(root)
            path = root / "06-video-task-package/data/node-index.jsonl"
            nodes = load_jsonl(path)
            nodes[1]["shot_ids"] = [nodes[0]["shot_ids"][0]]
            write_jsonl(path, nodes)
            self.assertIn("node shot coverage/order mismatch", validate_step(root, 6).errors)

    def test_rejects_hard_duration_story_rewrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_video_package_fixture(root)
            path = root / "06-video-task-package/data/node-index.jsonl"
            nodes = load_jsonl(path)
            nodes[0]["duration_policy"] = "hard_rewrite"
            write_jsonl(path, nodes)
            self.assertIn("duration preference must remain soft NODE-000001", validate_step(root, 6).errors)

    def test_rejects_stale_final_approval_after_node_task_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_video_package_fixture(root)
            state_path = root / "workflow-state.json"
            state = load_json(state_path)
            decision = next(item for item in state["pending_decisions"] if item["review_item"] == "video_task_package")
            decision["status"] = "approved"
            decision["resolution"] = {"outcome": "approved", "approved_artifacts": [decision["artifact"]]}
            state["steps"]["step_06"]["status"] = "approved"
            state["approved_artifacts"].append({**decision["artifact"], "review_item": "video_task_package", "decision_id": decision["decision_id"], "step": 6})
            write_json(state_path, state)
            task = root / "06-video-task-package/nodes/NODE-000001/video-node-task.md"
            task.write_text(task.read_text(encoding="utf-8") + "\n已被修改\n", encoding="utf-8")
            self.assertTrue(any("stale" in error for error in validate_step(root, 6).errors))


if __name__ == "__main__":
    unittest.main()
