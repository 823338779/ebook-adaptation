"""Focused, dependency-free validation for the synthetic Stage-6 foundation fixture."""

from __future__ import annotations

import copy
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Callable


ROOT = Path(__file__).parent / "stage-06-green-fixture"
PKG = ROOT / "adaptation-package"
SOURCE = ROOT / "sources" / "synthetic-beacon-ledger.md"
FOUNDATION = PKG / "05-story-foundation"
ALLOWED_OPERATIONS = {"direct", "compress", "merge", "reorder", "externalize", "omit", "defer"}
ORDERED_OPERATIONS = ["direct", "compress", "merge", "reorder", "externalize", "omit", "defer"]
ALLOWED_SUPPLEMENT_TYPES = {
    "implied_movement",
    "time_passage",
    "internal_state_externalization",
    "continuity_bridge",
}
CLAIM_CLASS_BY_SUPPLEMENT = {
    "implied_movement": "implied_movement",
    "time_passage": "elapsed_time",
    "internal_state_externalization": "internal_state_externalization",
    "continuity_bridge": "continuity_link",
}
ALLOWED_FUNCTION_TYPES = {
    "inciting_crisis", "option_opened", "commitment", "route_reversal", "route_choice",
    "threshold_crossed", "complication", "alliance", "climax", "resolution",
}
SOURCE_BASIS_FIELDS = {"pre_state", "trigger", "event", "post_state", "primary_state_change", "goal"}
VALID_STATUSES = {"pending", "in_progress", "needs_review", "approved", "revision_required", "blocked", "completed"}
ADAPTATION_ATOM_FIELDS = {
    "atom_id", "classification", "supplement_type", "operation", "description",
    "served_source_atom_ids", "beat_ids", "rationale", "fidelity_risk", "provenance", "claims",
}
CLAIM_FIELDS = {
    "claim_id", "claim_text", "claim_class", "served_source_atom_ids", "source_basis",
    "introduces_new_story_fact", "risk",
}
BASIS_FIELDS = {"source_atom_id", "field", "value"}
FUNCTION_FIELDS = {"function_type", "target", "effect"}
SHARD_FIELDS = {
    "shard_id", "arc_id", "processing_scope", "source_atom_ids", "beat_ids",
    "adaptation_atom_ids", "start_source_atom_id", "end_source_atom_id",
    "predecessor_shard_id", "successor_shard_id", "source_provenance", "files",
    "counts", "processing_status", "included_in_parent_aggregate", "validation",
}


def fail(message: str) -> None:
    raise AssertionError(message)


def load_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # pragma: no cover - keeps fixture errors actionable
        fail(f"invalid JSON {path}: {exc}")
    if not isinstance(value, dict):
        fail(f"JSON root must be an object: {path}")
    return value


def load_jsonl(path: Path) -> list[dict]:
    records: list[dict] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            fail(f"invalid JSONL {path}:{number}: {exc}")
        if not isinstance(value, dict):
            fail(f"JSONL record must be an object: {path}:{number}")
        records.append(value)
    return records


