"""Validate source-locked release slices over an approved storyboard master."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def sha256_jsonl(rows: list[dict[str, Any]]) -> str:
    payload = "".join(canonical_json(row) + "\n" for row in rows)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def validate_release(master_shot_ids: list[str], slices: list[dict[str, Any]]) -> list[str]:
    """Return coverage/order errors for one profile's full-coverage release slices."""
    errors: list[str] = []
    master_counts = Counter(master_shot_ids)
    for shot_id, count in master_counts.items():
        if count != 1:
            errors.append(f"master duplicate {shot_id}")
    master_positions = {shot_id: index for index, shot_id in enumerate(master_shot_ids)}
    seen_clips: set[str] = set()
    flattened: list[str] = []
    owners: dict[str, str] = {}
    for slice_record in slices:
        clip_id = slice_record.get("clip_id")
        if not isinstance(clip_id, str) or not clip_id:
            errors.append("missing clip_id")
            clip_id = "<unnamed>"
        elif clip_id in seen_clips:
            errors.append(f"duplicate clip_id {clip_id}")
        seen_clips.add(clip_id)
        shot_ids = slice_record.get("shot_ids")
        if not isinstance(shot_ids, list) or not shot_ids:
            errors.append(f"empty {clip_id}")
            continue
        positions: list[int] = []
        for shot_id in shot_ids:
            if shot_id not in master_positions:
                errors.append(f"unknown {shot_id}")
                continue
            positions.append(master_positions[shot_id])
            prior_owner = owners.get(shot_id)
            if prior_owner is not None:
                errors.append(f"overlapping {shot_id} in {prior_owner} and {clip_id}")
            owners[shot_id] = clip_id
        if positions and positions != list(range(positions[0], positions[0] + len(positions))):
            errors.append(f"noncontiguous {clip_id}")
        flattened.extend(shot_ids)

    output_counts = Counter(flattened)
    for shot_id, count in output_counts.items():
        if count > 1:
            errors.append(f"duplicate {shot_id}")
    for shot_id in master_shot_ids:
        if output_counts[shot_id] == 0:
            errors.append(f"missing {shot_id}")
    known_flattened = [shot_id for shot_id in flattened if shot_id in master_positions]
    if known_flattened != master_shot_ids:
        errors.append("master order changed")
    return _unique(errors)


def validate_release_package(root: Path) -> list[str]:
    """Validate the Stage-10 release package and its immutable Stage-9 master."""
    errors: list[str] = []
    state = _load_json(root / "workflow-state.json", errors)
    graph = _load_json(root / "04-story-graph" / "story-arcs.json", errors)
    package_manifest = _load_json(root / "package-manifest.json", errors)
    release = root / "09-release"
    master = _load_json(release / "master-shot-index.json", errors)
    profiles = _load_json(release / "release-profiles.json", errors)
    slices = _load_json(release / "release-slices.json", errors)
    candidates = _load_json(release / "natural-cut-candidates.json", errors)
    final_qc = _load_json(release / "final-qc.json", errors)
    if any(item is None for item in (state, graph, package_manifest, master, profiles, slices, candidates, final_qc)):
        return _unique(errors)

    decisions = _validated_decision_index(state, errors)
    _validate_gates(state, graph, decisions, errors)
    storyboard_rows, source_paths, approved_arc_digests = _storyboard_rows(root, state, graph, package_manifest, decisions, errors)
    if not storyboard_rows:
        return _unique(errors)
    _validate_master(master, storyboard_rows, source_paths, approved_arc_digests, errors)
    _validate_profiles(profiles, errors)
    _validate_candidates(candidates, storyboard_rows, errors)
    _validate_slices(master, profiles, slices, candidates, decisions, storyboard_rows, errors)
    _validate_final_state(state, package_manifest, release, final_qc, master, profiles, decisions, errors)
    return _unique(errors)


