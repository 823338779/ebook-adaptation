"""Dependency-free deep validation for the synthetic Stage-7 screenplay fixture."""
from __future__ import annotations

import copy
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent / "stage-07-green-fixture"
PKG = ROOT / "adaptation-package"
SCREENPLAY = PKG / "06-screenplay"
SOURCE = ROOT / "sources" / "synthetic-beacon-ledger.md"

FORBIDDEN_KEYS = {"shot_size", "camera", "framing", "entity_id", "generation_prompt", "clip", "release", "hook", "recap", "preview", "duration"}
FORBIDDEN_TEXT = re.compile(r"\b(?:camera|framing|shot(?:\s+size)?|generation\s+prompt|release(?:\s+cut)?|hook|recap|preview)\b|\b(?:CHAR|LOC|PROP|COSTUME|STYLE|SHOT|CLIP)-\d+\b", re.I)
SCENE_FIELDS = {"scene_id", "arc_id", "order", "beat_ids", "source_atom_ids", "adaptation_atom_ids", "raw_anchor_refs", "scene_goal", "conflict", "observable_action", "dialogue_block_ids", "sound", "next_scene_handoff", "start_state", "end_state"}
DIALOGUE_FIELDS = {"dialogue_block_id", "scene_id", "speaker", "text", "provenance_type", "source_atom_ids", "adaptation_atom_id", "claim_ids", "source_basis", "raw_anchor"}
RAW_ANCHOR_FIELDS = {"dialogue_span_id", "source_id", "source_sha256", "segment_id", "cache_path", "line_start", "line_end", "exact_text", "char_start", "char_end"}
SPAN_FIELDS = {"span_id", "speaker", "source_id", "source_sha256", "segment_id", "cache_path", "char_start", "char_end", "exact_text"}
ACTION_CLAIM_FIELDS = {"claim_id", "scene_id", "source_atom_ids", "adaptation_atom_ids", "raw_anchor_refs", "actors", "recipients", "target", "action_predicate", "predicate_evidence", "action_count", "action_type", "state_preserving_transformations", "ai_risk_features"}
PREDICATE_EVIDENCE_FIELDS = {"atom_id", "relation_id", "field"}
ACTION_TYPES = {"source_event", "source_context", "approved_adaptation"}
TRANSFORMATION_CATEGORIES = {"direct_semantic_rendering", "preserve_actor_recipient_relation", "preserve_target_state_change", "approved_internal_state_externalization", "approved_continuity_bridge"}
AI_RISK_FEATURES = {"prop_transfer", "complex_interaction", "precise_lip_sync", "environmental_motion", "complex_motion", "object_alignment", "multi_actor_coordination"}
CLAIM_FORBIDDEN = re.compile(r"\b(?:medium|wide|close(?:-?up)?|two-person)\s+(?:view|shot)\b|\b(?:view|shot|camera|framing|composition|lens|pan|tilt|dolly|cut|transition|prompt|release)\b|\b(?:CHAR|LOC|PROP|COSTUME|STYLE|SHOT|CLIP)-\d+\b", re.I)

# Complete explicit derivation plan for every approved observable source action.
# Tuple: atom, relation, field, derivation, scene, actors, recipients, target,
# action_type, transformations, risks.
SOURCE_RELATION_PLAN = [
    ("ATOM-SRC-0001", "SRC-0001-trigger", "trigger", "identity", "SCENE-0001", ("council",), (), "fuel ledger", "source_context", ("direct_semantic_rendering",), ()),
    ("ATOM-SRC-0001", "SRC-0001-event", "event", "identity", "SCENE-0001", ("Lio",), (), "beacon", "source_event", ("direct_semantic_rendering", "preserve_target_state_change"), ()),
    ("ATOM-SRC-0002", "SRC-0002-event", "event", "identity", "SCENE-0001", ("Nera",), ("Lio",), "star map", "source_event", ("direct_semantic_rendering", "preserve_actor_recipient_relation"), ("prop_transfer", "complex_interaction")),
    ("ATOM-SRC-0003", "SRC-0003-event", "event", "identity", "SCENE-0002", ("Lio",), (), "relay", "source_event", ("direct_semantic_rendering", "preserve_target_state_change"), ("precise_lip_sync",)),
    ("ATOM-SRC-0004", "SRC-0004-trigger", "trigger", "identity", "SCENE-0002", ("storm tide",), (), "storm tide", "source_context", ("direct_semantic_rendering", "preserve_target_state_change"), ("environmental_motion",)),
    ("ATOM-SRC-0004", "SRC-0004-event", "event", "identity", "SCENE-0002", ("storm",), (), "low road", "source_event", ("direct_semantic_rendering", "preserve_target_state_change"), ("environmental_motion",)),
    ("ATOM-SRC-0005", "SRC-0005-trigger", "trigger", "identity", "SCENE-0003", ("Lio",), (), "flooded low road", "source_context", ("direct_semantic_rendering",), ()),
    ("ATOM-SRC-0005", "SRC-0005-event", "event", "identity", "SCENE-0003", ("Lio",), (), "cliff route", "source_event", ("direct_semantic_rendering", "preserve_target_state_change"), ("complex_motion",)),
    ("ATOM-SRC-0006", "SRC-0006-trigger", "trigger", "identity", "SCENE-0004", ("Lio",), (), "cliff climb", "source_context", ("direct_semantic_rendering",), ("complex_motion",)),
    ("ATOM-SRC-0006", "SRC-0006-event", "event", "identity", "SCENE-0004", ("Lio",), (), "abandoned relay", "source_event", ("direct_semantic_rendering", "preserve_target_state_change"), ()),
    ("ATOM-SRC-0007", "SRC-0007-trigger", "trigger", "identity", "SCENE-0004", ("Lio",), (), "star map", "source_context", ("direct_semantic_rendering", "preserve_target_state_change"), ("object_alignment",)),
    ("ATOM-SRC-0007", "SRC-0007-event", "event", "identity", "SCENE-0004", ("hidden fuel store",), (), "hidden fuel store", "source_event", ("direct_semantic_rendering", "preserve_target_state_change"), ()),
    ("ATOM-SRC-0008", "SRC-0008-trigger", "trigger", "identity", "SCENE-0004", ("Lio",), (), "opened store", "source_context", ("direct_semantic_rendering",), ()),
    ("ATOM-SRC-0008", "SRC-0008-event-find-fuel", "event", "before_but", "SCENE-0004", ("Lio",), (), "full fuel canister", "source_event", ("direct_semantic_rendering", "preserve_target_state_change"), ()),
    ("ATOM-SRC-0008", "SRC-0008-event-learn-wick", "event", "after_but:Lio", "SCENE-0004", ("Lio",), (), "beacon wick", "source_event", ("direct_semantic_rendering", "preserve_target_state_change"), ()),
    ("ATOM-SRC-0009", "SRC-0009-event-give-wick", "event", "before_and", "SCENE-0005", ("Nera",), ("Lio",), "spare wick", "source_event", ("direct_semantic_rendering", "preserve_actor_recipient_relation"), ("prop_transfer", "complex_interaction")),
    ("ATOM-SRC-0009", "SRC-0009-event-join-repair", "event", "after_and:Nera", "SCENE-0005", ("Nera",), (), "repair", "source_event", ("direct_semantic_rendering",), ("complex_interaction",)),
    ("ATOM-SRC-0010", "SRC-0010-trigger", "trigger", "identity", "SCENE-0005", ("Lio", "Nera"), (), "wick and fuel", "source_context", ("direct_semantic_rendering", "preserve_target_state_change"), ("multi_actor_coordination", "complex_interaction")),
    ("ATOM-SRC-0010", "SRC-0010-event", "event", "identity", "SCENE-0005", ("Lio",), (), "beacon", "source_event", ("direct_semantic_rendering", "preserve_target_state_change"), ("complex_interaction",)),
    ("ATOM-SRC-0011", "SRC-0011-trigger", "trigger", "identity", "SCENE-0005", ("relit beacon",), (), "water", "source_context", ("direct_semantic_rendering", "preserve_target_state_change"), ("environmental_motion",)),
    ("ATOM-SRC-0011", "SRC-0011-event", "event", "identity", "SCENE-0005", ("boats",), (), "visible harbor light", "source_event", ("direct_semantic_rendering", "preserve_target_state_change"), ("environmental_motion",)),
]

