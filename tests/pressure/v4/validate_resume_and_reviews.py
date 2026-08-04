#!/usr/bin/env python3
"""Require disk resume and exactly four human review gates."""

from __future__ import annotations

import tempfile
from pathlib import Path

from support import require
from pipeline_runtime import REVIEW_STEPS, begin_step, load_active_run, next_action
from tests.helpers.v4_fixtures import build_v4_control_fixture


def state_for(step: int, status: str) -> dict:
    return {"current_step": step, "steps": {f"step_{step:02d}": {"status": status}}}


def main() -> None:
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        build_v4_control_fixture(root)
        run_dir = begin_step(root, 1, "RUN-RESUME-001")
        resumed = load_active_run(root)
        require(resumed is not None, "active run was not persisted")
        require(resumed["step"] == 1, "resumed Step differs from persisted Step")
        require(root / resumed["run_dir"] == run_dir, "resumed workspace path drifted")
        require((run_dir / "input-manifest.json").is_file(), "resumed input manifest missing")

    require(REVIEW_STEPS == {2, 4, 5, 6}, f"unexpected review gates: {REVIEW_STEPS}")
    for step in (0, 1, 3):
        require(
            next_action(state_for(step, "completed")) == {"action": "run_step", "step": step + 1},
            f"automatic Step {step} did not advance",
        )
    for step in sorted(REVIEW_STEPS):
        require(
            next_action(state_for(step, "needs_review")) == {
                "action": "await_review",
                "step": step,
            },
            f"review Step {step} did not pause",
        )
    for step in (2, 4, 5):
        require(
            next_action(state_for(step, "approved")) == {"action": "run_step", "step": step + 1},
            f"approved Step {step} did not advance",
        )
    require(next_action(state_for(6, "approved")) == {"action": "complete"}, "Step 6 did not finish")

    print("layout v4 resume and review routing: PASS")


if __name__ == "__main__":
    main()