def _validated_decision_index(state: dict[str, Any], errors: list[str]) -> dict[str, dict[str, Any]]:
    records = state.get("pending_decisions")
    if not isinstance(records, list):
        errors.append("malformed pending_decisions registry")
        return {}
    index: dict[str, dict[str, Any]] = {}
    duplicates: set[str] = set()
    pattern = re.compile(r"^DEC-[0-9]{3}[A-Z]?(?:-[A-Z0-9]+)*$")
    for position, record in enumerate(records):
        if not isinstance(record, dict):
            errors.append(f"malformed decision record at index {position}")
            continue
        if "decision_id" not in record:
            errors.append(f"missing decision_id at index {position}")
            continue
        decision_id = record.get("decision_id")
        if decision_id is None:
            errors.append(f"missing decision_id at index {position}")
            continue
        if not isinstance(decision_id, str):
            errors.append(f"malformed decision_id guard at index {position}")
            continue
        stripped_id = decision_id.strip()
        if not stripped_id:
            errors.append(f"missing decision_id at index {position}")
            continue
        if stripped_id != decision_id or pattern.fullmatch(decision_id) is None:
            errors.append(f"malformed decision_id {decision_id}")
            continue
        if decision_id in index or decision_id in duplicates:
            if decision_id not in duplicates:
                errors.append(f"duplicate decision_id {decision_id}")
            index.pop(decision_id, None)
            duplicates.add(decision_id)
            continue
        index[decision_id] = record
    return index


def _validate_gates(state: dict[str, Any], graph: dict[str, Any], decisions: dict[str, dict[str, Any]], errors: list[str]) -> None:
    stages = state.get("stages", {})
    if stages.get("stage_09", {}).get("status") != "approved":
        errors.append("stage 9 requires approved storyboard")
    for arc in graph.get("arcs", []):
        arc_id = arc.get("arc_id")
        decision = decisions.get(f"DEC-009-{arc_id}")
        if not isinstance(decision, dict) or decision.get("status") != "approved":
            errors.append(f"storyboard arc {arc_id} requires approval")


