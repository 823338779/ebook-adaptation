"""Mutation-tested Stage-9 validation over immutable Stage-7 semantic claims."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent / "stage-09-green-fixture" / "adaptation-package"
BOARD = ROOT / "08-storyboard" / "shards" / "STORYBOARD-SHARD-001"
CORE = {"shot_id", "scene_id", "duration_seconds", "visual", "performance", "dialogue_audio", "entity_ids", "end_state"}
DERIVED = {
    "shot_id", "arc_id", "scene_id", "scene_order", "shot_order", "beat_ids",
    "source_atom_ids", "adaptation_atom_ids", "raw_anchor_refs", "claim_ids",
    "semantic_realization", "state_preserving_transformations", "framing",
    "dialogue_block_id", "start_state", "end_state", "style_entity_ids",
    "costume_entity_ids", "camera", "camera_justification", "transition",
    "transition_justification", "music", "music_justification", "risk", "fallback",
}
CLAIM = {
    "claim_id", "scene_id", "source_atom_ids", "adaptation_atom_ids", "raw_anchor_refs",
    "actors", "recipients", "target", "action_predicate", "action_type",
    "predicate_evidence", "action_count", "state_preserving_transformations", "ai_risk_features",
}
SEMANTIC = {"actors", "recipients", "target", "action_predicate"}
FALLBACK = {
    "fallback_type", "basis_claim_ids", "semantic_realization",
    "state_preserving_transformations", "entity_ids", "end_state",
}
HIGH_RISK_FEATURES = {"environmental_motion", "complex_motion", "multi_actor_coordination"}
SHOT_SIZES = {"extreme-wide", "wide", "full", "medium", "medium-close", "close", "insert", "two-person"}
COMPOSITIONS = {"single-subject", "actor-recipient", "dialogue-pause", "environment-target"}
FALLBACK_TYPES = {"reaction", "insert", "static_light_motion", "shot_split"}
DIGEST_PATH = "08-storyboard/shards/STORYBOARD-SHARD-001/arc-master-digest.json"
DECISION_ID_PATTERN = re.compile(r"^DEC-[0-9]{3}[A-Z]?(?:-[A-Z0-9]+)*$")

sys.path.insert(0, str(Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"))
from compile_shot_prompts import compile_shot_prompt


def fail(message):
    raise AssertionError(message)


def obj(path):
    value = json.loads(path.read_text(encoding="utf8"))
    if not isinstance(value, dict):
        fail(f"object required: {path}")
    return value


def rows(path):
    value = [json.loads(line) for line in path.read_text(encoding="utf8").splitlines() if line.strip()]
    if not all(isinstance(item, dict) for item in value):
        fail(f"object rows required: {path}")
    return value


def jsonl_hash(items):
    payload = "\n".join(json.dumps(item, separators=(",", ":")) for item in items) + "\n"
    return hashlib.sha256(payload.encode("utf8")).hexdigest()


def json_hash(item):
    payload = json.dumps(item, separators=(",", ":")) + "\n"
    return hashlib.sha256(payload.encode("utf8")).hexdigest()


def canonical_sha256(value):
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf8")
    return hashlib.sha256(payload).hexdigest()


def validated_decision_index(state):
    records = state.get("pending_decisions")
    if not isinstance(records, list):
        fail("decision_id guard: malformed pending_decisions registry")
    decisions = {}
    for position, record in enumerate(records):
        if not isinstance(record, dict):
            fail(f"decision_id guard: malformed decision record at index {position}")
        if "decision_id" not in record or record.get("decision_id") in {None, ""}:
            fail(f"decision_id guard: missing decision_id at index {position}")
        decision_id = record.get("decision_id")
        if not isinstance(decision_id, str) or DECISION_ID_PATTERN.fullmatch(decision_id) is None:
            fail(f"decision_id guard: malformed decision_id {decision_id}")
        if decision_id in decisions:
            fail(f"duplicate decision_id guard: {decision_id}")
        decisions[decision_id] = record
    return decisions


def build_arc_master_digest(shots, derived_rows, prompts, arc_id, arcs):
    arc_order = arcs.index(arc_id) + 1
    shot_entries = [
        {"order": index, "shot_id": shot["shot_id"], "authored_row_sha256": canonical_sha256(shot)}
        for index, shot in enumerate(shots, 1)
    ]
    payload = {
        "arc_id": arc_id,
        "arc_order": arc_order,
        "predecessor_arc_id": arcs[arc_order - 2] if arc_order > 1 else None,
        "successor_arc_id": arcs[arc_order] if arc_order < len(arcs) else None,
        "ordered_shot_ids": [shot["shot_id"] for shot in shots],
        "shots": shot_entries,
        "derived_rows_sha256": canonical_sha256(derived_rows),
        "prompt_rows_sha256": canonical_sha256(prompts),
    }
    return {
        "schema_version": 1,
        "shard_id": f"STORYBOARD-SHARD-{arc_order:03d}",
        **payload,
        "aggregate_sha256": canonical_sha256(payload),
    }


def digest_identity(digest_file_hash):
    return {"path": DIGEST_PATH, "sha256": digest_file_hash, "decision_id": "DEC-009-ARC-001"}


def validate_arc_digest_approval(digest_file_hash, state, decisions, package, manifest, qc, require_approved=False):
    identity = digest_identity(digest_file_hash)
    manifest_lock = manifest.get("arc_master_digest", {})
    qc_lock = qc.get("arc_master_digest", {})
    stage9 = state.get("stages", {}).get("stage_09", {})
    package_lock = next((item for item in package.get("artifacts", []) if item.get("path") == DIGEST_PATH), {})
    if manifest_lock != {**identity, "approval_status": "approved" if require_approved else "pending"} or qc_lock != {**identity, "approval_status": "approved" if require_approved else "pending"}:
        fail("arc master digest manifest/QC identity mismatch")
    review_entries = [item for item in stage9.get("review_artifacts", []) if isinstance(item, dict) and item.get("path") == DIGEST_PATH]
    def digest_ledger_entries(items):
        return [item for item in items if item == DIGEST_PATH or isinstance(item, dict) and item.get("path") == DIGEST_PATH]

    local_approved = digest_ledger_entries(stage9.get("approved_artifacts", []))
    global_approved = digest_ledger_entries(state.get("approved_artifacts", []))
    if review_entries != [identity]:
        fail("arc master digest workflow review identity mismatch")
    if package_lock.get("sha256") != digest_file_hash or package_lock.get("review_decision_id") != identity["decision_id"]:
        fail("arc master digest package identity mismatch")
    decision = decisions.get(identity["decision_id"], {})
    if not require_approved:
        if stage9.get("status") != "needs_review" or decision.get("status") != "pending" or decision.get("resolution") is not None or local_approved or global_approved:
            fail("approval state coherence guard: pending arc digest is advertised as approved")
        if package_lock.get("validation") != "needs_review" or package_lock.get("approved_by") is not None:
            fail("pending arc digest must remain unapproved")
        return
    if stage9.get("status") != "approved":
        fail("approval state coherence guard: approved arc digest has non-approved stage status")
    resolution = decision.get("resolution") if isinstance(decision.get("resolution"), dict) else {}
    approved = resolution.get("approved_artifacts", [])
    decision_lock = next((item for item in approved if item.get("path") == DIGEST_PATH), {})
    if decision.get("status") != "approved" or resolution.get("outcome") != "approved" or decision_lock != {"path": DIGEST_PATH, "sha256": digest_file_hash}:
        fail("immutable storyboard approval identity mismatch")
    if local_approved != [identity] or global_approved != [identity]:
        fail("approval state coherence guard: approved arc digest evidence is incomplete or contradictory")
    if package_lock.get("validation") != "approved" or package_lock.get("approved_by") != identity["decision_id"]:
        fail("approved arc digest package evidence mismatch")


def approve_arc_digest_state(digest_file_hash, state, package, manifest, qc):
    identity = digest_identity(digest_file_hash)
    approved_state, approved_package, approved_manifest, approved_qc = map(copy.deepcopy, (state, package, manifest, qc))
    decision = validated_decision_index(approved_state)[identity["decision_id"]]
    decision["status"] = "approved"
    decision["resolution"] = {"outcome": "approved", "approved_artifacts": [{"path": DIGEST_PATH, "sha256": digest_file_hash}], "note": "Synthetic Stage-9 approval evidence for transition validation."}
    approved_state["stages"]["stage_09"]["status"] = "approved"
    approved_state["stages"]["stage_09"]["approved_artifacts"] = [identity]
    approved_state["approved_artifacts"].append(identity)
    package_lock = next(item for item in approved_package["artifacts"] if item.get("path") == DIGEST_PATH)
    package_lock.update({"validation": "approved", "approved_by": identity["decision_id"]})
    approved_manifest["arc_master_digest"]["approval_status"] = "approved"
    approved_qc["arc_master_digest"]["approval_status"] = "approved"
    return approved_state, approved_package, approved_manifest, approved_qc


def gate(state, decisions, manifest, qc, scenes, arcs):
    arc_id = state.get("current_arc_id")
    if state.get("current_stage") != 9 or arc_id not in arcs:
        fail("Stage 9 must name one known current arc")
    if state.get("stages", {}).get("stage_08", {}).get("status") != "approved":
        fail("Stage 9 requires approved Stage 8")
    if decisions.get("DEC-008B-001", {}).get("status") != "approved":
        fail("Stage 9 requires second Stage-8 approval")
    prior = arcs.index(arc_id) - 1
    if prior >= 0 and decisions.get(f"DEC-009-{arcs[prior]}", {}).get("status") != "approved":
        fail("prior arc approval required before transition")
    if decisions.get(f"DEC-009-{arc_id}", {}).get("status") != "pending":
        fail("current arc must stop pending review")
    expected = [scene_id for scene_id, scene in scenes.items() if scene["arc_id"] == arc_id]
    if manifest.get("arc_id") != arc_id or manifest.get("scene_ids") != expected or qc.get("arc_id") != arc_id:
        fail("wrong arc manifest")
    if qc.get("status") != "needs_review" or qc.get("next_arc_permitted") is not False:
        fail("one arc must stop for human review")


def entity_context(registry, cards):
    by_proposed = {card["identity"]["proposed_id"]: card for card in cards}
    result = {}
    for entity in registry["entities"]:
        card = by_proposed.get(entity["proposed_id"])
        if not card or entity.get("stable_status") != "locked":
            fail("locked entity has no approved card")
        result[entity["entity_id"]] = {
            "canonical_description": card["canonical_description"],
            "negative_prompt": card["negative_prompt"],
        }
    return result


def semantic_relation(claim):
    return {key: claim[key] for key in ("actors", "recipients", "target", "action_predicate")}


def render_visual(claim, framing):
    actors = " and ".join(claim["actors"])
    parts = [f'{framing["shot_size"]} view of {actors}']
    if claim["recipients"]:
        parts.append(f'recipient {" and ".join(claim["recipients"])}')
    if claim["target"]:
        parts.append(f'target {claim["target"]}')
    parts.append(f'composition {framing["composition"]}')
    return "; ".join(parts)


def validate_arc2_atomic_phase(claims_rows):
    """Positive phase proof: compound ARC-002 source events become separate one-action shots."""
    required_pairs = [("ATOM-SRC-0007", "trigger"), ("ATOM-SRC-0007", "event"), ("ATOM-SRC-0010", "trigger"), ("ATOM-SRC-0010", "event")]
    by_pair = {(claim.get("predicate_evidence", {}).get("atom_id"), claim.get("predicate_evidence", {}).get("field")): claim for claim in claims_rows}
    if any(pair not in by_pair for pair in required_pairs):
        fail("ARC-002 compound relations lack atomic claim coverage")
    phase_claims = [by_pair[pair] for pair in required_pairs]
    phase = [
        {"shot_id": f"ARC2-PHASE-{index:03d}", "claim_id": claim["claim_id"], "performance": claim["action_predicate"]}
        for index, claim in enumerate(phase_claims, 1)
    ]
    by_id = {claim["claim_id"]: claim for claim in claims_rows}
    if len({row["shot_id"] for row in phase}) != 4 or any(by_id[row["claim_id"]].get("action_count") != 1 or row["performance"] != by_id[row["claim_id"]]["action_predicate"] for row in phase):
        fail("ARC-002 atomic shot phase does not preserve one main action per shot")
    pairs = [(by_id[row["claim_id"]]["predicate_evidence"]["atom_id"], by_id[row["claim_id"]]["predicate_evidence"]["field"]) for row in phase]
    if pairs != required_pairs:
        fail("ARC-002 compound relations are not split into ordered atomic shots")


def validate_embedded_stage7():
    """Run the authoritative Stage-7 validator against Stage-9's embedded upstream package."""
    validator_path = Path(__file__).parent / "validate_stage_07.py"
    spec = importlib.util.spec_from_file_location("stage7_cross_stage_validator", validator_path)
    if spec is None or spec.loader is None:
        fail("cannot load authoritative Stage-7 validator")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.ROOT = ROOT.parent
    module.PKG = ROOT
    module.SCREENPLAY = ROOT / "06-screenplay"
    module.SOURCE = ROOT.parent / "sources" / "synthetic-beacon-ledger.md"

    screenplay = module.SCREENPLAY
    scenes = module.rows(screenplay / "scenes.jsonl")
    dialogue = module.rows(screenplay / "dialogue-provenance.jsonl")
    claims = module.rows(screenplay / "approved-action-claims.jsonl")
    claim_hash = hashlib.sha256((screenplay / "approved-action-claims.jsonl").read_bytes()).hexdigest()
    continuity = module.obj(screenplay / "scene-continuity.json")
    state = module.obj(ROOT / "workflow-state.json")
    stage7_projection = copy.deepcopy(state)
    stage7_projection["current_stage"] = 8
    stage7_projection["current_arc_id"] = None
    source_atoms = module.rows(ROOT / "03-story-atoms" / "story-atoms.jsonl")
    dialogue_registry = module.obj(ROOT / "03-story-atoms" / "verbatim-dialogue-spans.json")
    beats = module.rows(ROOT / "05-story-foundation" / "adaptation-beats.jsonl")
    adaptations = module.rows(ROOT / "05-story-foundation" / "adaptation-atoms.jsonl")
    arcs = module.obj(ROOT / "04-story-graph" / "story-arcs.json")["arcs"]
    package = module.obj(ROOT / "package-manifest.json")
    foundation_qc = module.obj(ROOT / "05-story-foundation" / "foundation-qc.json")
    screenplay_qc = module.obj(screenplay / "screenplay-qc.json")
    manifests = [module.obj(screenplay / "shards" / f"SCREENPLAY-SHARD-{index:03d}" / "manifest.json") for index in range(1, 3)]
    docs = [(screenplay / "shards" / manifest["shard_id"] / "screenplay.md").read_text(encoding="utf-8") for manifest in manifests]
    module.validate_fixture(scenes, dialogue, claims, claim_hash, continuity, manifests, docs, stage7_projection, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc)
    return claim_hash


