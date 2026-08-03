"""校验 Step 3 故事图、自然故事弧与连续改编底稿。"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from decision_index import validated_decision_index
from validation import ValidationReport, load_json, load_jsonl, sha256_file


RELATION_TYPES = {"causes", "enables", "motivates", "precedes", "setup_for", "payoff_of"}
CAUSAL_TYPES = {"causes", "enables", "motivates"}
OPERATIONS = {"direct", "compress", "merge", "reorder", "externalize", "omit", "defer"}
DISPOSITIONS = {"retained", "omitted", "deferred"}
BRIDGE_KINDS = {"implied_movement", "elapsed_time", "externalize_internal_state", "continuity_link"}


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


def _approved_story_artifact(root: Path, state: dict, report: ValidationReport) -> dict | None:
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
    return artifact


def validate(root: Path) -> ValidationReport:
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

    approved_artifact = None
    if isinstance(state, dict):
        approved_artifact = _approved_story_artifact(root, state, report)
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

    if not isinstance(arc_index, dict):
        return report
    if arc_index.get("arc_strategy") != "natural_story_boundaries" or any(
        key in arc_index for key in ("target_duration_seconds", "equal_duration", "duration_balanced")
    ):
        report.errors.append("arcs must follow natural story boundaries")
    if arc_index.get("ordered_source_atom_ids") != source_atoms:
        report.errors.append("arc index source atom order mismatch")
    approved_climax = source_registers.get("climax_atom_id") if isinstance(source_registers, dict) else None
    if arc_index.get("climax_atom_id") != approved_climax:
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
        if approved_artifact is not None and manifest.get("story_understanding_approval") != {
            **approved_artifact,
            "step": 2,
            "review_item": "story_understanding",
            "decision_id": state["pending_decisions"][0]["decision_id"],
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