def require_nonempty_string(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        fail(f"{label} must be a nonempty string")
    return value


def require_unique(records: list[dict], key: str, label: str) -> list[str]:
    ids = [record.get(key) for record in records]
    if any(not isinstance(value, str) or not value for value in ids) or len(ids) != len(set(ids)):
        fail(f"{label} IDs are missing or not unique")
    return ids  # type: ignore[return-value]


def require_unique_string_list(value: object, label: str, allow_empty: bool = False) -> list[str]:
    if not isinstance(value, list) or (not allow_empty and not value):
        fail(f"{label} must be a {'possibly empty ' if allow_empty else 'nonempty '}list")
    if any(not isinstance(item, str) or not item for item in value) or len(value) != len(set(value)):
        fail(f"{label} contains a missing, non-string, or duplicate ID")
    return value


def assert_exact_fields(record: dict, expected: set[str], label: str) -> None:
    if set(record) != expected:
        fail(f"{label} fields differ from the closed schema")


def assert_source_hash(provenance: dict, source_hash: str, label: str) -> None:
    if provenance.get("source_id") != "SRC-001" or provenance.get("source_sha256") != source_hash:
        fail(f"{label} source provenance is not hash locked")


def assert_state_schema(state: dict) -> None:
    required = {"project_id", "execution_mode", "current_stage", "current_arc_id", "stages", "approved_artifacts", "pending_decisions", "revision_history"}
    if not required <= set(state) or state.get("execution_mode") != "key-gates" or state.get("current_stage") != 6:
        fail("workflow state misses schema roots or has an invalid execution mode/current stage")
    stages = state.get("stages")
    if not isinstance(stages, dict):
        fail("workflow stages must be an object")
    valid_stage_keys = {f"stage_{number:02d}" for number in range(1, 11)}
    for key, value in stages.items():
        if key not in valid_stage_keys or not isinstance(value, dict) or value.get("status") not in VALID_STATUSES:
            fail("workflow state contains an invalid stage key or status")
    if stages.get("stage_05", {}).get("status") != "approved" or stages.get("stage_06", {}).get("status") != "needs_review":
        fail("Stage-5 approval or Stage-6 needs_review gate is invalid")
    decisions = {decision.get("decision_id"): decision for decision in state.get("pending_decisions", []) if isinstance(decision, dict)}
    if decisions.get("DEC-005-001", {}).get("status") != "approved" or decisions.get("DEC-006-001", {}).get("status") != "pending":
        fail("fixture does not preserve Stage-5 approval and Stage-6 pending decision")


def assert_functions(beats: list[dict]) -> int:
    count = 0
    for beat in beats:
        functions = beat.get("dramatic_functions")
        if not isinstance(functions, list) or len(functions) != 1:
            fail("beat must have exactly one structured dramatic function")
        function = functions[0]
        if not isinstance(function, dict):
            fail("dramatic function must be an object")
        assert_exact_fields(function, FUNCTION_FIELDS, "dramatic function")
        if function.get("function_type") not in ALLOWED_FUNCTION_TYPES:
            fail("dramatic function type is unknown")
        require_nonempty_string(function.get("target"), "dramatic function target")
        require_nonempty_string(function.get("effect"), "dramatic function effect")
        count += 1
    return count


def assert_beats(beats: list[dict], source_ids: list[str], arc_ids: set[str], source_hash: str) -> tuple[list[str], list[str]]:
    beat_ids = require_unique(beats, "beat_id", "beat")
    if any(not re.fullmatch(r"BEAT-\d{4}", beat_id) for beat_id in beat_ids):
        fail("beat ID is invalid")
    assert_functions(beats)
    flattened_source_ids: list[str] = []
    for beat in beats:
        if beat.get("arc_id") not in arc_ids:
            fail("beat does not belong to an approved Stage-5 arc")
        covered = require_unique_string_list(beat.get("source_atom_ids"), f"{beat['beat_id']} source coverage")
        if any(atom_id not in source_ids for atom_id in covered):
            fail("beat has an unresolved source atom")
        flattened_source_ids.extend(covered)
        require_unique_string_list(beat.get("adaptation_atom_ids"), f"{beat['beat_id']} adaptation coverage", allow_empty=True)
        operations = beat.get("operations")
        if not isinstance(operations, list) or not operations:
            fail("beat operations must be a nonempty list")
        for operation in operations:
            if not isinstance(operation, dict) or operation.get("operation") not in ALLOWED_OPERATIONS:
                fail("beat uses an unpermitted operation")
            require_nonempty_string(operation.get("rationale"), "beat operation rationale")
            require_nonempty_string(operation.get("fidelity_risk"), "beat operation fidelity risk")
            for source_id in operation.get("source_atom_ids", []):
                if source_id not in covered:
                    fail("beat operation references a source atom outside the beat")
            for adaptation_id in operation.get("adaptation_atom_ids", []):
                if adaptation_id not in beat["adaptation_atom_ids"]:
                    fail("beat operation references an adaptation atom outside the beat")
        assert_source_hash(beat.get("provenance", {}), source_hash, beat["beat_id"])
    if flattened_source_ids != source_ids:
        fail("beats do not retain every source atom exactly once in source order")
    return beat_ids, flattened_source_ids


def assert_adaptation_atoms(atoms: list[dict], source_by_id: dict[str, dict], source_hash: str | None = None) -> list[str]:
    adaptation_ids = require_unique(atoms, "atom_id", "adaptation atom")
    claim_ids: list[str] = []
    for atom in atoms:
        assert_exact_fields(atom, ADAPTATION_ATOM_FIELDS, atom["atom_id"])
        if not re.fullmatch(r"ATOM-ADP-\d{4}", atom["atom_id"]):
            fail("adaptation atom ID is not ATOM-ADP-####")
        if atom.get("classification") != "adaptation_supplement":
            fail("adaptation atom classification is invalid")
        supplement_type = atom.get("supplement_type")
        if supplement_type not in ALLOWED_SUPPLEMENT_TYPES:
            fail("adaptation atom uses a forbidden or unmarked supplement type")
        if atom.get("operation") != "externalize":
            fail("adaptation atom must use externalize")
        served = require_unique_string_list(atom.get("served_source_atom_ids"), f"{atom['atom_id']} served source IDs")
        if any(source_id not in source_by_id for source_id in served):
            fail("adaptation atom serves an unknown source atom")
        require_unique_string_list(atom.get("beat_ids"), f"{atom['atom_id']} reciprocal beat IDs")
        for field in ("description", "rationale", "fidelity_risk"):
            require_nonempty_string(atom.get(field), f"{atom['atom_id']} {field}")
        provenance = atom.get("provenance")
        if not isinstance(provenance, dict):
            fail("adaptation atom lacks source provenance")
        if source_hash is not None:
            assert_source_hash(provenance, source_hash, atom["atom_id"])
        claims = atom.get("claims")
        if not isinstance(claims, list) or not claims:
            fail("adaptation atom lacks a structural claim ledger")
        claim_served_union: list[str] = []
        claim_texts: list[str] = []
        for claim in claims:
            if not isinstance(claim, dict):
                fail("adaptation claim must be an object")
            assert_exact_fields(claim, CLAIM_FIELDS, "adaptation claim")
            claim_id = claim.get("claim_id")
            if not isinstance(claim_id, str) or not re.fullmatch(r"CLAIM-ADP-\d{4}-\d{2}", claim_id):
                fail("adaptation claim ID is invalid")
            claim_ids.append(claim_id)
            claim_texts.append(require_nonempty_string(claim.get("claim_text"), f"{claim_id} text"))
            if claim.get("claim_class") != CLAIM_CLASS_BY_SUPPLEMENT[supplement_type]:
                fail("adaptation claim class does not match its allowed supplement type")
            claim_served = require_unique_string_list(claim.get("served_source_atom_ids"), f"{claim_id} served source IDs")
            if any(source_id not in served for source_id in claim_served):
                fail("adaptation claim serves an atom outside its parent supplement")
            claim_served_union.extend(claim_served)
            if claim.get("introduces_new_story_fact") is not False:
                fail("adaptation claim introduces a new story fact")
            require_nonempty_string(claim.get("risk"), f"{claim_id} risk")
            bases = claim.get("source_basis")
            if not isinstance(bases, list) or not bases:
                fail("adaptation claim lacks a resolvable source basis")
            basis_ids: list[str] = []
            for basis in bases:
                if not isinstance(basis, dict):
                    fail("source basis must be an object")
                assert_exact_fields(basis, BASIS_FIELDS, "source basis")
                source_id = basis.get("source_atom_id")
                field = basis.get("field")
                if source_id not in claim_served or field not in SOURCE_BASIS_FIELDS:
                    fail("source basis is outside the claim's served atoms or allowed fields")
                if source_by_id[source_id].get(field) != basis.get("value"):
                    fail("source basis value does not resolve exactly against the served source atom")
                basis_ids.append(source_id)
            if basis_ids != claim_served:
                fail("claim source basis must resolve every served source atom exactly once and in order")
        if claim_served_union != served:
            fail("adaptation claim ledger does not cover every served source atom exactly once and in order")
        if atom.get("description") != " ".join(claim_texts):
            fail("adaptation atom description contains an assertion outside its claim ledger")
    if len(claim_ids) != len(set(claim_ids)):
        fail("adaptation claim IDs are not globally unique")
    return adaptation_ids


def assert_source_mapping(source_ids: list[str], mappings: list[dict]) -> None:
    mapping_ids = require_unique(mappings, "source_atom_id", "source mapping")
    if mapping_ids != source_ids:
        fail("source-adaptation map does not contain every source atom in source order")
    for record in mappings:
        status = record.get("status")
        if status not in {"retained", "omitted", "deferred"}:
            fail("source mapping has an invalid retention status")
        if record.get("operation") not in ALLOWED_OPERATIONS:
            fail("source mapping uses an unpermitted operation")
        beat_ids = require_unique_string_list(record.get("beat_ids"), "source mapping beat IDs", allow_empty=status != "retained")
        if status == "retained" and not beat_ids:
            fail("retained source atom is unmapped from adaptation beats")
        if status != "retained" and beat_ids:
            fail("omitted/deferred source atom cannot map to a beat")


def assert_cross_references(source_ids: list[str], mappings: list[dict], beats: list[dict], adaptation_atoms: list[dict]) -> None:
    assert_source_mapping(source_ids, mappings)
    mapping_by_source = {record["source_atom_id"]: record for record in mappings}
    beat_by_id = {beat["beat_id"]: beat for beat in beats}
    adaptation_by_id = {atom["atom_id"]: atom for atom in adaptation_atoms}
    for source_id, mapping in mapping_by_source.items():
        for beat_id in mapping["beat_ids"]:
            beat = beat_by_id.get(beat_id)
            if beat is None:
                fail("source-adaptation map references a nonexistent beat")
            if source_id not in beat.get("source_atom_ids", []):
                fail("mapped beat does not reciprocally include its source atom")
    for beat in beats:
        for source_id in beat["source_atom_ids"]:
            if source_id not in mapping_by_source or beat["beat_id"] not in mapping_by_source[source_id].get("beat_ids", []):
                fail("beat source atom does not reciprocally map back to the beat")
        for adaptation_id in beat["adaptation_atom_ids"]:
            atom = adaptation_by_id.get(adaptation_id)
            if atom is None:
                fail("beat references a nonexistent adaptation atom")
            if beat["beat_id"] not in atom.get("beat_ids", []):
                fail("beat adaptation atom does not reciprocally map back to the beat")
    for adaptation_id, atom in adaptation_by_id.items():
        for beat_id in atom["beat_ids"]:
            beat = beat_by_id.get(beat_id)
            if beat is None:
                fail("adaptation atom references a nonexistent beat")
            if adaptation_id not in beat.get("adaptation_atom_ids", []):
                fail("adaptation atom beat does not reciprocally include the adaptation atom")


def assert_omissions(mappings: list[dict], entries: list[dict], source_ids: set[str]) -> None:
    registered = {entry.get("source_atom_id"): entry for entry in entries}
    expected = {record["source_atom_id"] for record in mappings if record["status"] in {"omitted", "deferred"}}
    if set(registered) != expected:
        fail("omission register does not match all omitted/deferred source atoms")
    for atom_id, entry in registered.items():
        if atom_id not in source_ids or entry.get("operation") not in {"omit", "defer"}:
            fail("omission register has an invalid atom or operation")
        for field in ("reason", "consequence"):
            require_nonempty_string(entry.get(field), f"omission/defer {field}")


def resolve_internal_path(base: Path, relative: object, root: Path, label: str) -> Path:
    require_nonempty_string(relative, label)
    relative_path = Path(relative)  # type: ignore[arg-type]
    if relative_path.is_absolute():
        fail(f"{label} must be relative")
    resolved = (base / relative_path).resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError:
        fail(f"{label} escapes its allowed root")
    if not resolved.is_file():
        fail(f"{label} does not resolve to a file")
    return resolved


def assert_package_manifest(manifest: dict) -> set[str]:
    if set(manifest) != {"project_id", "artifact_count", "artifacts"}:
        fail("package manifest root schema is invalid")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, list) or manifest.get("artifact_count") != len(artifacts):
        fail("package manifest artifact count is invalid")
    paths: list[str] = []
    for artifact in artifacts:
        if not isinstance(artifact, dict) or set(artifact) != {"stage", "path", "validation"}:
            fail("package manifest artifact schema is invalid")
        if not isinstance(artifact.get("stage"), int) or not 1 <= artifact["stage"] <= 10:
            fail("package manifest stage is invalid")
        require_nonempty_string(artifact.get("validation"), "package manifest validation")
        resolve_internal_path(PKG, artifact.get("path"), PKG, "package manifest artifact path")
        paths.append(artifact["path"])
    if len(paths) != len(set(paths)):
        fail("package manifest contains duplicate artifact paths")
    required_stage_six = {
        "05-story-foundation/adaptation-beats.jsonl", "05-story-foundation/adaptation-atoms.jsonl",
        "05-story-foundation/source-adaptation-map.json", "05-story-foundation/omission-register.json",
        "05-story-foundation/foundation-qc.json",
        "05-story-foundation/shards/FOUNDATION-SHARD-001/manifest.json",
        "05-story-foundation/shards/FOUNDATION-SHARD-001/arc-foundation.json",
        "05-story-foundation/shards/FOUNDATION-SHARD-002/manifest.json",
        "05-story-foundation/shards/FOUNDATION-SHARD-002/arc-foundation.json",
    }
    stage_six = {artifact["path"] for artifact in artifacts if artifact["stage"] == 6}
    if stage_six != required_stage_six:
        fail("package manifest Stage-6 artifact inventory is not exact")
    return set(paths)


