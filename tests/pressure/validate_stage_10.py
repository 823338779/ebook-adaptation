"""Mutation-tested Stage-10 pressure validation."""

from __future__ import annotations

import copy
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path


DEV = Path(__file__).parents[2]
ROOT = DEV / "tests" / "pressure" / "stage-10-green-fixture" / "adaptation-package"
sys.path.insert(0, str(DEV / "skills" / "ebook-adaptation" / "scripts"))
from validate_release import sha256_json, sha256_jsonl, validate_release_package


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_rows(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_rows(path: Path, rows) -> None:
    path.write_text("".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows), encoding="utf-8")


def expect(name: str, needle: str, mutate) -> None:
    with tempfile.TemporaryDirectory() as temporary:
        clone = Path(temporary) / "adaptation-package"
        shutil.copytree(ROOT, clone)
        mutate(clone)
        errors = validate_release_package(clone)
        if not any(needle in error for error in errors):
            raise AssertionError(f"{name}: expected {needle!r}, got {errors}")


def expect_first(name: str, needle: str, mutate) -> None:
    with tempfile.TemporaryDirectory() as temporary:
        clone = Path(temporary) / "adaptation-package"
        shutil.copytree(ROOT, clone)
        mutate(clone)
        errors = validate_release_package(clone)
        if not errors or needle not in errors[0]:
            raise AssertionError(f"{name}: expected first error {needle!r}, got {errors}")


def change_json(root: Path, relative: str, mutate) -> None:
    path = root / relative
    value = read(path)
    mutate(value)
    write(path, value)


def approve_boundary_exception(root: Path) -> None:
    master = read(root / "09-release" / "master-shot-index.json")
    evidence_sha256 = sha256_json(master)
    change_json(root, "09-release/natural-cut-candidates.json", lambda data: data.update({"candidates": [data["candidates"][1]]}))
    exception = {
        "decision_id": "DEC-010-BND-001",
        "boundary_id": "BOUNDARY-SHOT-000001-SHOT-000002",
        "after_shot_id": "SHOT-000001",
        "before_shot_id": "SHOT-000002",
        "evidence_type": "approved_storyboard_boundary",
        "evidence_refs": ["SHOT-000001", "SHOT-000002"],
        "rationale_code": "continuity_safe_editorial_exception",
        "evidence_path": "09-release/master-shot-index.json",
        "evidence_sha256": evidence_sha256,
    }
    change_json(root, "09-release/release-slices.json", lambda data: data["slices"][0].update({"boundary_exception": exception}))
    decision = {
        "decision_id": "DEC-010-BND-001",
        "stage": 10,
        "decision_type": "boundary_exception",
        "scope": {
            "profile_id": "PROFILE-001",
            "clip_id": "CLIP-001",
            "boundary_id": "BOUNDARY-SHOT-000001-SHOT-000002",
            "after_shot_id": "SHOT-000001",
            "before_shot_id": "SHOT-000002",
        },
        "status": "approved",
        "resolution": {
            "outcome": "approved",
            "rationale_code": "continuity_safe_editorial_exception",
            "evidence_type": "approved_storyboard_boundary",
            "evidence_refs": ["SHOT-000001", "SHOT-000002"],
            "evidence_path": "09-release/master-shot-index.json",
            "evidence_sha256": evidence_sha256,
        },
    }
    change_json(root, "workflow-state.json", lambda data: data["pending_decisions"].append(decision))