def _storyboard_rows(root: Path, state: dict[str, Any], graph: dict[str, Any], package_manifest: dict[str, Any], decisions: dict[str, dict[str, Any]], errors: list[str]) -> tuple[list[dict[str, Any]], list[str], list[dict[str, Any]]]:
    storyboard = root / "08-storyboard" / "shards"
    rows: list[dict[str, Any]] = []
    paths: list[str] = []
    approved_arc_digests: list[dict[str, Any]] = []
    manifests: dict[str, Path] = {}
    for manifest_path in storyboard.glob("STORYBOARD-SHARD-*/manifest.json"):
        manifest = _load_json(manifest_path, errors)
        arc_id = manifest.get("arc_id") if isinstance(manifest, dict) else None
        if not isinstance(arc_id, str) or arc_id in manifests:
            errors.append("storyboard shard arc mapping mismatch")
            continue
        manifests[arc_id] = manifest_path
    arcs = sorted(graph.get("arcs", []), key=lambda item: item.get("order", 0))
    stage_approved = state.get("stages", {}).get("stage_09", {}).get("approved_artifacts", [])
    global_approved = state.get("approved_artifacts", [])
    package_artifacts = package_manifest.get("artifacts", [])
    for arc_index, arc in enumerate(arcs):
        arc_id = arc.get("arc_id")
        manifest_path = manifests.get(arc_id)
        if manifest_path is None:
            errors.append(f"missing approved storyboard shard {arc_id}")
            continue
        path = manifest_path.parent / "shots.jsonl"
        derived_path = manifest_path.parent / "shot-derived.jsonl"
        prompt_path = manifest_path.parent / "shot-prompts.jsonl"
        qc_path = manifest_path.parent / "storyboard-qc.json"
        paths.append(path.relative_to(root).as_posix())
        arc_rows = _load_jsonl(path, errors)
        derived_rows = _load_jsonl(derived_path, errors)
        prompt_rows = _load_jsonl(prompt_path, errors)
        rows.extend(arc_rows)
        manifest = _load_json(manifest_path, errors)
        qc = _load_json(qc_path, errors)
        digest_path = manifest_path.parent / "arc-master-digest.json"
        digest_relative = digest_path.relative_to(root).as_posix()
        digest = _load_json(digest_path, errors)
        if not isinstance(digest, dict):
            errors.append(f"approved master identity {arc_id}")
            continue
        digest_sha256 = _sha256_file(digest_path)
        decision_id = f"DEC-009-{arc_id}"
        predecessor = arcs[arc_index - 1].get("arc_id") if arc_index else None
        successor = arcs[arc_index + 1].get("arc_id") if arc_index + 1 < len(arcs) else None
        shot_entries = [
            {"order": order, "shot_id": row.get("shot_id"), "authored_row_sha256": sha256_json(row)}
            for order, row in enumerate(arc_rows, start=1)
        ]
        payload = {
            "arc_id": arc_id,
            "arc_order": arc_index + 1,
            "predecessor_arc_id": predecessor,
            "successor_arc_id": successor,
            "ordered_shot_ids": [row.get("shot_id") for row in arc_rows],
            "shots": shot_entries,
            "derived_rows_sha256": sha256_json(derived_rows),
            "prompt_rows_sha256": sha256_json(prompt_rows),
        }
        expected_digest = {
            "schema_version": 1,
            "shard_id": manifest.get("shard_id") if isinstance(manifest, dict) else None,
            **payload,
            "aggregate_sha256": sha256_json(payload),
        }
        binding = {
            "path": digest_relative,
            "sha256": digest_sha256,
            "decision_id": decision_id,
            "approval_status": "approved",
        }
        decision = decisions.get(decision_id)
        decision_artifact = {"path": digest_relative, "sha256": digest_sha256}
        state_artifact = {**decision_artifact, "decision_id": decision_id}
        package_matches = [item for item in package_artifacts if isinstance(item, dict) and item.get("stage") == 9 and item.get("path") == digest_relative]
        identity_valid = (
            digest == expected_digest
            and isinstance(manifest, dict) and manifest.get("arc_master_digest") == binding
            and isinstance(qc, dict) and qc.get("arc_master_digest") == binding
            and state_artifact in stage_approved
            and state_artifact in global_approved
            and isinstance(decision, dict) and decision.get("stage") == 9 and decision.get("status") == "approved"
            and decision.get("resolution", {}).get("outcome") == "approved"
            and decision.get("resolution", {}).get("approved_artifacts") == [decision_artifact]
            and len(package_matches) == 1
            and package_matches[0].get("sha256") == digest_sha256
            and package_matches[0].get("review_decision_id") == decision_id
            and package_matches[0].get("approved_by") == decision_id
            and package_matches[0].get("validation") == "approved"
        )
        if not identity_valid:
            errors.append(f"approved master identity {arc_id}")
        approved_arc_digests.append({
            "arc_id": arc_id,
            "arc_order": arc_index + 1,
            "path": digest_relative,
            "sha256": digest_sha256,
            "aggregate_sha256": digest.get("aggregate_sha256"),
            "ordered_shot_ids": digest.get("ordered_shot_ids"),
        })
    if not rows:
        errors.append("no approved storyboard shots")
    return rows, paths, approved_arc_digests


def _validate_master(master: dict[str, Any], source_rows: list[dict[str, Any]], source_paths: list[str], approved_arc_digests: list[dict[str, Any]], errors: list[str]) -> None:
    required = {"master_id", "source_paths", "source_shot_hash", "approved_arc_digests", "shots", "total_duration_seconds"}
    if set(master) != required:
        errors.append("master index schema mismatch")
        return
    if master["source_paths"] != source_paths:
        errors.append("master source paths mismatch")
    if master["approved_arc_digests"] != approved_arc_digests:
        errors.append("master approved arc digest mismatch")
    if master["source_shot_hash"] != sha256_jsonl(source_rows):
        errors.append("master storyboard hash mismatch")
    records = master.get("shots")
    if not isinstance(records, list) or len(records) != len(source_rows):
        errors.append("master shot coverage mismatch")
        return
    expected_start = 0
    for index, (record, source) in enumerate(zip(records, source_rows), start=1):
        expected = {"master_index", "shot_id", "duration_seconds", "start_seconds", "end_seconds", "end_state", "content_sha256"}
        if set(record) != expected:
            errors.append("master shot record schema mismatch")
            continue
        if record["master_index"] != index or record["shot_id"] != source.get("shot_id"):
            errors.append("master shot order changed")
        if record["duration_seconds"] != source.get("duration_seconds"):
            errors.append(f"master duration modified {record.get('shot_id')}")
        if record["end_state"] != source.get("end_state"):
            errors.append(f"master state modified {record.get('shot_id')}")
        if record["content_sha256"] != sha256_json(source):
            errors.append(f"master content modified {record.get('shot_id')}")
        if record["start_seconds"] != expected_start or record["end_seconds"] != expected_start + source.get("duration_seconds", 0):
            errors.append(f"master timecode mismatch {record.get('shot_id')}")
        expected_start += source.get("duration_seconds", 0)
    if master.get("total_duration_seconds") != expected_start:
        errors.append("master total duration mismatch")