ADAPTATION_RELATION_PLAN = [
    ("ATOM-ADP-0001", "ADP-0001-pause", "description", "before_before", "SCENE-0002", ("Lio",), (), "star map", "approved_adaptation", ("approved_internal_state_externalization",), ()),
    ("ATOM-ADP-0002", "ADP-0002-turn-away", "description", "before_and", "SCENE-0003", ("Lio",), (), "impassable low road", "approved_adaptation", ("approved_continuity_bridge",), ("complex_motion",)),
]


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
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            fail(f"invalid JSONL {path}:{line_number}: {exc}")
        if not isinstance(value, dict):
            fail(f"JSONL object required: {path}:{line_number}")
        result.append(value)
    return result


def record_ids(records: list[dict], key: str, label: str) -> list[str]:
    values = [record.get(key) for record in records]
    if not values or any(not isinstance(value, str) or not value for value in values) or len(values) != len(set(values)):
        fail(f"{label} IDs are missing or not unique")
    return values  # type: ignore[return-value]


def string_ids(value: object, label: str, allow_empty: bool = False) -> list[str]:
    if not isinstance(value, list) or (not allow_empty and not value) or any(not isinstance(item, str) or not item for item in value) or len(value) != len(set(value)):
        fail(f"{label} must be a {'possibly empty ' if allow_empty else 'nonempty '}unique string list")
    return value


def check_forbidden(value: object) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if key in FORBIDDEN_KEYS or key.startswith(("CHAR-", "LOC-", "PROP-", "COSTUME-", "STYLE-", "SHOT-", "CLIP-")):
                fail(f"forbidden production field {key}")
            check_forbidden(child)
    elif isinstance(value, list):
        for child in value:
            check_forbidden(child)
    elif isinstance(value, str) and FORBIDDEN_TEXT.search(value):
        fail(f"forbidden production instruction in prose: {FORBIDDEN_TEXT.search(value).group(0)}")


def validate_state(value: object, label: str) -> None:
    expected = {"story_state", "location_state", "objective_state", "material_state"}
    if not isinstance(value, dict) or set(value) != expected or not isinstance(value["story_state"], dict) or not value["story_state"]:
        fail(f"{label} is not a structured four-part state")
    if any(not isinstance(value[key], str) or not value[key] for key in expected - {"story_state"}):
        fail(f"{label} has empty state content")


def validate_source_basis(bases: object, source_by_id: dict[str, dict], required_ids: list[str], label: str) -> None:
    if not isinstance(bases, list) or not bases:
        fail(f"{label} lacks source basis")
    seen: list[str] = []
    for basis in bases:
        if not isinstance(basis, dict) or set(basis) != {"source_atom_id", "field", "value"}:
            fail(f"{label} has malformed source basis")
        atom_id, field = basis.get("source_atom_id"), basis.get("field")
        if atom_id not in required_ids or field not in source_by_id[atom_id] or source_by_id[atom_id][field] != basis.get("value"):
            fail(f"{label} source basis does not resolve")
        seen.append(atom_id)
    if seen != required_ids:
        fail(f"{label} source basis does not cover cited source atoms in order")


def validate_dialogue_registry(registry: dict, source_atoms: list[dict], source_hash: str) -> dict[str, list[dict]]:
    if set(registry) != {"schema_version", "source_id", "source_sha256", "atoms"} or registry.get("schema_version") != 1 or registry.get("source_id") != "SRC-001" or registry.get("source_sha256") != source_hash:
        fail("verbatim dialogue registry schema or source lock is invalid")
    entries = registry.get("atoms")
    if not isinstance(entries, list) or [entry.get("source_atom_id") for entry in entries if isinstance(entry, dict)] != [atom["atom_id"] for atom in source_atoms]:
        fail("verbatim dialogue registry must cover source atoms exactly in order")
    source_by_id = {atom["atom_id"]: atom for atom in source_atoms}
    by_atom: dict[str, list[dict]] = {}
    span_ids: list[str] = []
    for entry in entries:
        if set(entry) != {"source_atom_id", "spans"} or not isinstance(entry["spans"], list):
            fail("verbatim dialogue registry atom entry is malformed")
        atom_id = entry["source_atom_id"]
        atom_anchor = source_by_id[atom_id]["raw_anchors"][0]
        by_atom[atom_id] = entry["spans"]
        for span in entry["spans"]:
            if not isinstance(span, dict) or set(span) != SPAN_FIELDS or not re.fullmatch(r"DIALOGUE-SPAN-\d{4}", str(span.get("span_id", ""))) or not isinstance(span.get("speaker"), str) or not span["speaker"]:
                fail("verbatim dialogue span schema is invalid")
            span_ids.append(span["span_id"])
            if span["source_id"] != atom_anchor["source_id"] or span["source_sha256"] != source_hash or span["segment_id"] != atom_anchor["segment_id"] or span["cache_path"] != atom_anchor["cache_path"]:
                fail("verbatim dialogue span source identity does not resolve")
            cache_path = PKG / span["cache_path"]
            cache_text = cache_path.read_text(encoding="utf-8") if cache_path.is_file() else ""
            start, end = span.get("char_start"), span.get("char_end")
            if not isinstance(start, int) or not isinstance(end, int) or start < 0 or end <= start or end > len(cache_text) or cache_text[start:end] != span.get("exact_text"):
                fail("verbatim dialogue span offsets do not resolve to exact cache text")
    if len(span_ids) != len(set(span_ids)):
        fail("verbatim dialogue span IDs are not unique")
    return by_atom


def validate_direct_anchor(block: dict, source_by_id: dict[str, dict], source_hash: str, spans_by_atom: dict[str, list[dict]]) -> None:
    cited = block["source_atom_ids"]
    anchor = block.get("raw_anchor")
    if len(cited) != 1 or not isinstance(anchor, dict) or set(anchor) != RAW_ANCHOR_FIELDS:
        fail("source-direct dialogue lacks a closed exact raw anchor")
    spans = spans_by_atom.get(cited[0], [])
    span = next((item for item in spans if item["span_id"] == anchor.get("dialogue_span_id")), None)
    if span is None:
        fail("source-direct text is not a verified source dialogue span")
    if block.get("speaker") != span["speaker"]:
        fail("source-direct speaker does not match verified dialogue span")
    expected = {key: span[key] for key in SPAN_FIELDS - {"span_id", "speaker"}}
    expected["dialogue_span_id"] = span["span_id"]
    if any(anchor.get(key) != value for key, value in expected.items()):
        fail("source-direct dialogue raw anchor does not match its verified dialogue span")
    cache_path = PKG / anchor["cache_path"]
    if not cache_path.is_file() or anchor["source_sha256"] != source_hash:
        fail("source-direct dialogue cache path or source hash is invalid")
    cache_text = cache_path.read_text(encoding="utf-8")
    line_start = cache_text.count("\n", 0, anchor["char_start"]) + 1
    line_end = cache_text.count("\n", 0, max(anchor["char_end"] - 1, anchor["char_start"])) + 1
    if anchor.get("line_start") != line_start or anchor.get("line_end") != line_end or cache_text[anchor["char_start"]:anchor["char_end"]] != anchor["exact_text"]:
        fail("source-direct dialogue character offsets do not resolve")
    if block["text"] != anchor["exact_text"]:
        fail("source-direct dialogue is not an exact anchored substring")


