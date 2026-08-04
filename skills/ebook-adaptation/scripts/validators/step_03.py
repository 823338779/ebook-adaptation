"""校验 Step 3 故事图、自然故事弧与连续改编底稿。"""

from __future__ import annotations

from collections import defaultdict
import hashlib
from pathlib import Path

from decision_index import validated_decision_index
from layout_version import detect_layout_version
from markdown_contract import parse_sections, parse_stable_blocks, validate_self_contained_document
from story_integrity import V4_FREEZE_PATH, validate_freeze_reference, validate_v4_story_freeze
from validation import ValidationReport, load_json, load_jsonl, sha256_file
from v4_layout import internal_root, machine_file_violations


RELATION_TYPES = {"causes", "enables", "motivates", "precedes", "setup_for", "payoff_of"}
CAUSAL_TYPES = {"causes", "enables", "motivates"}
OPERATIONS = {"direct", "compress", "merge", "reorder", "externalize", "omit", "defer"}
DISPOSITIONS = {"retained", "omitted", "deferred"}
BRIDGE_KINDS = {"implied_movement", "elapsed_time", "externalize_internal_state", "continuity_link"}
V4_INDEX_KEYS = {"chapter_ids", "chapters", "upstream", "climax_atom_id"}
V4_CHAPTER_KEYS = {
    "chapter_id",
    "path",
    "sha256",
    "source_atom_ids",
    "dispositions",
    "beats",
    "entry_state_sha256",
    "exit_state_sha256",
}
V4_DISPOSITION_KEYS = {"id", "markdown_anchor", "status", "beat_ids"}
V4_BEAT_KEYS = {"id", "markdown_anchor", "source_atom_ids", "bridge_atom_ids"}
V4_DISPOSITION_LABELS = {"retained": "保留", "omitted": "省略", "deferred": "延后"}


def _json(path: Path, report: ValidationReport) -> object:
    if not path.is_file():
        report.errors.append(f"missing {path.as_posix()}")
        return None
    return load_json(path, report)


def _has_cycle(nodes: set[str], edges: list[tuple[str, str]]) -> bool:
    graph: dict[str, list[str]] = defaultdict(list)
    for source, target in edges:
        graph[source].append(target)
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> bool:
        if node in visiting:
            return True
        if node in visited:
            return False
        visiting.add(node)
        if any(visit(target) for target in graph.get(node, [])):
            return True
        visiting.remove(node)
        visited.add(node)
        return False

    return any(visit(node) for node in nodes if node not in visited)


def _approved_story_artifact(root: Path, state: dict, report: ValidationReport) -> tuple[dict, dict] | None:
    try:
        decisions = validated_decision_index(state.get("pending_decisions"))
    except ValueError as exc:
        report.errors.append(str(exc))
        return None
    matches = [item for item in decisions.values() if item.get("review_item") == "story_understanding"]
    if len(matches) != 1 or matches[0].get("status") != "approved":
        report.errors.append("step 3 requires approved story_understanding decision")
        return None
    decision = matches[0]
    artifact = decision.get("artifact")
    if not isinstance(artifact, dict):
        report.errors.append("story understanding approval artifact missing")
        return None
    path = root / str(artifact.get("path", ""))
    if not path.is_file() or artifact.get("sha256") != sha256_file(path):
        report.errors.append("story understanding approval path/hash mismatch")
        return None
    approved = state.get("approved_artifacts")
    if not isinstance(approved, list) or not any(
        isinstance(item, dict)
        and item.get("path") == artifact.get("path")
        and item.get("sha256") == artifact.get("sha256")
        and item.get("decision_id") == decision.get("decision_id")
        for item in approved
    ):
        report.errors.append("story understanding approval evidence mismatch")
        return None
    return decision, artifact


def _v4_exact_keys(value: object, allowed: set[str], report: ValidationReport, label: str) -> bool:
    if not isinstance(value, dict) or set(value) != allowed:
        report.errors.append(f"invalid step 3 {label} index record")
        return False
    return True


def _text_hash(value: str) -> str:
    return hashlib.sha256(value.strip().encode("utf-8")).hexdigest()


