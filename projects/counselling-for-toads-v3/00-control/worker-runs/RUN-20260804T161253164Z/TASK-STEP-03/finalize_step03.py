from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(r"E:\IdeaProjects\XunBao-Pictures\ebook-adaptation\projects\counselling-for-toads-v3")
TASK = ROOT / "00-control/worker-runs/RUN-20260804T161253164Z/TASK-STEP-03"
VALIDATOR = Path(r"C:\Users\82333\.codex\skills\ebook-adaptation\scripts\validate_step.py")
COMMAND = ["python", str(VALIDATOR), str(ROOT), "3"]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


assignment = json.loads((TASK / "assignment.json").read_text(encoding="utf-8"))
completed_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
run = subprocess.run(COMMAND, capture_output=True, text=True, encoding="utf-8")
report = json.loads(run.stdout)

validation = {
    "run_id": assignment["run_id"],
    "task_id": assignment["task_id"],
    "step": 3,
    "phase": 2,
    "validator": str(VALIDATOR),
    "command": " ".join(COMMAND),
    "executed_at": completed_at,
    "read_only_candidate_validation": True,
    "exit_code": run.returncode,
    "errors": report.get("errors", []),
    "warnings": report.get("warnings", []),
    "artifacts": report.get("artifacts", []),
    "passed": run.returncode == 0 and not report.get("errors"),
}
write_json(TASK / "validation.json", validation)

actual_inputs = []
for item in assignment["inputs"]:
    path = ROOT / item["path"]
    actual_hash = sha(path)
    actual_inputs.append(
        {
            "path": item["path"],
            "assigned_sha256": item["sha256"],
            "actual_sha256": actual_hash,
            "matches_assignment": actual_hash == item["sha256"],
            "controller_gate_mutation": item["path"] == "workflow-state.json" and actual_hash != item["sha256"],
        }
    )

candidate_paths = sorted(path for path in (ROOT / "03-adaptation-design").rglob("*") if path.is_file())
outputs = [
    {"path": path.relative_to(ROOT).as_posix(), "sha256": sha(path)}
    for path in candidate_paths
]
outputs.append({"path": (TASK / "validation.json").relative_to(ROOT).as_posix(), "sha256": sha(TASK / "validation.json")})

handoff = {
    "run_id": assignment["run_id"],
    "task_id": assignment["task_id"],
    "step": 3,
    "worker": "ebook-adaptation-design-story",
    "status": "candidate_ready" if validation["passed"] else "blocked",
    "completed_at": completed_at,
    "upstream_approval": {
        "decision_id": "DEC-V3-006",
        "review_item": "story_understanding",
        "revision": 3,
        "artifact": assignment["upstream_approval"]["artifact"],
        "freeze_manifest": assignment["upstream_approval"]["freeze_manifest"],
        "climax_atom_id": "ATOM-SRC-0044",
    },
    "actual_inputs": actual_inputs,
    "controller_gate_transition": {
        "field": "workflow-state.json.steps.step_03.status",
        "assigned_value": "in_progress",
        "validated_value": "completed",
        "owner": "controller",
        "authorized_by": "assignment.controller_gate_handshake.phase_2",
    },
    "outputs": outputs,
    "aggregation": {
        "source_atom_count": 61,
        "source_atom_coverage": "61/61 unique",
        "arc_count": 8,
        "beat_count": 61,
        "bridge_claim_count": 7,
        "relation_count": 97,
        "completed_shards": 8,
        "failed_shards": 0,
        "parent_aggregation_status": "completed",
        "climax_atom_id": "ATOM-SRC-0044",
        "climax_arc_id": "ARC-007",
    },
    "validation": {
        "path": (TASK / "validation.json").relative_to(ROOT).as_posix(),
        "sha256": sha(TASK / "validation.json"),
        "command": validation["command"],
        "exit_code": validation["exit_code"],
        "errors": validation["errors"],
        "warnings": validation["warnings"],
    },
    "unresolved_issues": [],
    "assumptions": [
        "自然故事弧按人物状态与因果转折划分，不按平台时长均分。",
        "61 个批准来源原子全部直接保留；没有 omitted、deferred 或 reorder。",
        "七条桥接只连接相邻弧，不改变故事事实。",
        "结尾只确认当下康复，不推断永久治愈。",
    ],
    "only_allowed_next_action": "Controller may verify this handoff and dispatch Step 4; Step 3 requires no user review decision.",
    "scope_compliance": {
        "created_step_3_review_decision": False,
        "entered_step_4": False,
        "modified_approved_step_2_artifacts": False,
        "phase_2_modified_step_3_candidate": False,
    },
}
write_json(TASK / "handoff.json", handoff)
print(json.dumps({"validation": validation, "handoff_status": handoff["status"], "handoff_sha256": sha(TASK / "handoff.json")}, ensure_ascii=False, indent=2))

