"""校验 Step 4 连续场景剧本边界。"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from decision_index import validated_decision_index
from layout_version import detect_layout_version
from markdown_contract import parse_sections, parse_stable_blocks, validate_self_contained_document
from validation import ValidationReport, load_json, load_jsonl, sha256_file, within_root
from v4_layout import internal_root, machine_file_violations


FORBIDDEN_PRODUCTION_FIELDS = {
    "entity_id",
    "entity_ids",
    "shot_size",
    "camera",
    "framing",
    "prompt",
    "duration",
    "lens",
    "aspect_ratio",
    "resolution",
}
V4_FORBIDDEN_PATTERN = re.compile(
    r"(?i)(镜头运动|镜头景别|摄影机|构图|焦距|提示词|时长|宽高比|分辨率|平台|"
    r"\bcamera\b|\bframing\b|\blens\b|\bprompt\b|\bduration\b|"
    r"\baspect[_ -]?ratio\b|\bresolution\b|\bplatform\b)"
)
V4_INDEX_KEYS = {"chapter_ids", "chapters", "review"}
V4_CHAPTER_KEYS = {
    "chapter_id",
    "path",
    "sha256",
    "foundation",
    "scenes",
    "dialogues",
    "claims",
    "entry_state_sha256",
    "exit_state_sha256",
}
V4_FOUNDATION_KEYS = {"path", "sha256"}
V4_SCENE_KEYS = {"id", "markdown_anchor", "beat_ids", "source_atom_ids"}
V4_DIALOGUE_KEYS = {"id", "markdown_anchor", "scene_id", "source_anchor"}
V4_CLAIM_KEYS = {"id", "markdown_anchor", "scene_id", "beat_id", "source_atom_ids"}
V4_ANCHOR_KEYS = {"path", "sha256", "start_offset", "end_offset"}
V4_REVIEW_KEYS = {"path", "sha256"}


def _json(path: Path, report: ValidationReport) -> object:
    if not path.is_file():
        report.errors.append(f"missing {path.as_posix()}")
        return None
    return load_json(path, report)


def _contains_forbidden(value: object) -> set[str]:
    found: set[str] = set()
    if isinstance(value, dict):
        found.update(FORBIDDEN_PRODUCTION_FIELDS.intersection(value))
        for child in value.values():
            found.update(_contains_forbidden(child))
    elif isinstance(value, list):
        for child in value:
            found.update(_contains_forbidden(child))
    return found


def _raw_dialogue_valid(root: Path, row: dict) -> bool:
    anchor = row.get("raw_anchor")
    if not isinstance(anchor, dict):
        return False
    relative = anchor.get("path")
    chapter_id = anchor.get("chapter_id")
    if relative != f"01-source-preparation/chapters/{chapter_id}/source.txt":
        return False
    path = root / str(relative)
    if not within_root(root, path) or not path.is_file() or anchor.get("sha256") != sha256_file(path):
        return False
    start = anchor.get("start_offset")
    end = anchor.get("end_offset")
    if not isinstance(start, int) or isinstance(start, bool) or not isinstance(end, int) or isinstance(end, bool):
        return False
    text = path.read_text(encoding="utf-8")
    return (
        0 <= start < end <= len(text)
        and text[start:end] == anchor.get("excerpt")
        and row.get("text") == anchor.get("excerpt")
    )


def _canonical_screenplay(arc_id: str, scenes: list[dict], dialogues: dict[str, dict]) -> str:
    blocks = [f"# ARC {arc_id}"]
    for scene in scenes:
        dialogue_lines = []
        for dialogue_id in scene.get("dialogue_block_ids", []):
            dialogue = dialogues.get(dialogue_id)
            if isinstance(dialogue, dict):
                dialogue_lines.append(
                    f"DIALOGUE: {dialogue_id} | {dialogue.get('speaker_label')} | {dialogue.get('text')}"
                )
        if not dialogue_lines:
            dialogue_lines = ["DIALOGUE: NONE"]
        narration = scene.get("narration")
        blocks.extend(
            [
                f"## SCENE {scene.get('scene_id')}",
                f"GOAL: {scene.get('goal')}",
                f"CONFLICT: {scene.get('conflict')}",
                f"ACTION: {scene.get('observable_action')}",
                *dialogue_lines,
                f"NARRATION: {narration if narration is not None else 'NONE'}",
                f"SOUND: {scene.get('sound')}",
            ]
        )
    return "\n\n".join(blocks) + "\n"


def _v4_exact_keys(value: object, allowed: set[str], report: ValidationReport, label: str) -> bool:
    if not isinstance(value, dict) or set(value) != allowed:
        report.errors.append(f"invalid step 4 {label} index record")
        return False
    return True


def _v4_text_hash(value: str) -> str:
    return hashlib.sha256(value.strip().encode("utf-8")).hexdigest()


def _v4_source_excerpt(root: Path, anchor: object, report: ValidationReport, owner: str) -> str | None:
    if not _v4_exact_keys(anchor, V4_ANCHOR_KEYS, report, "source anchor"):
        return None
    relative = anchor.get("path")
    path = root / relative if isinstance(relative, str) else root
    if (
        not isinstance(relative, str)
        or not within_root(internal_root(root), path)
        or not path.is_file()
        or anchor.get("sha256") != sha256_file(path)
    ):
        report.errors.append(f"dialogue source anchor mismatch {owner}")
        return None
    start = anchor.get("start_offset")
    end = anchor.get("end_offset")
    text = path.read_text(encoding="utf-8")
    if (
        not isinstance(start, int)
        or isinstance(start, bool)
        or not isinstance(end, int)
        or isinstance(end, bool)
        or not 0 <= start < end <= len(text)
    ):
        report.errors.append(f"dialogue source anchor mismatch {owner}")
        return None
    return text[start:end]


def _v4_outputs(manifest: object) -> dict[str, str]:
    if not isinstance(manifest, dict):
        return {}
    return {
        row.get("path"): row.get("sha256")
        for row in manifest.get("step_outputs", {}).get("step_04", [])
        if isinstance(row, dict) and row.get("step") == 4
    }


def _validate_v4(root: Path) -> ValidationReport:
    report = ValidationReport()
    internal = internal_root(root)
    index = _json(internal / "indices/step-04.json", report)
    foundation_index = _json(internal / "indices/step-03.json", report)
    state = _json(internal / "workflow-state.json", report)
    manifest = _json(internal / "package-manifest.json", report)
    if machine_file_violations(root):
        report.errors.append("machine file outside internal root")
    if not _v4_exact_keys(index, V4_INDEX_KEYS, report, "root") or not isinstance(foundation_index, dict):
        return report
    chapter_ids = index.get("chapter_ids")
    if chapter_ids != foundation_index.get("chapter_ids"):
        report.errors.append("screenplay chapter coverage mismatch")
        return report
    foundation_chapters = {
        item.get("chapter_id"): item
        for item in foundation_index.get("chapters", [])
        if isinstance(item, dict)
    }
    chapters = index.get("chapters")
    if not isinstance(chapters, list) or len(chapters) != len(chapter_ids):
        report.errors.append("screenplay chapter ownership mismatch")
        return report

    public_outputs: dict[str, str] = {}
    previous_id: str | None = None
    previous_exit: str | None = None
    for position, chapter in enumerate(chapters):
        if not _v4_exact_keys(chapter, V4_CHAPTER_KEYS, report, "chapter"):
            continue
        chapter_id = chapter.get("chapter_id")
        if position >= len(chapter_ids) or chapter_id != chapter_ids[position]:
            report.errors.append("screenplay chapter order mismatch")
            continue
        expected_path = f"04-screenplay/chapters/{chapter_id}/chapter-screenplay.md"
        screenplay_path = root / expected_path
        if chapter.get("path") != expected_path or not screenplay_path.is_file():
            report.errors.append(f"missing {expected_path}")
            continue
        digest = sha256_file(screenplay_path)
        public_outputs[expected_path] = digest
        if chapter.get("sha256") != digest:
            report.errors.append(f"chapter screenplay hash mismatch {chapter_id}")
        report.extend(validate_self_contained_document(screenplay_path, "chapter_screenplay"))
        text = screenplay_path.read_text(encoding="utf-8")
        if V4_FORBIDDEN_PATTERN.search(text):
            report.errors.append("production field forbidden in screenplay")
        sections = parse_sections(text)
        blocks = parse_stable_blocks(text)

        foundation_record = foundation_chapters.get(chapter_id, {})
        foundation_ref = chapter.get("foundation")
        if not _v4_exact_keys(foundation_ref, V4_FOUNDATION_KEYS, report, "foundation"):
            continue
        expected_foundation = {
            "path": foundation_record.get("path"),
            "sha256": foundation_record.get("sha256"),
        }
        if foundation_ref != expected_foundation:
            report.errors.append(f"screenplay foundation identity mismatch {chapter_id}")
        foundation_path = root / str(foundation_ref.get("path", ""))
        foundation_sections = (
            parse_sections(foundation_path.read_text(encoding="utf-8"))
            if foundation_path.is_file()
            else {}
        )
        foundation_blocks = (
            parse_stable_blocks(foundation_path.read_text(encoding="utf-8"))
            if foundation_path.is_file()
            else {}
        )
        known_beats = {key for key in foundation_blocks if key.startswith("BEAT-")}
        known_atoms = {key for key in foundation_blocks if key.startswith("ATOM-")}

        scene_records = chapter.get("scenes")
        scene_ids: list[str] = []
        if not isinstance(scene_records, list) or not scene_records:
            report.errors.append(f"screenplay requires scenes {chapter_id}")
            scene_records = []
        for scene in scene_records:
            if not _v4_exact_keys(scene, V4_SCENE_KEYS, report, "scene"):
                continue
            scene_id = scene.get("id")
            if isinstance(scene_id, str):
                scene_ids.append(scene_id)
            if scene.get("markdown_anchor") != scene_id or scene_id not in blocks:
                report.errors.append("indexed scene missing from Markdown")
                continue
            fields = blocks[scene_id]
            for field in ("目标", "冲突", "主动作", "开始状态", "结束状态"):
                if not fields.get(field, "").strip():
                    report.errors.append(f"scene requires {field} {scene_id}")
            if not set(scene.get("beat_ids", [])).issubset(known_beats):
                report.errors.append(f"scene references unknown beat {scene_id}")
            if not set(scene.get("source_atom_ids", [])).issubset(known_atoms):
                report.errors.append(f"scene references unknown atom {scene_id}")
        markdown_scene_ids = {key for key in blocks if key.startswith("SCENE-")}
        if set(scene_ids) != markdown_scene_ids or len(scene_ids) != len(set(scene_ids)):
            report.errors.append(f"screenplay scene order/identity mismatch {chapter_id}")

        dialogue_records = chapter.get("dialogues")
        dialogue_ids: list[str] = []
        if not isinstance(dialogue_records, list):
            report.errors.append(f"screenplay dialogues missing {chapter_id}")
            dialogue_records = []
        for dialogue in dialogue_records:
            if not _v4_exact_keys(dialogue, V4_DIALOGUE_KEYS, report, "dialogue"):
                continue
            dialogue_id = dialogue.get("id")
            if isinstance(dialogue_id, str):
                dialogue_ids.append(dialogue_id)
            if dialogue.get("markdown_anchor") != dialogue_id or dialogue_id not in blocks:
                report.errors.append("indexed dialogue missing from Markdown")
                continue
            fields = blocks[dialogue_id]
            if not fields.get("说话人") or not fields.get("文本") or not fields.get("来源"):
                report.errors.append(f"dialogue readable fields missing {dialogue_id}")
            if dialogue.get("scene_id") not in scene_ids or fields.get("所属场景") != dialogue.get("scene_id"):
                report.errors.append(f"dialogue references unknown scene {dialogue_id}")
            excerpt = _v4_source_excerpt(root, dialogue.get("source_anchor"), report, str(dialogue_id))
            if fields.get("来源") == "原文直接" and excerpt != fields.get("文本"):
                report.errors.append(f"direct dialogue span mismatch {dialogue_id}")
        if set(dialogue_ids) != {key for key in blocks if key.startswith("DIALOGUE-")}:
            report.errors.append(f"screenplay dialogue ownership mismatch {chapter_id}")

        claim_records = chapter.get("claims")
        claim_ids: list[str] = []
        if not isinstance(claim_records, list) or not claim_records:
            report.errors.append(f"screenplay action claims missing {chapter_id}")
            claim_records = []
        for claim in claim_records:
            if not _v4_exact_keys(claim, V4_CLAIM_KEYS, report, "claim"):
                continue
            claim_id = claim.get("id")
            if isinstance(claim_id, str):
                claim_ids.append(claim_id)
            if claim.get("markdown_anchor") != claim_id or claim_id not in blocks:
                report.errors.append("indexed action claim missing from Markdown")
                continue
            fields = blocks[claim_id]
            scene_id = claim.get("scene_id")
            if fields.get("动作数量") != "1":
                report.errors.append(f"semantic claim requires one main action {claim_id}")
            if scene_id not in blocks or fields.get("所属场景") != scene_id:
                report.errors.append(f"semantic claim references unknown scene {claim_id}")
            elif fields.get("主动作") != blocks[scene_id].get("主动作"):
                report.errors.append(f"semantic claim action mismatch {claim_id}")
            if claim.get("beat_id") not in known_beats:
                report.errors.append(f"semantic claim beat mismatch {claim_id}")
            if not set(claim.get("source_atom_ids", [])).issubset(known_atoms):
                report.errors.append(f"semantic claim atom mismatch {claim_id}")
        if set(claim_ids) != {key for key in blocks if key.startswith("CLAIM-")}:
            report.errors.append(f"screenplay action claim ownership mismatch {chapter_id}")

        entry = sections.get("进入状态", "").strip()
        exit_state = sections.get("离开状态", "").strip()
        handoff = sections.get("跨章交接", "").strip()
        if entry != foundation_sections.get("进入本章前的连续状态", "").strip():
            report.errors.append(f"screenplay entry differs from foundation {chapter_id}")
        if exit_state != foundation_sections.get("本章结束状态", "").strip():
            report.errors.append(f"screenplay exit differs from foundation {chapter_id}")
        if chapter.get("entry_state_sha256") != _v4_text_hash(entry):
            report.errors.append(f"screenplay entry state hash mismatch {chapter_id}")
        if chapter.get("exit_state_sha256") != _v4_text_hash(exit_state):
            report.errors.append(f"screenplay exit state hash mismatch {chapter_id}")
        if handoff != exit_state:
            report.errors.append(f"screenplay chapter handoff mismatch {chapter_id}")
        if previous_exit is not None and entry != previous_exit:
            report.errors.append(f"screenplay chapter continuity mismatch {previous_id} -> {chapter_id}")
        previous_id = chapter_id
        previous_exit = exit_state

    review = index.get("review")
    if not _v4_exact_keys(review, V4_REVIEW_KEYS, report, "review"):
        return report
    review_path = root / str(review.get("path", ""))
    if review.get("path") != "reviews/screenplay-review.md" or not review_path.is_file():
        report.errors.append("missing screenplay review Markdown")
    else:
        review_digest = sha256_file(review_path)
        public_outputs[review["path"]] = review_digest
        if review.get("sha256") != review_digest:
            report.errors.append("screenplay review hash mismatch")
    if _v4_outputs(manifest) != public_outputs:
        report.errors.append("step 4 package manifest mismatch")

    if isinstance(state, dict):
        if state.get("steps", {}).get("step_03", {}).get("status") != "completed":
            report.errors.append("step 4 requires completed step 3")
        phase = state.get("steps", {}).get("step_04", {}).get("status")
        if phase not in {"needs_review", "approved"}:
            report.errors.append("step 4 must be needs_review or approved")
        try:
            decisions = validated_decision_index(state.get("pending_decisions"))
        except ValueError as exc:
            report.errors.append(str(exc))
            decisions = {}
        matching = [
            item for item in decisions.values()
            if item.get("review_item") == "screenplay"
        ]
        if len(matching) != 1:
            report.errors.append("screenplay requires one decision")
        elif matching[0].get("artifact") != review:
            report.errors.append("screenplay decision hash mismatch")
        elif matching[0].get("status") != (
            "pending" if phase == "needs_review" else "approved"
        ):
            report.errors.append("screenplay decision phase mismatch")
        if phase == "approved" and matching:
            approved = state.get("approved_artifacts", [])
            if not any(
                isinstance(item, dict)
                and item.get("path") == review.get("path")
                and item.get("sha256") == review.get("sha256")
                and item.get("decision_id") == matching[0].get("decision_id")
                for item in approved
            ):
                report.errors.append("screenplay approved artifact mismatch")
    return report


def validate(root: Path) -> ValidationReport:
    if detect_layout_version(root) == 4:
        return _validate_v4(root)

    report = ValidationReport()
    design_root = root / "03-adaptation-design"
    screenplay_root = root / "04-screenplay"
    data_root = screenplay_root / "data"
    state = _json(root / "workflow-state.json", report)
    arc_index = _json(design_root / "data/arc-index.json", report)
    relation_graph = _json(design_root / "data/relation-graph.json", report)
    scene_index = _json(data_root / "scene-index.json", report)
    review = _json(data_root / "screenplay-review.json", report)
    review_path = screenplay_root / "screenplay-review.md"
    if not review_path.is_file():
        report.errors.append("missing screenplay-review.md")

    if isinstance(state, dict):
        if state.get("steps", {}).get("step_03", {}).get("status") != "completed":
            report.errors.append("step 4 requires completed step 3")
        if state.get("steps", {}).get("step_04", {}).get("status") != "needs_review":
            report.errors.append("step 4 must stop at needs_review")

    if not isinstance(arc_index, dict) or not isinstance(scene_index, dict):
        return report
    arcs = arc_index.get("arcs")
    scenes = scene_index.get("scenes")
    ordered_scene_ids = scene_index.get("ordered_scene_ids")
    if not isinstance(arcs, list) or not isinstance(scenes, list) or not isinstance(ordered_scene_ids, list):
        report.errors.append("invalid screenplay scene or arc index")
        return report
    scene_ids = [row.get("scene_id") for row in scenes if isinstance(row, dict)]
    if scene_ids != ordered_scene_ids or len(scene_ids) != len(set(scene_ids)):
        report.errors.append("screenplay scene order/identity mismatch")

    known_atoms = set(arc_index.get("ordered_source_atom_ids", []))
    beat_order: list[str] = []
    known_beats: set[str] = set()
    arc_continuity: dict[str, dict] = {}
    adaptation_inputs: list[dict] = []
    for arc in arcs:
        if not isinstance(arc, dict):
            continue
        arc_id = arc.get("arc_id")
        arc_root = design_root / "arcs" / str(arc_id)
        beats = load_jsonl(arc_root / "beats.jsonl", report)
        for beat in beats:
            beat_id = beat.get("beat_id")
            if isinstance(beat_id, str):
                beat_order.append(beat_id)
                known_beats.add(beat_id)
        continuity = load_json(arc_root / "continuity.json", report)
        if isinstance(continuity, dict):
            arc_continuity[str(arc_id)] = continuity
        manifest_path = arc_root / "manifest.json"
        adaptation_inputs.append(
            {
                "arc_id": arc_id,
                "path": f"03-adaptation-design/arcs/{arc_id}/manifest.json",
                "sha256": sha256_file(manifest_path),
            }
        )

    scene_by_id = {row.get("scene_id"): row for row in scenes if isinstance(row, dict)}
    scene_beat_order: list[str] = []
    for scene in scenes:
        if not isinstance(scene, dict):
            report.errors.append("invalid scene record")
            continue
        scene_id = scene.get("scene_id")
        beats = scene.get("beat_ids")
        atoms = scene.get("source_atom_ids")
        if not isinstance(beats, list) or not beats or not set(beats).issubset(known_beats):
            report.errors.append(f"scene references unknown beat {scene_id}")
        else:
            scene_beat_order.extend(beats)
        if not isinstance(atoms, list) or not atoms or not set(atoms).issubset(known_atoms):
            report.errors.append(f"scene references unknown atom {scene_id}")
        for field in ("goal", "conflict", "observable_action"):
            if not isinstance(scene.get(field), str) or not scene.get(field).strip():
                report.errors.append(f"scene requires {field} {scene_id}")
        forbidden = _contains_forbidden(scene)
        if forbidden:
            report.errors.append(f"production fields forbidden in screenplay scene {scene_id}: {sorted(forbidden)}")
    if scene_beat_order != beat_order:
        report.errors.append("scene-to-beat coverage mismatch")

    dialogue_rows = load_jsonl(data_root / "dialogue-blocks.jsonl", report)
    dialogues: dict[str, dict] = {}
    bridge_ids = {row.get("atom_id") for row in load_jsonl(design_root / "data/bridge-claims.jsonl", report)}
    for row in dialogue_rows:
        dialogue_id = row.get("dialogue_id")
        if not isinstance(dialogue_id, str) or dialogue_id in dialogues:
            report.errors.append(f"duplicate or invalid dialogue_id {dialogue_id}")
            continue
        dialogues[dialogue_id] = row
        if row.get("scene_id") not in scene_by_id:
            report.errors.append(f"dialogue references unknown scene {dialogue_id}")
        provenance = row.get("provenance")
        if row.get("block_type") == "narration" and provenance == "source_direct":
            report.errors.append(f"narration cannot use source_direct dialogue {dialogue_id}")
        if provenance == "source_direct" and not _raw_dialogue_valid(root, row):
            report.errors.append(f"direct dialogue span mismatch {dialogue_id}")
        elif provenance == "approved_bridge" and row.get("bridge_atom_id") not in bridge_ids:
            report.errors.append(f"dialogue bridge provenance mismatch {dialogue_id}")
        elif provenance not in {"source_direct", "approved_bridge"}:
            report.errors.append(f"unsupported dialogue provenance {dialogue_id}")
        forbidden = _contains_forbidden(row)
        if forbidden:
            report.errors.append(f"production fields forbidden in dialogue {dialogue_id}: {sorted(forbidden)}")
    for scene in scenes:
        if isinstance(scene, dict):
            for dialogue_id in scene.get("dialogue_block_ids", []):
                dialogue = dialogues.get(dialogue_id)
                if not isinstance(dialogue, dict) or dialogue.get("scene_id") != scene.get("scene_id"):
                    report.errors.append(f"scene/dialogue ownership mismatch {dialogue_id}")

    continuity_rows = load_jsonl(data_root / "scene-continuity.jsonl", report)
    if [row.get("scene_id") for row in continuity_rows] != scene_ids:
        report.errors.append("scene continuity order mismatch")
    previous = None
    for row in continuity_rows:
        scene_id = row.get("scene_id")
        scene = scene_by_id.get(scene_id)
        if isinstance(scene, dict) and (
            row.get("start_state") != scene.get("start_state") or row.get("end_state") != scene.get("end_state")
        ):
            report.errors.append(f"scene continuity sidecar mismatch {scene_id}")
        if previous is not None and previous.get("end_state") != row.get("start_state"):
            report.errors.append(f"scene handoff mismatch {previous.get('scene_id')} -> {scene_id}")
        previous = row
    for arc in arcs:
        if not isinstance(arc, dict):
            continue
        arc_id = arc.get("arc_id")
        arc_scenes = [scene for scene in scenes if isinstance(scene, dict) and scene.get("arc_id") == arc_id]
        expected_continuity = arc_continuity.get(str(arc_id))
        if not arc_scenes or not isinstance(expected_continuity, dict):
            report.errors.append(f"arc screenplay continuity missing {arc_id}")
        elif (
            arc_scenes[0].get("start_state") != expected_continuity.get("start_state")
            or arc_scenes[-1].get("end_state") != expected_continuity.get("end_state")
        ):
            report.errors.append(f"arc screenplay handoff mismatch {arc_id}")

    claims = load_jsonl(data_root / "semantic-action-claims.jsonl", report)
    relation_ids = {
        row.get("relation_id")
        for row in relation_graph.get("relations", [])
        if isinstance(relation_graph, dict) and isinstance(row, dict)
    }
    claim_relation_ids: list[str] = []
    for claim in claims:
        claim_id = claim.get("claim_id")
        scene = scene_by_id.get(claim.get("scene_id"))
        if claim.get("action_count") != 1:
            report.errors.append(f"semantic claim requires one main action {claim_id}")
        if not isinstance(scene, dict):
            report.errors.append(f"semantic claim references unknown scene {claim_id}")
        else:
            if claim.get("beat_id") not in scene.get("beat_ids", []):
                report.errors.append(f"semantic claim beat mismatch {claim_id}")
            if claim.get("predicate") != scene.get("observable_action"):
                report.errors.append(f"semantic claim action mismatch {claim_id}")
            if not set(claim.get("source_atom_ids", [])).issubset(set(scene.get("source_atom_ids", []))):
                report.errors.append(f"semantic claim atom mismatch {claim_id}")
        relation_id = claim.get("relation_id")
        if isinstance(relation_id, str):
            claim_relation_ids.append(relation_id)
        forbidden = _contains_forbidden(claim)
        if forbidden:
            report.errors.append(f"production fields forbidden in semantic claim {claim_id}: {sorted(forbidden)}")
    if set(claim_relation_ids) != relation_ids or len(claim_relation_ids) != len(relation_ids):
        report.errors.append("semantic claim relation coverage mismatch")

    screenplay_manifests: list[dict] = []
    for arc in arcs:
        if not isinstance(arc, dict):
            continue
        arc_id = str(arc.get("arc_id"))
        arc_scenes = [scene for scene in scenes if isinstance(scene, dict) and scene.get("arc_id") == arc_id]
        arc_root = screenplay_root / "arcs" / arc_id
        screenplay_path = arc_root / "screenplay.md"
        manifest_path = arc_root / "manifest.json"
        if not screenplay_path.is_file() or not manifest_path.is_file():
            report.errors.append(f"missing screenplay arc artifacts {arc_id}")
            continue
        if screenplay_path.read_text(encoding="utf-8") != _canonical_screenplay(arc_id, arc_scenes, dialogues):
            report.errors.append(f"screenplay markdown block order/content mismatch {arc_id}")
        manifest = load_json(manifest_path, report)
        design_manifest = design_root / "arcs" / arc_id / "manifest.json"
        if not isinstance(manifest, dict) or (
            manifest.get("scene_ids") != [scene.get("scene_id") for scene in arc_scenes]
            or manifest.get("screenplay_sha256") != sha256_file(screenplay_path)
            or manifest.get("adaptation_manifest")
            != {"path": f"03-adaptation-design/arcs/{arc_id}/manifest.json", "sha256": sha256_file(design_manifest)}
        ):
            report.errors.append(f"screenplay arc manifest mismatch {arc_id}")
        screenplay_manifests.append(
            {"arc_id": arc_id, "path": f"04-screenplay/arcs/{arc_id}/manifest.json", "sha256": sha256_file(manifest_path)}
        )

    if isinstance(review, dict):
        if review.get("review_item") != "screenplay":
            report.errors.append("screenplay review item mismatch")
        if review.get("adaptation_inputs") != adaptation_inputs:
            report.errors.append("screenplay review input hashes mismatch")
        if review.get("screenplay_manifests") != screenplay_manifests:
            report.errors.append("screenplay review manifest hashes mismatch")
        if review.get("semantic_action_claims_sha256") != sha256_file(data_root / "semantic-action-claims.jsonl"):
            report.errors.append("screenplay review claim hash mismatch")
        review_markdown = review.get("review_markdown")
        if (
            not isinstance(review_markdown, dict)
            or not review_path.is_file()
            or review_markdown.get("path") != "04-screenplay/screenplay-review.md"
            or review_markdown.get("sha256") != sha256_file(review_path)
        ):
            report.errors.append("screenplay review markdown hash mismatch")

    if isinstance(state, dict):
        try:
            decisions = validated_decision_index(state.get("pending_decisions"))
        except ValueError as exc:
            report.errors.append(str(exc))
            decisions = {}
        matching = [item for item in decisions.values() if item.get("review_item") == "screenplay"]
        if len(matching) != 1 or matching[0].get("status") != "pending":
            report.errors.append("screenplay requires one pending decision")
        elif review_path.is_file():
            artifact = matching[0].get("artifact")
            if not isinstance(artifact, dict) or artifact != {
                "path": "04-screenplay/screenplay-review.md",
                "sha256": sha256_file(review_path),
            }:
                report.errors.append("screenplay decision hash mismatch")
        if any(
            isinstance(item, dict) and item.get("review_item") == "screenplay"
            for item in state.get("approved_artifacts", [])
        ):
            report.errors.append("screenplay cannot be approved while needs_review")

    report.artifacts.extend(
        [
            "04-screenplay/data/scene-index.json",
            "04-screenplay/data/semantic-action-claims.jsonl",
            "04-screenplay/screenplay-review.md",
        ]
    )
    return report