def _validate_profiles(profiles: Any, errors: list[str]) -> None:
    if not isinstance(profiles, dict) or set(profiles) != {"profiles"} or not isinstance(profiles["profiles"], list):
        errors.append("release profile schema mismatch")
        return
    ids: set[str] = set()
    for profile in profiles["profiles"]:
        required = {"profile_id", "label", "target_duration_seconds", "duration_policy"}
        if isinstance(profile, dict) and any(key in profile for key in ("master_shot_ids", "master", "override_shots")):
            errors.append(f"profile-specific master divergence {profile.get('profile_id')}")
        if not isinstance(profile, dict) or set(profile) != required:
            errors.append("release profile record schema mismatch")
            continue
        profile_id = profile.get("profile_id")
        if not isinstance(profile_id, str) or profile_id in ids:
            errors.append("release profile ID is missing or duplicated")
        ids.add(profile_id)
        if profile.get("duration_policy") != "soft":
            errors.append(f"exact-duration forcing {profile_id}")
        if not isinstance(profile.get("target_duration_seconds"), (int, float)) or profile["target_duration_seconds"] <= 0:
            errors.append(f"invalid target duration {profile_id}")


def _validate_candidates(candidates: Any, source_rows: list[dict[str, Any]], errors: list[str]) -> None:
    if not isinstance(candidates, dict) or set(candidates) != {"candidates"} or not isinstance(candidates["candidates"], list):
        errors.append("natural cut candidate schema mismatch")
        return
    shot_ids = {row.get("shot_id") for row in source_rows}
    candidate_ids: set[str] = set()
    for candidate in candidates["candidates"]:
        required = {"after_shot_id", "reason_type", "reason"}
        if not isinstance(candidate, dict) or set(candidate) != required:
            errors.append("natural cut candidate record schema mismatch")
            continue
        shot_id = candidate.get("after_shot_id")
        if shot_id not in shot_ids:
            errors.append(f"natural candidate references unknown {shot_id}")
        if shot_id in candidate_ids:
            errors.append(f"duplicate natural candidate {shot_id}")
        candidate_ids.add(shot_id)
        if candidate.get("reason_type") not in {"action_complete", "dialogue_complete", "scene_change", "time_change", "decision", "reveal", "emotional_pause"}:
            errors.append(f"invalid natural cut reason {shot_id}")
        if not isinstance(candidate.get("reason"), str) or not candidate["reason"].strip():
            errors.append(f"missing natural cut reason {shot_id}")