def validate_approval_chain(claims_rows, screenplay_qc, package, state, decisions, stage7_shards):
    approved_hash = jsonl_hash(claims_rows)
    lock = screenplay_qc.get("approved_action_claims", {})
    decision = decisions.get("DEC-007-001", {})
    resolution = decision.get("resolution") if isinstance(decision.get("resolution"), dict) else {}
    decision_artifacts = resolution.get("approved_artifacts", [])
    decision_claim = next((item for item in decision_artifacts if item.get("path") == "06-screenplay/approved-action-claims.jsonl"), {})
    if decision.get("status") != "approved" or resolution.get("outcome") != "approved" or decision_claim.get("sha256") != approved_hash:
        fail("approval identity guard: claim bytes differ from DEC-007 approval")

    stage_artifacts = state.get("stages", {}).get("stage_07", {}).get("approved_artifacts", [])
    global_artifacts = state.get("approved_artifacts", [])
    state_claim = next((item for item in stage_artifacts if isinstance(item, dict) and item.get("path") == lock.get("path")), {})
    global_claim = next((item for item in global_artifacts if isinstance(item, dict) and item.get("path") == lock.get("path")), {})
    package_claim = next((item for item in package.get("artifacts", []) if item.get("stage") == 7 and item.get("path") == lock.get("path")), {})
    if lock != {"path": "06-screenplay/approved-action-claims.jsonl", "sha256": approved_hash, "decision_id": "DEC-007-001"}:
        fail("approved claim QC lock mismatch")
    for item in (state_claim, global_claim):
        if item.get("sha256") != approved_hash or item.get("decision_id") != "DEC-007-001":
            fail("approved claim workflow lock mismatch")
    if package_claim.get("sha256") != approved_hash or package_claim.get("approved_by") != "DEC-007-001" or package_claim.get("validation") != "approved":
        fail("approved claim package lock mismatch")

    qc_hash = json_hash(screenplay_qc)
    decision_qc = next((item for item in decision_artifacts if item.get("path") == "06-screenplay/screenplay-qc.json"), {})
    state_qc = next((item for item in stage_artifacts if isinstance(item, dict) and item.get("path") == "06-screenplay/screenplay-qc.json"), {})
    global_qc = next((item for item in global_artifacts if isinstance(item, dict) and item.get("path") == "06-screenplay/screenplay-qc.json"), {})
    package_qc = next((item for item in package.get("artifacts", []) if item.get("stage") == 7 and item.get("path") == "06-screenplay/screenplay-qc.json"), {})
    if any(item.get("sha256") != qc_hash for item in (decision_qc, state_qc, global_qc, package_qc)):
        fail("screenplay QC approval chain mismatch")

    if len(stage7_shards) != 2:
        fail("two screenplay shard locks required")
    claim_ids = {claim["claim_id"] for claim in claims_rows}
    shard_claim_ids = []
    for shard in stage7_shards:
        shard_lock = shard.get("approved_action_claims", {})
        if shard_lock != {"path": "../../approved-action-claims.jsonl", "sha256": approved_hash, "decision_id": "DEC-007-001"}:
            fail("screenplay shard claim lock mismatch")
        if "../../approved-action-claims.jsonl" not in shard.get("files", []):
            fail("screenplay shard omits approved claim ledger")
        shard_claim_ids.extend(shard.get("approved_action_claim_ids", []))
    if len(shard_claim_ids) != len(set(shard_claim_ids)) or set(shard_claim_ids) != claim_ids:
        fail("screenplay shard claim partition mismatch")
    return approved_hash


