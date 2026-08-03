"""Dependency-free, mutation-tested validation for the Stage-8 entity fixture."""
from __future__ import annotations

import json
import re
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).parent / "stage-08-green-fixture" / "adaptation-package"
ASSETS = ROOT / "07-entity-assets"
SHORTLIST_FIELDS = {"proposed_id", "name", "type", "rationale", "scene_ids", "source_anchors", "review_status"}
CARD_FIELDS = {"identity", "canonical_description", "identity_features", "mutable_states", "appearances", "visual_prompt", "negative_prompt"}
TEXT_FIELDS = {"text", "provenance", "source_anchors"}
STATE_FIELDS = {"state", "provenance", "source_anchors"}
ALLOWED_TYPES = {"character", "location", "prop", "costume", "style", "background"}
TYPE_FIELDS = {
    "character": {"personality", "speech_tendency", "core_relationships", "prohibited_drift"},
    "location": {"overall_look", "spatial_anchors", "lighting_palette", "fixed_set"},
    "prop": {"shape", "material", "dramatic_function", "state_rules"},
    "costume": {"silhouette", "color", "material", "condition"},
    "style": {"art_direction", "palette", "texture", "photographic_tendency"},
}
ENTITY_REASONS = {"repeated", "plot_critical", "manipulated", "state_changing", "close_up"}
BACKGROUND_REASONS = {"ordinary_background"}
NOUN_CANDIDATES = {"Lio", "Nera", "fuel ledger", "beacon", "boats", "star map", "flooded low road", "cliff route", "abandoned relay", "brass wall mark", "fuel store", "fuel canister", "spare wick"}
QC_CORE = {"stage_07_live_approval", "shortlist_only_contract", "noun_candidates_covered", "entity_selection_concise", "ordinary_background_not_entityized"}
QC_CARDS = {"all_unsupported_visuals_labeled", "cards_have_exact_minimum_core", "appearance_references_resolve", "no_stage_09_shot_appearances", "first_approval_before_cards"}
QC_FINAL = {"second_approval_before_lock_and_backfill", "registry_and_backfill_reciprocal", "resource_requirements_complete", "manifest_registered"}
QC_FIELDS = QC_CORE | QC_CARDS | QC_FINAL


def fail(message: str) -> None:
    raise AssertionError(message)


def obj(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"invalid JSON {path}: {exc}")
    if not isinstance(value, dict):
        fail(f"JSON object required: {path}")
    return value


def rows(path: Path) -> list[dict]:
    result: list[dict] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            fail(f"invalid JSONL {path}:{number}: {exc}")
        if not isinstance(value, dict):
            fail(f"JSONL object required: {path}:{number}")
        result.append(value)
    return result


def require_decision(state: dict, decision_id: str, expected: str) -> None:
    decision = next((item for item in state.get("pending_decisions", []) if item.get("decision_id") == decision_id), None)
    if not isinstance(decision, dict) or decision.get("status") != expected:
        fail(f"{decision_id} must be {expected}")


def source_atoms(root: Path) -> dict[str, dict]:
    result = {record["atom_id"]: record for record in rows(root / "03-story-atoms" / "story-atoms.jsonl")}
    if not result:
        fail("source atom registry is empty")
    return result


def screenplay_context(root: Path, atoms: dict[str, dict]) -> dict:
    arcs_doc = obj(root / "04-story-graph" / "story-arcs.json")
    arcs = {arc["arc_id"]: arc for arc in arcs_doc.get("arcs", []) if isinstance(arc, dict) and isinstance(arc.get("arc_id"), str)}
    scenes = {scene["scene_id"]: scene for scene in rows(root / "06-screenplay" / "scenes.jsonl")}
    beats = {beat["beat_id"]: beat for beat in rows(root / "05-story-foundation" / "adaptation-beats.jsonl")}
    mapping_doc = obj(root / "05-story-foundation" / "source-adaptation-map.json")
    source_to_beats = {item["source_atom_id"]: set(item["beat_ids"]) for item in mapping_doc.get("mappings", []) if isinstance(item, dict) and isinstance(item.get("source_atom_id"), str) and isinstance(item.get("beat_ids"), list)}
    if not arcs or not scenes or not beats or set(source_to_beats) != set(atoms):
        fail("approved arc/scene/atom/beat context is incomplete")
    for scene_id, scene in scenes.items():
        if scene.get("arc_id") not in arcs or not isinstance(scene.get("beat_ids"), list) or not isinstance(scene.get("source_atom_ids"), list):
            fail(f"screenplay scene {scene_id} has invalid arc or mappings")
        scene_beats = set(scene["beat_ids"])
        if not scene_beats <= set(beats) or any(beats[beat_id].get("arc_id") != scene["arc_id"] for beat_id in scene_beats):
            fail(f"screenplay scene {scene_id} beat mapping is invalid")
        for atom_id in scene["source_atom_ids"]:
            if atom_id not in atoms or not (source_to_beats.get(atom_id, set()) & scene_beats):
                fail(f"screenplay scene {scene_id} does not carry source atom {atom_id}")
    return {"arcs": arcs, "scenes": scenes, "beats": beats, "source_to_beats": source_to_beats}


