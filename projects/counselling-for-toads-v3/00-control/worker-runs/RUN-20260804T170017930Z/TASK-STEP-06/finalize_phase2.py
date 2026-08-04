"""Run the official Step 6 validator read-only and write Phase-2 evidence."""

from __future__ import annotations

import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import build_candidate as build


VALIDATOR_ROOT = Path(r"C:\Users\82333\.codex\skills\ebook-adaptation\scripts")
sys.path.insert(0, str(VALIDATOR_ROOT))
from validate_step import validate_step  # noqa: E402


def main() -> None:
    package = build.PACKAGE_ROOT
    task = build.TASK_ROOT
    video = build.VIDEO_ROOT
    state = build.load_json(package / "workflow-state.json")
    phase1 = build.load_json(task / "phase-1-evidence.json")
    verification = build.load_json(task / "phase-1-verification.json")

    decisions = [
        item
        for item in state["pending_decisions"]
        if isinstance(item, dict) and item.get("review_item") == "video_task_package"
    ]
    if state["steps"]["step_06"]["status"] != "needs_review" or len(decisions) != 1:
        raise RuntimeError("controller gate is not exact")
    decision = decisions[0]
    if decision.get("status") != "pending":
        raise RuntimeError("video decision is not pending")
    expected_review = {
        "path": "06-video-task-package/video-package-review.md",
        "sha256": build.sha256_file(video / "video-package-review.md"),
    }
    if decision.get("artifact") != expected_review:
        raise RuntimeError("video decision does not bind the current review")

    command = (
        "python C:\\Users\\82333\\.codex\\skills\\ebook-adaptation\\scripts\\validate_step.py "
        "E:\\IdeaProjects\\XunBao-Pictures\\ebook-adaptation\\projects\\counselling-for-toads-v3 6"
    )
    report = validate_step(package, 6)
    if not report.errors:
        raise RuntimeError("expected preserved validator blockers were not reproduced")
    messages = Counter()
    for error in report.errors:
        if error == "video package project realization settings incomplete":
            messages[error] += 1
        elif error.startswith("adjacent node state mismatch"):
            messages["adjacent node state mismatch"] += 1
        elif error.startswith("compiled node output mismatch"):
            messages["compiled node output mismatch"] += 1
        elif error.startswith("video node markdown mismatch"):
            messages["video node markdown mismatch"] += 1
        else:
            messages[error] += 1
    expected_counts = {
        "video package project realization settings incomplete": 1,
        "adjacent node state mismatch": 67,
        "compiled node output mismatch": 97,
        "video node markdown mismatch": 97,
    }
    if dict(messages) != expected_counts:
        raise RuntimeError(f"unexpected official validator deltas: {dict(messages)}")

    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    decision_record_path = package / "00-control/decisions" / f"{decision['decision_id']}.json"
    validation = {
        "run_id": "RUN-20260804T170017930Z",
        "task_id": "TASK-STEP-06",
        "step": 6,
        "phase": 2,
        "worker": "ebook-adaptation-build-video-package",
        "validated_at": now,
        "validation_mode": "read_only_after_controller_gate",
        "command": command,
        "exit_code": 1,
        "result": "failed_blocked",
        "report": {
            "errors": report.errors,
            "warnings": report.warnings,
            "artifacts": report.artifacts,
        },
        "error_summary": {
            "total": len(report.errors),
            "by_message": expected_counts,
        },
        "controller_gate": {
            "step_06_status": "needs_review",
            "decision_id": decision["decision_id"],
            "decision_status": decision["status"],
            "review_item": decision["review_item"],
            "review_artifact": decision["artifact"],
            "decision_record": {
                "path": f"00-control/decisions/{decision['decision_id']}.json",
                "sha256": build.sha256_file(decision_record_path),
            },
            "is_approval": False,
        },
        "candidate_artifacts": [
            {"path": "06-video-task-package/video-package-review.md", "sha256": phase1["candidate_hashes"]["video_package_review_md"]},
            {"path": "06-video-task-package/data/video-package-review.json", "sha256": phase1["candidate_hashes"]["video_package_review_json"]},
            {"path": "06-video-task-package/data/shot-index.jsonl", "sha256": phase1["candidate_hashes"]["shot_index"]},
            {"path": "06-video-task-package/data/node-index.jsonl", "sha256": phase1["candidate_hashes"]["node_index"]},
            {"path": "06-video-task-package/data/continuity.jsonl", "sha256": phase1["candidate_hashes"]["continuity"]},
        ],
        "counts": {
            **verification["counts"],
            "risk_levels": verification["risk_levels"],
            "stable_entities": phase1["coverage"]["stable_entities"],
            "temporary_entity_references": phase1["coverage"]["temporary_entity_references"],
        },
        "minimal_reproductions": {
            "claim_order_non_narrative": phase1["validator_risks"]["semantic_claim_order_not_narrative"]["minimal_repro"],
            "tracked_project_config": phase1["validator_risks"]["tracked_project_config_raw_read"]["repro"],
            "entity_card_field_mismatch": {
                "visual_detail_objects_with_detail": phase1["validator_risks"]["entity_card_detail_text_mismatch"]["visual_detail_objects_with_detail"],
                "visual_detail_objects_with_text": phase1["validator_risks"]["entity_card_detail_text_mismatch"]["visual_detail_objects_with_text"],
            },
            "first_continuity_mismatch": phase1["validator_risks"]["scene_state_vs_node_chain"]["examples"][0],
            "multi_shot_contract_validator_conflict": phase1["validator_risks"]["segmented_multi_shot_unsupported"],
        },
        "scope_compliance": {
            "modified_root_control": False,
            "modified_approved_upstream": False,
            "modified_skill_or_validator": False,
            "generated_media": False,
            "self_approved_video_package": False,
            "entered_step_07_or_later": False,
        },
    }
    validation_path = task / "validation.json"
    build.write_json(validation_path, validation)

    handoff = {
        "run_id": "RUN-20260804T170017930Z",
        "task_id": "TASK-STEP-06",
        "step": 6,
        "from_worker": "ebook-adaptation-build-video-package",
        "to": "controller",
        "handoff_at": now,
        "status": "blocked_validation_failure",
        "review_item": "video_task_package",
        "decision": {
            "decision_id": decision["decision_id"],
            "status": decision["status"],
            "is_approval": False,
            "artifact": decision["artifact"],
        },
        "candidate_bindings": {
            "review_markdown": expected_review,
            "review_sidecar": {
                "path": "06-video-task-package/data/video-package-review.json",
                "sha256": phase1["candidate_hashes"]["video_package_review_json"],
            },
            "shot_index": {
                "path": "06-video-task-package/data/shot-index.jsonl",
                "sha256": phase1["candidate_hashes"]["shot_index"],
            },
            "node_index": {
                "path": "06-video-task-package/data/node-index.jsonl",
                "sha256": phase1["candidate_hashes"]["node_index"],
            },
            "continuity": {
                "path": "06-video-task-package/data/continuity.jsonl",
                "sha256": phase1["candidate_hashes"]["continuity"],
            },
            "node_manifest_set_sha256": phase1["candidate_hashes"]["node_manifest_set"],
            "storyboard_set_sha256": phase1["candidate_hashes"]["storyboard_set"],
            "compiled_task_set_sha256": phase1["candidate_hashes"]["compiled_task_set"],
            "video_node_task_set_sha256": phase1["candidate_hashes"]["video_node_task_set"],
        },
        "validation": {
            "path": "00-control/worker-runs/RUN-20260804T170017930Z/TASK-STEP-06/validation.json",
            "sha256": build.sha256_file(validation_path),
            "result": "failed_blocked",
            "exit_code": 1,
            "errors": len(report.errors),
            "warnings": len(report.warnings),
            "by_message": expected_counts,
        },
        "summary": {
            "claims": 97,
            "shots": 97,
            "nodes": 97,
            "scenes": 23,
            "arcs": 8,
            "stable_entities": 22,
            "temporary_entity_references": 0,
            "media_files": 0,
        },
        "blockers": [
            {
                "severity": "P0",
                "id": "P0-STEP6-CLAIM-ORDER-NONNARRATIVE",
                "evidence": "9 scene-sequence regressions and 10 beat-sequence regressions; CLAIM-000060 ending -> CLAIM-000061 early crisis",
                "earliest_owner": "Step 4 semantic-action-claims ordering or Step 6 order contract",
            },
            {
                "severity": "P0",
                "id": "P0-STEP6-TRACKED-CONFIG-RAW-READ",
                "evidence": "validator reads four tracked objects as raw dicts; one realization-incomplete error and 97 compiled/97 markdown mismatches",
                "earliest_owner": "Step 6 validator project adapter",
            },
            {
                "severity": "P0",
                "id": "P0-STEP6-ENTITY-CARD-DETAIL-TEXT",
                "evidence": "approved cards contain 38 detail values and 0 text values; validator reconstruction drops all descriptions",
                "earliest_owner": "Step 6 validator entity-card adapter",
            },
            {
                "severity": "P0",
                "id": "P0-STEP6-SCENE-STATE-NODE-CHAIN",
                "evidence": "67 adjacent-node mismatches: 45 same-scene and 22 cross-scene under mandatory claim order",
                "earliest_owner": "Step 4 per-claim state granularity or Step 6 continuity contract",
            },
            {
                "severity": "P0",
                "id": "P0-STEP6-MULTISHOT-UNIMPLEMENTED",
                "evidence": "contract permits segmented multi-shot nodes, compiler has no segmented schema, validator rejects every len != 1 node",
                "earliest_owner": "Step 6 compiler and validator",
            },
            {
                "severity": "P1",
                "id": "P1-STEP6-SCENE-DIALOGUE-REPEATED",
                "evidence": "16 multi-claim scenes with dialogue repeat whole-scene dialogue IDs in each one-shot node",
                "earliest_owner": "Step 4 claim-to-dialogue mapping or Step 6 shot dialogue contract",
            },
        ],
        "prohibitions_confirmed": {
            "no_root_or_upstream_mutation_by_worker": True,
            "no_skill_or_validator_mutation": True,
            "no_media_generation": True,
            "no_self_approval": True,
            "no_step_07_or_later": True,
        },
        "next_action_owner": "controller_and_skill_maintainer",
        "next_action": "Do not approve this validation-failing package. Resolve the earliest-owner P0s, then rebuild Step 6 from unchanged approved semantics or formally revise the owning upstream step.",
    }
    build.write_json(task / "handoff.json", handoff)


if __name__ == "__main__":
    main()
