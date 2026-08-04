"""Read and update the ebook-adaptation workflow state."""

from __future__ import annotations

import json
from pathlib import Path

from layout_version import detect_layout_version
from v4_layout import internal_root


VALID_STATUSES = {
    "pending",
    "in_progress",
    "needs_review",
    "approved",
    "revision_required",
    "blocked",
    "completed",
}

REVIEW_GATES = {3, 5, 6, 7, 8, 9, 10}
_STAGE_COUNT = 10
REVIEW_STEPS = {2, 4, 5, 6}
_STEP_COUNT = 6
_STATE_FILENAME = "workflow-state.json"


def _state_path(root: Path, state: dict | None = None) -> Path:
    if isinstance(state, dict) and state.get("layout_version") in {4, "4"}:
        return internal_root(root) / _STATE_FILENAME
    if detect_layout_version(root) == 4:
        return internal_root(root) / _STATE_FILENAME
    return root / _STATE_FILENAME


def load_state(root: Path) -> dict:
    """Load the project's workflow state from its output root."""
    with _state_path(root).open("r", encoding="utf-8") as state_file:
        return json.load(state_file)


def save_state(root: Path, state: dict) -> None:
    """Save the project's workflow state to its output root."""
    path = _state_path(root, state)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as state_file:
        json.dump(state, state_file, ensure_ascii=False, indent=2)
        state_file.write("\n")


def assert_stage_allowed(state: dict, stage: int, arc_id: str | None = None) -> None:
    """Raise ValueError unless the stage's immediate predecessor is complete."""
    _assert_valid_stage(stage)
    if stage == 1:
        return

    predecessor = stage - 1
    predecessor_state = state.get("stages", {}).get(_stage_key(predecessor))
    if predecessor_state is None:
        raise ValueError(f"stage {stage} requires stage {predecessor} to be completed")

    predecessor_status = predecessor_state.get("status")
    if predecessor in REVIEW_GATES:
        if predecessor_status != "approved":
            raise ValueError(f"stage {predecessor} requires approval")
    elif predecessor_status not in {"completed", "approved"}:
        raise ValueError(f"stage {stage} requires stage {predecessor} to be completed")

    if stage == 9 and arc_id is not None:
        current_arc_id = state.get("current_arc_id")
        stage_nine_status = state.get("stages", {}).get(_stage_key(9), {}).get("status")
        if current_arc_id is not None and current_arc_id != arc_id and stage_nine_status != "approved":
            raise ValueError("previous arc requires approval before starting a new arc")


def set_stage_status(
    state: dict,
    stage: int,
    status: str,
    artifact_manifest: str | None = None,
) -> dict:
    """Set a stage status and optionally record its artifact manifest path."""
    _assert_valid_stage(stage)
    if status not in VALID_STATUSES:
        raise ValueError(f"invalid stage status: {status}")

    stage_state = state.setdefault("stages", {}).setdefault(_stage_key(stage), {})
    stage_state["status"] = status
    if artifact_manifest is not None:
        stage_state["artifact_manifest"] = artifact_manifest
    return state


def mark_downstream_stale(state: dict, from_stage: int) -> dict:
    """Require revision of every stage after a revised upstream stage."""
    _assert_valid_stage(from_stage)
    stages = state.setdefault("stages", {})
    for stage in range(from_stage + 1, _STAGE_COUNT + 1):
        stages.setdefault(_stage_key(stage), {})["status"] = "revision_required"
    return state


def assert_step_allowed(state: dict, step: int) -> None:
    """Raise ValueError unless the v3 step's predecessor is complete."""
    _assert_valid_step(step)
    if step == 0:
        return

    predecessor = step - 1
    record = state.get("steps", {}).get(_step_key(predecessor))
    if not isinstance(record, dict):
        raise ValueError(f"step {step} requires step {predecessor} to be completed")

    status = record.get("status")
    if predecessor in REVIEW_STEPS and status != "approved":
        raise ValueError(f"step {predecessor} requires approval")
    if predecessor not in REVIEW_STEPS and status not in {"completed", "approved"}:
        raise ValueError(f"step {step} requires step {predecessor} to be completed")


def set_step_status(
    state: dict,
    step: int,
    status: str,
    artifact_manifest: str | None = None,
) -> dict:
    """Set a v3 step status and optionally record its artifact manifest."""
    _assert_valid_step(step)
    if status not in VALID_STATUSES:
        raise ValueError(f"invalid step status: {status}")

    record = state.setdefault("steps", {}).setdefault(_step_key(step), {})
    record["status"] = status
    if artifact_manifest is not None:
        record["artifact_manifest"] = artifact_manifest
    return state


def mark_downstream_steps_stale(state: dict, from_step: int) -> dict:
    """Require revision of every v3 step after a revised upstream step."""
    _assert_valid_step(from_step)
    steps = state.setdefault("steps", {})
    for step in range(from_step + 1, _STEP_COUNT + 1):
        steps.setdefault(_step_key(step), {})["status"] = "revision_required"
    return state


def _assert_valid_stage(stage: int) -> None:
    if not isinstance(stage, int) or isinstance(stage, bool) or not 1 <= stage <= _STAGE_COUNT:
        raise ValueError(f"invalid stage: {stage}")


def _stage_key(stage: int) -> str:
    return f"stage_{stage:02d}"


def _assert_valid_step(step: int) -> None:
    if not isinstance(step, int) or isinstance(step, bool) or not 0 <= step <= _STEP_COUNT:
        raise ValueError(f"invalid step: {step}")


def _step_key(step: int) -> str:
    return f"step_{step:02d}"