def source_anchor_resolves(anchor: object, atoms: dict[str, dict], root: Path) -> bool:
    if not isinstance(anchor, dict) or set(anchor) != {"source_atom_id", "segment_id", "exact_text"}:
        return False
    atom = atoms.get(anchor["source_atom_id"])
    if not atom:
        return False
    for raw in atom.get("raw_anchors", []):
        if raw.get("segment_id") == anchor["segment_id"] and raw.get("text_locator", {}).get("exact_text") == anchor["exact_text"]:
            cache = root / raw["cache_path"]
            return cache.is_file() and anchor["exact_text"] in cache.read_text(encoding="utf-8")
    return False


def annotated(value: object, atoms: dict[str, dict], root: Path, label: str, limit: int = 360, sentence: bool = False) -> None:
    if not isinstance(value, dict) or set(value) != TEXT_FIELDS or not isinstance(value.get("text"), str) or not value["text"].strip():
        fail(f"{label} must be a concise annotated text object")
    text = value["text"].strip()
    if "\n" in text or len(text) > limit:
        fail(f"{label} violates the compact single-line limit")
    if sentence and (not re.search(r"[.!?。！？]$", text) or re.search(r"[.!?。！？]\s+\S", text)):
        fail(f"{label} must be one sentence")
    if value.get("provenance") not in {"source_locked", "visualization_inference"}:
        fail(f"{label} has unsupported provenance")
    anchors = value.get("source_anchors")
    if not isinstance(anchors, list):
        fail(f"{label} lacks source anchors")
    if value["provenance"] == "source_locked":
        if not anchors or not any(value["text"] in anchor.get("exact_text", "") for anchor in anchors if isinstance(anchor, dict)):
            fail(f"{label} claims an unsupported visual fact")
    if not all(source_anchor_resolves(anchor, atoms, root) for anchor in anchors):
        fail(f"{label} has an unresolvable source anchor")