def _v4_approval(state: object, review: dict, report: ValidationReport) -> dict | None:
    if not isinstance(state, dict):
        return None
    try:
        decisions = validated_decision_index(state.get("pending_decisions"))
    except ValueError as exc:
        report.errors.append(str(exc))
        return None
    matches = [
        item for item in decisions.values()
        if item.get("review_item") == "story_understanding"
        and item.get("status") == "approved"
    ]
    if len(matches) != 1:
        report.errors.append("step 3 requires approved story_understanding decision")
        return None
    decision = matches[0]
    if decision.get("artifact") != review:
        report.errors.append("story understanding approval path/hash mismatch")
    approved = state.get("approved_artifacts")
    if not isinstance(approved, list) or not any(
        isinstance(item, dict)
        and item.get("path") == review.get("path")
        and item.get("sha256") == review.get("sha256")
        and item.get("decision_id") == decision.get("decision_id")
        for item in approved
    ):
        report.errors.append("story understanding approval evidence mismatch")
    return decision


def _v4_outputs(manifest: object, step: int) -> dict[str, str]:
    if not isinstance(manifest, dict):
        return {}
    rows = manifest.get("step_outputs", {}).get(f"step_{step:02d}", [])
    return {
        row.get("path"): row.get("sha256")
        for row in rows
        if isinstance(row, dict) and row.get("step") == step
    }