def parse_screenplay(text: str, label: str) -> dict:
    if FORBIDDEN_TEXT.search(text):
        fail(f"forbidden production instruction in Markdown: {FORBIDDEN_TEXT.search(text).group(0)}")
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines or not re.fullmatch(r"# ARC ARC-\d{3}", lines[0]):
        fail(f"{label} lacks its strict arc heading")
    arc_id = lines[0].removeprefix("# ARC ")
    sections: list[dict] = []
    index = 1
    while index < len(lines):
        if not re.fullmatch(r"## SCENE SCENE-\d{4}", lines[index]):
            fail(f"{label} contains extra prose or a malformed scene section")
        scene_id = lines[index].removeprefix("## SCENE ")
        index += 1
        if index >= len(lines) or not lines[index].startswith("ACTION: "):
            fail(f"{scene_id} lacks its ordered ACTION block")
        action = lines[index].removeprefix("ACTION: ")
        index += 1
        dialogue_lines: list[dict] = []
        saw_none = False
        while index < len(lines) and lines[index].startswith("DIALOGUE: "):
            payload = lines[index].removeprefix("DIALOGUE: ")
            index += 1
            if payload == "NONE":
                if dialogue_lines or saw_none:
                    fail(f"{scene_id} has a malformed DIALOGUE block")
                saw_none = True
                continue
            if saw_none:
                fail(f"{scene_id} mixes NONE with dialogue")
            parts = payload.split(" | ")
            if len(parts) != 3 or not re.fullmatch(r"DIALOGUE-\d{4}", parts[0]) or not parts[1] or not parts[2]:
                fail(f"{scene_id} has a malformed DIALOGUE line")
            dialogue_lines.append({"dialogue_block_id": parts[0], "speaker": parts[1], "text": parts[2]})
        if not saw_none and not dialogue_lines:
            fail(f"{scene_id} lacks its ordered DIALOGUE block")
        if index >= len(lines) or not lines[index].startswith("SOUND: "):
            fail(f"{scene_id} lacks its ordered SOUND block")
        sound = lines[index].removeprefix("SOUND: ")
        index += 1
        sections.append({"scene_id": scene_id, "action": action, "dialogue": dialogue_lines, "sound": sound})
    return {"arc_id": arc_id, "sections": sections}


def validate_markdown(docs: list[str], manifests: list[dict], scenes: list[dict], dialogue: list[dict]) -> None:
    if len(docs) != len(manifests):
        fail("screenplay Markdown count does not match shard manifests")
    scene_by_id = {scene["scene_id"]: scene for scene in scenes}
    dialogue_by_id = {block["dialogue_block_id"]: block for block in dialogue}
    seen_scenes: list[str] = []
    seen_dialogue: list[str] = []
    for doc_index, (text, manifest) in enumerate(zip(docs, manifests), 1):
        parsed = parse_screenplay(text, f"screenplay shard {doc_index}")
        section_ids = [section["scene_id"] for section in parsed["sections"]]
        if parsed["arc_id"] != manifest["arc_id"] or section_ids != manifest["scene_ids"]:
            fail("screenplay Markdown scene sections do not match shard manifest")
        seen_scenes.extend(section_ids)
        for section in parsed["sections"]:
            scene = scene_by_id[section["scene_id"]]
            if section["action"] != scene["observable_action"]:
                fail("Markdown action does not match scenes.jsonl")
            if section["sound"] != scene["sound"]:
                fail("Markdown sound does not match scenes.jsonl")
            markdown_ids = [entry["dialogue_block_id"] for entry in section["dialogue"]]
            for entry in section["dialogue"]:
                if entry["dialogue_block_id"] not in dialogue_by_id:
                    fail("unledgered Markdown dialogue")
                ledger = dialogue_by_id[entry["dialogue_block_id"]]
                if ledger["scene_id"] != section["scene_id"] or entry["speaker"] != ledger["speaker"] or entry["text"] != ledger["text"]:
                    fail("Markdown dialogue does not exactly match its ledger block")
            if markdown_ids != scene["dialogue_block_ids"]:
                fail("Markdown dialogue inventory does not match scenes.jsonl")
            seen_dialogue.extend(markdown_ids)
    if seen_scenes != [scene["scene_id"] for scene in scenes]:
        fail("screenplay Markdown global scene order mismatch")
    if seen_dialogue != [block["dialogue_block_id"] for block in dialogue] or len(seen_dialogue) != len(set(seen_dialogue)):
        fail("each dialogue ledger block must appear exactly once in Markdown")