def validate_shortlist(root: Path, atoms: dict[str, dict], context: dict, phase: str) -> tuple[list[dict], dict[str, dict]]:
    shortlist = obj(root / "07-entity-assets" / "entity-shortlist.json")
    if set(shortlist) != {"candidates"} or not isinstance(shortlist["candidates"], list):
        fail("Gate 8A must output only the shortlist candidates")
    candidates = shortlist["candidates"]
    names: dict[str, dict] = {}
    for candidate in candidates:
        if not isinstance(candidate, dict) or set(candidate) != SHORTLIST_FIELDS:
            fail("Gate 8A candidate has fields beyond the approved shortlist contract")
        name, kind, status = candidate.get("name"), candidate.get("type"), candidate.get("review_status")
        allowed_statuses = {"proposed", "not_proposed_background"} if phase == "8A" else {"approved", "not_proposed_background"}
        if not isinstance(name, str) or name in names or kind not in ALLOWED_TYPES or status not in allowed_statuses:
            fail("Gate 8A candidate identity or review status is invalid")
        if not isinstance(candidate.get("rationale"), str) or not isinstance(candidate.get("scene_ids"), list) or not candidate["scene_ids"]:
            fail("Gate 8A candidate lacks a rationale or scene coverage")
        if not all(isinstance(scene, str) and scene in context["scenes"] for scene in candidate["scene_ids"]):
            fail("Gate 8A scene reference does not resolve")
        if not isinstance(candidate.get("source_anchors"), list) or not candidate["source_anchors"] or not all(source_anchor_resolves(anchor, atoms, root) for anchor in candidate["source_anchors"]):
            fail("Gate 8A candidate has unresolvable source provenance")
        rationale = candidate["rationale"]
        reason_tokens = set(rationale.split("+"))
        if status in {"approved", "proposed"}:
            if not isinstance(candidate.get("proposed_id"), str) or not candidate["proposed_id"].startswith("PROPOSED-"):
                fail("Gate 8A approved candidates must use provisional IDs")
            if kind == "background" or not reason_tokens <= ENTITY_REASONS or not reason_tokens:
                fail("Gate 8A selection evidence is missing or includes an unlabelled visual claim")
            if not any(name.lower() in anchor.get("exact_text", "").lower() for anchor in candidate["source_anchors"]):
                fail("Gate 8A selection evidence lacks source support")
        else:
            folded = rationale.startswith("folded_into:PROPOSED-")
            if candidate.get("proposed_id") is not None or kind != "background" or (rationale not in BACKGROUND_REASONS and not folded):
                fail("background candidates must use an explicit ordinary-background or fold relation")
            if folded:
                parent = next((item for item in candidates if item.get("proposed_id") == rationale.removeprefix("folded_into:")), None)
                if not isinstance(parent, dict) or parent.get("review_status") not in {"approved", "proposed"} or not set(candidate["scene_ids"]) <= set(parent.get("scene_ids", [])):
                    fail("folded non-entity lacks a source-supported parent relation")
        names[name] = candidate
    if set(names) != NOUN_CANDIDATES:
        fail("candidate decisions do not cover every screenplay noun candidate")
    return candidates, names


def validate_cards(root: Path, atoms: dict[str, dict], candidates: dict[str, dict], context: dict) -> dict[str, dict]:
    cards = rows(root / "07-entity-assets" / "entity-cards.jsonl")
    if not cards:
        fail("Gate 8B cards are missing")
    by_name: dict[str, dict] = {}
    for card in cards:
        if not isinstance(card, dict) or not CARD_FIELDS.issubset(card) or set(card) - CARD_FIELDS - {"type_specific"}:
            fail("entity card must contain exactly the seven core fields and approved type-specific fields")
        identity = card.get("identity")
        if not isinstance(identity, dict) or set(identity) != {"proposed_id", "name", "type"}:
            fail("entity card identity must use a provisional ID only")
        name, kind = identity["name"], identity["type"]
        candidate = candidates.get(name)
        if not candidate or candidate["review_status"] != "approved" or candidate["proposed_id"] != identity["proposed_id"] or candidate["type"] != kind or name in by_name:
            fail("entity card does not resolve to an approved Gate 8A candidate")
        annotated(card["canonical_description"], atoms, root, f"{name} canonical description", limit=240, sentence=True)
        features = card["identity_features"]
        if not isinstance(features, list) or not 3 <= len(features) <= 7:
            fail("entity cards require three to seven concise identity features")
        for index, feature in enumerate(features):
            annotated(feature, atoms, root, f"{name} feature {index}", limit=180)
        states = card["mutable_states"]
        if not isinstance(states, list) or not states:
            fail("entity card lacks mutable states")
        for state in states:
            if not isinstance(state, dict) or set(state) != STATE_FIELDS or not isinstance(state.get("state"), str) or state["provenance"] not in {"source_locked", "visualization_inference"} or not isinstance(state.get("source_anchors"), list) or not all(source_anchor_resolves(anchor, atoms, root) for anchor in state["source_anchors"]):
                fail("entity state is malformed or unsupported")
            if "\n" in state["state"] or len(state["state"].strip()) > 180:
                fail("entity state violates the compact single-line limit")
        appearances = card["appearances"]
        if not isinstance(appearances, dict) or set(appearances) != {"source_atom_ids", "arc_ids", "scene_ids"} or "shot_ids" in appearances:
            fail("Stage 8 appearances must contain atom/arc/scene only; shots belong to Stage 9")
        if not all(isinstance(item, str) and item in atoms for item in appearances["source_atom_ids"]) or not all(isinstance(item, str) and item in context["arcs"] for item in appearances["arc_ids"]) or not all(isinstance(item, str) and item in context["scenes"] for item in appearances["scene_ids"]):
            fail("entity appearance references are invalid")
        scenes = [context["scenes"][scene_id] for scene_id in appearances["scene_ids"]]
        if any(scene["arc_id"] not in appearances["arc_ids"] for scene in scenes):
            fail("entity appearance scene does not belong to a cited arc")
        scene_atoms = {atom_id for scene in scenes for atom_id in scene["source_atom_ids"]}
        if not set(appearances["source_atom_ids"]) <= scene_atoms:
            fail("entity appearance atom is not carried by a cited scene")
        atom_arcs = {beats_arc for atom_id in appearances["source_atom_ids"] for beat_id in context["source_to_beats"][atom_id] for beats_arc in [context["beats"][beat_id]["arc_id"]]}
        if not atom_arcs <= set(appearances["arc_ids"]):
            fail("entity appearance atom does not belong to a cited arc")
        annotated(card["visual_prompt"], atoms, root, f"{name} visual prompt", limit=420)
        annotated(card["negative_prompt"], atoms, root, f"{name} negative prompt", limit=360)
        specific = card.get("type_specific", {})
        if not isinstance(specific, dict) or set(specific) - TYPE_FIELDS[kind]:
            fail("entity card contains unapproved type-specific fields")
        for field, value in specific.items():
            if field not in TYPE_FIELDS[kind]:
                fail("type-specific field does not match entity type")
            if isinstance(value, list):
                for part in value:
                    annotated(part, atoms, root, f"{name} {field}")
            else:
                annotated(value, atoms, root, f"{name} {field}")
        by_name[name] = card
    approved_names = {name for name, candidate in candidates.items() if candidate["review_status"] == "approved"}
    if set(by_name) != approved_names:
        fail("Gate 8B must card every and only approved shortlist entity")
    return by_name