def validate(shots, derived_rows, claims_rows, continuity, prompts, appearances, qc, manifest,
             state, scenes, arcs, registry, cards, backfill, dialogue, atoms, project,
             screenplay_qc, package, stage7_shards, stage9_claim_outputs, arc_digest, arc_digest_file_hash):
    decisions = validated_decision_index(state)
    gate(state, decisions, manifest, qc, scenes, arcs)
    validate_approval_chain(claims_rows, screenplay_qc, package, state, decisions, stage7_shards)
    validate_arc_digest_approval(arc_digest_file_hash, state, decisions, package, manifest, qc)
    if stage9_claim_outputs or any("claim" in name.lower() for name in manifest.get("files", [])) or any(
        item.get("stage") == 9 and "claim" in item.get("path", "").lower() for item in package.get("artifacts", [])
    ):
        fail("Stage 9 must not output claims")

    required = {
        "stage_08_second_approval", "one_arc_only", "eight_core_fields", "source_locked",
        "approved_entities_only", "continuity_valid", "prompt_layers_separated",
        "high_risk_fallbacks_present", "arc_master_digest_valid", "approval_state_coherent",
    }
    if set(qc.get("validation", {})) != required or not all(qc["validation"].values()):
        fail("Stage 9 QC is incomplete")

    current = state["current_arc_id"]
    expected_scenes = [scene_id for scene_id, scene in scenes.items() if scene["arc_id"] == current]
    if [item["scene_id"] for item in shots] != sorted(item["scene_id"] for item in shots) or set(item["scene_id"] for item in shots) != set(expected_scenes):
        fail("shots must cover only current arc")
    if [item["shot_id"] for item in shots] != manifest.get("shot_ids") or [item["shot_id"] for item in derived_rows] != manifest.get("shot_ids"):
        fail("shot and derived order mismatch")

    entities = entity_context(registry, cards)
    entity_names = {entity["name"]: entity["entity_id"] for entity in registry["entities"]}
    dialogue_by_id = {item["dialogue_block_id"]: item for item in dialogue}
    claims_by = {claim["claim_id"]: claim for claim in claims_rows}
    prior_end = None
    for index, (shot, derived) in enumerate(zip(shots, derived_rows), 1):
        if set(shot) != CORE:
            fail("shot row must contain exactly eight core fields")
        if set(derived) != DERIVED:
            fail("derived record is incomplete or contains authored-row leakage")
        scene = scenes.get(shot["scene_id"])
        if not scene or derived.get("scene_id") != shot["scene_id"] or derived.get("arc_id") != current:
            fail("derived owning scene or arc mismatch")
        if derived.get("scene_order") != scene["order"] or derived.get("shot_order") != index:
            fail("derived shot order mismatch")
        if derived.get("beat_ids") != scene["beat_ids"] or len(derived.get("claim_ids", [])) != 1:
            fail("one approved atomic claim is required per shot")

        claim = claims_by.get(derived["claim_ids"][0])
        if not claim or set(claim) != CLAIM or claim["scene_id"] != shot["scene_id"]:
            fail("claim relation is not owned by its scene")
        if not set(claim["adaptation_atom_ids"]) <= set(scene["adaptation_atom_ids"]) or not set(claim["raw_anchor_refs"]) <= set(scene["raw_anchor_refs"]):
            fail("claim source relation is invalid")
        atom_anchor_refs = {
            f'{anchor["segment_id"]}:1'
            for atom_id in claim["source_atom_ids"]
            for anchor in atoms.get(atom_id, {}).get("raw_anchors", [])
        }
        if not claim["source_atom_ids"] or any(atom_id not in atoms for atom_id in claim["source_atom_ids"]) or not set(claim["raw_anchor_refs"]) <= atom_anchor_refs:
            fail("claim atom-anchor relation is invalid")
        if derived["source_atom_ids"] != claim["source_atom_ids"] or derived["adaptation_atom_ids"] != claim["adaptation_atom_ids"] or derived["raw_anchor_refs"] != claim["raw_anchor_refs"]:
            fail("derived provenance does not equal approved claim")
        if claim.get("action_count") != 1 or set(claim.get("predicate_evidence", {})) != {"atom_id", "relation_id", "field"}:
            fail("claim is not an approved atomic predicate")
        if set(derived.get("semantic_realization", {})) != SEMANTIC or derived["semantic_realization"] != semantic_relation(claim):
            fail("semantic realization differs from approved claim relation")
        selected_transforms = derived.get("state_preserving_transformations", [])
        if not selected_transforms or not set(selected_transforms) <= set(claim["state_preserving_transformations"]):
            fail("state-preserving transformation is not approved")
        framing = derived.get("framing", {})
        if set(framing) != {"shot_size", "composition"} or framing.get("shot_size") not in SHOT_SIZES or framing.get("composition") not in COMPOSITIONS:
            fail("Stage-9 framing is incomplete")
        if shot["visual"] != render_visual(claim, framing) or shot["performance"] != claim["action_predicate"]:
            fail("visual/performance realization differs from claim semantics")

        block_id = derived.get("dialogue_block_id")
        if block_id is None:
            if shot["dialogue_audio"] not in {None, scene["sound"]}:
                fail("new dialogue or audio is not approved")
        else:
            block = dialogue_by_id.get(block_id)
            if not block or block["scene_id"] != shot["scene_id"] or block_id not in scene["dialogue_block_ids"] or shot["dialogue_audio"] != f'{block["speaker"]}: {block["text"]}':
                fail("dialogue block is not aligned to its scene")

        allowed = set(backfill["entities_by_scene"].get(shot["scene_id"], []))
        for entity_id in shot["entity_ids"]:
            if entity_id not in entities:
                fail("unknown or provisional entity")
            if entity_id not in allowed:
                fail("entity missing Stage-8 scene backfill")
        relation_entity_ids = {
            entity_names[name]
            for name in claim["actors"] + claim["recipients"] + ([claim["target"]] if claim["target"] else [])
            if name in entity_names
        }
        if not relation_entity_ids <= set(shot["entity_ids"]):
            fail("claim actor-recipient-target relation is missing from shot")
        for entity_id in derived["style_entity_ids"] + derived["costume_entity_ids"]:
            if entity_id not in entities:
                fail("style or costume reference is unknown")

        for value, key, default in (
            (derived["camera"], "camera_justification", "fixed"),
            (derived["transition"], "transition_justification", "cut"),
            (derived["music"], "music_justification", "unchanged"),
        ):
            if value == default and derived[key] not in {None, ""}:
                fail("default override justification must be empty")
            if value != default and (not isinstance(derived[key], str) or len(derived[key].strip()) < 8):
                fail(f"{key.removesuffix('_justification')} override lacks justification")

        risk_features = set(claim["ai_risk_features"])
        expected_risk = "high" if risk_features & HIGH_RISK_FEATURES else (
            "medium" if risk_features or len(relation_entity_ids & {key for key in entities if key.startswith("CHAR-")}) > 1 or block_id else "low"
        )
        if derived.get("risk") != expected_risk:
            fail("risk is not derived from approved ai_risk_features")
        if expected_risk == "low":
            if derived.get("fallback") is not None:
                fail("low-risk shot must not invent a fallback")
        else:
            fallback = derived.get("fallback")
            if not isinstance(fallback, dict) or set(fallback) != FALLBACK:
                fail("medium/high-risk shot lacks structured fallback")
            if fallback["fallback_type"] not in FALLBACK_TYPES or fallback["basis_claim_ids"] != derived["claim_ids"]:
                fail("fallback claim basis is invalid")
            if fallback["semantic_realization"] != semantic_relation(claim):
                fail("fallback semantic relation differs from approved claim")
            if not fallback["state_preserving_transformations"] or not set(fallback["state_preserving_transformations"]) <= set(claim["state_preserving_transformations"]):
                fail("fallback transformation is not approved")
            if not relation_entity_ids <= set(fallback["entity_ids"]) or not set(fallback["entity_ids"]) <= set(shot["entity_ids"]) or fallback["end_state"] != derived["end_state"]:
                fail("fallback does not preserve entities or end state")

        if derived.get("start_state") not in (scene["start_state"], scene["end_state"]) or derived.get("end_state") not in (scene["start_state"], scene["end_state"]):
            fail("derived state is not screenplay-derived")
        if index == 1 and derived.get("start_state") != scene["start_state"]:
            fail("first shot does not inherit scene start state")
        if prior_end is not None and derived.get("start_state") != prior_end:
            fail("derived shot continuity is fabricated")
        prior_end = derived.get("end_state")
        last_of_scene = index == len(shots) or shots[index]["scene_id"] != shot["scene_id"]
        if last_of_scene and derived.get("end_state") != scene["end_state"]:
            fail("last shot does not reach scene end state")

    by_id = {item["shot_id"]: item for item in shots}
    if set(appearances) != {"by_shot", "by_entity"}:
        fail("appearance map shape")
    for shot_id, entity_ids in appearances["by_shot"].items():
        if shot_id not in by_id or entity_ids != by_id[shot_id]["entity_ids"]:
            fail("appearance map missing shot-side reference")
        if any(shot_id not in appearances["by_entity"].get(entity_id, []) for entity_id in entity_ids):
            fail("appearance map is not bidirectional")
    for entity_id, shot_ids in appearances["by_entity"].items():
        if any(entity_id not in appearances["by_shot"].get(shot_id, []) for shot_id in shot_ids):
            fail("appearance map is not bidirectional")

    prompts_by = {prompt.get("shot_id"): prompt for prompt in prompts}
    if set(prompts_by) != set(by_id):
        fail("prompts must cover every shot")
    for shot in shots:
        prompt = prompts_by[shot["shot_id"]]
        if prompt.get("static", "").find(prompt.get("dynamic", "")) >= 0:
            fail("prompt layer contamination")
        expected = compile_shot_prompt(shot, scenes[shot["scene_id"]], entities, project)
        if set(prompt) != {"shot_id", *expected}:
            fail("prompt layers or language are missing")
        if any(prompt[key] != expected[key] for key in expected):
            fail("compiler artifact mismatch")

    codes = continuity.get("timecodes", [])
    previous = 0
    if [item.get("shot_id") for item in codes] != list(by_id):
        fail("timecode order mismatch")
    for code, shot in zip(codes, shots):
        if code.get("start_seconds") != previous or code.get("end_seconds") != previous + shot["duration_seconds"]:
            fail("timecode or duration continuity failure")
        previous = code["end_seconds"]
    handoffs = continuity.get("handoffs", [])
    if len(handoffs) != len(shots) - 1:
        fail("missing start-end continuity handoff")
    for index, handoff in enumerate(handoffs):
        if handoff.get("from_shot") != shots[index]["shot_id"] or handoff.get("to_shot") != shots[index + 1]["shot_id"] or handoff.get("end_state") != derived_rows[index]["end_state"] or handoff.get("start_state") != derived_rows[index + 1]["start_state"]:
            fail("screenplay-derived handoff mismatch")
    expected_digest = build_arc_master_digest(shots, derived_rows, prompts, state["current_arc_id"], arcs)
    if arc_digest != expected_digest or arc_digest_file_hash != json_hash(arc_digest):
        fail("arc master digest content or aggregate mismatch")