def _validate_slices(master: dict[str, Any], profiles: dict[str, Any], slices: Any, candidates: dict[str, Any], decisions: dict[str, dict[str, Any]], source_rows: list[dict[str, Any]], errors: list[str]) -> None:
    if not isinstance(slices, dict) or set(slices) != {"slices", "suggestions"} or not isinstance(slices["slices"], list) or not isinstance(slices["suggestions"], list):
        errors.append("release slices schema mismatch")
        return
    master_records = master.get("shots", [])
    master_ids = [record.get("shot_id") for record in master_records]
    shot_by_id = {record.get("shot_id"): record for record in master_records}
    profile_ids = {profile.get("profile_id") for profile in profiles.get("profiles", [])}
    natural = {item.get("after_shot_id") for item in candidates.get("candidates", [])}
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    clip_ids: set[str] = set()
    for clip in slices["slices"]:
        required = {"clip_id", "profile_id", "shot_ids", "start_shot_id", "end_shot_id", "start_seconds", "end_seconds", "duration_seconds", "start_state", "end_state", "previous_clip_id", "next_clip_id", "cut_rationale", "boundary_exception"}
        if not isinstance(clip, dict) or set(clip) != required:
            errors.append("release slice record schema mismatch")
            continue
        clip_id = clip.get("clip_id")
        if not isinstance(clip_id, str) or clip_id in clip_ids:
            errors.append("release clip ID is missing or duplicated")
        clip_ids.add(clip_id)
        profile_id = clip.get("profile_id")
        if profile_id not in profile_ids:
            errors.append(f"unknown release profile {profile_id}")
        grouped[profile_id].append(clip)
        shot_ids = clip.get("shot_ids")
        if not isinstance(shot_ids, list) or not shot_ids:
            continue
        if clip.get("start_shot_id") != shot_ids[0] or clip.get("end_shot_id") != shot_ids[-1]:
            errors.append(f"slice endpoint mismatch {clip_id}")
        if any(shot_id not in shot_by_id for shot_id in shot_ids):
            continue
        start = shot_by_id[shot_ids[0]]["start_seconds"]
        end = shot_by_id[shot_ids[-1]]["end_seconds"]
        if clip.get("start_seconds") != start or clip.get("end_seconds") != end or clip.get("duration_seconds") != end - start:
            errors.append(f"slice timecode mismatch {clip_id}")
        first_source = shot_by_id[shot_ids[0]]
        last_source = shot_by_id[shot_ids[-1]]
        if clip.get("end_state") != _source_end_state(last_source):
            errors.append(f"slice end state mismatch {clip_id}")
        if clip.get("start_state") != _source_start_state(first_source, master_records):
            errors.append(f"slice start state mismatch {clip_id}")
        exception = clip.get("boundary_exception")
        is_final = shot_ids[-1] == master_ids[-1]
        if not is_final and shot_ids[-1] not in natural:
            before_shot_id = master_ids[shot_by_id[shot_ids[-1]]["master_index"]]
            if exception is None:
                errors.append(f"boundary not natural {clip_id}")
            elif not _approved_boundary_exception(exception, clip, before_shot_id, decisions, master):
                errors.append(f"unsupported boundary exception {clip_id}")
        elif exception is not None:
            errors.append(f"unnecessary boundary exception {clip_id}")
        rationale = clip.get("cut_rationale")
        if not isinstance(rationale, str) or not rationale.strip():
            errors.append(f"missing cut rationale {clip_id}")

    for profile_id in profile_ids:
        group = grouped.get(profile_id, [])
        errors.extend(validate_release(master_ids, group))
        _validate_clip_links(group, errors)
    _validate_suggestions(slices["suggestions"], profile_ids, slices["slices"], source_rows, errors)