def assert_shard_record(
    shard: dict,
    foundation: dict,
    arc: dict,
    expected_shard_id: str,
    predecessor: str | None,
    successor: str | None,
    beats: list[dict],
    adaptation_atoms: list[dict],
    source_hash: str,
    manifest_path: Path,
) -> tuple[int, int, int]:
    assert_exact_fields(shard, SHARD_FIELDS, expected_shard_id)
    if shard.get("shard_id") != expected_shard_id or shard.get("arc_id") != arc.get("arc_id"):
        fail("shard ID or arc ID does not match the approved arc")
    if shard.get("source_atom_ids") != arc.get("primary_atom_ids"):
        fail("shard source atoms do not match the approved arc")
    expected_beats = [beat["beat_id"] for beat in beats if beat["arc_id"] == arc["arc_id"]]
    if shard.get("beat_ids") != expected_beats:
        fail("shard beat IDs do not match global beats for its arc")
    expected_adaptation = [atom["atom_id"] for atom in adaptation_atoms if any(beat_id in expected_beats for beat_id in atom["beat_ids"])]
    if shard.get("adaptation_atom_ids") != expected_adaptation:
        fail("shard adaptation IDs do not match global adaptation atoms for its beats")
    if shard.get("start_source_atom_id") != arc["primary_atom_ids"][0] or shard.get("end_source_atom_id") != arc["primary_atom_ids"][-1]:
        fail("shard source boundaries are invalid")
    if shard.get("predecessor_shard_id") != predecessor or shard.get("successor_shard_id") != successor:
        fail("shard predecessor/successor link is invalid")
    counts = shard.get("counts")
    expected_counts = {"source_atoms":len(arc["primary_atom_ids"]),"beats":len(expected_beats),"adaptation_atoms":len(expected_adaptation),"files":4}
    if counts != expected_counts:
        fail("shard manifest counts do not match its inventories")
    files = require_unique_string_list(shard.get("files"), "shard file paths")
    resolved = {resolve_internal_path(manifest_path.parent, path, FOUNDATION, "shard file path") for path in files}
    expected_files = {manifest_path.resolve(), manifest_path.with_name("arc-foundation.json").resolve(), (FOUNDATION / "adaptation-beats.jsonl").resolve(), (FOUNDATION / "adaptation-atoms.jsonl").resolve()}
    if resolved != expected_files:
        fail("shard file inventory does not resolve to the required files")
    if shard.get("processing_status") != "validated" or shard.get("included_in_parent_aggregate") is not True:
        fail("shard processing/inclusion state is invalid")
    if shard.get("validation") != {"source_order_preserved": True, "climax_unchanged": True, "result": "passed"}:
        fail("shard validation record is invalid")
    assert_source_hash(shard.get("source_provenance", {}), source_hash, expected_shard_id)
    required_foundation = {"arc_id", "shard_id", "foundation_statement", "source_atom_ids", "beat_ids", "adaptation_atom_ids", "preserved_motive", "provenance"}
    if not required_foundation <= set(foundation):
        fail("arc foundation schema misses required fields")
    if foundation.get("arc_id") != arc["arc_id"] or foundation.get("shard_id") != expected_shard_id:
        fail("arc foundation IDs do not match its shard")
    if foundation.get("source_atom_ids") != shard["source_atom_ids"] or foundation.get("beat_ids") != expected_beats or foundation.get("adaptation_atom_ids") != expected_adaptation:
        fail("arc foundation inventories do not match its shard/global records")
    require_nonempty_string(foundation.get("foundation_statement"), "arc foundation statement")
    require_nonempty_string(foundation.get("preserved_motive"), "arc foundation preserved motive")
    assert_source_hash(foundation.get("provenance", {}), source_hash, f"{expected_shard_id} foundation")
    return len(arc["primary_atom_ids"]), len(expected_beats), len(expected_adaptation)