def expect(name, needle, function):
    try:
        function()
    except AssertionError as error:
        if needle not in str(error):
            fail(f"{name}: expected {needle!r}, got {error}")
        return
    fail(f"{name} unexpectedly passed")


def main():
    shots = rows(BOARD / "shots.jsonl")
    derived = rows(BOARD / "shot-derived.jsonl")
    claims = rows(ROOT / "06-screenplay" / "approved-action-claims.jsonl")
    prompts = rows(BOARD / "shot-prompts.jsonl")
    arc_digest = obj(BOARD / "arc-master-digest.json")
    arc_digest_file_hash = hashlib.sha256((BOARD / "arc-master-digest.json").read_bytes()).hexdigest()
    dialogue = rows(ROOT / "06-screenplay" / "dialogue-provenance.jsonl")
    continuity, appearances, qc, manifest = (obj(BOARD / name) for name in ("shot-continuity.json", "entity-shot-appearance.json", "storyboard-qc.json", "manifest.json"))
    state = obj(ROOT / "workflow-state.json")
    registry = obj(ROOT / "07-entity-assets" / "entity-registry.json")
    backfill = obj(ROOT / "07-entity-assets" / "scene-entity-backfill.json")
    project = obj(ROOT / "project-config.json")
    screenplay_qc = obj(ROOT / "06-screenplay" / "screenplay-qc.json")
    package = obj(ROOT / "package-manifest.json")
    stage7_shards = [obj(path) for path in sorted((ROOT / "06-screenplay" / "shards").glob("SCREENPLAY-SHARD-*/manifest.json"))]
    scenes = {item["scene_id"]: item for item in rows(ROOT / "06-screenplay" / "scenes.jsonl")}
    arcs = [item["arc_id"] for item in obj(ROOT / "04-story-graph" / "story-arcs.json")["arcs"]]
    cards = rows(ROOT / "07-entity-assets" / "entity-cards.jsonl")
    atoms = {item["atom_id"]: item for item in rows(ROOT / "03-story-atoms" / "story-atoms.jsonl")}
    stage9_claim_outputs = [str(path) for path in BOARD.rglob("*claim*")]
    if validate_embedded_stage7() != jsonl_hash(claims):
        fail("cross-stage Stage-7 validator hash differs from Stage-9 claim bytes")
    validate_arc2_atomic_phase(claims)
    args = [derived, claims, continuity, prompts, appearances, qc, manifest, state, scenes, arcs, registry, cards, backfill, dialogue, atoms, project, screenplay_qc, package, stage7_shards, stage9_claim_outputs, arc_digest, arc_digest_file_hash]
    validate(shots, *args)

    approved_state, approved_package, approved_manifest, approved_qc = approve_arc_digest_state(arc_digest_file_hash, state, package, manifest, qc)
    approved_decisions = validated_decision_index(approved_state)
    validate_arc_digest_approval(arc_digest_file_hash, approved_state, approved_decisions, approved_package, approved_manifest, approved_qc, require_approved=True)

    pending_global_approval = copy.deepcopy(state)
    pending_global_approval["approved_artifacts"].append(digest_identity(arc_digest_file_hash))
    expect("pending global approved-artifact injection", "approval state coherence guard", lambda: validate_arc_digest_approval(arc_digest_file_hash, pending_global_approval, validated_decision_index(pending_global_approval), package, manifest, qc))

    pending_local_approval = copy.deepcopy(state)
    pending_local_approval["stages"]["stage_09"]["approved_artifacts"].append(digest_identity(arc_digest_file_hash))
    expect("pending Stage-9 approved-artifact injection", "approval state coherence guard", lambda: validate_arc_digest_approval(arc_digest_file_hash, pending_local_approval, validated_decision_index(pending_local_approval), package, manifest, qc))

    pending_with_approved_status = copy.deepcopy(state)
    pending_with_approved_status["stages"]["stage_09"]["status"] = "approved"
    expect("pending decision with approved stage status", "approval state coherence guard", lambda: validate_arc_digest_approval(arc_digest_file_hash, pending_with_approved_status, validated_decision_index(pending_with_approved_status), package, manifest, qc))

    approved_with_review_status = copy.deepcopy(approved_state)
    approved_with_review_status["stages"]["stage_09"]["status"] = "needs_review"
    expect("approved evidence with needs-review stage status", "approval state coherence guard", lambda: validate_arc_digest_approval(arc_digest_file_hash, approved_with_review_status, validated_decision_index(approved_with_review_status), approved_package, approved_manifest, approved_qc, require_approved=True))

    pending_global_string = copy.deepcopy(state)
    pending_global_string["approved_artifacts"].append(DIGEST_PATH)
    expect("pending global string approved-artifact injection", "approval state coherence guard", lambda: validate_arc_digest_approval(arc_digest_file_hash, pending_global_string, validated_decision_index(pending_global_string), package, manifest, qc))

    pending_local_string = copy.deepcopy(state)
    pending_local_string["stages"]["stage_09"]["approved_artifacts"].append(DIGEST_PATH)
    expect("pending Stage-9 string approved-artifact injection", "approval state coherence guard", lambda: validate_arc_digest_approval(arc_digest_file_hash, pending_local_string, validated_decision_index(pending_local_string), package, manifest, qc))

    approved_global_string_duplicate = copy.deepcopy(approved_state)
    approved_global_string_duplicate["approved_artifacts"].append(DIGEST_PATH)
    expect("approved global string duplicate", "approval state coherence guard", lambda: validate_arc_digest_approval(arc_digest_file_hash, approved_global_string_duplicate, validated_decision_index(approved_global_string_duplicate), approved_package, approved_manifest, approved_qc, require_approved=True))

    approved_local_string_duplicate = copy.deepcopy(approved_state)
    approved_local_string_duplicate["stages"]["stage_09"]["approved_artifacts"].append(DIGEST_PATH)
    expect("approved Stage-9 string duplicate", "approval state coherence guard", lambda: validate_arc_digest_approval(arc_digest_file_hash, approved_local_string_duplicate, validated_decision_index(approved_local_string_duplicate), approved_package, approved_manifest, approved_qc, require_approved=True))

    rewritten_shots = copy.deepcopy(shots); rewritten_shots[0]["visual"] = "wide view of council; target secret revelation; composition environment-target"
    rewritten_digest = build_arc_master_digest(rewritten_shots, derived, prompts, "ARC-001", arcs); rewritten_hash = json_hash(rewritten_digest)
    forged_state, forged_package, forged_manifest, forged_qc = map(copy.deepcopy, (approved_state, approved_package, approved_manifest, approved_qc))
    replacement = digest_identity(rewritten_hash)
    for collection in (forged_state["stages"]["stage_09"]["review_artifacts"], forged_state["stages"]["stage_09"]["approved_artifacts"], forged_state["approved_artifacts"]):
        item = next(entry for entry in collection if isinstance(entry, dict) and entry.get("path") == DIGEST_PATH)
        item.update(replacement)
    package_digest = next(item for item in forged_package["artifacts"] if item.get("path") == DIGEST_PATH); package_digest["sha256"] = rewritten_hash
    forged_manifest["arc_master_digest"]["sha256"] = rewritten_hash; forged_qc["arc_master_digest"]["sha256"] = rewritten_hash
    expect("coordinated storyboard rewrite with unchanged DEC", "immutable storyboard approval identity", lambda: validate_arc_digest_approval(rewritten_hash, forged_state, validated_decision_index(forged_state), forged_package, forged_manifest, forged_qc, require_approved=True))

    bad = copy.deepcopy(state); bad["stages"]["stage_08"]["status"] = "needs_review"
    expect("unapproved Stage 8", "requires approved Stage 8", lambda: validate(shots, derived, claims, continuity, prompts, appearances, qc, manifest, bad, scenes, arcs, registry, cards, backfill, dialogue, atoms, project, screenplay_qc, package, stage7_shards, stage9_claim_outputs, arc_digest, arc_digest_file_hash))

    s2 = copy.deepcopy(state); s2["current_arc_id"] = "ARC-002"; next(item for item in s2["pending_decisions"] if item["decision_id"] == "DEC-009-ARC-001")["status"] = "approved"; s2["pending_decisions"].append({"decision_id": "DEC-009-ARC-002", "status": "pending"})
    m2 = {"arc_id": "ARC-002", "scene_ids": ["SCENE-0003", "SCENE-0004", "SCENE-0005"]}; q2 = {"arc_id": "ARC-002", "status": "needs_review", "next_arc_permitted": False}; gate(s2, validated_decision_index(s2), m2, q2, scenes, arcs)
    next(item for item in s2["pending_decisions"] if item["decision_id"] == "DEC-009-ARC-001")["status"] = "pending"
    try:
        gate(s2, validated_decision_index(s2), m2, q2, scenes, arcs)
    except AssertionError as error:
        if "prior arc approval" not in str(error):
            raise
    else:
        fail("prior pending transition unexpectedly passed")

    def duplicate_decision_arc_bypass():
        attack = copy.deepcopy(state)
        shadow = copy.deepcopy(next(item for item in attack["pending_decisions"] if item["decision_id"] == "DEC-009-ARC-001"))
        shadow["status"] = "approved"
        attack["pending_decisions"].append(shadow)
        attack["pending_decisions"].append({"decision_id": "DEC-009-ARC-002", "status": "pending"})
        attack_decisions = validated_decision_index(attack)
        validate_arc_digest_approval(arc_digest_file_hash, attack, attack_decisions, package, manifest, qc)
        attack["current_arc_id"] = "ARC-002"
        gate(attack, attack_decisions, m2, q2, scenes, arcs)

    expect("duplicate decision pending-to-next-arc bypass", "duplicate decision_id guard", duplicate_decision_arc_bypass)

    bad = copy.deepcopy(shots); bad[0]["dialogue_audio"] = "Lio: A new confession."
    expect("new dialogue", "new dialogue", lambda: validate(bad, *args))
    bad = copy.deepcopy(shots); bad[0]["dialogue_audio"] = "Lio: I will search the relay before sunset."; bad_derived = copy.deepcopy(derived); bad_derived[0]["dialogue_block_id"] = "DIALOGUE-0001"
    expect("wrong-scene dialogue", "dialogue block is not aligned", lambda: validate(bad, bad_derived, *args[1:]))

    bad_claims = copy.deepcopy(claims); bad_claims[0]["actors"] = ["Lio"]; bad_claims[0]["target"] = "fuel ledger"; bad_claims[0]["action_predicate"] = "Lio declares the fuel ledger cursed."
    expect("unsynchronized forged claim", "approval identity guard", lambda: validate(shots, derived, bad_claims, *args[2:]))

    forged_hash = jsonl_hash(bad_claims)
    forged_shots = copy.deepcopy(shots); forged_shots[0]["performance"] = "Lio declares the fuel ledger cursed."; forged_shots[0]["visual"] = "wide view of Lio; target fuel ledger; composition environment-target"; forged_shots[0]["entity_ids"] = ["CHAR-001", "PROP-001"]
    forged_derived = copy.deepcopy(derived); forged_derived[0]["semantic_realization"]["actors"] = ["Lio"]; forged_derived[0]["semantic_realization"]["target"] = "fuel ledger"; forged_derived[0]["semantic_realization"]["action_predicate"] = "Lio declares the fuel ledger cursed."
    forged_prompts = copy.deepcopy(prompts); forged_prompts[0] = {"shot_id": forged_shots[0]["shot_id"], **compile_shot_prompt(forged_shots[0], scenes[forged_shots[0]["scene_id"]], entity_context(registry, cards), project)}
    forged_appearances = copy.deepcopy(appearances); forged_appearances["by_shot"]["SHOT-000001"] = ["CHAR-001", "PROP-001"]; forged_appearances["by_entity"]["CHAR-001"] = ["SHOT-000001", *forged_appearances["by_entity"]["CHAR-001"]]
    forged_qc = copy.deepcopy(screenplay_qc); forged_qc["approved_action_claims"]["sha256"] = forged_hash
    forged_package = copy.deepcopy(package); next(item for item in forged_package["artifacts"] if item.get("stage") == 7 and item.get("path") == "06-screenplay/approved-action-claims.jsonl")["sha256"] = forged_hash
    forged_state = copy.deepcopy(state)
    for collection in (forged_state["stages"]["stage_07"]["approved_artifacts"], forged_state["approved_artifacts"]):
        next(item for item in collection if isinstance(item, dict) and item.get("path") == "06-screenplay/approved-action-claims.jsonl")["sha256"] = forged_hash
    forged_shards = copy.deepcopy(stage7_shards)
    for shard in forged_shards: shard["approved_action_claims"]["sha256"] = forged_hash
    expect("coordinated forgery with unchanged DEC", "approval identity guard", lambda: validate(forged_shots, forged_derived, bad_claims, continuity, forged_prompts, forged_appearances, qc, manifest, forged_state, scenes, arcs, registry, cards, backfill, dialogue, atoms, project, forged_qc, forged_package, forged_shards, stage9_claim_outputs, arc_digest, arc_digest_file_hash))

    bad_derived = copy.deepcopy(derived); bad_derived[0]["claim_ids"] = ["ACTION-CLAIM-9999"]
    expect("unapproved claim ID", "claim relation is not owned", lambda: validate(shots, bad_derived, *args[1:]))
    bad_derived = copy.deepcopy(derived); bad_derived[1]["semantic_realization"]["target"] = "fuel ledger"
    expect("semantic recombination", "semantic realization differs", lambda: validate(shots, bad_derived, *args[1:]))
    bad = copy.deepcopy(shots); bad[1]["visual"] = "close view of Nera reading the fuel ledger"
    expect("visual recombination", "visual/performance realization", lambda: validate(bad, *args))
    bad = copy.deepcopy(shots); bad[0]["performance"] = "waves at the beacon"
    expect("performance forgery", "visual/performance realization", lambda: validate(bad, *args))
    bad_derived = copy.deepcopy(derived); bad_derived[0]["framing"]["composition"] = "single-subject"
    expect("composition-only visual mismatch", "visual/performance realization", lambda: validate(shots, bad_derived, *args[1:]))
    bad_derived = copy.deepcopy(derived); bad_derived[0]["framing"]["composition"] = "single-subject"; bad_shots = copy.deepcopy(shots); bad_shots[0]["visual"] = render_visual(claims[0], bad_derived[0]["framing"])
    expect("composition prompt mismatch", "compiler artifact mismatch", lambda: validate(bad_shots, bad_derived, claims, continuity, prompts, *args[4:]))
    bad_derived = copy.deepcopy(derived); bad_derived[0]["state_preserving_transformations"] = ["invent_new_outcome"]
    expect("unapproved transformation", "transformation is not approved", lambda: validate(shots, bad_derived, *args[1:]))
    bad = copy.deepcopy(shots); bad[2]["entity_ids"] = ["CHAR-002", "PROP-003"]
    expect("missing recipient entity", "relation is missing", lambda: validate(bad, *args))
    bad = copy.deepcopy(shots); bad[0]["entity_ids"] = ["PROPOSED-PROP-999"]
    expect("provisional entity", "unknown or provisional", lambda: validate(bad, *args))
    bad_derived = copy.deepcopy(derived); bad_derived[0]["arc_id"] = "ARC-009"
    expect("forged provenance", "derived owning", lambda: validate(shots, bad_derived, *args[1:]))
    bad = copy.deepcopy(shots); bad[0]["extra"] = "bloat"
    expect("authored row bloat", "exactly eight", lambda: validate(bad, *args))
    bad = copy.deepcopy(appearances); bad["by_entity"]["CHAR-001"] = []
    expect("appearance", "not bidirectional", lambda: validate(shots, derived, claims, continuity, prompts, bad, *args[5:]))
    bad = copy.deepcopy(continuity); bad["timecodes"][1]["start_seconds"] = 7
    expect("timecode", "timecode or duration", lambda: validate(shots, derived, claims, bad, *args[3:]))
    bad_derived = copy.deepcopy(derived); bad_derived[0]["end_state"] = {"invented": "state"}; bad_derived[1]["start_state"] = {"invented": "state"}
    expect("fabricated continuity", "derived state is not screenplay-derived", lambda: validate(shots, bad_derived, *args[1:]))
    bad = copy.deepcopy(prompts); bad[0]["static"] += bad[0]["dynamic"]; bad[0]["first_frame"] = bad[0]["static"]
    expect("layer contamination", "prompt layer contamination", lambda: validate(shots, derived, claims, continuity, bad, *args[4:]))
    bad = copy.deepcopy(prompts); del bad[0]["language"]
    expect("missing prompt language", "prompt layers or language", lambda: validate(shots, derived, claims, continuity, bad, *args[4:]))
    bad = copy.deepcopy(prompts); bad[0]["negative"] = "no watermark"
    expect("compiler mismatch", "compiler artifact mismatch", lambda: validate(shots, derived, claims, continuity, bad, *args[4:]))
    good = copy.deepcopy(derived); good[0]["camera"] = "push"; good[0]["camera_justification"] = "Slow push emphasizes the approved semantic realization."
    good_digest = build_arc_master_digest(shots, good, prompts, "ARC-001", arcs); good_hash = json_hash(good_digest)
    good_state, good_package, good_manifest, good_qc = map(copy.deepcopy, (state, package, manifest, qc)); good_identity = digest_identity(good_hash)
    good_state["stages"]["stage_09"]["review_artifacts"] = [good_identity]
    good_package_digest = next(item for item in good_package["artifacts"] if item.get("path") == DIGEST_PATH); good_package_digest["sha256"] = good_hash
    good_manifest["arc_master_digest"]["sha256"] = good_hash; good_qc["arc_master_digest"]["sha256"] = good_hash
    validate(shots, good, claims, continuity, prompts, appearances, good_qc, good_manifest, good_state, scenes, arcs, registry, cards, backfill, dialogue, atoms, project, screenplay_qc, good_package, stage7_shards, stage9_claim_outputs, good_digest, good_hash)
    bad_derived = copy.deepcopy(derived); bad_derived[0]["camera"] = "push"
    expect("override", "camera override", lambda: validate(shots, bad_derived, *args[1:]))
    bad_derived = copy.deepcopy(derived); bad_derived[2]["fallback"] = None
    expect("medium fallback", "lacks structured fallback", lambda: validate(shots, bad_derived, *args[1:]))
    bad_derived = copy.deepcopy(derived); bad_derived[2]["fallback"]["semantic_realization"]["action_predicate"] = "performs circus magic"
    expect("fallback semantic forgery", "fallback semantic relation", lambda: validate(shots, bad_derived, *args[1:]))
    bad_derived = copy.deepcopy(derived); bad_derived[4]["risk"] = "medium"
    expect("wrong high risk", "risk is not derived", lambda: validate(shots, bad_derived, *args[1:]))
    bad_derived = copy.deepcopy(derived); bad_derived[4]["fallback"] = None
    expect("high-risk fallback", "lacks structured fallback", lambda: validate(shots, bad_derived, *args[1:]))
    expect("Stage-9 claim output", "must not output claims", lambda: validate(shots, derived, claims, continuity, prompts, appearances, qc, manifest, state, scenes, arcs, registry, cards, backfill, dialogue, atoms, project, screenplay_qc, package, stage7_shards, ["08-storyboard/scene-action-claims.jsonl"], arc_digest, arc_digest_file_hash))
    bad_shards = copy.deepcopy(stage7_shards); bad_shards[1]["approved_action_claims"]["sha256"] = "0" * 64
    expect("second shard claim mismatch", "shard claim lock", lambda: validate(shots, derived, claims, continuity, prompts, appearances, qc, manifest, state, scenes, arcs, registry, cards, backfill, dialogue, atoms, project, screenplay_qc, package, bad_shards, stage9_claim_outputs, arc_digest, arc_digest_file_hash))

    print("PASS: authoritative Stage-7 cross-stage validation, 23 immutable semantic claims, per-arc master digest approval boundary, deterministic composition, ARC-002 atomic phase, locked prompts, gated arcs, continuity, derived risk, and 38 named negatives.")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as error:
        print(f"FAIL: {error}", file=sys.stderr)
        raise SystemExit(1)