def validate_lock_and_backfill(root: Path, cards: dict[str, dict]) -> None:
    registry = obj(root / "07-entity-assets" / "entity-registry.json")
    if set(registry) != {"entities", "locked_after_decision", "scene_backfill"} or registry["locked_after_decision"] != "DEC-008B-001" or registry["scene_backfill"] != "scene-entity-backfill.json":
        fail("stable entity registry lock record is invalid")
    records = registry.get("entities")
    if not isinstance(records, list) or len(records) != len(cards):
        fail("stable registry does not match approved entity cards")
    registry_ids: set[str] = set()
    for item in records:
        if not isinstance(item, dict) or set(item) != {"entity_id", "proposed_id", "name", "type", "stable_status", "approval_decision_id", "scene_ids"}:
            fail("stable registry record is malformed")
        if not isinstance(item["entity_id"], str) or not item["entity_id"].split("-")[0] in {"CHAR", "LOC", "PROP", "COSTUME", "STYLE"} or item["entity_id"] in registry_ids:
            fail("stable entity IDs are missing or invalid")
        registry_ids.add(item["entity_id"])
        card = cards.get(item["name"])
        if not card or item["proposed_id"] != card["identity"]["proposed_id"] or item["type"] != card["identity"]["type"] or item["stable_status"] != "locked" or item["approval_decision_id"] != "DEC-008B-001" or item["scene_ids"] != card["appearances"]["scene_ids"]:
            fail("stable registry record does not resolve to a card")
    backfill = obj(root / "07-entity-assets" / "scene-entity-backfill.json")
    if set(backfill) != {"approval_decision_id", "entities_by_scene"} or backfill["approval_decision_id"] != "DEC-008B-001" or not isinstance(backfill["entities_by_scene"], dict):
        fail("scene backfill is malformed or premature")
    reverse = {item["entity_id"]: set(item["scene_ids"]) for item in records}
    for scene, entity_ids in backfill["entities_by_scene"].items():
        if not scene.startswith("SCENE-") or not isinstance(entity_ids, list) or len(entity_ids) != len(set(entity_ids)) or not set(entity_ids) <= registry_ids:
            fail("scene backfill references unknown entity IDs")
        for entity_id in entity_ids:
            if scene not in reverse[entity_id]:
                fail("scene backfill is not reciprocal")
    for entity_id, scenes in reverse.items():
        for scene in scenes:
            if entity_id not in backfill["entities_by_scene"].get(scene, []):
                fail("entity appearance is missing from backfill")