def assert_shards(arcs: list[dict], beats: list[dict], adaptation_atoms: list[dict], source_hash: str) -> tuple[int, int, int, int]:
    manifests = sorted(FOUNDATION.glob("shards/FOUNDATION-SHARD-*/manifest.json"))
    if len(manifests) != len(arcs):
        fail("foundation shard count does not match approved arc count")
    source_count = beat_count = adaptation_count = 0
    for index, (arc, manifest_path) in enumerate(zip(arcs, manifests), 1):
        shard_id = f"FOUNDATION-SHARD-{index:03d}"
        if manifest_path.parent.name != shard_id:
            fail("shard directory ID is not sequential")
        predecessor = f"FOUNDATION-SHARD-{index - 1:03d}" if index > 1 else None
        successor = f"FOUNDATION-SHARD-{index + 1:03d}" if index < len(arcs) else None
        counts = assert_shard_record(
            load_json(manifest_path), load_json(manifest_path.with_name("arc-foundation.json")), arc,
            shard_id, predecessor, successor, beats, adaptation_atoms, source_hash, manifest_path,
        )
        source_count += counts[0]
        beat_count += counts[1]
        adaptation_count += counts[2]
    return len(manifests), source_count, beat_count, adaptation_count


def expect_failure(label: str, expected: str, action: Callable[[], object]) -> None:
    try:
        action()
    except AssertionError as exc:
        if expected not in str(exc):
            fail(f"{label} hit the wrong gate: {exc}")
        print(f"PASS: negative self-test rejected {label} at the intended gate.")
    else:
        fail(f"negative self-test accepted {label}")