def _approved_boundary_exception(exception: Any, clip: dict[str, Any], before_shot_id: str, decisions: dict[str, dict[str, Any]], master: dict[str, Any]) -> bool:
    fields = {
        "decision_id", "boundary_id", "after_shot_id", "before_shot_id",
        "evidence_type", "evidence_refs", "rationale_code", "evidence_path",
        "evidence_sha256",
    }
    if not isinstance(exception, dict) or set(exception) != fields:
        return False
    after_shot_id = clip.get("end_shot_id")
    boundary_id = f"BOUNDARY-{after_shot_id}-{before_shot_id}"
    evidence_refs = [after_shot_id, before_shot_id]
    if (
        exception.get("boundary_id") != boundary_id
        or exception.get("after_shot_id") != after_shot_id
        or exception.get("before_shot_id") != before_shot_id
        or exception.get("evidence_type") != "approved_storyboard_boundary"
        or exception.get("evidence_refs") != evidence_refs
        or exception.get("rationale_code") != "continuity_safe_editorial_exception"
        or exception.get("evidence_path") != "09-release/master-shot-index.json"
        or exception.get("evidence_sha256") != sha256_json(master)
    ):
        return False
    decision_id = exception.get("decision_id")
    if not isinstance(decision_id, str) or not decision_id.startswith("DEC-010-BND-"):
        return False
    decision = decisions.get(decision_id)
    if not isinstance(decision, dict) or decision.get("stage") != 10 or decision.get("decision_type") != "boundary_exception" or decision.get("status") != "approved":
        return False
    expected_scope = {
        "profile_id": clip.get("profile_id"),
        "clip_id": clip.get("clip_id"),
        "boundary_id": boundary_id,
        "after_shot_id": after_shot_id,
        "before_shot_id": before_shot_id,
    }
    if decision.get("scope") != expected_scope:
        return False
    expected_resolution = {
        "outcome": "approved",
        "rationale_code": exception["rationale_code"],
        "evidence_type": exception["evidence_type"],
        "evidence_refs": evidence_refs,
        "evidence_path": exception["evidence_path"],
        "evidence_sha256": exception["evidence_sha256"],
    }
    return decision.get("resolution") == expected_resolution


def _source_start_state(record: dict[str, Any], master_records: list[dict[str, Any]]) -> Any:
    index = record["master_index"] - 1
    if index == 0:
        return {"before_shot": record["shot_id"]}
    return master_records[index - 1].get("end_state", {"after_shot": master_records[index - 1]["shot_id"]})


def _source_end_state(record: dict[str, Any]) -> Any:
    return record.get("end_state", {"after_shot": record["shot_id"]})


def _validate_clip_links(group: list[dict[str, Any]], errors: list[str]) -> None:
    for index, clip in enumerate(group):
        previous = group[index - 1]["clip_id"] if index else None
        following = group[index + 1]["clip_id"] if index + 1 < len(group) else None
        if clip.get("previous_clip_id") != previous or clip.get("next_clip_id") != following:
            errors.append(f"clip link mismatch {clip.get('clip_id')}")


def _validate_suggestions(suggestions: list[Any], profile_ids: set[Any], slices: list[dict[str, Any]], source_rows: list[dict[str, Any]], errors: list[str]) -> None:
    clips = {(clip.get("profile_id"), clip.get("clip_id")): clip for clip in slices if isinstance(clip, dict)}
    shots = {shot.get("shot_id"): shot for shot in source_rows}
    claim_fields = {
        "visible_excerpt": "visual",
        "action_excerpt": "performance",
        "dialogue_excerpt": "dialogue_audio",
        "state_excerpt": "end_state",
    }
    kinds = {
        "title": {"visible_excerpt", "action_excerpt", "state_excerpt"},
        "cover": {"visible_excerpt"},
        "summary": {"action_excerpt", "dialogue_excerpt", "state_excerpt"},
    }
    for suggestion in suggestions:
        required = {"clip_id", "profile_id", "kind", "claim_type", "source_shot_ids", "evidence_refs", "text", "scope"}
        if not isinstance(suggestion, dict) or set(suggestion) != required:
            errors.append(f"suggestion evidence gate {suggestion.get('clip_id') if isinstance(suggestion, dict) else '<unknown>'}")
            continue
        valid = True
        profile_id = suggestion["profile_id"]
        clip_id = suggestion["clip_id"]
        clip = clips.get((profile_id, clip_id))
        kind = suggestion["kind"]
        claim_type = suggestion["claim_type"]
        if profile_id not in profile_ids or clip is None or kind not in kinds or claim_type not in kinds.get(kind, set()) or suggestion["scope"] != "suggestion_only":
            valid = False
        source_shot_ids = suggestion["source_shot_ids"]
        if not isinstance(source_shot_ids, list) or not source_shot_ids or len(set(source_shot_ids)) != len(source_shot_ids):
            valid = False
        elif clip is not None:
            clip_ids = clip.get("shot_ids", [])
            try:
                positions = [clip_ids.index(shot_id) for shot_id in source_shot_ids]
            except ValueError:
                valid = False
            else:
                if positions != list(range(positions[0], positions[0] + len(positions))):
                    valid = False
        evidence_refs = suggestion["evidence_refs"]
        excerpts: list[str] = []
        evidence_shot_ids: list[str] = []
        expected_field = claim_fields.get(claim_type)
        if not isinstance(evidence_refs, list) or not evidence_refs:
            valid = False
        else:
            for ref in evidence_refs:
                if not isinstance(ref, dict) or set(ref) != {"shot_id", "field", "value_sha256", "excerpt"}:
                    valid = False
                    continue
                shot = shots.get(ref.get("shot_id"))
                value = shot.get(ref.get("field")) if isinstance(shot, dict) else None
                excerpt = ref.get("excerpt")
                if ref.get("field") != expected_field or not isinstance(value, str) or not isinstance(excerpt, str) or not excerpt.strip() or excerpt not in value or ref.get("value_sha256") != sha256_json(value):
                    valid = False
                excerpts.append(excerpt if isinstance(excerpt, str) else "")
                if ref.get("shot_id") not in evidence_shot_ids:
                    evidence_shot_ids.append(ref.get("shot_id"))
        if evidence_shot_ids != source_shot_ids or suggestion["text"] != " / ".join(excerpts):
            valid = False
        if not valid:
            errors.append(f"suggestion evidence gate {clip_id}")