def stage8_files(root: Path) -> set[str]:
    directory = root / "07-entity-assets"
    return {path.name for path in directory.iterdir() if path.is_file()} if directory.is_dir() else set()


def validate_phase_qc(qc: dict, phase: str) -> None:
    expected_qc_status = "approved" if phase == "final" else "needs_review"
    if qc.get("stage") != 8 or qc.get("decision", {}).get("status") != expected_qc_status:
        fail("Stage 8 QC decision does not match its phase")
    validation = qc.get("validation")
    if not isinstance(validation, dict) or set(validation) != QC_FIELDS:
        fail("Stage 8 QC validation shape is incomplete")
    expected = {key: True if key in QC_CORE else "not_run" for key in QC_FIELDS}
    if phase in {"8B", "final"}:
        expected.update({key: True for key in QC_CARDS})
    if phase == "final":
        expected.update({key: True for key in QC_FINAL})
    if validation != expected:
        fail("Stage 8 QC has dishonest phase-specific checks")
    gate_a = qc.get("gate_8a", {})
    gate_b = qc.get("gate_8b", {})
    expected_a, expected_b = ("needs_review", "not_run") if phase == "8A" else (("approved", "needs_review") if phase == "8B" else ("approved", "approved"))
    if not isinstance(gate_a, dict) or gate_a.get("status") != expected_a or not isinstance(gate_b, dict) or gate_b.get("status") != expected_b:
        fail("Stage 8 QC gate status is dishonest")


def validate(root: Path) -> None:
    state = obj(root / "workflow-state.json")
    if state.get("current_stage") != 8 or state.get("stages", {}).get("stage_07", {}).get("status") != "approved":
        fail("Stage 8 requires a live approved Stage 7")
    require_decision(state, "DEC-007-001", "approved")
    stage8 = state.get("stages", {}).get("stage_08", {})
    decision_a = next((item for item in state.get("pending_decisions", []) if item.get("decision_id") == "DEC-008A-001"), None)
    decision_b = next((item for item in state.get("pending_decisions", []) if item.get("decision_id") == "DEC-008B-001"), None)
    if not isinstance(decision_a, dict):
        fail("Gate 8A decision is missing")
    files = stage8_files(root)
    lock_files = {"entity-registry.json", "scene-entity-backfill.json", "resource-requirements.json"}
    if decision_a.get("status") == "pending" and stage8.get("status") == "needs_review":
        phase = "8A"
        if files - {"entity-shortlist.json", "entity-qc.json"}:
            fail("Gate 8A absence guard: cards or stable artifacts exist before first approval")
    elif decision_a.get("status") == "approved" and isinstance(decision_b, dict) and decision_b.get("status") == "pending" and stage8.get("status") == "needs_review":
        phase = "8B"
        if not {"entity-shortlist.json", "entity-cards.jsonl", "entity-qc.json"} <= files:
            fail("Gate 8B cards-only package is incomplete")
        if files & lock_files:
            fail("Gate 8B absence guard: stable lock artifacts exist before second approval")
    elif decision_a.get("status") == "approved" and isinstance(decision_b, dict) and decision_b.get("status") == "approved" and stage8.get("status") == "approved":
        phase = "final"
        if not lock_files <= files:
            fail("final Stage 8 package lacks stable lock artifacts")
    else:
        fail("Stage 8 decision/state phase is invalid")
    manifest = obj(root / "package-manifest.json")
    paths = {item.get("path") for item in manifest.get("artifacts", []) if isinstance(item, dict)}
    required = {"07-entity-assets/entity-shortlist.json", "07-entity-assets/entity-qc.json"}
    if phase in {"8B", "final"}:
        required.add("07-entity-assets/entity-cards.jsonl")
    if phase == "final":
        required |= {"07-entity-assets/entity-registry.json", "07-entity-assets/scene-entity-backfill.json", "07-entity-assets/resource-requirements.json"}
    if not required <= paths:
        fail("package manifest does not register all Stage 8 artifacts")
    atoms = source_atoms(root)
    context = screenplay_context(root, atoms)
    _, candidates = validate_shortlist(root, atoms, context, phase)
    if phase in {"8B", "final"}:
        cards = validate_cards(root, atoms, candidates, context)
    if phase == "final":
        validate_lock_and_backfill(root, cards)
        requirements = obj(root / "07-entity-assets" / "resource-requirements.json")
        if set(requirements) != {"requirements"} or not isinstance(requirements["requirements"], list):
            fail("resource requirements are malformed")
        registry_ids = {item["entity_id"] for item in obj(root / "07-entity-assets" / "entity-registry.json")["entities"]}
        if {item.get("entity_id") for item in requirements["requirements"] if isinstance(item, dict)} != registry_ids:
            fail("resource requirements do not cover the locked registry")
        for item in requirements["requirements"]:
            if not isinstance(item, dict) or set(item) != {"entity_id", "requirement", "priority", "status"} or item["priority"] not in {"P0", "P1", "P2"} or item["status"] != "not_generated":
                fail("resource requirement record is invalid")
    validate_phase_qc(obj(root / "07-entity-assets" / "entity-qc.json"), phase)


