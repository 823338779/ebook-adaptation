"""校验 Step 6 章节分镜和最终 SHOT 镜头包。"""

from __future__ import annotations

import json
from pathlib import Path

from compile_video_node import compile_video_node
from decision_index import validated_decision_index
from layout_version import detect_layout_version
from markdown_contract import parse_sections, parse_stable_blocks, validate_self_contained_document
from validation import ValidationReport, load_json, load_jsonl, sha256_file
from v4_layout import internal_root, machine_file_violations


V4_INDEX_KEYS = {"chapter_ids", "chapters", "shots", "review"}
V4_CHAPTER_KEYS = {
    "chapter_id",
    "storyboard_path",
    "storyboard_sha256",
    "shot_ids",
}
V4_SHOT_KEYS = {"id", "markdown_anchor", "scene_id", "claim_id"}
V4_REVIEW_KEYS = {"path", "sha256"}
V4_REQUIRED_SHOT_FIELDS = {
    "场景", "故事位置", "镜头目标", "实体", "静态构图", "主动作", "动作时间线",
    "摄影机", "镜头时长", "声音与对白", "进入状态", "离开状态", "相邻镜头交接",
    "负面约束", "风险与降级方案", "即梦参考素材职责", "即梦生成模式建议",
    "片段衔接类型", "前镜衔接依据", "即梦提交提示词", "下一镜交接锚点",
    "已完成动作与后续保留",
}
V4_DREAMINA_MODES = {"T2V", "I2V", "R2V", "FLF2V", "edit", "extend"}
V4_CONTINUITY_TYPES = {"首镜建立", "同场景连续", "有动机剪切", "已知状态桥接"}


def _json(path: Path, report: ValidationReport) -> object:
    if not path.is_file():
        report.errors.append(f"missing {path.as_posix()}")
        return None
    return load_json(path, report)


def _video_markdown(node: dict, shot_id: str, compiled: dict) -> str:
    audio = compiled["audio"]
    platform = compiled["platform"]
    continuity = compiled["continuity"]
    fallback = compiled["fallback"]
    return (
        f"# 视频节点 {node['node_id']}\n\n"
        f"- 镜头：{shot_id}\n"
        f"- 静态首帧：{compiled['static_first_frame']}\n"
        f"- 动态动作：{compiled['dynamic_motion']}\n"
        f"- Camera：{compiled['camera']}\n"
        f"- 对白块：{','.join(audio['dialogue_block_ids']) or 'NONE'}\n"
        f"- 旁白：{audio['narration'] or 'NONE'}\n"
        f"- 音乐：{audio['music'] or 'NONE'}\n"
        f"- 音效：{','.join(audio['sfx']) or 'NONE'}\n"
        f"- 负向约束：{compiled['negative_prompt']}\n"
        f"- 平台：{platform['name']}\n"
        f"- 画幅：{platform['aspect_ratio']}\n"
        f"- 分辨率：{platform['resolution']}\n"
        f"- 生成方式：{platform['generation_method']}\n"
        f"- 首状态：{json.dumps(continuity['start_state'], ensure_ascii=False, separators=(',', ':'))}\n"
        f"- 尾状态：{json.dumps(continuity['end_state'], ensure_ascii=False, separators=(',', ':'))}\n"
        f"- 降级：{json.dumps(fallback, ensure_ascii=False, separators=(',', ':')) if fallback else 'NONE'}\n"
    )


def _project_view(config: dict) -> dict:
    platforms = config.get("release_brief", {}).get("platforms")
    platform = platforms[0] if isinstance(platforms, list) and platforms else platforms
    return {
        "platform": platform,
        "aspect_ratio": config.get("visual_brief", {}).get("aspect_ratio"),
        "resolution": config.get("visual_brief", {}).get("resolution"),
        "generation_method": config.get("production_brief", {}).get("generation_method"),
        "negative_constraints": ["不得新增动作、对白或道具"],
    }