def _validate_v4(root: Path) -> ValidationReport:
    report = ValidationReport()
    internal = internal_root(root)
    index = _json(internal / "indices/step-03.json", report)
    story_index = _json(internal / "indices/step-02.json", report)
    state = _json(internal / "workflow-state.json", report)
    manifest = _json(internal / "package-manifest.json", report)
    if machine_file_violations(root):
        report.errors.append("machine file outside internal root")
    if not _v4_exact_keys(index, V4_INDEX_KEYS, report, "root") or not isinstance(story_index, dict):
        return report

    chapter_ids = index.get("chapter_ids")
    if chapter_ids != story_index.get("chapter_ids"):
        report.errors.append("foundation chapter coverage mismatch")
        return report
    story_chapters = {
        item.get("chapter_id"): item
        for item in story_index.get("chapters", [])
        if isinstance(item, dict)
    }
    canon = story_index.get("global_canon")
    review = story_index.get("review")
    if not isinstance(canon, dict) or not isinstance(review, dict):
        report.errors.append("step 3 upstream story index is incomplete")
        return report
    decision = _v4_approval(state, review, report)
    freeze_path = root / V4_FREEZE_PATH
    expected_upstream = {
        "story_freeze": {
            "path": V4_FREEZE_PATH,
            "sha256": sha256_file(freeze_path) if freeze_path.is_file() else "",
        },
        "global_canon": canon,
        "approval_decision_id": decision.get("decision_id") if isinstance(decision, dict) else None,
    }
    if index.get("upstream") != expected_upstream:
        report.errors.append("step 3 upstream identity mismatch")
    frozen_paths = {
        item.get("path")
        for item in story_index.get("chapters", [])
        if isinstance(item, dict) and isinstance(item.get("path"), str)
    }
    frozen_paths.update(
        item.get("path") for item in (canon, review) if isinstance(item.get("path"), str)
    )
    climax_atom_id = canon.get("climax_atom_id")
    validate_v4_story_freeze(
        root,
        report,
        required_paths=frozen_paths,
        climax_atom_id=climax_atom_id if isinstance(climax_atom_id, str) else "",
    )
    if index.get("climax_atom_id") != climax_atom_id:
        report.errors.append("approved climax moved")

    chapters = index.get("chapters")
    if not isinstance(chapters, list) or len(chapters) != len(chapter_ids):
        report.errors.append("foundation chapter ownership mismatch")
        return report
    public_outputs: dict[str, str] = {}
    previous_id: str | None = None
    previous_exit: str | None = None
    for position, chapter in enumerate(chapters):
        if not _v4_exact_keys(chapter, V4_CHAPTER_KEYS, report, "chapter"):
            continue
        chapter_id = chapter.get("chapter_id")
        if position >= len(chapter_ids) or chapter_id != chapter_ids[position]:
            report.errors.append("foundation chapter order mismatch")
            continue
        expected_path = f"03-foundation/chapters/{chapter_id}/chapter-foundation.md"
        path = root / expected_path
        if chapter.get("path") != expected_path or not path.is_file():
            report.errors.append(f"missing {expected_path}")
            continue
        digest = sha256_file(path)
        public_outputs[expected_path] = digest
        if chapter.get("sha256") != digest:
            report.errors.append(f"chapter foundation hash mismatch {chapter_id}")
        report.extend(
            validate_self_contained_document(
                path,
                "chapter_foundation",
                global_version=canon.get("version") if isinstance(canon.get("version"), str) else None,
            )
        )
        text = path.read_text(encoding="utf-8")
        sections = parse_sections(text)
        blocks = parse_stable_blocks(text)
        story_record = story_chapters.get(chapter_id, {})
        source_atom_ids = [
            item.get("id")
            for item in story_record.get("atoms", [])
            if isinstance(item, dict)
        ]
        if chapter.get("source_atom_ids") != source_atom_ids:
            report.errors.append(f"foundation source atom order mismatch {chapter_id}")
        dispositions = chapter.get("dispositions")
        disposition_ids: list[object] = []
        if not isinstance(dispositions, list):
            report.errors.append(f"foundation dispositions missing {chapter_id}")
            dispositions = []
        for disposition in dispositions:
            if not _v4_exact_keys(disposition, V4_DISPOSITION_KEYS, report, "disposition"):
                continue
            atom_id = disposition.get("id")
            disposition_ids.append(atom_id)
            if disposition.get("markdown_anchor") != atom_id or atom_id not in blocks:
                report.errors.append("indexed source atom missing from Markdown")
                continue
            status = disposition.get("status")
            if status not in V4_DISPOSITION_LABELS:
                report.errors.append(f"invalid atom disposition {atom_id}")
            elif blocks[atom_id].get("处置") != V4_DISPOSITION_LABELS[status]:
                report.errors.append(f"atom disposition drift {atom_id}")
            beat_ids = disposition.get("beat_ids")
            if status in {"retained", "deferred"} and (not isinstance(beat_ids, list) or not beat_ids):
                report.errors.append(f"adapted atom requires beat mapping {atom_id}")
        if disposition_ids != source_atom_ids or len(disposition_ids) != len(set(disposition_ids)):
            report.errors.append(f"atom disposition coverage mismatch {chapter_id}")

        beats = chapter.get("beats")
        beat_lookup: dict[str, dict] = {}
        if not isinstance(beats, list):
            report.errors.append(f"foundation beats missing {chapter_id}")
            beats = []
        for beat in beats:
            if not _v4_exact_keys(beat, V4_BEAT_KEYS, report, "beat"):
                continue
            beat_id = beat.get("id")
            if not isinstance(beat_id, str):
                report.errors.append("invalid beat id")
                continue
            beat_lookup[beat_id] = beat
            if beat.get("markdown_anchor") != beat_id or beat_id not in blocks:
                report.errors.append("indexed beat missing from Markdown")
            if not set(beat.get("source_atom_ids", [])).issubset(set(source_atom_ids)):
                report.errors.append(f"beat references unknown atom {beat_id}")
            for bridge_id in beat.get("bridge_atom_ids", []):
                if not isinstance(bridge_id, str) or not bridge_id.startswith("ATOM-ADP-") or bridge_id not in blocks:
                    report.errors.append(f"unsupported bridge claim {bridge_id}")
        for disposition in dispositions:
            for beat_id in disposition.get("beat_ids", []):
                beat = beat_lookup.get(beat_id)
                if not isinstance(beat, dict) or disposition.get("id") not in beat.get("source_atom_ids", []):
                    report.errors.append(f"beat/source mapping mismatch {disposition.get('id')}")

        entry = sections.get("进入本章前的连续状态", "").strip()
        exit_state = sections.get("本章结束状态", "").strip()
        handoff = sections.get("向下一章的交接", "").strip()
        if chapter.get("entry_state_sha256") != _text_hash(entry):
            report.errors.append(f"entry state hash mismatch {chapter_id}")
        if chapter.get("exit_state_sha256") != _text_hash(exit_state):
            report.errors.append(f"exit state hash mismatch {chapter_id}")
        if handoff != exit_state:
            report.errors.append(f"chapter handoff does not match exit state {chapter_id}")
        if previous_exit is not None and entry != previous_exit:
            report.errors.append(f"chapter handoff mismatch {previous_id} -> {chapter_id}")
        previous_id = chapter_id
        previous_exit = exit_state

    if _v4_outputs(manifest, 3) != public_outputs:
        report.errors.append("step 3 package manifest mismatch")
    if isinstance(state, dict):
        if state.get("steps", {}).get("step_02", {}).get("status") != "approved":
            report.errors.append("step 3 requires step 2 approval")
        if state.get("steps", {}).get("step_03", {}).get("status") != "completed":
            report.errors.append("step 3 must auto-complete")
        if any(
            isinstance(item, dict) and item.get("review_item") == "story_foundation"
            for item in state.get("pending_decisions", [])
        ):
            report.errors.append("step 3 must not create a review decision")
    return report