def jsonl_sha256(records: list[dict]) -> str:
    payload = "".join(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n" for record in records)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def atomic_predicate(value: str, derivation: str) -> str:
    def sentence(text: str) -> str:
        return text.strip().rstrip(".") + "."

    if derivation == "identity":
        return value
    if derivation == "before_but" and " but " in value:
        return sentence(value.split(" but ", 1)[0])
    if derivation == "before_and" and " and " in value:
        return sentence(value.split(" and ", 1)[0])
    if derivation == "before_before" and " before " in value:
        return sentence(value.split(" before ", 1)[0])
    if derivation.startswith("after_but:") and " but " in value:
        subject = derivation.split(":", 1)[1]
        return sentence(subject + " " + value.split(" but ", 1)[1])
    if derivation.startswith("after_and:") and " and " in value:
        subject = derivation.split(":", 1)[1]
        return sentence(subject + " " + value.split(" and ", 1)[1])
    fail("approved atomic relation derivation does not resolve against its source field")


def derive_expected_atomic_relations(source_atoms: list[dict], adaptation_atoms: list[dict]) -> dict[tuple[str, str], dict]:
    source_by_id = {atom["atom_id"]: atom for atom in source_atoms}
    adaptation_by_id = {atom["atom_id"]: atom for atom in adaptation_atoms}
    if {item[0] for item in SOURCE_RELATION_PLAN} != set(source_by_id):
        fail("source atomic relation plan does not cover every approved source atom")
    if {item[0] for item in ADAPTATION_RELATION_PLAN} != set(adaptation_by_id):
        fail("adaptation atomic relation plan does not cover every approved adaptation atom")
    result: dict[tuple[str, str], dict] = {}
    for item in SOURCE_RELATION_PLAN + ADAPTATION_RELATION_PLAN:
        atom_id, relation_id, field, derivation, scene_id, actors, recipients, target, action_type, transformations, risks = item
        is_adaptation = atom_id.startswith("ATOM-ADP-")
        atom = adaptation_by_id[atom_id] if is_adaptation else source_by_id[atom_id]
        if field not in atom or not isinstance(atom[field], str):
            fail("atomic relation plan references a missing approved semantic field")
        key = (atom_id, relation_id)
        if key in result:
            fail("approved atomic relation inventory contains a duplicate relation identity")
        source_ids = list(atom["served_source_atom_ids"]) if is_adaptation else [atom_id]
        result[key] = {
            "scene_id": scene_id,
            "source_atom_ids": source_ids,
            "adaptation_atom_ids": [atom_id] if is_adaptation else [],
            "actors": list(actors),
            "recipients": list(recipients),
            "target": target,
            "action_predicate": atomic_predicate(atom[field], derivation),
            "predicate_evidence": {"atom_id": atom_id, "relation_id": relation_id, "field": field},
            "action_count": 1,
            "action_type": action_type,
            "state_preserving_transformations": list(transformations),
            "ai_risk_features": list(risks),
        }
    return result


def validate_action_claims(claims: list[dict], scenes: list[dict], source_atoms: list[dict], adaptation_atoms: list[dict]) -> list[str]:
    claim_ids = record_ids(claims, "claim_id", "action claim")
    if any(not re.fullmatch(r"ACTION-CLAIM-\d{4}", claim_id) for claim_id in claim_ids):
        fail("action claim ID format is invalid")
    scene_by_id = {scene["scene_id"]: scene for scene in scenes}
    source_by_id = {atom["atom_id"]: atom for atom in source_atoms}
    adaptation_by_id = {atom["atom_id"]: atom for atom in adaptation_atoms}
    expected_relations = derive_expected_atomic_relations(source_atoms, adaptation_atoms)
    actual_relation_keys: list[tuple[str, str]] = []
    claims_by_scene = {scene_id: [] for scene_id in scene_by_id}
    for claim in claims:
        if set(claim) != ACTION_CLAIM_FIELDS:
            fail("action claim fields differ from the closed semantic schema")
        if CLAIM_FORBIDDEN.search(json.dumps(claim, ensure_ascii=False)):
            fail("action claim contains concrete framing or camera language")
        scene = scene_by_id.get(claim["scene_id"])
        if scene is None:
            fail("action claim references unknown scene")
        source_ids = string_ids(claim["source_atom_ids"], f"{claim['claim_id']} source atoms")
        adaptation_ids = string_ids(claim["adaptation_atom_ids"], f"{claim['claim_id']} adaptation atoms", True)
        if any(atom_id not in source_by_id for atom_id in source_ids):
            fail("action claim references unknown source atom")
        if any(atom_id not in adaptation_by_id for atom_id in adaptation_ids):
            fail("action claim references unknown adaptation atom")
        if any(atom_id not in scene["adaptation_atom_ids"] for atom_id in adaptation_ids):
            fail("action claim adaptation atom is not owned by its scene")
        permitted_sources = set(scene["source_atom_ids"])
        for scene_adaptation_id in scene["adaptation_atom_ids"]:
            permitted_sources.update(adaptation_by_id[scene_adaptation_id]["served_source_atom_ids"])
        if any(atom_id not in permitted_sources for atom_id in source_ids):
            fail("action claim source atom is not owned by its scene")
        expected_anchors = [source_by_id[atom_id]["raw_anchors"][0]["segment_id"] + ":1" for atom_id in source_ids]
        if string_ids(claim["raw_anchor_refs"], f"{claim['claim_id']} raw anchors") != expected_anchors or any(anchor not in scene["raw_anchor_refs"] for anchor in expected_anchors):
            fail("action claim raw anchor ownership mismatch")
        actors = string_ids(claim["actors"], f"{claim['claim_id']} actors")
        recipients = string_ids(claim["recipients"], f"{claim['claim_id']} recipients", True)
        target = claim["target"]
        if not isinstance(target, str) or not target.strip() or not isinstance(claim["action_predicate"], str) or not claim["action_predicate"].strip():
            fail("action claim target or predicate is empty")
        support_records = [source_by_id[atom_id] for atom_id in source_ids] + [adaptation_by_id[atom_id] for atom_id in adaptation_ids]
        support_text = json.dumps(support_records, ensure_ascii=False).lower()
        if any(value.lower() not in support_text for value in actors + recipients + [target]):
            fail("action claim actor recipient or target lacks source support")
        if claim["action_type"] not in ACTION_TYPES or (claim["action_type"] == "approved_adaptation") != bool(adaptation_ids):
            fail("action claim type does not match its adaptation ownership")
        evidence = claim["predicate_evidence"]
        if not isinstance(evidence, dict) or set(evidence) != PREDICATE_EVIDENCE_FIELDS or type(claim["action_count"]) is not int or claim["action_count"] != 1:
            fail("action claim must resolve to one approved atomic predicate relation")
        evidence_atom_id = evidence.get("atom_id")
        evidence_relation_id = evidence.get("relation_id")
        evidence_field = evidence.get("field")
        relation_key = (evidence_atom_id, evidence_relation_id)
        if relation_key not in expected_relations:
            fail("action claim references an unapproved atomic relation")
        expected = expected_relations[relation_key]
        if evidence_field != expected["predicate_evidence"]["field"]:
            fail("action claim must resolve to one approved atomic predicate relation")
        predicate = claim["action_predicate"]
        if predicate != expected["action_predicate"]:
            fail("action claim predicate lacks exact cited semantic support")
        predicate_text = predicate.lower()
        if any(value.lower() not in predicate_text for value in actors + recipients + [target]):
            fail("action claim predicate does not preserve actor action target relation")
        transformations = string_ids(claim["state_preserving_transformations"], f"{claim['claim_id']} transformations")
        if any(category not in TRANSFORMATION_CATEGORIES for category in transformations):
            fail("action claim uses a non-semantic or unapproved transformation category")
        risks = string_ids(claim["ai_risk_features"], f"{claim['claim_id']} AI risks", True)
        if any(feature not in AI_RISK_FEATURES for feature in risks):
            fail("action claim uses an unknown AI risk feature")
        for field in ("scene_id", "source_atom_ids", "adaptation_atom_ids", "actors", "recipients", "target", "predicate_evidence", "action_count", "action_type", "state_preserving_transformations", "ai_risk_features"):
            if claim[field] != expected[field]:
                fail("action claim does not match approved atomic relation identity")
        actual_relation_keys.append(relation_key)
        claims_by_scene[claim["scene_id"]].append(claim["claim_id"])
    if any(not claim_ids_for_scene for claim_ids_for_scene in claims_by_scene.values()):
        fail("every scene must own at least one approved action claim")
    relation_counts = Counter(actual_relation_keys)
    if any(count > 1 for count in relation_counts.values()):
        fail("atomic relation inventory has duplicate claim coverage")
    if set(actual_relation_keys) != set(expected_relations):
        fail("atomic relation inventory is missing required claim coverage")
    return claim_ids


def validate_fixture(scenes: list[dict], dialogue: list[dict], action_claims: list[dict], action_claims_hash: str, continuity: dict, manifests: list[dict], docs: list[str], state: dict, source_atoms: list[dict], dialogue_registry: dict, beats: list[dict], adaptation_atoms: list[dict], arcs: list[dict], package: dict, foundation_qc: dict, screenplay_qc: dict) -> None:
    check_forbidden({"scenes": scenes, "dialogue": dialogue, "continuity": continuity, "manifests": manifests})
    source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    spans_by_atom = validate_dialogue_registry(dialogue_registry, source_atoms, source_hash)
    action_claim_ids = validate_action_claims(action_claims, scenes, source_atoms, adaptation_atoms)
    if jsonl_sha256(action_claims) != action_claims_hash:
        fail("approved action claims content hash mismatch")
    stage_06 = state.get("stages", {}).get("stage_06", {})
    stage_07 = state.get("stages", {}).get("stage_07", {})
    if state.get("project_id") != "stage-07-green-fixture" or state.get("current_stage") != 8 or stage_06.get("status") != "approved" or stage_07.get("status") != "approved":
        fail("workflow gate does not preserve approved Stage 6 and Stage 7")
    decisions = {item.get("decision_id"): item for item in state.get("pending_decisions", []) if isinstance(item, dict)}
    decision_06 = decisions.get("DEC-006-001", {})
    decision_07 = decisions.get("DEC-007-001", {})
    if decision_06.get("status") != "approved" or decision_06.get("resolution") is None or decision_07.get("status") != "approved" or decision_07.get("resolution", {}).get("outcome") != "approved":
        fail("live Stage-6 approval decision is unresolved")
    foundation_path = stage_06.get("artifact_manifest")
    if foundation_path != "05-story-foundation/foundation-qc.json" or foundation_path not in state.get("approved_artifacts", []) or not (PKG / foundation_path).is_file() or foundation_qc.get("inputs", {}).get("source_sha256") != source_hash:
        fail("live Stage-6 approval artifact path or source hash is inconsistent")
    if package.get("project_id") != state.get("project_id") or package.get("artifact_count") != len(package.get("artifacts", [])):
        fail("package manifest project ID or artifact count mismatches")
    if any(not (PKG / artifact.get("path", "")).is_file() for artifact in package.get("artifacts", [])):
        fail("package manifest path does not resolve")
    claims_path = "06-screenplay/approved-action-claims.jsonl"
    qc_path = "06-screenplay/screenplay-qc.json"
    claims_identity = {"path": claims_path, "sha256": action_claims_hash, "decision_id": "DEC-007-001"}
    decision_artifacts = {item.get("path"): item for item in decision_07["resolution"].get("approved_artifacts", []) if isinstance(item, dict)}
    if decision_artifacts.get(claims_path) != {"path": claims_path, "sha256": action_claims_hash}:
        fail("DEC-007 approved action claim evidence hash mismatch")
    qc_hash = hashlib.sha256((SCREENPLAY / "screenplay-qc.json").read_bytes()).hexdigest()
    qc_identity = {"path": qc_path, "sha256": qc_hash, "decision_id": "DEC-007-001"}
    if decision_artifacts.get(qc_path) != {"path": qc_path, "sha256": qc_hash}:
        fail("DEC-007 screenplay QC evidence hash mismatch")
    if claims_identity not in stage_07.get("approved_artifacts", []) or claims_identity not in state.get("approved_artifacts", []) or qc_identity not in stage_07.get("approved_artifacts", []) or qc_identity not in state.get("approved_artifacts", []):
        fail("workflow Stage-7 approved artifact identity mismatch")
    package_by_path = {artifact.get("path"): artifact for artifact in package.get("artifacts", [])}
    package_claim = package_by_path.get(claims_path, {})
    package_qc = package_by_path.get(qc_path, {})
    if package_claim.get("sha256") != action_claims_hash or package_claim.get("approved_by") != "DEC-007-001" or package_qc.get("sha256") != qc_hash or package_qc.get("approved_by") != "DEC-007-001":
        fail("package Stage-7 approved artifact identity mismatch")
    if screenplay_qc.get("approved_action_claims") != claims_identity:
        fail("screenplay QC approved action claim identity mismatch")

    scene_ids = record_ids(scenes, "scene_id", "scene")
    dialogue_ids = record_ids(dialogue, "dialogue_block_id", "dialogue")
    if any(not re.fullmatch(r"SCENE-\d{4}", scene_id) for scene_id in scene_ids) or [scene["order"] for scene in scenes] != list(range(1, len(scenes) + 1)):
        fail("scene IDs or order are invalid")
    source_by_id = {atom["atom_id"]: atom for atom in source_atoms}
    beat_by_id = {beat["beat_id"]: beat for beat in beats}
    adaptation_by_id = {atom["atom_id"]: atom for atom in adaptation_atoms}
    arc_by_id = {arc["arc_id"]: arc for arc in arcs}
    all_beats: list[str] = []
    all_sources: list[str] = []
    all_adaptations: list[str] = []
    for scene in scenes:
        if set(scene) != SCENE_FIELDS:
            fail("scene fields differ from the closed schema")
        beat_ids = string_ids(scene["beat_ids"], f"{scene['scene_id']} beats")
        source_ids = string_ids(scene["source_atom_ids"], f"{scene['scene_id']} source atoms")
        adaptation_ids = string_ids(scene["adaptation_atom_ids"], f"{scene['scene_id']} adaptation atoms", True)
        if scene["arc_id"] not in arc_by_id or any(beat_id not in beat_by_id for beat_id in beat_ids):
            fail("scene references an unknown beat or arc")
        if any(source_id not in source_by_id for source_id in source_ids):
            fail("scene references an unknown source atom")
        if any(atom_id not in adaptation_by_id for atom_id in adaptation_ids):
            fail("scene references an unknown adaptation atom")
        if any(beat_by_id[beat_id]["arc_id"] != scene["arc_id"] for beat_id in beat_ids):
            fail("scene beat belongs to the wrong arc")
        if source_ids != [atom_id for beat_id in beat_ids for atom_id in beat_by_id[beat_id]["source_atom_ids"]]:
            fail("scene source atoms do not reciprocally match its beats")
        if adaptation_ids != [atom_id for beat_id in beat_ids for atom_id in beat_by_id[beat_id]["adaptation_atom_ids"]]:
            fail("scene adaptation atoms do not reciprocally match its beats")
        if set(source_ids) - set(arc_by_id[scene["arc_id"]]["primary_atom_ids"]):
            fail("scene source ownership conflicts with arc")
        anchor_ids = set(source_ids)
        for adaptation_id in adaptation_ids:
            anchor_ids.update(adaptation_by_id[adaptation_id]["served_source_atom_ids"])
        expected_anchors = [atom["raw_anchors"][0]["segment_id"] + ":1" for atom in source_atoms if atom["atom_id"] in anchor_ids]
        if string_ids(scene["raw_anchor_refs"], f"{scene['scene_id']} raw anchors") != expected_anchors:
            fail("scene did not re-read the exact raw source anchors")
        if any(not isinstance(scene[key], str) or not scene[key] for key in ("scene_goal", "conflict", "observable_action", "sound")):
            fail("scene lacks goal, conflict, action, or sound")
        validate_state(scene["start_state"], scene["scene_id"] + " start")
        validate_state(scene["end_state"], scene["scene_id"] + " end")
        if any(block_id not in dialogue_ids for block_id in string_ids(scene["dialogue_block_ids"], "scene dialogue", True)):
            fail("scene references unknown dialogue")
        all_beats.extend(beat_ids); all_sources.extend(source_ids); all_adaptations.extend(adaptation_ids)
    if all_beats != [beat["beat_id"] for beat in beats] or all_sources != [atom["atom_id"] for atom in source_atoms] or all_adaptations != [atom["atom_id"] for atom in adaptation_atoms]:
        fail("scenes do not cover approved inventories exactly in order")

    dialogue_by_scene = {scene_id: [] for scene_id in scene_ids}
    for block in dialogue:
        if set(block) != DIALOGUE_FIELDS or block.get("scene_id") not in dialogue_by_scene or block.get("provenance_type") not in {"source_direct", "approved_bridge"}:
            fail("dialogue schema, scene reference, or provenance type is invalid")
        cited = string_ids(block["source_atom_ids"], "dialogue source atoms")
        if any(atom_id not in source_by_id for atom_id in cited):
            fail("dialogue references unknown source atom")
        validate_source_basis(block["source_basis"], source_by_id, cited, block["dialogue_block_id"])
        if block["provenance_type"] == "source_direct":
            if block["adaptation_atom_id"] is not None or block["claim_ids"]:
                fail("source-direct dialogue may not cite an adaptation bridge")
            scene_sources = next(scene["source_atom_ids"] for scene in scenes if scene["scene_id"] == block["scene_id"])
            if any(atom_id not in scene_sources for atom_id in cited):
                fail("source-direct dialogue atom is not carried by its scene")
            validate_direct_anchor(block, source_by_id, source_hash, spans_by_atom)
        else:
            if block.get("raw_anchor") is not None:
                fail("approved-bridge dialogue may not carry a direct raw anchor")
            adaptation_id = block.get("adaptation_atom_id")
            if adaptation_id not in adaptation_by_id or not block.get("claim_ids"):
                fail("bridge dialogue references an unapproved or missing adaptation atom")
            atom = adaptation_by_id[adaptation_id]
            scene_beats = next(scene["beat_ids"] for scene in scenes if scene["scene_id"] == block["scene_id"])
            if any(beat_id not in scene_beats for beat_id in atom["beat_ids"]):
                fail("bridge dialogue adaptation atom is not approved for the scene beat")
            claims = {claim["claim_id"]: claim for claim in atom["claims"]}
            if any(claim_id not in claims for claim_id in block["claim_ids"]):
                fail("bridge dialogue references a missing adaptation claim")
            if atom["served_source_atom_ids"] != cited or atom["claims"][0]["source_basis"] != block["source_basis"]:
                fail("bridge dialogue does not retain approved claim/source basis")
            support = " ".join(str(basis["value"]).lower() for basis in block["source_basis"]) + " " + " ".join(claims[claim_id]["claim_text"].lower() for claim_id in block["claim_ids"])
            if any(word not in support for word in re.findall(r"[a-z]{5,}", block["text"].lower())):
                fail("dialogue injects an unledgered new fact")
        dialogue_by_scene[block["scene_id"]].append(block["dialogue_block_id"])
    if any(dialogue_by_scene[scene_id] != next(scene for scene in scenes if scene["scene_id"] == scene_id)["dialogue_block_ids"] for scene_id in scene_ids):
        fail("scene/dialogue reciprocal maps mismatch")

    if set(continuity) != {"state_schema", "scenes", "handoffs"} or continuity["state_schema"] != ["story_state", "location_state", "objective_state", "material_state"]:
        fail("continuity schema is invalid")
    if set(continuity["scenes"]) != set(scene_ids) or len(continuity["handoffs"]) != len(scenes) - 1:
        fail("continuity inventory mismatch")
    for index, scene in enumerate(scenes):
        if continuity["scenes"][scene["scene_id"]] != {"start_state": scene["start_state"], "end_state": scene["end_state"]}:
            fail("continuity record differs from scene state")
        if index:
            prior = scenes[index - 1]
            expected_handoff = {"from_scene_id": prior["scene_id"], "to_scene_id": scene["scene_id"], "state": prior["end_state"], "arc_boundary": prior["arc_id"] != scene["arc_id"]}
            if prior["end_state"] != scene["start_state"] or continuity["handoffs"][index - 1] != expected_handoff:
                fail("scene handoff mismatch")
    if continuity["handoffs"][1]["arc_boundary"] is not True:
        fail("arc boundary handoff is missing")

    if len(manifests) != len(arcs):
        fail("shard manifest count differs from approved arcs")
    for index, manifest in enumerate(manifests):
        arc = arcs[index]
        expected_scene_ids = [scene["scene_id"] for scene in scenes if scene["arc_id"] == arc["arc_id"]]
        expected_beat_ids = [beat["beat_id"] for beat in beats if beat["arc_id"] == arc["arc_id"]]
        if manifest.get("arc_id") != arc["arc_id"] or manifest.get("scene_ids") != expected_scene_ids or manifest.get("beat_ids") != expected_beat_ids or manifest.get("source_atom_ids") != arc["primary_atom_ids"]:
            fail("shard manifest mismatch")
        expected_adaptations = [atom["atom_id"] for atom in adaptation_atoms if any(beat_id in expected_beat_ids for beat_id in atom["beat_ids"])]
        if manifest.get("adaptation_atom_ids") != expected_adaptations or manifest.get("source_provenance", {}).get("source_sha256") != source_hash:
            fail("shard manifest adaptation inventory or source lock mismatch")
        expected_claim_ids = [claim["claim_id"] for claim in action_claims if claim["scene_id"] in expected_scene_ids]
        if manifest.get("approved_action_claim_ids") != expected_claim_ids or manifest.get("approved_action_claims") != {"path": "../../approved-action-claims.jsonl", "sha256": action_claims_hash, "decision_id": "DEC-007-001"} or "../../approved-action-claims.jsonl" not in manifest.get("files", []):
            fail("screenplay shard approved action claim link mismatch")
        expected_counts = {"scenes": len(expected_scene_ids), "beats": len(expected_beat_ids), "source_atoms": len(arc["primary_atom_ids"]), "adaptation_atoms": len(expected_adaptations), "approved_action_claims": len(expected_claim_ids), "files": 6}
        if manifest.get("counts") != expected_counts:
            fail("shard manifest counts mismatch")
        if any(not (SCREENPLAY / "shards" / manifest["shard_id"] / relative).resolve().is_file() for relative in manifest.get("files", [])):
            fail("shard manifest file path does not resolve")

    validate_markdown(docs, manifests, scenes, dialogue)
    required_qc = {"markdown_sections_match_manifests", "markdown_blocks_match_scenes", "markdown_dialogue_matches_ledger", "source_direct_dialogue_exact_anchor", "source_direct_speaker_verified", "forbidden_production_fields_absent", "approved_action_claims_schema_valid", "approved_action_claims_semantic_scope_valid", "approved_action_claims_atomic_actions_valid", "approved_action_claims_exact_relation_multiset_valid", "approved_action_claims_hash_locked"}
    if screenplay_qc.get("decision", {}).get("status") != "needs_review" or screenplay_qc.get("decision", {}).get("next_stage_permitted") is not False or any(screenplay_qc.get("validation", {}).get(key) is not True for key in required_qc):
        fail("screenplay QC does not record required deep validation and needs_review")
    expected_inventory = {"shards": 2, "scenes": len(scenes), "beats": len(beats), "source_atoms": len(source_atoms), "adaptation_atoms": len(adaptation_atoms), "dialogue_blocks": len(dialogue), "approved_bridge_dialogue_blocks": sum(block["provenance_type"] == "approved_bridge" for block in dialogue), "approved_action_claims": len(action_claim_ids), "missing_support": len(screenplay_qc.get("missing_support", []))}
    if screenplay_qc.get("inventories") != expected_inventory:
        fail("screenplay QC inventory mismatch")


def expect_failure(name: str, expected: str, action) -> None:
    try:
        action()
    except AssertionError as exc:
        if expected not in str(exc):
            fail(f"negative test {name} failed with wrong message: {exc}")
        return
    fail(f"negative test {name} unexpectedly passed")


def main() -> None:
    scenes = rows(SCREENPLAY / "scenes.jsonl")
    dialogue = rows(SCREENPLAY / "dialogue-provenance.jsonl")
    action_claims = rows(SCREENPLAY / "approved-action-claims.jsonl")
    action_claims_hash = hashlib.sha256((SCREENPLAY / "approved-action-claims.jsonl").read_bytes()).hexdigest()
    continuity = obj(SCREENPLAY / "scene-continuity.json")
    state = obj(PKG / "workflow-state.json")
    package = obj(PKG / "package-manifest.json")
    source_atoms = rows(PKG / "03-story-atoms" / "story-atoms.jsonl")
    dialogue_registry = obj(PKG / "03-story-atoms" / "verbatim-dialogue-spans.json")
    beats = rows(PKG / "05-story-foundation" / "adaptation-beats.jsonl")
    adaptations = rows(PKG / "05-story-foundation" / "adaptation-atoms.jsonl")
    arcs = obj(PKG / "04-story-graph" / "story-arcs.json")["arcs"]
    foundation_qc = obj(PKG / "05-story-foundation" / "foundation-qc.json")
    screenplay_qc = obj(SCREENPLAY / "screenplay-qc.json")
    manifests = [obj(SCREENPLAY / "shards" / f"SCREENPLAY-SHARD-{index:03d}" / "manifest.json") for index in range(1, 3)]
    docs = [(SCREENPLAY / "shards" / manifest["shard_id"] / "screenplay.md").read_text(encoding="utf-8") for manifest in manifests]

    args = [action_claims, action_claims_hash, continuity, manifests, docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc]
    validate_fixture(scenes, dialogue, *args)

    bad_scenes = copy.deepcopy(scenes); bad_scenes[0]["beat_ids"] = ["BEAT-9999"]
    expect_failure("unknown beat", "unknown beat", lambda: validate_fixture(bad_scenes, dialogue, *args))
    bad_claims = copy.deepcopy(action_claims); bad_claims[0]["source_atom_ids"] = ["ATOM-SRC-9999"]
    expect_failure("unknown source atom", "action claim references unknown source atom", lambda: validate_fixture(scenes, dialogue, bad_claims, jsonl_sha256(bad_claims), continuity, manifests, docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))
    bad_continuity = copy.deepcopy(continuity); bad_continuity["handoffs"][0]["state"]["location_state"] = "elsewhere"
    expect_failure("handoff mismatch", "handoff mismatch", lambda: validate_fixture(scenes, dialogue, action_claims, action_claims_hash, bad_continuity, manifests, docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))
    bad_dialogue = copy.deepcopy(dialogue); bad_dialogue[0]["adaptation_atom_id"] = "ATOM-ADP-9999"
    expect_failure("unapproved bridge", "unapproved or missing adaptation atom", lambda: validate_fixture(scenes, bad_dialogue, *args))
    bad_dialogue = copy.deepcopy(dialogue); bad_dialogue[0]["text"] = "My childhood taught me to abandon the beacon."
    expect_failure("unledgered fact", "unledgered new fact", lambda: validate_fixture(scenes, bad_dialogue, *args))
    bad_scenes = copy.deepcopy(scenes); bad_scenes[0]["sound"] = "Camera pushes forward."
    expect_failure("forbidden JSON instruction", "forbidden production instruction in prose", lambda: validate_fixture(bad_scenes, dialogue, *args))
    bad_manifests = copy.deepcopy(manifests); bad_manifests[0]["source_atom_ids"] = bad_manifests[0]["source_atom_ids"][:-1]
    expect_failure("shard mismatch", "shard manifest mismatch", lambda: validate_fixture(scenes, dialogue, action_claims, action_claims_hash, continuity, bad_manifests, docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))
    bad_state = copy.deepcopy(state); next(item for item in bad_state["pending_decisions"] if item["decision_id"] == "DEC-006-001")["resolution"] = None
    expect_failure("unresolved Stage-6 approval", "live Stage-6 approval decision is unresolved", lambda: validate_fixture(scenes, dialogue, action_claims, action_claims_hash, continuity, manifests, docs, bad_state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))

    bad_docs = copy.deepcopy(docs); bad_docs[0] = bad_docs[0].replace("SOUND: Water rises.", "DIALOGUE: DIALOGUE-9999 | Nera | Unsupported line.\nSOUND: Water rises.")
    expect_failure("unledgered Markdown dialogue", "unledgered Markdown dialogue", lambda: validate_fixture(scenes, dialogue, action_claims, action_claims_hash, continuity, manifests, bad_docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))
    bad_docs = copy.deepcopy(docs); bad_docs[1] = bad_docs[1].replace("ACTION: Lio turns from the flooded low road and takes the cliff route.", "ACTION: Lio remains beside the flooded low road.")
    expect_failure("Markdown action mismatch", "Markdown action does not match", lambda: validate_fixture(scenes, dialogue, action_claims, action_claims_hash, continuity, manifests, bad_docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))
    bad_docs = copy.deepcopy(docs); bad_docs[1] = bad_docs[1].replace("## SCENE SCENE-0003", "## SCENE SCENE-9999")
    expect_failure("wrong Markdown scene section", "scene sections do not match", lambda: validate_fixture(scenes, dialogue, action_claims, action_claims_hash, continuity, manifests, bad_docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))
    bad_docs = copy.deepcopy(docs); bad_docs[1] = bad_docs[1].replace("ACTION: Lio turns", "ACTION: Camera follows Lio as he turns")
    expect_failure("forbidden Markdown instruction", "forbidden production instruction in Markdown", lambda: validate_fixture(scenes, dialogue, action_claims, action_claims_hash, continuity, manifests, bad_docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))

    forged_claims = copy.deepcopy(action_claims); forged_claims[0], forged_claims[1] = forged_claims[1], forged_claims[0]; forged_hash = jsonl_sha256(forged_claims)
    forged_qc = copy.deepcopy(screenplay_qc); forged_qc["approved_action_claims"]["sha256"] = forged_hash
    forged_state = copy.deepcopy(state)
    for collection in (forged_state["stages"]["stage_07"]["approved_artifacts"], forged_state["approved_artifacts"]):
        next(item for item in collection if isinstance(item, dict) and item.get("path") == "06-screenplay/approved-action-claims.jsonl")["sha256"] = forged_hash
    forged_package = copy.deepcopy(package); next(item for item in forged_package["artifacts"] if item.get("path") == "06-screenplay/approved-action-claims.jsonl")["sha256"] = forged_hash
    forged_manifests = copy.deepcopy(manifests)
    for manifest in forged_manifests:
        manifest["approved_action_claims"]["sha256"] = forged_hash
    forged_manifests[0]["approved_action_claim_ids"][:2] = list(reversed(forged_manifests[0]["approved_action_claim_ids"][:2]))
    expect_failure("forged claim with coordinated mutable metadata", "DEC-007 approved action claim evidence hash mismatch", lambda: validate_fixture(scenes, dialogue, forged_claims, forged_hash, continuity, forged_manifests, docs, forged_state, source_atoms, dialogue_registry, beats, adaptations, arcs, forged_package, foundation_qc, forged_qc))

    expect_failure("approved action claim content hash mismatch", "approved action claims content hash mismatch", lambda: validate_fixture(scenes, dialogue, action_claims, "0" * 64, continuity, manifests, docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))
    bad_claims = copy.deepcopy(action_claims); bad_claims[0]["raw_anchor_refs"] = ["SEG-99999:1"]
    expect_failure("unknown action claim raw anchor", "action claim raw anchor ownership mismatch", lambda: validate_fixture(scenes, dialogue, bad_claims, jsonl_sha256(bad_claims), continuity, manifests, docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))
    bad_claims = copy.deepcopy(action_claims); bad_claims[0]["action_predicate"] = "medium view with camera pan"
    expect_failure("concrete framing in action claim", "action claim contains concrete framing or camera language", lambda: validate_fixture(scenes, dialogue, bad_claims, jsonl_sha256(bad_claims), continuity, manifests, docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))
    bad_claims = copy.deepcopy(action_claims); bad_claims[0]["action_predicate"] = "betrays Nera and destroys the beacon"
    expect_failure("unsupported malicious action predicate", "action claim predicate lacks exact cited semantic support", lambda: validate_fixture(scenes, dialogue, bad_claims, jsonl_sha256(bad_claims), continuity, manifests, docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))
    bad_claims = copy.deepcopy(action_claims); bad_claims[1]["actors"] = ["council"]
    expect_failure("predicate actor action target relation mismatch", "action claim predicate does not preserve actor action target relation", lambda: validate_fixture(scenes, dialogue, bad_claims, jsonl_sha256(bad_claims), continuity, manifests, docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))
    bad_claims = copy.deepcopy(action_claims); bad_claims[0]["action_count"] = 2
    expect_failure("multiple actions declared in one claim", "action claim must resolve to one approved atomic predicate relation", lambda: validate_fixture(scenes, dialogue, bad_claims, jsonl_sha256(bad_claims), continuity, manifests, docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))
    bad_claims = copy.deepcopy(action_claims); claim = next(item for item in bad_claims if item["claim_id"] == "ACTION-CLAIM-0013"); claim.update({"action_predicate":"Lio aligned the star map with a brass wall mark, and the hidden fuel store opened.","predicate_evidence":{"atom_id":"ATOM-SRC-0007","relation_id":"SRC-0007-trigger","field":"raw_anchor_exact_text"},"action_type":"source_event","target":"hidden fuel store"})
    expect_failure("compound alignment and store-opening predicate", "action claim must resolve to one approved atomic predicate relation", lambda: validate_fixture(scenes, dialogue, bad_claims, jsonl_sha256(bad_claims), continuity, manifests, docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))
    bad_claims = copy.deepcopy(action_claims); claim = next(item for item in bad_claims if item["claim_id"] == "ACTION-CLAIM-0020"); claim.update({"action_predicate":"Lio and Nera fitted the wick and fuel, and Lio relit the beacon before sunset.","predicate_evidence":{"atom_id":"ATOM-SRC-0010","relation_id":"SRC-0010-trigger","field":"raw_anchor_exact_text"},"action_type":"source_event","target":"beacon"})
    expect_failure("compound fitting and relighting predicate", "action claim must resolve to one approved atomic predicate relation", lambda: validate_fixture(scenes, dialogue, bad_claims, jsonl_sha256(bad_claims), continuity, manifests, docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))
    bad_claims = [claim for claim in copy.deepcopy(action_claims) if claim["claim_id"] != "ACTION-CLAIM-0002"]
    expect_failure("missing non-ARC2 source relation", "atomic relation inventory is missing required claim coverage", lambda: validate_fixture(scenes, dialogue, bad_claims, jsonl_sha256(bad_claims), continuity, manifests, docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))
    bad_claims = copy.deepcopy(action_claims); duplicate = copy.deepcopy(bad_claims[0]); duplicate["claim_id"] = "ACTION-CLAIM-0002"; bad_claims[1] = duplicate
    expect_failure("duplicate evidence under a different claim ID", "atomic relation inventory has duplicate claim coverage", lambda: validate_fixture(scenes, dialogue, bad_claims, jsonl_sha256(bad_claims), continuity, manifests, docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))
    bad_claims = [claim for claim in copy.deepcopy(action_claims) if claim["claim_id"] != "ACTION-CLAIM-0005"]
    expect_failure("missing approved pause adaptation relation", "atomic relation inventory is missing required claim coverage", lambda: validate_fixture(scenes, dialogue, bad_claims, jsonl_sha256(bad_claims), continuity, manifests, docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))
    bad_claims = [claim for claim in copy.deepcopy(action_claims) if claim["claim_id"] != "ACTION-CLAIM-0010"]
    expect_failure("missing approved turn-away adaptation relation", "atomic relation inventory is missing required claim coverage", lambda: validate_fixture(scenes, dialogue, bad_claims, jsonl_sha256(bad_claims), continuity, manifests, docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))
    bad_claims = copy.deepcopy(action_claims); invented = copy.deepcopy(bad_claims[0]); invented["claim_id"] = "ACTION-CLAIM-9998"; invented["predicate_evidence"]["relation_id"] = "SRC-0001-invented"; bad_claims.append(invented)
    expect_failure("extra invented atomic relation", "action claim references an unapproved atomic relation", lambda: validate_fixture(scenes, dialogue, bad_claims, jsonl_sha256(bad_claims), continuity, manifests, docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))

    atom = source_atoms[1]; anchor = atom["raw_anchors"][0]; locator = anchor["text_locator"]
    span = {"span_id": "DIALOGUE-SPAN-0001", "speaker": "Nera", "source_id": anchor["source_id"], "source_sha256": anchor["source_sha256"], "segment_id": anchor["segment_id"], "cache_path": anchor["cache_path"], "char_start": 0, "char_end": len(locator["exact_text"]), "exact_text": locator["exact_text"]}
    registered = copy.deepcopy(dialogue_registry); registered["atoms"][1]["spans"] = [span]
    direct_anchor = {"dialogue_span_id": span["span_id"], "source_id": span["source_id"], "source_sha256": span["source_sha256"], "segment_id": span["segment_id"], "cache_path": span["cache_path"], "line_start": 1, "line_end": 1, "exact_text": span["exact_text"], "char_start": span["char_start"], "char_end": span["char_end"]}
    direct = copy.deepcopy(dialogue[0]); direct.update({"scene_id": "SCENE-0001", "speaker": "Nera", "text": "Nera offered the old relay star map.", "provenance_type": "source_direct", "source_atom_ids": [atom["atom_id"]], "adaptation_atom_id": None, "claim_ids": [], "source_basis": [{"source_atom_id": atom["atom_id"], "field": "event", "value": atom["event"]}], "raw_anchor": direct_anchor})
    expect_failure("recombined source-direct words", "not an exact anchored substring", lambda: validate_fixture(scenes, [direct], action_claims, action_claims_hash, continuity, manifests, docs, state, source_atoms, registered, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))

    narration = copy.deepcopy(direct); narration["text"] = locator["exact_text"]; narration["speaker"] = "Lio"
    expect_failure("source narration masquerading as direct dialogue", "not a verified source dialogue span", lambda: validate_fixture(scenes, [narration], action_claims, action_claims_hash, continuity, manifests, docs, state, source_atoms, dialogue_registry, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))

    wrong_speaker = copy.deepcopy(direct); wrong_speaker["text"] = locator["exact_text"]; wrong_speaker["speaker"] = "Lio"
    expect_failure("source-direct speaker mismatch", "speaker does not match verified dialogue span", lambda: validate_fixture(scenes, [wrong_speaker], action_claims, action_claims_hash, continuity, manifests, docs, state, source_atoms, registered, beats, adaptations, arcs, package, foundation_qc, screenplay_qc))

    print("PASS: Stage-7 integration package; 33/33 manifest paths, exact 23-of-23 atomic relation multiset coverage across all 11 source atoms and 2 approved adaptation supplements, one-main-action claims with exact cited predicate relations, immutable DEC-007 path/hash evidence across workflow/package/QC/both shards, zero Stage-8 entity IDs or framing instructions, 2 Markdown shards, 5 scenes, 10 beats, 4 continuous handoffs, live Stage-7 approval with historical QC needs_review, and 29 named negative tests passed.")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1)