def _approval_chains(root: Path, state: dict, decisions: dict[str, dict], report: ValidationReport) -> tuple[dict | None, list[dict]]:
    screenplay_matches = [item for item in decisions.values() if item.get("review_item") == "screenplay"]
    screenplay_artifact = None
    if len(screenplay_matches) != 1 or screenplay_matches[0].get("status") != "approved":
        report.errors.append("video package requires approved screenplay")
    else:
        decision = screenplay_matches[0]
        artifact = decision.get("artifact")
        if isinstance(artifact, dict):
            expected = {
                "step": 4,
                "review_item": "screenplay",
                "path": artifact.get("path"),
                "sha256": artifact.get("sha256"),
                "decision_id": decision.get("decision_id"),
            }
            path = root / str(artifact.get("path", ""))
            if (
                path.is_file()
                and artifact.get("sha256") == sha256_file(path)
                and expected in state.get("approved_artifacts", [])
            ):
                screenplay_artifact = expected
            else:
                report.errors.append("screenplay approval evidence mismatch")
        else:
            report.errors.append("screenplay approval evidence mismatch")

    entity_matches = [item for item in decisions.values() if item.get("review_item") == "entity_bible"]
    entity_artifacts: list[dict] = []
    if len(entity_matches) != 1 or entity_matches[0].get("status") != "approved":
        report.errors.append("video package requires approved entity_bible")
    else:
        decision = entity_matches[0]
        resolution = decision.get("resolution")
        artifacts = resolution.get("approved_artifacts") if isinstance(resolution, dict) else None
        if not isinstance(artifacts, list) or not artifacts:
            report.errors.append("entity bible approval evidence mismatch")
        else:
            valid = True
            for artifact in artifacts:
                path = root / str(artifact.get("path", "")) if isinstance(artifact, dict) else root
                if (
                    not isinstance(artifact, dict)
                    or not path.is_file()
                    or artifact.get("sha256") != sha256_file(path)
                    or artifact not in state.get("approved_artifacts", [])
                ):
                    valid = False
            if valid:
                entity_artifacts = artifacts
            else:
                report.errors.append("entity bible approval evidence mismatch")
    return screenplay_artifact, entity_artifacts


def _v4_exact_keys(value: object, allowed: set[str], report: ValidationReport, label: str) -> bool:
    if not isinstance(value, dict) or set(value) != allowed:
        report.errors.append(f"invalid step 6 {label} index record")
        return False
    return True


def _v4_outputs(manifest: object) -> dict[str, str]:
    if not isinstance(manifest, dict):
        return {}
    return {
        row.get("path"): row.get("sha256")
        for row in manifest.get("step_outputs", {}).get("step_06", [])
        if isinstance(row, dict) and row.get("step") == 6
    }


def _split_ids(value: str) -> list[str]:
    return [item.strip() for item in value.replace("，", "、").split("、") if item.strip()]


def _v4_project_view(config: dict) -> dict[str, str]:
    platforms = config.get("release_brief", {}).get("platforms", [])
    return {
        "platform": platforms[0] if isinstance(platforms, list) and platforms else "",
        "aspect_ratio": config.get("visual_brief", {}).get("aspect_ratio", ""),
        "resolution": config.get("visual_brief", {}).get("resolution", ""),
        "generation_method": config.get("production_brief", {}).get("generation_method", ""),
        "visual_style": config.get("visual_brief", {}).get("visual_style", ""),
    }