def validate(root: Path) -> ValidationReport:
    if detect_layout_version(root) == 4:
        return _validate_v4(root)

    report = ValidationReport()
    story_root = root / "02-story-understanding"
    design_root = root / "03-adaptation-design"
    state = _json(root / "workflow-state.json", report)
    arc_index = _json(design_root / "data/arc-index.json", report)
    graph = _json(design_root / "data/relation-graph.json", report)
    source_registers = _json(story_root / "data/global-registers.json", report)
    overview = design_root / "adaptation-design-overview.md"
    if not overview.is_file():
        report.errors.append("missing adaptation-design-overview.md")

    approved_decision = None
    approved_artifact = None
    if isinstance(state, dict):
        approved_story = _approved_story_artifact(root, state, report)
        if approved_story is not None:
            approved_decision, approved_artifact = approved_story
        if state.get("steps", {}).get("step_02", {}).get("status") != "approved":
            report.errors.append("step 3 requires step 2 approval")
        if state.get("steps", {}).get("step_03", {}).get("status") != "completed":
            report.errors.append("step 3 must auto-complete")
        if any(
            isinstance(item, dict) and item.get("step") == 3 and item.get("status") == "pending"
            for item in state.get("pending_decisions", [])
        ):
            report.errors.append("step 3 must not create a review decision")

    source_index = _json(root / "01-source-preparation/book-index.json", report)
    source_atoms: list[str] = []
    if isinstance(source_index, dict):
        for chapter_id in source_index.get("chapter_ids", []):
            atoms_path = story_root / "chapters" / chapter_id / "story-atoms.jsonl"
            source_atoms.extend(row.get("atom_id") for row in load_jsonl(atoms_path, report))
    source_atom_set = set(source_atoms)

    if approved_decision is not None and isinstance(source_index, dict):
        chapter_ids = source_index.get("chapter_ids", [])
        required_frozen_paths = {
            "02-story-understanding/chapter-index.json",
            "02-story-understanding/data/global-registers.json",
            "02-story-understanding/data/claim-support-audit.jsonl",
            "02-story-understanding/story-understanding-review.md",
            *(
                f"02-story-understanding/chapters/{chapter_id}/{filename}"
                for chapter_id in chapter_ids
                for filename in (
                    "chapter-analysis.md",
                    "facts.jsonl",
                    "story-atoms.jsonl",
                    "ambiguities.json",
                    "manifest.json",
                )
            ),
        }
        freeze, _ = validate_freeze_reference(
            root,
            approved_decision.get("freeze_manifest"),
            report,
            required_paths=required_frozen_paths,
        )
        if isinstance(freeze, dict) and isinstance(source_registers, dict):
            if freeze.get("climax_atom_id") != source_registers.get("climax_atom_id"):
                report.errors.append("approved story understanding climax evidence mismatch")

    if not isinstance(arc_index, dict):
        return report
    if arc_index.get("arc_strategy") != "natural_story_boundaries" or any(
        key in arc_index for key in ("target_duration_seconds", "equal_duration", "duration_balanced")
    ):
        report.errors.append("arcs must follow natural story boundaries")
    if arc_index.get("ordered_source_atom_ids") != source_atoms:
        report.errors.append("arc index source atom order mismatch")
    approved_climax = source_registers.get("climax_atom_id") if isinstance(source_registers, dict) else None
    if approved_climax not in source_atom_set:
        report.errors.append("approved climax unavailable")
    elif arc_index.get("climax_atom_id") != approved_climax:
        report.errors.append("approved climax moved")

    arcs = arc_index.get("arcs")
    if not isinstance(arcs, list) or not arcs:
        report.errors.append("arc index requires natural arcs")
        return report
    owned_atoms = [atom_id for arc in arcs if isinstance(arc, dict) for atom_id in arc.get("source_atom_ids", [])]
    if owned_atoms != source_atoms or len(owned_atoms) != len(set(owned_atoms)):
        report.errors.append("arc atom ownership/order mismatch")

    if isinstance(graph, dict):
        if graph.get("nodes") != source_atoms:
            report.errors.append("relation graph nodes mismatch")
        relations = graph.get("relations")
        if not isinstance(relations, list):
            report.errors.append("relation graph relations must be a list")
            relations = []
        causal_edges: list[tuple[str, str]] = []
        pairs: dict[str, set[str]] = defaultdict(set)
        relation_ids: set[str] = set()
        for relation in relations:
            if not isinstance(relation, dict):
                report.errors.append("invalid relation record")
                continue
            relation_id = relation.get("relation_id")
            if not isinstance(relation_id, str) or relation_id in relation_ids:
                report.errors.append(f"duplicate or invalid relation_id {relation_id}")
            relation_ids.add(relation_id)
            relation_type = relation.get("type")
            source = relation.get("from_atom_id")
            target = relation.get("to_atom_id")
            if relation_type not in RELATION_TYPES:
                report.errors.append(f"unsupported relation type {relation_type}")
            if source not in source_atom_set or target not in source_atom_set:
                report.errors.append(f"relation references unknown atom {relation_id}")
            if relation_type in CAUSAL_TYPES and isinstance(source, str) and isinstance(target, str):
                causal_edges.append((source, target))
            if relation_type in {"setup_for", "payoff_of"}:
                pair_id = relation.get("pair_id")
                if isinstance(pair_id, str):
                    pairs[pair_id].add(relation_type)
                else:
                    report.errors.append(f"setup/payoff relation missing pair {relation_id}")
        if _has_cycle(source_atom_set, causal_edges):
            report.errors.append("causal cycle detected")
        for pair_id, relation_types in pairs.items():
            if relation_types != {"setup_for", "payoff_of"}:
                report.errors.append(f"setup/payoff pair incomplete {pair_id}")

    dispositions = load_jsonl(design_root / "data/atom-dispositions.jsonl", report)
    disposition_ids = [row.get("atom_id") for row in dispositions]
    if set(disposition_ids) != source_atom_set or len(disposition_ids) != len(source_atoms):
        report.errors.append("atom disposition coverage mismatch")
    disposition_map = {}
    for row in dispositions:
        atom_id = row.get("atom_id")
        if row.get("disposition") not in DISPOSITIONS:
            report.errors.append(f"invalid atom disposition {atom_id}")
        if row.get("operation") not in OPERATIONS:
            report.errors.append(f"invalid adaptation operation {atom_id}")
        disposition_map[atom_id] = row

    source_map = load_jsonl(design_root / "data/source-to-beat-map.jsonl", report)
    map_tuples = {(row.get("atom_id"), row.get("arc_id"), row.get("beat_id"), row.get("operation")) for row in source_map}
    expected_map_tuples = {
        (row.get("atom_id"), row.get("arc_id"), beat_id, row.get("operation"))
        for row in dispositions
        for beat_id in row.get("beat_ids", [])
    }
    if map_tuples != expected_map_tuples:
        report.errors.append("source-to-beat mapping is not reciprocal")

    omissions = load_jsonl(design_root / "data/omission-register.jsonl", report)
    omission_ids = {row.get("atom_id") for row in omissions}
    expected_omissions = {
        row.get("atom_id") for row in dispositions if row.get("disposition") in {"omitted", "deferred"}
    }
    if omission_ids != expected_omissions:
        report.errors.append("omission/defer register mismatch")

    bridges = load_jsonl(design_root / "data/bridge-claims.jsonl", report)
    bridge_ids: set[str] = set()
    for bridge in bridges:
        bridge_id = bridge.get("atom_id")
        if not isinstance(bridge_id, str) or not bridge_id.startswith("ATOM-ADP-") or bridge_id in bridge_ids:
            report.errors.append(f"invalid bridge atom id {bridge_id}")
        bridge_ids.add(bridge_id)
        if (
            bridge.get("kind") not in BRIDGE_KINDS
            or bridge.get("changes_story_fact") is not False
            or not isinstance(bridge.get("basis_atom_ids"), list)
            or not bridge.get("basis_atom_ids")
            or not set(bridge.get("basis_atom_ids", [])).issubset(source_atom_set)
        ):
            report.errors.append(f"unsupported bridge claim {bridge_id}")

    previous_arc_id = None
    previous_end_state = None
    used_bridge_ids: set[str] = set()
    beat_lookup: dict[str, dict] = {}
    for arc in arcs:
        if not isinstance(arc, dict):
            report.errors.append("invalid arc index record")
            continue
        arc_id = arc.get("arc_id")
        arc_root = design_root / "arcs" / str(arc_id)
        required = ("story-foundation.md", "beats.jsonl", "continuity.json", "manifest.json")
        if any(not (arc_root / name).is_file() for name in required):
            report.errors.append(f"missing arc artifacts {arc_id}")
            continue
        beats = load_jsonl(arc_root / "beats.jsonl", report)
        continuity = load_json(arc_root / "continuity.json", report)
        manifest = load_json(arc_root / "manifest.json", report)
        if not isinstance(continuity, dict) or not isinstance(manifest, dict):
            continue
        if previous_end_state is not None and continuity.get("start_state") != previous_end_state:
            report.errors.append(f"adjacent arc handoff mismatch {previous_arc_id} -> {arc_id}")
        previous_arc_id = arc_id
        previous_end_state = continuity.get("end_state")
        for beat in beats:
            beat_id = beat.get("beat_id")
            beat_lookup[beat_id] = beat
            if beat.get("operation") not in OPERATIONS:
                report.errors.append(f"invalid beat operation {beat_id}")
            if not set(beat.get("source_atom_ids", [])).issubset(source_atom_set):
                report.errors.append(f"beat references unknown atom {beat_id}")
            used_bridge_ids.update(beat.get("bridge_atom_ids", []))
        if arc.get("manifest_sha256") != sha256_file(arc_root / "manifest.json"):
            report.errors.append(f"arc manifest hash mismatch {arc_id}")
        if manifest.get("source_atom_ids") != arc.get("source_atom_ids"):
            report.errors.append(f"arc manifest atom ownership mismatch {arc_id}")
        if approved_decision is not None and approved_artifact is not None and manifest.get("story_understanding_approval") != {
            **approved_artifact,
            "step": 2,
            "review_item": "story_understanding",
            "decision_id": approved_decision["decision_id"],
        }:
            report.errors.append(f"arc approval evidence mismatch {arc_id}")
        artifacts = manifest.get("artifacts")
        if not isinstance(artifacts, dict):
            report.errors.append(f"arc artifact hashes missing {arc_id}")
        else:
            expected_hashes = {
                "story_foundation_sha256": sha256_file(arc_root / "story-foundation.md"),
                "beats_sha256": sha256_file(arc_root / "beats.jsonl"),
                "continuity_sha256": sha256_file(arc_root / "continuity.json"),
            }
            if artifacts != expected_hashes:
                report.errors.append(f"arc artifact hash mismatch {arc_id}")

    if used_bridge_ids != bridge_ids:
        report.errors.append("bridge claim ledger is not closed")
    for atom_id, row in disposition_map.items():
        if row.get("disposition") == "retained":
            for beat_id in row.get("beat_ids", []):
                beat = beat_lookup.get(beat_id)
                if not isinstance(beat, dict) or atom_id not in beat.get("source_atom_ids", []):
                    report.errors.append(f"beat/source mapping mismatch {atom_id}")

    report.artifacts.extend(
        [
            "03-adaptation-design/adaptation-design-overview.md",
            "03-adaptation-design/data/arc-index.json",
            "03-adaptation-design/data/relation-graph.json",
        ]
    )
    return report