def _validate_final_state(state: dict[str, Any], manifest: dict[str, Any], release: Path, final_qc: dict[str, Any], master: dict[str, Any], profiles: dict[str, Any], decisions: dict[str, dict[str, Any]], errors: list[str]) -> None:
    stage = state.get("stages", {}).get("stage_10", {})
    if stage.get("status") != "needs_review":
        errors.append("premature final approval")
    if state.get("current_stage") != 10:
        errors.append("workflow current stage mismatch")
    final_decision = decisions.get("DEC-010-001")
    if not isinstance(final_decision, dict) or final_decision.get("status") != "pending":
        errors.append("premature final decision")
    expected = {"status", "errors", "master_shot_hash", "profiles", "validation_scope"}
    if set(final_qc) != expected or final_qc.get("status") != "needs_review" or final_qc.get("errors") != [] or final_qc.get("validation_scope") != "full_master_and_each_profile":
        errors.append("final QC state mismatch")
    if final_qc.get("master_shot_hash") != master.get("source_shot_hash") or final_qc.get("profiles") != [item.get("profile_id") for item in profiles.get("profiles", [])]:
        errors.append("final QC master/profile mismatch")
    artifacts = manifest.get("artifacts", []) if isinstance(manifest, dict) else []
    release_paths = {
        "09-release/master-shot-index.json",
        "09-release/release-profiles.json",
        "09-release/release-slices.json",
        "09-release/natural-cut-candidates.json",
        "09-release/final-qc.json",
    }
    found = {item.get("path") for item in artifacts if isinstance(item, dict) and item.get("stage") == 10}
    if found != release_paths or any(item.get("validation") != "needs_review" for item in artifacts if isinstance(item, dict) and item.get("stage") == 10):
        errors.append("package manifest stage 10 mismatch")
    if stage.get("artifact_manifest") != "09-release/final-qc.json":
        errors.append("workflow final manifest mismatch")


def _load_json(path: Path, errors: list[str]) -> Any:
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (FileNotFoundError, json.JSONDecodeError) as error:
        errors.append(f"unreadable {path.name}: {error}")
        return None


def _load_jsonl(path: Path, errors: list[str]) -> list[dict[str, Any]]:
    try:
        rows = []
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if line.strip():
                rows.append(json.loads(line))
        return rows
    except (FileNotFoundError, json.JSONDecodeError) as error:
        errors.append(f"unreadable {path.name}: {error}")
        return []


def _sha256_file(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except FileNotFoundError:
        return ""


def _unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    errors = validate_release_package(args.root)
    if errors:
        print("FAIL: " + "; ".join(errors))
        return 1
    print("PASS: approved immutable master, full profile coverage, natural release boundaries, and final review gate.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