def _validate_v4(root: Path) -> ValidationReport:
    report = ValidationReport()
    internal = internal_root(root)
    index = _json(internal / "indices/step-06.json", report)
    screenplay_index = _json(internal / "indices/step-04.json", report)
    entity_index = _json(internal / "indices/step-05.json", report)
    registry = _json(internal / "entity-registry/entities.json", report)
    config = _json(internal / "project-config.json", report)
    state = _json(internal / "workflow-state.json", report)
    manifest = _json(internal / "package-manifest.json", report)
    if machine_file_violations(root):
        report.errors.append("machine file outside internal root")
    node_root = root / "06-video-package/nodes"
    compiled_root = internal / "compiled-tasks"
    if node_root.exists() or (compiled_root.exists() and any(compiled_root.rglob("*"))):
        report.errors.append("shot-only video package must not contain node artifacts")
    if (
        not _v4_exact_keys(index, V4_INDEX_KEYS, report, "root")
        or not isinstance(screenplay_index, dict)
        or not isinstance(entity_index, dict)
        or not isinstance(registry, dict)
        or not isinstance(config, dict)
    ):
        return report
    if entity_index.get("phase") != "approved":
        report.errors.append("video package requires approved entity_bible")
    chapter_ids = index.get("chapter_ids")
    if chapter_ids != screenplay_index.get("chapter_ids"):
        report.errors.append("video package chapter coverage mismatch")
        return report
    project = _v4_project_view(config)
    if any(not value for value in project.values()):
        report.errors.append("video package project realization settings incomplete")

    entity_bible = root / "05-entity-bible/entity-bible.md"
    entity_blocks = parse_stable_blocks(entity_bible.read_text(encoding="utf-8")) if entity_bible.is_file() else {}
    registry_entities = registry.get("entities")
    if not isinstance(registry_entities, list):
        report.errors.append("stable entity registry missing")
        registry_entities = []
    entities: dict[str, dict[str, object]] = {}
    for record in registry_entities:
        if not isinstance(record, dict):
            continue
        entity_id = record.get("entity_id")
        fields = entity_blocks.get(entity_id, {}) if isinstance(entity_id, str) else {}
        if not fields:
            report.errors.append(f"stable entity missing from Markdown {entity_id}")
            continue
        entities[entity_id] = {
            "name": fields.get("名称", ""),
            "description": fields.get("描述", ""),
            "scene_ids": record.get("scene_ids", []),
        }

    screenplay_chapters = {
        item.get("chapter_id"): item
        for item in screenplay_index.get("chapters", [])
        if isinstance(item, dict)
    }
    screenplay_blocks: dict[str, dict[str, str]] = {}
    for chapter_id, record in screenplay_chapters.items():
        path = root / str(record.get("path", ""))
        if path.is_file():
            screenplay_blocks.update(parse_stable_blocks(path.read_text(encoding="utf-8")))

    chapters = index.get("chapters")
    shot_records = index.get("shots")
    if not isinstance(chapters, list) or not isinstance(shot_records, list):
        report.errors.append("invalid video package ownership indexes")
        return report
    shot_by_id: dict[str, dict] = {}
    public_outputs: dict[str, str] = {}
    storyboard_blocks: dict[str, dict[str, str]] = {}
    storyboard_sections_by_chapter: dict[str, dict[str, str]] = {}
    ordered_shot_ids: list[str] = []
    for position, chapter in enumerate(chapters):
        if not _v4_exact_keys(chapter, V4_CHAPTER_KEYS, report, "chapter"):
            continue
        chapter_id = chapter.get("chapter_id")
        if position >= len(chapter_ids) or chapter_id != chapter_ids[position]:
            report.errors.append("video package chapter order mismatch")
            continue
        expected_path = f"06-video-package/chapters/{chapter_id}/chapter-storyboard.md"
        path = root / expected_path
        if chapter.get("storyboard_path") != expected_path or not path.is_file():
            report.errors.append(f"missing chapter storyboard {chapter_id}")
            continue
        digest = sha256_file(path)
        public_outputs[expected_path] = digest
        if chapter.get("storyboard_sha256") != digest:
            report.errors.append(f"chapter storyboard hash mismatch {chapter_id}")
        report.extend(validate_self_contained_document(path, "chapter_storyboard"))
        text = path.read_text(encoding="utf-8")
        blocks = parse_stable_blocks(text)
        storyboard_blocks.update(blocks)
        storyboard_sections_by_chapter[chapter_id] = parse_sections(text)
        ordered_shot_ids.extend(chapter.get("shot_ids", []))
        entity_section = parse_sections(text).get("适用实体与全局风格", "")
        for entity_id, entity in entities.items():
            if chapter_id == "CH-0001" and (
                entity_id not in entity_section
                or str(entity["name"]) not in entity_section
                or str(entity["description"]) not in entity_section
            ):
                report.errors.append("storyboard global entity snapshot drift")
        if project["visual_style"] not in entity_section:
            report.errors.append("storyboard global visual style drift")

    previous_exit: str | None = None
    previous_shot_id: str | None = None
    previous_scene_id: str | None = None
    for shot in shot_records:
        if not _v4_exact_keys(shot, V4_SHOT_KEYS, report, "shot"):
            continue
        shot_id = shot.get("id")
        if not isinstance(shot_id, str) or shot_id in shot_by_id:
            report.errors.append(f"duplicate or invalid shot id {shot_id}")
            continue
        shot_by_id[shot_id] = shot
        if shot.get("markdown_anchor") != shot_id or shot_id not in storyboard_blocks:
            report.errors.append("indexed shot missing from Markdown")
            continue
        fields = storyboard_blocks[shot_id]
        missing_fields = sorted(field for field in V4_REQUIRED_SHOT_FIELDS if not fields.get(field, "").strip())
        if missing_fields:
            report.errors.append(f"shot realization fields missing {shot_id}: {', '.join(missing_fields)}")
        claim = screenplay_blocks.get(shot.get("claim_id"), {})
        if fields.get("场景") != shot.get("scene_id") or fields.get("主动作") != claim.get("主动作"):
            report.errors.append(f"shot changes screenplay claim {shot_id}")
        if not fields.get("摄影机") or not fields.get("静态构图"):
            report.errors.append(f"shot realization fields missing {shot_id}")
        if any(entity_id not in entities for entity_id in _split_ids(fields.get("实体", ""))):
            report.errors.append(f"shot uses unknown entity {shot_id}")
        start_state = fields.get("进入状态", "").strip()
        end_state = fields.get("离开状态", "").strip()
        if previous_exit is not None and start_state != previous_exit:
            report.errors.append(f"adjacent shot state mismatch {shot_id}")
        continuity_type = fields.get("片段衔接类型", "").strip()
        predecessor_basis = fields.get("前镜衔接依据", "").strip()
        if continuity_type not in V4_CONTINUITY_TYPES:
            report.errors.append(f"invalid Dreamina continuity type {shot_id}")
        if previous_shot_id is None:
            if continuity_type != "首镜建立" or "首镜" not in predecessor_basis:
                report.errors.append(f"first shot continuity corpus invalid {shot_id}")
        else:
            if previous_shot_id not in predecessor_basis:
                report.errors.append(f"Dreamina predecessor missing {shot_id}")
            same_scene = previous_scene_id == shot.get("scene_id")
            if same_scene:
                if continuity_type not in {"同场景连续", "已知状态桥接"}:
                    report.errors.append(f"same-scene continuity type invalid {shot_id}")
                if "实际尾态" not in predecessor_basis:
                    report.errors.append(f"same-scene prompt lacks observed-tail handoff {shot_id}")
            elif continuity_type != "有动机剪切":
                report.errors.append(f"scene boundary requires motivated cut {shot_id}")
        mode = fields.get("即梦生成模式建议", "")
        if not any(token in mode for token in V4_DREAMINA_MODES):
            report.errors.append(f"Dreamina generation mode missing {shot_id}")
        prompt = fields.get("即梦提交提示词", "")
        if fields.get("主动作", "") not in prompt:
            report.errors.append(f"Dreamina prompt omits main action {shot_id}")
        if end_state not in fields.get("下一镜交接锚点", ""):
            report.errors.append(f"Dreamina next-shot anchor omits end state {shot_id}")
        scope_guard = fields.get("已完成动作与后续保留", "")
        if "已完成" not in scope_guard or "后续保留" not in scope_guard:
            report.errors.append(f"Dreamina clip scope guard incomplete {shot_id}")
        if fields.get("相邻镜头交接", "").strip() != end_state:
            report.errors.append(f"shot handoff does not match end state {shot_id}")
        previous_exit = end_state
        previous_shot_id = shot_id
        previous_scene_id = shot.get("scene_id")
    if list(shot_by_id) != ordered_shot_ids:
        report.errors.append("shot coverage/order mismatch")


    review = index.get("review")
    if not _v4_exact_keys(review, V4_REVIEW_KEYS, report, "review"):
        return report
    review_path = root / str(review.get("path", ""))
    if review.get("path") != "reviews/video-package-review.md" or not review_path.is_file():
        report.errors.append("missing video package review Markdown")
    else:
        review_digest = sha256_file(review_path)
        public_outputs[review["path"]] = review_digest
        if review.get("sha256") != review_digest:
            report.errors.append("video package review hash mismatch")
    if _v4_outputs(manifest) != public_outputs:
        report.errors.append("step 6 package manifest mismatch")
    if isinstance(state, dict):
        try:
            decisions = validated_decision_index(state.get("pending_decisions"))
        except ValueError as exc:
            report.errors.append(str(exc))
            decisions = {}
        if state.get("steps", {}).get("step_05", {}).get("status") != "approved":
            report.errors.append("step 6 requires approved step 5")
        if state.get("steps", {}).get("step_06", {}).get("status") != "needs_review":
            report.errors.append("step 6 must stop at needs_review")
        screenplay_matches = [
            item for item in decisions.values()
            if item.get("review_item") == "screenplay"
        ]
        screenplay_review = screenplay_index.get("review")
        indexed_screenplay_approval = entity_index.get("screenplay_approval")
        if len(screenplay_matches) != 1:
            report.errors.append("step 6 requires exactly one screenplay decision")
        else:
            screenplay_decision = screenplay_matches[0]
            if screenplay_decision.get("status") != "approved":
                report.errors.append("step 6 requires approved screenplay")
            if screenplay_decision.get("artifact") != screenplay_review:
                report.errors.append("step 6 screenplay decision artifact mismatch")
            expected_screenplay_approval = (
                {
                    **screenplay_review,
                    "decision_id": screenplay_decision.get("decision_id"),
                }
                if isinstance(screenplay_review, dict)
                else None
            )
            if indexed_screenplay_approval != expected_screenplay_approval:
                report.errors.append("step 6 screenplay approval identity mismatch")
            approved_artifacts = state.get("approved_artifacts")
            if not isinstance(approved_artifacts, list) or not any(
                isinstance(item, dict)
                and isinstance(screenplay_review, dict)
                and item.get("path") == screenplay_review.get("path")
                and item.get("sha256") == screenplay_review.get("sha256")
                and item.get("decision_id") == screenplay_decision.get("decision_id")
                for item in approved_artifacts
            ):
                report.errors.append("step 6 screenplay approved artifact mismatch")
        matching = [
            item for item in decisions.values()
            if item.get("review_item") == "video_task_package" and item.get("status") == "pending"
        ]
        if len(matching) != 1 or matching[0].get("artifact") != review:
            report.errors.append("video_task_package requires exactly one pending decision")
    return report


