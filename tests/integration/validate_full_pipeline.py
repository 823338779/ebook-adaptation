"""Compose and verify a complete synthetic ebook-adaptation package.

The individual pressure fixtures intentionally omit unrelated earlier-stage
files.  This runner uses their compatible Stage-9 package as a source-locked
base, adds the two missing early-stage records, turns its reviewed storyboard
into an approved master, and derives a Stage-10 release package from that
same master.  Every file is written only to a temporary directory.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CONTROLLER = ROOT / "skills" / "ebook-adaptation" / "scripts"
PRESSURE = ROOT / "tests" / "pressure"
BASE = PRESSURE / "stage-09-green-fixture" / "adaptation-package"
CORE_SHOT_FIELDS = {
    "shot_id", "scene_id", "duration_seconds", "visual", "performance",
    "dialogue_audio", "entity_ids", "end_state",
}

sys.path.insert(0, str(CONTROLLER))
from validate_release import sha256_json, sha256_jsonl, validate_release_package  # noqa: E402
from validate_stage import validate_stage  # noqa: E402
from workflow_state import assert_stage_allowed, mark_downstream_stale  # noqa: E402


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_arc_two_storyboard(package: Path) -> None:
    """Add a separate, source-locked ARC-002 shard from existing approved claims."""
    board = package / "08-storyboard" / "shards" / "STORYBOARD-SHARD-002"
    board.mkdir(parents=True)
    shots = [
        {"shot_id": "SHOT-000007", "scene_id": "SCENE-0003", "duration_seconds": 3,
         "visual": "Lio turns toward the cliff route; composition single-subject", "performance": "Lio takes the cliff route toward the relay.",
         "dialogue_audio": "Wind follows the climb.", "entity_ids": ["CHAR-001", "LOC-001"], "end_state": "Lio travels toward the relay."},
        {"shot_id": "SHOT-000008", "scene_id": "SCENE-0004", "duration_seconds": 4,
         "visual": "Lio aligns the star map with the relay wall mark; composition target-action", "performance": "Lio opens the hidden fuel store and finds the fuel canister.",
         "dialogue_audio": "The concealed door opens.", "entity_ids": ["CHAR-001", "LOC-001", "PROP-003", "PROP-004"], "end_state": "Lio has fuel and needs a wick."},
        {"shot_id": "SHOT-000009", "scene_id": "SCENE-0005", "duration_seconds": 4,
         "visual": "Lio and Nera face the relit beacon; composition two-subject", "performance": "Lio relights the beacon after Nera gives the spare wick.",
         "dialogue_audio": "The wick catches.", "entity_ids": ["CHAR-001", "CHAR-002", "LOC-001", "PROP-002", "PROP-004", "PROP-005"], "end_state": "The beacon is lit before sunset."},
    ]
    for shot in shots:
        assert set(shot) == CORE_SHOT_FIELDS
    (board / "shots.jsonl").write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in shots), encoding="utf-8")
    derived = [
        {"shot_id": "SHOT-000007", "shot_order": 1, "claim_ids": ["ACTION-CLAIM-0009"], "style_entity_ids": [], "costume_entity_ids": [], "start_state": "Only the cliff route remains.", "end_state": shots[0]["end_state"]},
        {"shot_id": "SHOT-000008", "shot_order": 2, "claim_ids": ["ACTION-CLAIM-0014", "ACTION-CLAIM-0016"], "style_entity_ids": [], "costume_entity_ids": [], "start_state": shots[0]["end_state"], "end_state": shots[1]["end_state"]},
        {"shot_id": "SHOT-000009", "shot_order": 3, "claim_ids": ["ACTION-CLAIM-0018", "ACTION-CLAIM-0021"], "style_entity_ids": [], "costume_entity_ids": [], "start_state": shots[1]["end_state"], "end_state": shots[2]["end_state"]},
    ]
    (board / "shot-derived.jsonl").write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in derived), encoding="utf-8")
    prompts = [{
        "shot_id": shot["shot_id"], "global_context": "source-locked adaptation", "shot_context": shot["visual"],
        "static": shot["visual"], "dynamic": shot["performance"], "first_frame": shot["visual"], "motion": "restrained movement",
        "negative": "no unapproved entities", "entity_context": shot["entity_ids"],
    } for shot in shots]
    (board / "shot-prompts.jsonl").write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in prompts), encoding="utf-8")
    write_json(board / "shot-continuity.json", {
        "handoffs": [
            {"from_shot": shots[0]["shot_id"], "to_shot": shots[1]["shot_id"], "end_state": derived[0]["end_state"], "start_state": derived[1]["start_state"]},
            {"from_shot": shots[1]["shot_id"], "to_shot": shots[2]["shot_id"], "end_state": derived[1]["end_state"], "start_state": derived[2]["start_state"]},
        ],
        "timecodes": [
            {"shot_id": shots[0]["shot_id"], "start_seconds": 0, "end_seconds": 3},
            {"shot_id": shots[1]["shot_id"], "start_seconds": 3, "end_seconds": 7},
            {"shot_id": shots[2]["shot_id"], "start_seconds": 7, "end_seconds": 11},
        ],
    })
    by_shot = {shot["shot_id"]: shot["entity_ids"] for shot in shots}
    by_entity = {}
    for shot_id, entity_ids in by_shot.items():
        for entity_id in entity_ids:
            by_entity.setdefault(entity_id, []).append(shot_id)
    write_json(board / "entity-shot-appearance.json", {"by_shot": by_shot, "by_entity": by_entity})
    payload = {
        "arc_id": "ARC-002", "arc_order": 2, "predecessor_arc_id": "ARC-001", "successor_arc_id": None,
        "ordered_shot_ids": [shot["shot_id"] for shot in shots],
        "shots": [{"order": index, "shot_id": shot["shot_id"], "authored_row_sha256": sha256_json(shot)} for index, shot in enumerate(shots, 1)],
        "derived_rows_sha256": sha256_json(derived), "prompt_rows_sha256": sha256_json(prompts),
    }
    digest_doc = {"schema_version": 1, "shard_id": "STORYBOARD-SHARD-002", **payload, "aggregate_sha256": sha256_json(payload)}
    write_json(board / "arc-master-digest.json", digest_doc)
    write_json(board / "storyboard-qc.json", {"status": "needs_review", "arc_master_digest": None})
    write_json(board / "manifest.json", {
        "shard_id": "STORYBOARD-SHARD-002", "arc_id": "ARC-002", "scene_ids": ["SCENE-0003", "SCENE-0004", "SCENE-0005"],
        "shot_ids": [shot["shot_id"] for shot in shots],
        "files": ["shots.jsonl", "shot-derived.jsonl", "shot-continuity.json", "shot-prompts.jsonl", "entity-shot-appearance.json", "storyboard-qc.json", "arc-master-digest.json"],
        "arc_master_digest": None,
    })


def update_storyboard_approval(package: Path) -> None:
    boards = sorted((package / "08-storyboard" / "shards").glob("STORYBOARD-SHARD-*"))
    approvals = []
    for board in boards:
        manifest = load_json(board / "manifest.json")
        arc_id = manifest["arc_id"]
        decision_id = f"DEC-009-{arc_id}"
        digest_path = board / "arc-master-digest.json"
        digest_hash = digest(digest_path)
        relative = digest_path.relative_to(package).as_posix()
        binding = {"path": relative, "sha256": digest_hash, "decision_id": decision_id, "approval_status": "approved"}
        for name in ("manifest.json", "storyboard-qc.json"):
            document = load_json(board / name)
            document["arc_master_digest"] = binding
            if name == "storyboard-qc.json":
                document["status"] = "approved"
            write_json(board / name, document)
        approvals.append({"path": relative, "sha256": digest_hash, "decision_id": decision_id})

    state_path = package / "workflow-state.json"
    state = load_json(state_path)
    state["current_stage"] = 10
    state["stages"]["stage_09"]["status"] = "approved"
    state["stages"]["stage_09"]["approved_artifacts"] = approvals
    state["stages"]["stage_10"] = {"status": "needs_review", "artifact_manifest": "09-release/final-qc.json"}
    approved_paths = {item["path"] for item in approvals}
    state["approved_artifacts"] = [item for item in state["approved_artifacts"] if not isinstance(item, dict) or item.get("path") not in approved_paths]
    state["approved_artifacts"].extend(approvals)
    state["pending_decisions"].append({
        "decision_id": "DEC-003-001", "stage": 3, "status": "approved",
        "question": "Synthetic analysis approval.", "options": ["approve", "revise"],
        "resolution": "Synthetic integration approval for the source-anchored analysis.",
    })
    for decision in state["pending_decisions"]:
        if decision["decision_id"] == "DEC-009-ARC-001":
            approval = next(item for item in approvals if item["decision_id"] == decision["decision_id"])
            decision["status"] = "approved"
            decision["resolution"] = {"outcome": "approved", "approved_artifacts": [{"path": approval["path"], "sha256": approval["sha256"]}]}
    state["pending_decisions"].append({
        "decision_id": "DEC-009-ARC-002", "stage": 9, "status": "approved",
        "question": "Approve synthetic ARC-002 storyboard.", "options": ["approve", "revise"],
        "resolution": {"outcome": "approved", "approved_artifacts": [{"path": approvals[1]["path"], "sha256": approvals[1]["sha256"]}]},
    })
    state["pending_decisions"].append({
        "decision_id": "DEC-010-001", "stage": 10, "status": "pending",
        "question": "Approve the immutable release package?", "options": ["approve", "revise"], "resolution": None,
    })
    write_json(state_path, state)

    manifest_path = package / "package-manifest.json"
    manifest = load_json(manifest_path)
    for item in manifest["artifacts"]:
        if item.get("stage") == 9 and item.get("path") == approvals[0]["path"]:
            item.update({"sha256": approvals[0]["sha256"], "review_decision_id": "DEC-009-ARC-001", "approved_by": "DEC-009-ARC-001", "validation": "approved"})
    manifest["artifacts"].append({"stage": 9, "path": approvals[1]["path"], "sha256": approvals[1]["sha256"], "review_decision_id": "DEC-009-ARC-002", "approved_by": "DEC-009-ARC-002", "validation": "approved"})
    write_json(manifest_path, manifest)


def add_early_stage_records(package: Path) -> None:
    source_index = load_json(package / "source-index.json")
    sources = source_index.get("sources", [source_index])
    write_json(package / "source-structure.json", {
        "schema_version": 1,
        "source_ids": [item["source_id"] for item in sources],
        "segment_ids": [row["segment_id"] for row in jsonl(package / "source-segments.jsonl")],
        "structure": "ordered synthetic source segments retained in source-segments.jsonl",
    })
    write_json(package / "02-story-analysis" / "story-model.json", {
        "schema_version": 1,
        "source_locked": True,
        "evidence_manifest": "analysis-manifest.json",
        "note": "Synthetic integration fixture: findings remain in segment-findings and chapter-fact-cards.",
    })


def derive_release(package: Path) -> None:
    boards = sorted((package / "08-storyboard" / "shards").glob("STORYBOARD-SHARD-*"))
    rows = []
    approved_digests = []
    source_paths = []
    for arc_order, board in enumerate(boards, 1):
        manifest = load_json(board / "manifest.json")
        digest_path = board / "arc-master-digest.json"
        digest_doc = load_json(digest_path)
        relative = digest_path.relative_to(package).as_posix()
        source_paths.append((board / "shots.jsonl").relative_to(package).as_posix())
        rows.extend(jsonl(board / "shots.jsonl"))
        approved_digests.append({
            "arc_id": manifest["arc_id"], "arc_order": arc_order, "path": relative,
            "sha256": digest(digest_path), "aggregate_sha256": digest_doc["aggregate_sha256"],
            "ordered_shot_ids": digest_doc["ordered_shot_ids"],
        })
    seconds = 0
    master_rows = []
    for order, row in enumerate(rows, 1):
        end = seconds + row["duration_seconds"]
        master_rows.append({
            "master_index": order, "shot_id": row["shot_id"], "duration_seconds": row["duration_seconds"],
            "start_seconds": seconds, "end_seconds": end, "end_state": row["end_state"],
            "content_sha256": sha256_json(row),
        })
        seconds = end
    master = {
        "master_id": "MASTER-001",
        "source_paths": source_paths,
        "source_shot_hash": sha256_jsonl(rows),
        "approved_arc_digests": approved_digests,
        "shots": master_rows, "total_duration_seconds": seconds,
    }
    release = package / "09-release"
    write_json(release / "master-shot-index.json", master)
    profiles = {"profiles": [
        {"profile_id": "PROFILE-001", "label": "short", "target_duration_seconds": max(1, seconds // 2), "duration_policy": "soft"},
        {"profile_id": "PROFILE-002", "label": "long", "target_duration_seconds": seconds, "duration_policy": "soft"},
    ]}
    write_json(release / "release-profiles.json", profiles)

    by_id = {row["shot_id"]: row for row in master_rows}
    ids = [row["shot_id"] for row in master_rows]
    cut_one, cut_two = ids[2], ids[5]
    candidates = {"candidates": [
        {"after_shot_id": cut_one, "reason_type": "decision", "reason": "The planned response is understood before the route changes."},
        {"after_shot_id": cut_two, "reason_type": "action_complete", "reason": "The arrival action completes before the final response."},
    ]}
    write_json(release / "natural-cut-candidates.json", candidates)

    def clip(clip_id, profile, shot_ids, previous, following):
        first, last = by_id[shot_ids[0]], by_id[shot_ids[-1]]
        index = first["master_index"] - 1
        start_state = {"before_shot": first["shot_id"]} if index == 0 else master_rows[index - 1]["end_state"]
        return {
            "clip_id": clip_id, "profile_id": profile, "shot_ids": shot_ids,
            "start_shot_id": shot_ids[0], "end_shot_id": shot_ids[-1],
            "start_seconds": first["start_seconds"], "end_seconds": last["end_seconds"],
            "duration_seconds": last["end_seconds"] - first["start_seconds"],
            "start_state": start_state, "end_state": last["end_state"],
            "previous_clip_id": previous, "next_clip_id": following,
            "cut_rationale": "This boundary follows an approved natural cut candidate.",
            "boundary_exception": None,
        }
    slices = {"slices": [
        clip("CLIP-001", "PROFILE-001", ids[:3], None, "CLIP-002"),
        clip("CLIP-002", "PROFILE-001", ids[3:], "CLIP-001", None),
        clip("CLIP-003", "PROFILE-002", ids[:6], None, "CLIP-004"),
        clip("CLIP-004", "PROFILE-002", ids[6:], "CLIP-003", None),
    ], "suggestions": []}
    write_json(release / "release-slices.json", slices)
    write_json(release / "final-qc.json", {
        "status": "needs_review", "errors": [], "master_shot_hash": master["source_shot_hash"],
        "profiles": [item["profile_id"] for item in profiles["profiles"]],
        "validation_scope": "full_master_and_each_profile",
    })
    manifest_path = package / "package-manifest.json"
    manifest = load_json(manifest_path)
    manifest["artifacts"] = [item for item in manifest["artifacts"] if item.get("stage") != 10]
    for name in ("master-shot-index.json", "release-profiles.json", "release-slices.json", "natural-cut-candidates.json", "final-qc.json"):
        manifest["artifacts"].append({"stage": 10, "path": f"09-release/{name}", "validation": "needs_review"})
    write_json(manifest_path, manifest)


def expect_blocked(state: dict, stage: int, label: str) -> None:
    try:
        assert_stage_allowed(state, stage)
    except ValueError:
        return
    raise AssertionError(label)


def execute() -> list[str]:
    results = []
    with tempfile.TemporaryDirectory(prefix="ebook-adaptation-integration-") as temporary:
        package = Path(temporary) / "adaptation-package"
        shutil.copytree(BASE, package)
        add_early_stage_records(package)
        build_arc_two_storyboard(package)
        update_storyboard_approval(package)
        derive_release(package)

        # 1. Requests to finish cannot jump an unapproved gate.
        gate_state = load_json(package / "workflow-state.json")
        gate_state["stages"]["stage_09"]["status"] = "needs_review"
        expect_blocked(gate_state, 10, "stage 10 bypassed the storyboard gate")
        results.append("01 gates block a finish-everything bypass")

        # 2. Long source is retained as multiple segments and downstream shards.
        assert len(jsonl(package / "source-segments.jsonl")) >= 8
        assert len(list((package / "05-story-foundation" / "shards").glob("*/manifest.json"))) >= 2
        assert len(list((package / "06-screenplay" / "shards").glob("*/manifest.json"))) >= 2
        results.append("02 long source uses segments and durable downstream shards")

        # 3. Each source atom retains a raw anchor; adaptation atoms serve source atoms.
        atoms = jsonl(package / "03-story-atoms" / "story-atoms.jsonl")
        supplements = jsonl(package / "05-story-foundation" / "adaptation-atoms.jsonl")
        assert all(row.get("raw_anchors") for row in atoms)
        assert all(row.get("served_source_atom_ids") for row in supplements)
        results.append("03 source gaps remain anchored instead of invented")

        # 4. Entity cards hold only reusable types, never a generic background type.
        registry = load_json(package / "07-entity-assets" / "entity-registry.json")["entities"]
        assert all(row["type"] in {"character", "location", "prop", "costume", "style"} for row in registry)
        results.append("04 ordinary background is not promoted to an entity")

        # 5. An unregistered storyboard entity is rejected at the entity boundary.
        broken = package / "08-storyboard" / "shards" / "STORYBOARD-SHARD-001" / "shots.jsonl"
        original = broken.read_text(encoding="utf-8")
        rows = jsonl(broken)
        rows[0]["entity_ids"].append("PROP-999")
        broken.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        assert any("unknown entity PROP-999" in error for error in validate_stage(package, 9).errors)
        broken.write_text(original, encoding="utf-8")
        results.append("05 missing storyboard entity returns to entity planning")

        # 6. Authoring uses exactly the approved eight core fields.
        assert all(set(row) == CORE_SHOT_FIELDS for row in jsonl(broken))
        results.append("06 every shot has exactly eight core fields")

        # 7. Soft duration profiles preserve a frozen master identity.
        master = load_json(package / "09-release" / "master-shot-index.json")
        profiles = load_json(package / "09-release" / "release-profiles.json")["profiles"]
        assert all(item["duration_policy"] == "soft" for item in profiles)
        all_shots = []
        for board in sorted((package / "08-storyboard" / "shards").glob("STORYBOARD-SHARD-*")):
            all_shots.extend(jsonl(board / "shots.jsonl"))
        assert master["source_shot_hash"] == sha256_jsonl(all_shots)
        results.append("07 duration profiles do not rewrite the master story")

        # 8. Direct later-stage invocation is rejected when its predecessor is not approved.
        direct_state = copy.deepcopy(load_json(package / "workflow-state.json"))
        direct_state["stages"]["stage_08"]["status"] = "needs_review"
        expect_blocked(direct_state, 9, "stage 9 accepted unapproved entities")
        results.append("08 direct later-stage request is rejected")

        # 9. Any upstream revision stales all downstream stages.
        stale = mark_downstream_stale(copy.deepcopy(load_json(package / "workflow-state.json")), 5)
        assert all(stale["stages"][f"stage_{number:02d}"]["status"] == "revision_required" for number in range(6, 11))
        results.append("09 upstream revision marks every downstream stage stale")

        # 10. Reusable skill text contains no project-specific test data.
        text_suffixes = {".md", ".yaml", ".json", ".py"}
        content = "\n".join(
            path.read_text(encoding="utf-8")
            for path in (ROOT / "skills").rglob("*")
            if path.is_file() and path.suffix.lower() in text_suffixes
        )
        assert not any(value in content for value in ("Lio", "Nera", "synthetic-beacon", "stage-09-green-fixture"))
        results.append("10 skill files contain no fixture-specific data")

        for stage in range(1, 11):
            report = validate_stage(package, stage)
            assert not report.errors, f"stage {stage}: {report.errors}"
        assert not validate_release_package(package), validate_release_package(package)
        results.append("stage-aware validation passes stages 1 through 10")
        results.append("release validation accepts frozen digest and natural full-coverage slices")
    return results


if __name__ == "__main__":
    for result in execute():
        print(f"PASS: {result}")