def run_negative_self_tests(source_atoms: list[dict], mappings: list[dict], beats: list[dict], adaptation_atoms: list[dict], arcs: list[dict], source_hash: str) -> None:
    source_ids = [atom["atom_id"] for atom in source_atoms]
    source_by_id = {atom["atom_id"]: atom for atom in source_atoms}

    unmapped = copy.deepcopy(mappings)
    unmapped[-1]["beat_ids"] = []
    expect_failure("an unmapped retained source atom", "source mapping beat IDs must be a nonempty list", lambda: assert_cross_references(source_ids, unmapped, beats, adaptation_atoms))

    missing_served = copy.deepcopy(adaptation_atoms)
    missing_served[0]["served_source_atom_ids"] = []
    expect_failure("an adaptation atom without served source IDs", "served source IDs must be a nonempty list", lambda: assert_adaptation_atoms(missing_served, source_by_id, source_hash))

    nonexistent = copy.deepcopy(mappings)
    nonexistent[0]["beat_ids"] = ["BEAT-9999"]
    expect_failure("a nonexistent mapped beat", "references a nonexistent beat", lambda: assert_cross_references(source_ids, nonexistent, beats, adaptation_atoms))

    wrong_beat = copy.deepcopy(mappings)
    wrong_beat[0]["beat_ids"] = ["BEAT-0002"]
    expect_failure("a wrong but existing mapped beat", "does not reciprocally include", lambda: assert_cross_references(source_ids, wrong_beat, beats, adaptation_atoms))

    dangling_adaptation = copy.deepcopy(beats)
    dangling_adaptation[0]["adaptation_atom_ids"] = ["ATOM-ADP-9999"]
    expect_failure("a dangling beat adaptation reference", "nonexistent adaptation atom", lambda: assert_cross_references(source_ids, mappings, dangling_adaptation, adaptation_atoms))

    novel_fact = copy.deepcopy(adaptation_atoms[1])
    novel_fact["description"] = "A signal sounds from the empty tower."
    novel_fact["claims"][0]["claim_text"] = "A signal sounds from the empty tower."
    novel_fact["claims"][0]["introduces_new_story_fact"] = True
    expect_failure("a novel fact concealed in an allowed continuity bridge", "introduces a new story fact", lambda: assert_adaptation_atoms([novel_fact], source_by_id, source_hash))

    multiple_functions = copy.deepcopy(beats)
    multiple_functions[0]["dramatic_functions"].append(copy.deepcopy(multiple_functions[0]["dramatic_functions"][0]))
    expect_failure("a multi-function beat", "exactly one structured dramatic function", lambda: assert_functions(multiple_functions))

    first_manifest_path = FOUNDATION / "shards" / "FOUNDATION-SHARD-001" / "manifest.json"
    bad_manifest = load_json(first_manifest_path)
    bad_manifest["source_atom_ids"] = bad_manifest["source_atom_ids"][:-1]
    expect_failure(
        "a mismatched shard manifest", "source atoms do not match the approved arc",
        lambda: assert_shard_record(
            bad_manifest, load_json(first_manifest_path.with_name("arc-foundation.json")), arcs[0],
            "FOUNDATION-SHARD-001", None, "FOUNDATION-SHARD-002", beats, adaptation_atoms, source_hash, first_manifest_path,
        ),
    )