def validate(root: Path) -> ValidationReport:
    if detect_layout_version(root) == 4:
        return _validate_v4(root)

    report = ValidationReport()
    screenplay_root = root / "04-screenplay"
    entity_root = root / "05-entity-bible"
    video_root = root / "06-video-task-package"
    data_root = video_root / "data"
    state = _json(root / "workflow-state.json", report)
    config = _json(root / "project-config.json", report)
    scene_index = _json(screenplay_root / "data/scene-index.json", report)
    registry = _json(entity_root / "data/entity-registry.json", report)
    review = _json(data_root / "video-package-review.json", report)
    review_path = video_root / "video-package-review.md"
    if not review_path.is_file():
        report.errors.append("missing video-package-review.md")

    decisions: dict[str, dict] = {}
    screenplay_approval = None
    entity_artifacts: list[dict] = []
    phase = None
    if isinstance(state, dict):
        try:
            decisions = validated_decision_index(state.get("pending_decisions"))
        except ValueError as exc:
            report.errors.append(str(exc))
        screenplay_approval, entity_artifacts = _approval_chains(root, state, decisions, report)
        if state.get("steps", {}).get("step_05", {}).get("status") != "approved":
            report.errors.append("step 6 requires approved step 5")
        phase = state.get("steps", {}).get("step_06", {}).get("status")
        if phase not in {"needs_review", "approved"}:
            report.errors.append("step 6 must be needs_review or approved")

    if not isinstance(config, dict) or not isinstance(scene_index, dict) or not isinstance(registry, dict):
        return report
    project = _project_view(config)
    if any(not isinstance(project.get(field), str) or not project.get(field) for field in ("platform", "aspect_ratio", "resolution", "generation_method")):
        report.errors.append("video package project realization settings incomplete")

    scenes = scene_index.get("scenes")
    scene_by_id = {row.get("scene_id"): row for row in scenes if isinstance(row, dict)} if isinstance(scenes, list) else {}
    claims = load_jsonl(screenplay_root / "data/semantic-action-claims.jsonl", report)
    claim_by_id = {row.get("claim_id"): row for row in claims}
    if len(claim_by_id) != len(claims):
        report.errors.append("duplicate semantic action claim")

    cards = load_jsonl(entity_root / "data/provisional-entity-cards.jsonl", report)
    card_by_provisional = {row.get("provisional_id"): row for row in cards}
    stable_entities = registry.get("entities")
    if not isinstance(stable_entities, list):
        report.errors.append("stable entity registry missing")
        stable_entities = []
    stable_by_id = {row.get("entity_id"): row for row in stable_entities if isinstance(row, dict)}
    compiler_entities = {}
    for entity_id, entity in stable_by_id.items():
        card = card_by_provisional.get(entity.get("provisional_id"))
        if not isinstance(card, dict):
            report.errors.append(f"stable entity missing approved card {entity_id}")
            continue
        compiler_entities[entity_id] = {
            "description": "; ".join(
                detail.get("text", "")
                for detail in card.get("visual_details", [])
                if isinstance(detail, dict) and detail.get("text")
            ),
            "negative_constraints": card.get("negative_constraints", []),
        }

    shots = load_jsonl(data_root / "shot-index.jsonl", report)
    shot_ids = [row.get("shot_id") for row in shots]
    if len(shot_ids) != len(set(shot_ids)):
        report.errors.append("duplicate shot_id")
    if [row.get("claim_id") for row in shots] != [row.get("claim_id") for row in claims]:
        report.errors.append("shot screenplay claim coverage/order mismatch")
    shot_by_id = {row.get("shot_id"): row for row in shots}
    uncompileable_shot_ids: set[str] = set()
    for shot in shots:
        shot_id = shot.get("shot_id")
        claim = claim_by_id.get(shot.get("claim_id"))
        scene = scene_by_id.get(shot.get("scene_id"))
        if shot.get("action_count") != 1:
            report.errors.append(f"shot requires one main action {shot_id}")
        if not isinstance(claim, dict) or (
            shot.get("action_predicate") != claim.get("predicate")
            or shot.get("source_atom_ids") != claim.get("source_atom_ids")
            or shot.get("scene_id") != claim.get("scene_id")
        ):
            report.errors.append(f"shot changes screenplay claim {shot_id}")
        if not isinstance(scene, dict) or (
            shot.get("start_state") != scene.get("start_state")
            or shot.get("end_state") != scene.get("end_state")
            or shot.get("dialogue_block_ids") != scene.get("dialogue_block_ids")
        ):
            report.errors.append(f"shot scene state/dialogue mismatch {shot_id}")
        entity_ids = shot.get("entity_ids")
        if not isinstance(entity_ids, list) or any(entity_id not in stable_by_id for entity_id in entity_ids):
            report.errors.append(f"shot uses unknown or temporary entity {shot_id}")
            if isinstance(shot_id, str):
                uncompileable_shot_ids.add(shot_id)

    nodes = load_jsonl(data_root / "node-index.jsonl", report)
    node_ids = [row.get("node_id") for row in nodes]
    if len(node_ids) != len(set(node_ids)):
        report.errors.append("duplicate node_id")
    flattened_shots = [shot_id for node in nodes for shot_id in node.get("shot_ids", [])]
    if flattened_shots != shot_ids or len(flattened_shots) != len(set(flattened_shots)):
        report.errors.append("node shot coverage/order mismatch")
    shot_positions = {shot_id: position for position, shot_id in enumerate(shot_ids)}
    continuity_rows = load_jsonl(data_root / "continuity.jsonl", report)
    if [row.get("node_id") for row in continuity_rows] != node_ids:
        report.errors.append("node continuity order mismatch")
    continuity_by_node = {row.get("node_id"): row for row in continuity_rows}

    node_integrity_failed = False
    node_manifests = []
    previous_node = None
    for node in nodes:
        node_id = node.get("node_id")
        owned_shot_ids = node.get("shot_ids")
        if not isinstance(owned_shot_ids, list) or not owned_shot_ids:
            report.errors.append(f"node requires shots {node_id}")
            continue
        positions = [shot_positions.get(shot_id) for shot_id in owned_shot_ids]
        if any(position is None for position in positions) or positions != list(range(positions[0], positions[0] + len(positions))):
            report.errors.append(f"node shots must be contiguous {node_id}")
        if node.get("duration_policy") != "soft_preference":
            report.errors.append(f"duration preference must remain soft {node_id}")
        risk = node.get("risk_level")
        fallback = node.get("fallback")
        if risk in {"medium", "high"}:
            required_preserve = {"action_predicate", "entity_ids", "start_state", "end_state"}
            if not isinstance(fallback, dict) or not required_preserve.issubset(set(fallback.get("preserve", []))):
                report.errors.append(f"structured fallback required {node_id}")

        owned_shots = [shot_by_id.get(shot_id) for shot_id in owned_shot_ids]
        if any(not isinstance(shot, dict) for shot in owned_shots):
            continue
        first_shot = owned_shots[0]
        last_shot = owned_shots[-1]
        if node.get("start_state") != first_shot.get("start_state") or node.get("end_state") != last_shot.get("end_state"):
            report.errors.append(f"node state does not match shots {node_id}")
        if previous_node is not None and previous_node.get("end_state") != node.get("start_state"):
            report.errors.append(f"adjacent node state mismatch {previous_node.get('node_id')} -> {node_id}")
        previous_node = node
        continuity = continuity_by_node.get(node_id)
        if not isinstance(continuity, dict) or continuity.get("start_state") != node.get("start_state") or continuity.get("end_state") != node.get("end_state"):
            report.errors.append(f"node continuity sidecar mismatch {node_id}")

        node_root = video_root / "nodes" / str(node_id)
        compiled_path = node_root / "compiled-task.json"
        task_path = node_root / "video-node-task.md"
        manifest_path = node_root / "manifest.json"
        if any(not path.is_file() for path in (compiled_path, task_path, manifest_path)):
            report.errors.append(f"missing node artifacts {node_id}")
            node_integrity_failed = True
            continue
        if any(shot_id in uncompileable_shot_ids for shot_id in owned_shot_ids):
            node_integrity_failed = True
            continue
        if len(owned_shots) != 1:
            report.errors.append(f"multi-shot node requires segmented compiler payload {node_id}")
            node_integrity_failed = True
            continue
        scene = scene_by_id.get(first_shot.get("scene_id"), {})
        expected_compiled = compile_video_node(node, first_shot, scene, compiler_entities, project)
        compiled = load_json(compiled_path, report)
        if compiled != expected_compiled:
            report.errors.append(f"compiled node output mismatch {node_id}")
            node_integrity_failed = True
        expected_markdown = _video_markdown(node, first_shot["shot_id"], expected_compiled)
        if task_path.read_text(encoding="utf-8") != expected_markdown:
            report.errors.append(f"video node markdown mismatch {node_id}")
            node_integrity_failed = True
        manifest = load_json(manifest_path, report)
        if not isinstance(manifest, dict) or (
            manifest.get("node_id") != node_id
            or manifest.get("shot_ids") != owned_shot_ids
            or manifest.get("compiled_task_sha256") != sha256_file(compiled_path)
            or manifest.get("video_node_task_sha256") != sha256_file(task_path)
        ):
            report.errors.append(f"node manifest hash mismatch {node_id}")
            node_integrity_failed = True
        node_manifests.append(
            {"node_id": node_id, "path": f"06-video-task-package/nodes/{node_id}/manifest.json", "sha256": sha256_file(manifest_path)}
        )

    arc_ids = []
    for shot in shots:
        if shot.get("arc_id") not in arc_ids:
            arc_ids.append(shot.get("arc_id"))
    storyboards = []
    for arc_id in arc_ids:
        path = video_root / "arcs" / str(arc_id) / "storyboard.md"
        if not path.is_file():
            report.errors.append(f"missing storyboard {arc_id}")
            continue
        storyboards.append({"arc_id": arc_id, "path": f"06-video-task-package/arcs/{arc_id}/storyboard.md", "sha256": sha256_file(path)})

    expected_review = {
        "review_item": "video_task_package",
        "screenplay_approval": screenplay_approval,
        "entity_approval_artifacts": entity_artifacts,
        "semantic_action_claims_sha256": sha256_file(screenplay_root / "data/semantic-action-claims.jsonl"),
        "entity_registry_sha256": sha256_file(entity_root / "data/entity-registry.json"),
        "entity_cards_sha256": sha256_file(entity_root / "data/provisional-entity-cards.jsonl"),
        "scene_backfill_sha256": sha256_file(entity_root / "data/scene-entity-backfill.jsonl"),
        "shot_index_sha256": sha256_file(data_root / "shot-index.jsonl"),
        "node_index_sha256": sha256_file(data_root / "node-index.jsonl"),
        "node_manifests": node_manifests,
        "storyboards": storyboards,
        "review_markdown": {"path": "06-video-task-package/video-package-review.md", "sha256": sha256_file(review_path)} if review_path.is_file() else None,
    }
    if isinstance(review, dict) and review != expected_review:
        report.errors.append("video package review evidence mismatch")
        node_integrity_failed = True

    video_decisions = [item for item in decisions.values() if item.get("review_item") == "video_task_package"]
    if len(video_decisions) != 1:
        report.errors.append("video_task_package requires exactly one decision")
    else:
        decision = video_decisions[0]
        expected_artifact = {"path": "06-video-task-package/video-package-review.md", "sha256": sha256_file(review_path)} if review_path.is_file() else None
        if decision.get("artifact") != expected_artifact:
            report.errors.append("video task package decision hash mismatch")
        if phase == "needs_review" and decision.get("status") != "pending":
            report.errors.append("video package needs_review requires pending decision")
        if phase == "approved":
            expected_state_artifact = {
                **expected_artifact,
                "review_item": "video_task_package",
                "decision_id": decision.get("decision_id"),
                "step": 6,
            } if isinstance(expected_artifact, dict) else None
            if decision.get("status") != "approved" or expected_state_artifact not in state.get("approved_artifacts", []):
                report.errors.append("video task package approval evidence mismatch")
            if node_integrity_failed:
                report.errors.append("video task approval stale after node change")

    if phase == "needs_review" and isinstance(state, dict) and any(
        isinstance(item, dict) and item.get("review_item") == "video_task_package"
        for item in state.get("approved_artifacts", [])
    ):
        report.errors.append("pending video package has approved artifact")

    report.artifacts.extend(
        [
            "06-video-task-package/data/shot-index.jsonl",
            "06-video-task-package/data/node-index.jsonl",
            "06-video-task-package/video-package-review.md",
        ]
    )
    return report