def negative_cases() -> None:
    with tempfile.TemporaryDirectory() as temp:
        copied = Path(temp) / "package"

        def mutate_json(path: str, edit) -> None:
            target = copied / path
            value = json.loads(target.read_text(encoding="utf-8"))
            edit(value)
            target.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")

        def mutate_jsonl(path: str, edit) -> None:
            target = copied / path
            value = rows(target)
            edit(value)
            target.write_text("\n".join(json.dumps(item, ensure_ascii=False, separators=(",", ":")) for item in value) + "\n", encoding="utf-8")

        def remove_stage8_outputs(names: set[str]) -> None:
            for name in names:
                path = copied / "07-entity-assets" / name
                if path.exists():
                    path.unlink()
            mutate_json("package-manifest.json", lambda value: value.update({"artifacts": [item for item in value["artifacts"] if item.get("path") not in {f"07-entity-assets/{name}" for name in names}], "artifact_count": len(value["artifacts"]) - len(names)}))

        def set_phase(phase: str) -> None:
            def state_edit(value: dict) -> None:
                value["stages"]["stage_08"]["status"] = "needs_review"
                decision_a = next(item for item in value["pending_decisions"] if item["decision_id"] == "DEC-008A-001")
                decision_b = next(item for item in value["pending_decisions"] if item["decision_id"] == "DEC-008B-001")
                decision_a["status"] = "pending" if phase == "8A" else "approved"
                decision_b["status"] = "pending"
            mutate_json("workflow-state.json", state_edit)
            def qc_edit(value: dict) -> None:
                value["decision"].update({"status": "needs_review", "next_stage_permitted": False})
                value["gate_8a"]["status"] = "needs_review" if phase == "8A" else "approved"
                value["gate_8b"]["status"] = "not_run" if phase == "8A" else "needs_review"
                value["validation"] = {key: (True if key in QC_CORE else "not_run") for key in QC_FIELDS}
                if phase == "8B":
                    value["validation"].update({key: True for key in QC_CARDS})
            mutate_json("07-entity-assets/entity-qc.json", qc_edit)
            if phase == "8A":
                mutate_json("07-entity-assets/entity-shortlist.json", lambda value: [candidate.update({"review_status": "proposed"}) for candidate in value["candidates"] if candidate["review_status"] == "approved"])
                remove_stage8_outputs({"entity-cards.jsonl", "entity-registry.json", "scene-entity-backfill.json", "resource-requirements.json"})
            else:
                remove_stage8_outputs({"entity-registry.json", "scene-entity-backfill.json", "resource-requirements.json"})

        def expect(label: str, edit, expected: str) -> None:
            if copied.exists():
                shutil.rmtree(copied)
            shutil.copytree(ROOT, copied)
            edit()
            try:
                validate(copied)
            except AssertionError as exc:
                if expected not in str(exc):
                    fail(f"{label} failed at the wrong guard: {exc}")
            else:
                fail(f"{label} unexpectedly passed")

        def valid_phase(phase: str) -> None:
            if copied.exists():
                shutil.rmtree(copied)
            shutil.copytree(ROOT, copied)
            set_phase(phase)
            validate(copied)

        valid_phase("8A")
        valid_phase("8B")
        expect("dishonest Gate 8A card check", lambda: (set_phase("8A"), mutate_json("07-entity-assets/entity-qc.json", lambda value: value["validation"].update({"cards_have_exact_minimum_core": True}))), "dishonest phase-specific checks")
        expect("dishonest Gate 8B final check", lambda: (set_phase("8B"), mutate_json("07-entity-assets/entity-qc.json", lambda value: value["validation"].update({"registry_and_backfill_reciprocal": False}))), "dishonest phase-specific checks")
        expect("incidental entity explosion", lambda: mutate_json("07-entity-assets/entity-shortlist.json", lambda value: value["candidates"].__setitem__(8, {**value["candidates"][8], "name": "incidental chair", "type": "prop", "rationale": "plot_critical", "review_status": "approved", "proposed_id": "PROPOSED-PROP-999"})), "selection evidence lacks source support")
        expect("background as entity", lambda: mutate_json("07-entity-assets/entity-shortlist.json", lambda value: value["candidates"].__setitem__(9, {**value["candidates"][9], "type": "location", "review_status": "approved", "proposed_id": "PROPOSED-LOC-999"})), "selection evidence is missing")
        expect("unlabelled visual rationale", lambda: mutate_json("07-entity-assets/entity-shortlist.json", lambda value: value["candidates"][3].update({"rationale": "plot_critical blue velvet beacon"})), "selection evidence is missing")
        expect("unsupported visual fact", lambda: mutate_jsonl("07-entity-assets/entity-cards.jsonl", lambda value: value[0]["identity_features"][0].update({"text": "blue velvet coat", "provenance": "source_locked"})), "unsupported visual fact")
        expect("overlong multiline mutable state", lambda: mutate_jsonl("07-entity-assets/entity-cards.jsonl", lambda value: value[0]["mutable_states"][0].update({"state": "x" * 1001 + "\nmore"})), "entity state violates the compact single-line limit")
        expect("cards before first approval", lambda: (set_phase("8A"), shutil.copy2(ROOT / "07-entity-assets" / "entity-cards.jsonl", copied / "07-entity-assets" / "entity-cards.jsonl")), "Gate 8A absence guard")
        expect("stable lock before second approval", lambda: (set_phase("8B"), shutil.copy2(ROOT / "07-entity-assets" / "entity-registry.json", copied / "07-entity-assets" / "entity-registry.json")), "Gate 8B absence guard")
        expect("state mismatch", lambda: mutate_json("workflow-state.json", lambda value: value["stages"]["stage_07"].update({"status": "needs_review"})), "live approved Stage 7")
        expect("manifest mismatch", lambda: mutate_json("package-manifest.json", lambda value: value["artifacts"].pop()), "package manifest")
        expect("provenance mismatch", lambda: mutate_json("07-entity-assets/entity-shortlist.json", lambda value: value["candidates"][0]["source_anchors"][0].update({"exact_text": "invented source text"})), "unresolvable source provenance")
        expect("unknown arc", lambda: mutate_jsonl("07-entity-assets/entity-cards.jsonl", lambda value: value[0]["appearances"].update({"arc_ids": ["ARC-999"]})), "entity appearance references are invalid")
        def unknown_scene() -> None:
            mutate_jsonl("07-entity-assets/entity-cards.jsonl", lambda value: value[0]["appearances"].update({"scene_ids": ["SCENE-9999"]}))
            mutate_json("07-entity-assets/entity-registry.json", lambda value: value["entities"][0].update({"scene_ids": ["SCENE-9999"]}))
            mutate_json("07-entity-assets/scene-entity-backfill.json", lambda value: (value["entities_by_scene"].update({"SCENE-9999": ["CHAR-001"]}), [entity_ids.remove("CHAR-001") for scene, entity_ids in value["entities_by_scene"].items() if scene != "SCENE-9999" and "CHAR-001" in entity_ids]))
        expect("unknown internally reciprocal scene", unknown_scene, "entity appearance references are invalid")
        expect("wrong-scene atom", lambda: mutate_jsonl("07-entity-assets/entity-cards.jsonl", lambda value: value[4]["appearances"].update({"scene_ids": ["SCENE-0005"]})), "not carried by a cited scene")


if __name__ == "__main__":
    validate(ROOT)
    negative_cases()
    print("Stage 8 fixture: PASS")
