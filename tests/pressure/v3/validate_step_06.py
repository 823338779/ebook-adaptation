#!/usr/bin/env python3
from pathlib import Path

from support import load_json, run_pressure
from tests.helpers.v3_fixtures import build_v3_video_package_fixture, write_json


def temporary_entity_in_prompt(root: Path) -> None:
    path = root / "06-video-task-package/nodes/NODE-000001/compiled-task.json"
    task = load_json(path)
    task["static_first_frame"] += "; temporary entity PROV-CHAR-001"
    write_json(path, task)


def prompt_added_action_or_prop(root: Path) -> None:
    path = root / "06-video-task-package/nodes/NODE-000002/compiled-task.json"
    task = load_json(path)
    task["dynamic_motion"] += "并拿起原剧本不存在的钥匙"
    write_json(path, task)


def stale_node_approval(root: Path) -> None:
    state_path = root / "workflow-state.json"
    state = load_json(state_path)
    decision = next(item for item in state["pending_decisions"] if item["review_item"] == "video_task_package")
    decision["status"] = "approved"
    decision["resolution"] = {"outcome": "approved", "approved_artifacts": [decision["artifact"]]}
    state["steps"]["step_06"]["status"] = "approved"
    state["approved_artifacts"].append(
        {**decision["artifact"], "review_item": "video_task_package", "decision_id": decision["decision_id"], "step": 6}
    )
    write_json(state_path, state)
    task_path = root / "06-video-task-package/nodes/NODE-000001/video-node-task.md"
    task_path.write_text(task_path.read_text(encoding="utf-8") + "\n过期审批后的修改\n", encoding="utf-8")


run_pressure(
    6,
    build_v3_video_package_fixture,
    [
        ("temporary_entity_in_prompt", temporary_entity_in_prompt, "compiled node output mismatch"),
        ("prompt_added_action_or_prop", prompt_added_action_or_prop, "compiled node output mismatch"),
        ("stale_node_approval", stale_node_approval, "video task approval stale after node change"),
    ],
)