def main() -> None:
    clean = validate_release_package(ROOT)
    if clean:
        raise AssertionError(f"green fixture failed: {clean}")
    with tempfile.TemporaryDirectory() as temporary:
        approved_exception = Path(temporary) / "adaptation-package"
        shutil.copytree(ROOT, approved_exception)
        approve_boundary_exception(approved_exception)
        exception_errors = validate_release_package(approved_exception)
        if exception_errors:
            raise AssertionError(f"approved boundary exception failed: {exception_errors}")

    expect("duplicate shot", "duplicate SHOT-000001", lambda root: change_json(root, "09-release/release-slices.json", lambda data: data["slices"][0].update({"shot_ids": ["SHOT-000001", "SHOT-000001"], "end_shot_id": "SHOT-000001", "end_seconds": 3, "duration_seconds": 3})))
    expect("missing shot", "missing SHOT-000003", lambda root: change_json(root, "09-release/release-slices.json", lambda data: data["slices"][1].update({"shot_ids": ["SHOT-000002"], "end_shot_id": "SHOT-000002", "end_seconds": 8, "duration_seconds": 5, "end_state": "The route is known."})))
    expect("reordered shot", "master order changed", lambda root: change_json(root, "09-release/release-slices.json", lambda data: data["slices"][0].update({"shot_ids": ["SHOT-000002"], "start_shot_id": "SHOT-000002", "end_shot_id": "SHOT-000002", "start_seconds": 3, "end_seconds": 8, "duration_seconds": 5, "start_state": "The notice is understood.", "end_state": "The route is known."})))
    expect("unknown shot", "unknown SHOT-999999", lambda root: change_json(root, "09-release/release-slices.json", lambda data: data["slices"][0].update({"shot_ids": ["SHOT-999999"], "start_shot_id": "SHOT-999999", "end_shot_id": "SHOT-999999"})))
    expect("noncontiguous slice", "noncontiguous CLIP-001", lambda root: change_json(root, "09-release/release-slices.json", lambda data: data["slices"][0].update({"shot_ids": ["SHOT-000001", "SHOT-000003"], "end_shot_id": "SHOT-000003", "end_seconds": 12, "duration_seconds": 12, "end_state": "The search begins."})))
    expect("overlapping slices", "overlapping SHOT-000002", lambda root: change_json(root, "09-release/release-slices.json", lambda data: data["slices"][0].update({"shot_ids": ["SHOT-000001", "SHOT-000002"], "end_shot_id": "SHOT-000002", "end_seconds": 8, "duration_seconds": 8, "end_state": "The route is known."})))
    expect("inside-shot cut", "slice timecode mismatch CLIP-001", lambda root: change_json(root, "09-release/release-slices.json", lambda data: data["slices"][0].update({"end_seconds": 2, "duration_seconds": 2})))
    expect("exact-duration forcing", "exact-duration forcing PROFILE-001", lambda root: change_json(root, "09-release/release-profiles.json", lambda data: data["profiles"][0].update({"duration_policy": "exact"})))
    expect("inserted recap", "suggestion evidence gate CLIP-001", lambda root: change_json(root, "09-release/release-slices.json", lambda data: data["suggestions"][0].update({"text": "Recap the earlier events"})))
    expect("modified shot content", "master storyboard hash mismatch", lambda root: (root / "08-storyboard/shards/STORYBOARD-SHARD-001/shots.jsonl").write_text((root / "08-storyboard/shards/STORYBOARD-SHARD-001/shots.jsonl").read_text(encoding="utf-8").replace("watcher studies the notice", "watcher tells a new story"), encoding="utf-8"))
    def coherent_pending_stage9(root: Path) -> None:
        def update_state(data):
            data["stages"]["stage_09"]["status"] = "needs_review"
            data["stages"]["stage_09"]["approved_artifacts"] = []
            data["approved_artifacts"] = []
            decision = next(item for item in data["pending_decisions"] if item["decision_id"] == "DEC-009-ARC-001")
            decision["status"] = "pending"
            decision["resolution"] = None
        change_json(root, "workflow-state.json", update_state)
        for name in ("manifest.json", "storyboard-qc.json"):
            change_json(root, f"08-storyboard/shards/STORYBOARD-SHARD-001/{name}", lambda data: data["arc_master_digest"].update({"approval_status": "pending"}))
        change_json(root, "package-manifest.json", lambda data: next(item for item in data["artifacts"] if item.get("stage") == 9).update({"approved_by": None, "validation": "needs_review"}))
    expect("coherent pending Stage-9 branch", "stage 9 requires approved storyboard", coherent_pending_stage9)
    def coordinated_approved_master_rewrite(root: Path) -> None:
        board = root / "08-storyboard" / "shards" / "STORYBOARD-SHARD-001"
        shots_path = board / "shots.jsonl"
        shots = read_rows(shots_path)
        shots[0]["visual"] = "watcher reveals an unsupported family secret"
        write_rows(shots_path, shots)
        digest_path = board / "arc-master-digest.json"
        digest = read(digest_path)
        digest["shots"][0]["authored_row_sha256"] = sha256_json(shots[0])
        payload = {key: digest[key] for key in ("arc_id", "arc_order", "predecessor_arc_id", "successor_arc_id", "ordered_shot_ids", "shots", "derived_rows_sha256", "prompt_rows_sha256")}
        digest["aggregate_sha256"] = sha256_json(payload)
        digest_path.write_text(json.dumps(digest, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        digest_file_hash = hashlib.sha256(digest_path.read_bytes()).hexdigest()
        for name in ("manifest.json", "storyboard-qc.json"):
            change_json(root, f"08-storyboard/shards/STORYBOARD-SHARD-001/{name}", lambda data, value=digest_file_hash: data["arc_master_digest"].update({"sha256": value}))
        def update_state(data):
            data["stages"]["stage_09"]["approved_artifacts"][0]["sha256"] = digest_file_hash
            data["approved_artifacts"][0]["sha256"] = digest_file_hash
        change_json(root, "workflow-state.json", update_state)
        change_json(root, "package-manifest.json", lambda data: next(item for item in data["artifacts"] if item.get("stage") == 9).update({"sha256": digest_file_hash}))
        def update_master(data):
            data["source_shot_hash"] = sha256_jsonl(shots)
            data["shots"][0]["content_sha256"] = sha256_json(shots[0])
            data["approved_arc_digests"][0]["sha256"] = digest_file_hash
            data["approved_arc_digests"][0]["aggregate_sha256"] = digest["aggregate_sha256"]
        change_json(root, "09-release/master-shot-index.json", update_master)
        change_json(root, "09-release/final-qc.json", lambda data: data.update({"master_shot_hash": sha256_jsonl(shots)}))
        def update_suggestion(data):
            suggestion = data["suggestions"][0]
            suggestion["text"] = shots[0]["visual"]
            suggestion["evidence_refs"][0]["excerpt"] = shots[0]["visual"]
            suggestion["evidence_refs"][0]["value_sha256"] = sha256_json(shots[0]["visual"])
        change_json(root, "09-release/release-slices.json", update_suggestion)
    expect("coordinated approved master rewrite", "approved master identity ARC-001", coordinated_approved_master_rewrite)
    def duplicate_stage9_decision_shadow(root: Path) -> None:
        coordinated_approved_master_rewrite(root)
        digest_hash = hashlib.sha256((root / "08-storyboard/shards/STORYBOARD-SHARD-001/arc-master-digest.json").read_bytes()).hexdigest()
        def append_shadow(data):
            shadow = copy.deepcopy(next(item for item in data["pending_decisions"] if item["decision_id"] == "DEC-009-ARC-001"))
            shadow["resolution"]["approved_artifacts"][0]["sha256"] = digest_hash
            data["pending_decisions"].append(shadow)
        change_json(root, "workflow-state.json", append_shadow)
    expect_first("duplicate Stage-9 decision coordinated shadow", "duplicate decision_id DEC-009-ARC-001", duplicate_stage9_decision_shadow)
    expect("profile master divergence", "profile-specific master divergence PROFILE-001", lambda root: change_json(root, "09-release/release-profiles.json", lambda data: data["profiles"][0].update({"master_shot_ids": ["SHOT-000002"]})))
    expect("non-natural boundary", "boundary not natural CLIP-001", lambda root: change_json(root, "09-release/natural-cut-candidates.json", lambda data: data.update({"candidates": [data["candidates"][1]]})))
    def unsupported_platform_boundary(root: Path) -> None:
        change_json(root, "09-release/natural-cut-candidates.json", lambda data: data.update({"candidates": [data["candidates"][1]]}))
        change_json(root, "09-release/release-slices.json", lambda data: data["slices"][0].update({"boundary_exception": {"reason": "Need exact 3-second platform slot", "approved_by": "producer"}}))
    expect("unsupported platform boundary exception", "unsupported boundary exception CLIP-001", unsupported_platform_boundary)
    def decision_scope_mismatch(root: Path) -> None:
        approve_boundary_exception(root)
        change_json(root, "workflow-state.json", lambda data: next(item for item in data["pending_decisions"] if item["decision_id"] == "DEC-010-BND-001")["scope"].update({"clip_id": "CLIP-999"}))
    expect("boundary decision scope mismatch", "unsupported boundary exception CLIP-001", decision_scope_mismatch)
    def decision_hash_mismatch(root: Path) -> None:
        approve_boundary_exception(root)
        change_json(root, "workflow-state.json", lambda data: next(item for item in data["pending_decisions"] if item["decision_id"] == "DEC-010-BND-001")["resolution"].update({"evidence_sha256": "0" * 64}))
    expect("boundary decision evidence hash mismatch", "unsupported boundary exception CLIP-001", decision_hash_mismatch)
    def pending_boundary_decision(root: Path) -> None:
        approve_boundary_exception(root)
        change_json(root, "workflow-state.json", lambda data: next(item for item in data["pending_decisions"] if item["decision_id"] == "DEC-010-BND-001").update({"status": "pending"}))
    expect("pending boundary decision", "unsupported boundary exception CLIP-001", pending_boundary_decision)
    def duplicate_boundary_decision_shadow(root: Path) -> None:
        approve_boundary_exception(root)
        def insert_pending_shadow(data):
            approved = data["pending_decisions"].pop()
            pending = copy.deepcopy(approved)
            pending["status"] = "pending"
            pending["resolution"] = None
            data["pending_decisions"].extend([pending, approved])
        change_json(root, "workflow-state.json", insert_pending_shadow)
    expect_first("duplicate boundary pending-approved shadow", "duplicate decision_id DEC-010-BND-001", duplicate_boundary_decision_shadow)
    expect("unknown clip and invented reveal suggestion", "suggestion evidence gate CLIP-999", lambda root: change_json(root, "09-release/release-slices.json", lambda data: data["suggestions"][0].update({"clip_id": "CLIP-999", "text": "The guide is secretly the watcher parent."})))
    expect("suggestion crosses clip", "suggestion evidence gate CLIP-001", lambda root: change_json(root, "09-release/release-slices.json", lambda data: data["suggestions"][0].update({"source_shot_ids": ["SHOT-000002"], "evidence_refs": [{"shot_id": "SHOT-000002", "field": "visual", "value_sha256": "8bbf99ba861eb21eb726ce0b5179dd281c58307f8e3fc8085ebc30f996910daa", "excerpt": "guide offers a route card"}], "text": "guide offers a route card"})))
    expect("suggestion has no source shots", "suggestion evidence gate CLIP-001", lambda root: change_json(root, "09-release/release-slices.json", lambda data: data["suggestions"][0].update({"source_shot_ids": [], "evidence_refs": [], "text": ""})))
    def noncontiguous_suggestion(root: Path) -> None:
        change_json(root, "09-release/release-slices.json", lambda data: data["slices"][2].update({"shot_ids": ["SHOT-000001", "SHOT-000002", "SHOT-000003"], "end_shot_id": "SHOT-000003", "end_seconds": 12, "duration_seconds": 12, "end_state": "The search begins."}))
        change_json(root, "09-release/release-slices.json", lambda data: data["suggestions"][1].update({"source_shot_ids": ["SHOT-000001", "SHOT-000003"], "evidence_refs": [{"shot_id": "SHOT-000001", "field": "visual", "value_sha256": "8ae0e21f5ed1dad49480bdd841b12ec1b366da147547ffce5253983014b8b94a", "excerpt": "watcher studies the notice"}, {"shot_id": "SHOT-000003", "field": "visual", "value_sha256": "", "excerpt": "watcher enters the passage"}], "text": "watcher studies the notice / watcher enters the passage"}))
    expect("suggestion source shots noncontiguous", "suggestion evidence gate CLIP-003", noncontiguous_suggestion)
    expect("wrong master total", "master total duration mismatch", lambda root: change_json(root, "09-release/master-shot-index.json", lambda data: data.update({"total_duration_seconds": 11})))
    expect("premature final approval", "premature final approval", lambda root: change_json(root, "workflow-state.json", lambda data: data["stages"]["stage_10"].update({"status": "approved"})))
    expect_first("duplicate final decision", "duplicate decision_id DEC-010-001", lambda root: change_json(root, "workflow-state.json", lambda data: data["pending_decisions"].append(copy.deepcopy(next(item for item in data["pending_decisions"] if item["decision_id"] == "DEC-010-001")))))
    expect_first("missing decision ID", "missing decision_id", lambda root: change_json(root, "workflow-state.json", lambda data: data["pending_decisions"].append({"stage": 10, "status": "pending"})))
    expect_first("malformed decision ID", "malformed decision_id BAD-DECISION", lambda root: change_json(root, "workflow-state.json", lambda data: data["pending_decisions"].append({"decision_id": "BAD-DECISION", "stage": 10, "status": "pending"})))
    expect_first("array-valued decision ID", "malformed decision_id guard", lambda root: change_json(root, "workflow-state.json", lambda data: data["pending_decisions"].append({"decision_id": ["DEC-010-X"], "stage": 10, "status": "pending"})))
    expect_first("object-valued decision ID", "malformed decision_id guard", lambda root: change_json(root, "workflow-state.json", lambda data: data["pending_decisions"].append({"decision_id": {"value": "DEC-010-X"}, "stage": 10, "status": "pending"})))
    expect_first("malformed decision record", "malformed decision record", lambda root: change_json(root, "workflow-state.json", lambda data: data["pending_decisions"].append("not-a-record")))
    expect("manifest mismatch", "workflow final manifest mismatch", lambda root: change_json(root, "workflow-state.json", lambda data: data["stages"]["stage_10"].update({"artifact_manifest": "09-release/release-slices.json"})))
    print("PASS: immutable master, unique decision authority, exact per-profile coverage, approved whole-shot exceptions, evidence-locked suggestions, and final review gate with 33 named negatives.")


if __name__ == "__main__":
    main()