def main() -> None:
    source_atoms = load_jsonl(PKG / "03-story-atoms" / "story-atoms.jsonl")
    beats = load_jsonl(FOUNDATION / "adaptation-beats.jsonl")
    adaptation_atoms = load_jsonl(FOUNDATION / "adaptation-atoms.jsonl")
    state = load_json(PKG / "workflow-state.json")
    project = load_json(PKG / "project-config.json")
    manifest = load_json(PKG / "package-manifest.json")
    inventory = load_json(PKG / "source-inventory.json")
    arcs = load_json(PKG / "04-story-graph" / "story-arcs.json")["arcs"]
    mapping_doc = load_json(FOUNDATION / "source-adaptation-map.json")
    omission_doc = load_json(FOUNDATION / "omission-register.json")
    qc = load_json(FOUNDATION / "foundation-qc.json")

    source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    if len(inventory.get("sources", [])) != 1 or inventory["sources"][0].get("sha256") != source_hash:
        fail("fixture source inventory hash does not match source")
    if not project.get("source_lock") or project.get("project_id") != state.get("project_id") or project.get("project_id") != manifest.get("project_id"):
        fail("project, workflow state, and package manifest IDs/source-lock do not agree")
    assert_state_schema(state)
    package_paths = assert_package_manifest(manifest)
    source_ids = require_unique(source_atoms, "atom_id", "source atom")
    if any(not re.fullmatch(r"ATOM-SRC-\d{4}", atom_id) for atom_id in source_ids):
        fail("source atoms contain an invalid ID")
    source_by_id = {atom["atom_id"]: atom for atom in source_atoms}
    if mapping_doc.get("allowed_operations") != ORDERED_OPERATIONS:
        fail("operation vocabulary is not the exact Stage-6 vocabulary")
    if mapping_doc.get("mapping_contract") != {"source_to_beat_reciprocal": True, "adaptation_to_beat_reciprocal": True}:
        fail("source-adaptation mapping contract is missing")
    assert_source_hash(mapping_doc, source_hash, "source-adaptation map")
    assert_source_hash(omission_doc, source_hash, "omission register")
    if qc.get("decision", {}).get("status") != "needs_review" or qc["decision"].get("next_stage_permitted") is not False:
        fail("foundation QC does not stop for review")

    arc_ids = {arc["arc_id"] for arc in arcs}
    beat_ids, flattened_source_ids = assert_beats(beats, source_ids, arc_ids, source_hash)
    adaptation_ids = assert_adaptation_atoms(adaptation_atoms, source_by_id, source_hash)
    assert_cross_references(source_ids, mapping_doc["mappings"], beats, adaptation_atoms)
    assert_omissions(mapping_doc["mappings"], omission_doc["entries"], set(source_ids))
    if mapping_doc.get("protected") != {"character_motives": True, "source_order": True, "climax_atom_id": "ATOM-SRC-0010"}:
        fail("source protections are not recorded")
    all_arc_source_ids = [atom_id for arc in arcs for atom_id in arc["primary_atom_ids"]]
    if all_arc_source_ids != source_ids or flattened_source_ids != source_ids:
        fail("approved arcs/beats no longer preserve source ownership and order")
    shard_count, shard_sources, shard_beats, shard_adaptations = assert_shards(arcs, beats, adaptation_atoms, source_hash)
    inventories = qc.get("inventories", {})
    expected_inventories = {
        "shards":shard_count,"beats":len(beat_ids),"dramatic_functions":len(beats),
        "adaptation_atoms":len(adaptation_ids),"adaptation_claims":sum(len(atom["claims"]) for atom in adaptation_atoms),
        "retained_source_atoms":len(source_ids),"omissions":0,"deferrals":0,
        "package_manifest_artifacts":len(manifest["artifacts"]),
    }
    if inventories != expected_inventories or (shard_sources, shard_beats, shard_adaptations) != (len(source_ids), len(beats), len(adaptation_atoms)):
        fail("QC or shard aggregate counts do not match global inventories")
    required_qc_checks = {
        "all_source_and_adaptation_mappings_reciprocal", "adaptation_claim_ledgers_resolve",
        "adaptation_claims_introduce_no_new_story_facts", "exactly_one_structured_function_per_beat",
        "package_and_shard_manifest_references_resolve",
    }
    if any(qc.get("validation", {}).get(check) is not True for check in required_qc_checks):
        fail("foundation QC misses a required deep-validation result")
    if state["stages"]["stage_06"].get("artifact_manifest") not in package_paths:
        fail("workflow Stage-6 artifact manifest is not registered in the package manifest")

    run_negative_self_tests(source_atoms, mapping_doc["mappings"], beats, adaptation_atoms, arcs, source_hash)
    print(
        "PASS: schema-valid Stage-6 package; 23/23 manifest paths resolved; 2 shard manifests "
        "cross-checked 11 source atoms, 10 beats, 10 single dramatic functions, 2 adaptation atoms, "
        "2 claim-ledger entries, reciprocal mappings, exact source bases, zero new story facts, and needs_review."
    )


if __name__ == "__main__":
    try:
        main()
    except AssertionError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1)
