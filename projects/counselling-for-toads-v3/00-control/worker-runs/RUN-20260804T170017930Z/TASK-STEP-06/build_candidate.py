"""Build the Step 6 candidate from approved, hash-bound upstream artifacts.

This worker script writes only the assigned Step 6 directory and its own task
directory.  It deliberately compiles from the confirmed values and the actual
`detail` fields in approved entity cards; validator adapter discrepancies are
reported as evidence instead of being worked around.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


TASK_ROOT = Path(__file__).resolve().parent
PACKAGE_ROOT = TASK_ROOT.parents[3]
VIDEO_ROOT = PACKAGE_ROOT / "06-video-task-package"
ASSIGNMENT_PATH = TASK_ROOT / "assignment.json"
COMPILER_PATH = Path(
    r"C:\Users\82333\.codex\skills\ebook-adaptation\scripts\compile_video_node.py"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        if raw_line.strip():
            value = json.loads(raw_line)
            if not isinstance(value, dict):
                raise TypeError(f"JSONL row must be object: {path}")
            rows.append(value)
    return rows


def json_bytes(value: Any, *, pretty: bool = True) -> bytes:
    if pretty:
        text = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    else:
        text = json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n"
    return text.encode("utf-8")


def write_json(path: Path, value: Any, *, pretty: bool = True) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(json_bytes(value, pretty=pretty))


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = b"".join(json_bytes(row, pretty=False) for row in rows)
    path.write_bytes(payload)


def unwrap_tracked(value: Any) -> Any:
    if isinstance(value, dict) and "status" in value and "value" in value:
        return value["value"]
    return value


def load_compiler():
    spec = importlib.util.spec_from_file_location("step06_compile_video_node", COMPILER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load compiler: {COMPILER_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.compile_video_node


def markdown_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def video_markdown(node: dict[str, Any], shot_id: str, compiled: dict[str, Any]) -> str:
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
        f"- 首状态：{markdown_json(continuity['start_state'])}\n"
        f"- 尾状态：{markdown_json(continuity['end_state'])}\n"
        f"- 降级：{markdown_json(fallback) if fallback else 'NONE'}\n"
    )


def md_cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def verified_inputs(assignment: dict[str, Any]) -> list[dict[str, Any]]:
    evidence = []
    for item in assignment["inputs"]:
        path = PACKAGE_ROOT / item["path"]
        actual = sha256_file(path)
        match = actual == item["sha256"]
        evidence.append(
            {
                "path": item["path"],
                "expected_sha256": item["sha256"],
                "actual_sha256": actual,
                "match": match,
            }
        )
        if not match:
            raise RuntimeError(f"assignment input hash mismatch: {item['path']}")
    return evidence


def main() -> None:
    assignment = load_json(ASSIGNMENT_PATH)
    input_evidence = verified_inputs(assignment)

    if VIDEO_ROOT.exists() and not (VIDEO_ROOT / "video-package-review.md").is_file():
        raise RuntimeError(f"refusing to overwrite unrecognized directory: {VIDEO_ROOT}")

    config = load_json(PACKAGE_ROOT / "project-config.json")
    state = load_json(PACKAGE_ROOT / "workflow-state.json")
    scene_index = load_json(PACKAGE_ROOT / "04-screenplay/data/scene-index.json")
    claims = load_jsonl(PACKAGE_ROOT / "04-screenplay/data/semantic-action-claims.jsonl")
    dialogue_blocks = load_jsonl(PACKAGE_ROOT / "04-screenplay/data/dialogue-blocks.jsonl")
    cards = load_jsonl(PACKAGE_ROOT / "05-entity-bible/data/provisional-entity-cards.jsonl")
    registry = load_json(PACKAGE_ROOT / "05-entity-bible/data/entity-registry.json")
    backfill = load_jsonl(PACKAGE_ROOT / "05-entity-bible/data/scene-entity-backfill.jsonl")

    if len(claims) != 97:
        raise RuntimeError(f"expected 97 approved claims, got {len(claims)}")
    expected_claim_ids = [f"CLAIM-{index:06d}" for index in range(1, 98)]
    if [row.get("claim_id") for row in claims] != expected_claim_ids:
        raise RuntimeError("approved claims are not the assigned contiguous ordered range")

    scenes = scene_index.get("scenes")
    if not isinstance(scenes, list):
        raise RuntimeError("scene index missing scenes")
    scene_by_id = {row["scene_id"]: row for row in scenes}
    backfill_by_scene = {row["scene_id"]: row["entity_ids"] for row in backfill}
    dialogue_by_id = {row["dialogue_id"]: row for row in dialogue_blocks}
    stable_by_id = {row["entity_id"]: row for row in registry["entities"]}
    card_by_provisional = {row["provisional_id"]: row for row in cards}

    compiler_entities: dict[str, dict[str, Any]] = {}
    visual_detail_count = 0
    text_key_count = 0
    for entity_id, entity in stable_by_id.items():
        card = card_by_provisional[entity["provisional_id"]]
        visual_details = card.get("visual_details", [])
        visual_detail_count += sum(1 for detail in visual_details if isinstance(detail, dict) and detail.get("detail"))
        text_key_count += sum(1 for detail in visual_details if isinstance(detail, dict) and detail.get("text"))
        compiler_entities[entity_id] = {
            "description": "; ".join(
                detail["detail"]
                for detail in visual_details
                if isinstance(detail, dict) and isinstance(detail.get("detail"), str) and detail["detail"]
            ),
            "negative_constraints": card.get("negative_constraints", []),
        }

    release_platforms = unwrap_tracked(config["release_brief"]["platforms"])
    if not isinstance(release_platforms, list) or not release_platforms:
        raise RuntimeError("confirmed release platform list missing")
    project_view = {
        "platform": release_platforms[0],
        "aspect_ratio": unwrap_tracked(config["visual_brief"]["aspect_ratio"]),
        "resolution": unwrap_tracked(config["visual_brief"]["resolution"]),
        "generation_method": unwrap_tracked(config["production_brief"]["generation_method"]),
        "negative_constraints": [
            "不得新增动作、对白或道具",
            "不得新增角色、地点或事件结果",
            "不得改变稳定实体外观、服装与场景归属",
            "不得使用写实摄影镜头、传感器或景深术语",
            "保持9:16字幕安全区净空",
        ],
    }
    expected_project = assignment["confirmed_configuration"]
    if (
        project_view["platform"] != expected_project["platform"]
        or project_view["aspect_ratio"] != expected_project["aspect_ratio"]
        or project_view["resolution"] != expected_project["resolution"]
        or project_view["generation_method"] != expected_project["generation_method"]
    ):
        raise RuntimeError("confirmed project values disagree with assignment")

    duration = expected_project["duration_preference"]
    if duration != {"target_seconds": 8, "policy": "soft_preference", "hard_maximum": None}:
        raise RuntimeError("unexpected duration preference")

    shot_rows: list[dict[str, Any]] = []
    node_rows: list[dict[str, Any]] = []
    continuity_rows: list[dict[str, Any]] = []
    for position, claim in enumerate(claims, start=1):
        scene = scene_by_id[claim["scene_id"]]
        entity_ids = backfill_by_scene[claim["scene_id"]]
        if any(entity_id not in stable_by_id for entity_id in entity_ids):
            raise RuntimeError(f"unknown stable entity in {claim['scene_id']}")

        dialogue_ids = scene.get("dialogue_block_ids", [])
        spoken_characters = sum(len(dialogue_by_id[item]["text"]) for item in dialogue_ids)
        estimated_seconds = max(8, math.ceil(spoken_characters / 4 + 2) if spoken_characters else 8)
        predicate = claim["predicate"]
        risk_score = (
            (2 if len(predicate) >= 55 else 1 if len(predicate) >= 30 else 0)
            + (2 if len(dialogue_ids) >= 3 else 1 if dialogue_ids else 0)
            + (1 if len(entity_ids) >= 7 else 0)
        )
        risk_level = "high" if risk_score >= 4 else "medium" if risk_score >= 2 else "low"
        fallback = None
        if risk_level in {"medium", "high"}:
            fallback = {
                "strategy": "保持稳定首帧，将表演幅度降为最小，仅保留一次缓慢二维画稿层平移；不改写获批语义。",
                "preserve": ["action_predicate", "entity_ids", "start_state", "end_state"],
            }

        shot_id = f"SHOT-{position:06d}"
        node_id = f"NODE-{position:06d}"
        shot = {
            "shot_id": shot_id,
            "sequence": position,
            "claim_id": claim["claim_id"],
            "scene_id": claim["scene_id"],
            "arc_id": scene["arc_id"],
            "beat_id": claim["beat_id"],
            "source_atom_ids": claim["source_atom_ids"],
            "entity_ids": entity_ids,
            "action_predicate": predicate,
            "action_count": 1,
            "dialogue_block_ids": dialogue_ids,
            "start_state": scene["start_state"],
            "end_state": scene["end_state"],
            "static_composition": [
                "9:16竖向分层绘本首帧，柔和纸张纹理、水彩铺色、克制彩铅轮廓与低饱和自然色；字幕安全区保持净空",
                f"稳定实体 {','.join(entity_ids)} 仅按获批视觉卡呈现，停留在该获批动作开始前的静止起始姿态",
            ],
            "camera": f"单次缓慢二维画稿层平移，随“{predicate}”的主要行动方向移动；不引入第二动作",
            "negative_constraints": [
                "仅表现本镜头 action_predicate，不增加并行动作",
                "角色与场景保持二维水彩和彩铅纸面质感",
            ],
            "estimated_seconds": estimated_seconds,
            "duration_policy": "soft_preference",
        }
        node = {
            "node_id": node_id,
            "sequence": position,
            "arc_id": scene["arc_id"],
            "scene_id": claim["scene_id"],
            "shot_ids": [shot_id],
            "estimated_seconds": estimated_seconds,
            "duration_target_seconds": 8,
            "duration_policy": "soft_preference",
            "hard_maximum": None,
            "risk_level": risk_level,
            "dialogue_block_ids": dialogue_ids,
            "narration": scene.get("narration"),
            "music": None,
            "sfx": [] if scene.get("sound") in (None, "NONE") else [scene["sound"]],
            "start_state": scene["start_state"],
            "end_state": scene["end_state"],
            "negative_constraints": ["不得把8秒软偏好解释为删对白、压动作或改变结果"],
            "fallback": fallback,
            "compiled_task_path": f"06-video-task-package/nodes/{node_id}/compiled-task.json",
            "video_node_task_path": f"06-video-task-package/nodes/{node_id}/video-node-task.md",
            "manifest_path": f"06-video-task-package/nodes/{node_id}/manifest.json",
        }
        shot_rows.append(shot)
        node_rows.append(node)

    for position, node in enumerate(node_rows):
        previous_id = node_rows[position - 1]["node_id"] if position else None
        next_id = node_rows[position + 1]["node_id"] if position + 1 < len(node_rows) else None
        previous_matches = (
            True
            if position == 0
            else node_rows[position - 1]["end_state"] == node["start_state"]
        )
        continuity_rows.append(
            {
                "node_id": node["node_id"],
                "previous_node_id": previous_id,
                "next_node_id": next_id,
                "start_state": node["start_state"],
                "end_state": node["end_state"],
                "matches_previous_end_state": previous_matches,
            }
        )

    write_jsonl(VIDEO_ROOT / "data/shot-index.jsonl", shot_rows)
    write_jsonl(VIDEO_ROOT / "data/node-index.jsonl", node_rows)
    write_jsonl(VIDEO_ROOT / "data/continuity.jsonl", continuity_rows)

    compile_video_node = load_compiler()
    node_manifests: list[dict[str, Any]] = []
    compiled_hashes: dict[str, str] = {}
    task_hashes: dict[str, str] = {}
    for position, (shot, node) in enumerate(zip(shot_rows, node_rows), start=1):
        node_id = node["node_id"]
        node_root = VIDEO_ROOT / "nodes" / node_id
        compiled = compile_video_node(
            node,
            shot,
            scene_by_id[shot["scene_id"]],
            compiler_entities,
            project_view,
        )
        compiled_path = node_root / "compiled-task.json"
        task_path = node_root / "video-node-task.md"
        manifest_path = node_root / "manifest.json"
        write_json(compiled_path, compiled)
        task_path.parent.mkdir(parents=True, exist_ok=True)
        task_path.write_text(video_markdown(node, shot["shot_id"], compiled), encoding="utf-8", newline="\n")
        compiled_sha = sha256_file(compiled_path)
        task_sha = sha256_file(task_path)
        compiled_hashes[node_id] = compiled_sha
        task_hashes[node_id] = task_sha
        shot_line = json_bytes(shot, pretty=False)
        node_line = json_bytes(node, pretty=False)
        manifest = {
            "node_id": node_id,
            "sequence": position,
            "arc_id": node["arc_id"],
            "scene_id": node["scene_id"],
            "shot_ids": node["shot_ids"],
            "previous_node_id": node_rows[position - 2]["node_id"] if position > 1 else None,
            "next_node_id": node_rows[position]["node_id"] if position < len(node_rows) else None,
            "inputs": [
                {
                    "path": "04-screenplay/data/semantic-action-claims.jsonl",
                    "sha256": sha256_file(PACKAGE_ROOT / "04-screenplay/data/semantic-action-claims.jsonl"),
                },
                {
                    "path": "04-screenplay/data/scene-index.json",
                    "sha256": sha256_file(PACKAGE_ROOT / "04-screenplay/data/scene-index.json"),
                },
                {
                    "path": "05-entity-bible/data/entity-registry.json",
                    "sha256": sha256_file(PACKAGE_ROOT / "05-entity-bible/data/entity-registry.json"),
                },
                {
                    "path": "05-entity-bible/data/provisional-entity-cards.jsonl",
                    "sha256": sha256_file(PACKAGE_ROOT / "05-entity-bible/data/provisional-entity-cards.jsonl"),
                },
                {"shot_record_sha256": sha256_bytes(shot_line)},
                {"node_record_sha256": sha256_bytes(node_line)},
            ],
            "outputs": [
                {"path": node["compiled_task_path"], "sha256": compiled_sha},
                {"path": node["video_node_task_path"], "sha256": task_sha},
            ],
            "compiled_task_sha256": compiled_sha,
            "video_node_task_sha256": task_sha,
            "processing_status": "candidate_ready",
            "validation": {
                "single_shot": True,
                "action_count_one": shot["action_count"] == 1,
                "stable_entities_only": all(item in stable_by_id for item in shot["entity_ids"]),
                "compiled_from_approved_inputs": True,
            },
            "parent_aggregation_status": "referenced_by_arc_storyboard",
        }
        write_json(manifest_path, manifest)
        node_manifests.append(
            {
                "node_id": node_id,
                "path": f"06-video-task-package/nodes/{node_id}/manifest.json",
                "sha256": sha256_file(manifest_path),
            }
        )

    shots_by_arc: dict[str, list[dict[str, Any]]] = defaultdict(list)
    nodes_by_shot = {node["shot_ids"][0]: node for node in node_rows}
    for shot in shot_rows:
        shots_by_arc[shot["arc_id"]].append(shot)

    storyboards: list[dict[str, Any]] = []
    for arc_id in sorted(shots_by_arc):
        arc_shots = shots_by_arc[arc_id]
        lines = [
            f"# {arc_id} 分镜板",
            "",
            "- 视觉媒介：二维绘本动画；分层插画与有限角色动画。",
            "- 画风：英国乡野水彩与彩铅；低饱和自然色；纸张纹理。",
            "- 实现：每镜只保留一条获批动作谓词和一次受动作驱动的二维画稿层平移。",
            "- 平台：抖音，9:16，1080x1920，Seedance 2.0 首帧驱动图生视频。",
            "- 时长：8 秒仅为分组软偏好；不删对白、不压动作、不改变结果。",
            "",
            "| 顺序 | Node | Shot | Scene | Claim | 动作谓词 | 实体 | 风险 | 估算秒数 |",
            "| ---: | --- | --- | --- | --- | --- | --- | --- | ---: |",
        ]
        for shot in arc_shots:
            node = nodes_by_shot[shot["shot_id"]]
            lines.append(
                "| {sequence} | {node_id} | {shot_id} | {scene_id} | {claim_id} | {predicate} | {entities} | {risk} | {seconds} |".format(
                    sequence=shot["sequence"],
                    node_id=node["node_id"],
                    shot_id=shot["shot_id"],
                    scene_id=shot["scene_id"],
                    claim_id=shot["claim_id"],
                    predicate=md_cell(shot["action_predicate"]),
                    entities=",".join(shot["entity_ids"]),
                    risk=node["risk_level"],
                    seconds=node["estimated_seconds"],
                )
            )
        lines.extend(
            [
                "",
                "## 弧首尾状态",
                "",
                f"- 首状态：`{markdown_json(arc_shots[0]['start_state'])}`",
                f"- 尾状态：`{markdown_json(arc_shots[-1]['end_state'])}`",
                "",
            ]
        )
        storyboard_path = VIDEO_ROOT / "arcs" / arc_id / "storyboard.md"
        storyboard_path.parent.mkdir(parents=True, exist_ok=True)
        storyboard_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
        storyboards.append(
            {
                "arc_id": arc_id,
                "path": f"06-video-task-package/arcs/{arc_id}/storyboard.md",
                "sha256": sha256_file(storyboard_path),
            }
        )

    mismatch_rows = [row for row in continuity_rows if not row["matches_previous_end_state"]]
    mismatch_details = []
    for row in mismatch_rows:
        node = next(item for item in node_rows if item["node_id"] == row["node_id"])
        previous = next(item for item in node_rows if item["node_id"] == row["previous_node_id"])
        mismatch_details.append(
            {
                "previous_node_id": previous["node_id"],
                "node_id": node["node_id"],
                "previous_scene_id": previous["scene_id"],
                "scene_id": node["scene_id"],
                "same_scene": previous["scene_id"] == node["scene_id"],
                "previous_end_state": previous["end_state"],
                "current_start_state": node["start_state"],
            }
        )
    mismatch_examples = mismatch_details[:8]

    scene_sequence_by_id = {row["scene_id"]: row["sequence"] for row in scenes}
    scene_order_regressions = []
    beat_order_regressions = []
    for previous_claim, claim in zip(claims, claims[1:]):
        previous_scene_sequence = scene_sequence_by_id[previous_claim["scene_id"]]
        scene_sequence = scene_sequence_by_id[claim["scene_id"]]
        if scene_sequence < previous_scene_sequence:
            scene_order_regressions.append(
                {
                    "previous_claim_id": previous_claim["claim_id"],
                    "previous_scene_id": previous_claim["scene_id"],
                    "previous_scene_sequence": previous_scene_sequence,
                    "claim_id": claim["claim_id"],
                    "scene_id": claim["scene_id"],
                    "scene_sequence": scene_sequence,
                }
            )
        previous_beat = int(previous_claim["beat_id"].split("-")[-1])
        beat = int(claim["beat_id"].split("-")[-1])
        if beat < previous_beat:
            beat_order_regressions.append(
                {
                    "previous_claim_id": previous_claim["claim_id"],
                    "previous_beat_id": previous_claim["beat_id"],
                    "claim_id": claim["claim_id"],
                    "beat_id": claim["beat_id"],
                }
            )

    claims_by_scene = Counter(row["scene_id"] for row in claims)
    dialogue_duplication_scenes = []
    for scene_id, count in claims_by_scene.items():
        scene = scene_by_id[scene_id]
        if count > 1 and scene.get("dialogue_block_ids"):
            dialogue_duplication_scenes.append(
                {
                    "scene_id": scene_id,
                    "claim_count": count,
                    "dialogue_block_ids": scene["dialogue_block_ids"],
                    "forced_occurrences": count,
                }
            )

    review_lines = [
        "# 《蛤蟆先生去看心理医生》视频任务包审核",
        "",
        "## 审核范围",
        "",
        "本候选把已批准连续剧本的 97 条语义动作声明按原顺序映射为 97 个语义镜头，并采用默认的一镜一节点形成 97 个可生成任务；覆盖 8 个故事弧、23 个自然场景。未生成图片、视频或音频。",
        "",
        "## 发布与视觉实现",
        "",
        "- 平台：抖音；画幅：9:16；分辨率：1080x1920。",
        "- 生成方式：Seedance 2.0 首帧驱动图生视频。",
        "- 视觉：英国乡野水彩和彩铅的二维绘本动画，分层插画、有限角色动画、克制表演。",
        "- 镜头：每镜保留一个获批 action predicate；Camera 仅使用一次受主要动作驱动的二维画稿层平移，不使用摄影镜头/传感器术语。",
        "- 时长：8 秒为软偏好；估算超出时不删对白、不压动作、不改变场景结果。",
        "",
        "## 覆盖与锁定",
        "",
        "- Claim：97/97，按批准顺序，恰好一次进入 shot index。",
        "- Shot：97/97，全部 `action_count: 1`，动作谓词与 source atom 引用逐字保留。",
        "- Node：97/97，按 shot 顺序一镜一节点，无重排、无重复。",
        "- 实体：全部来自批准的稳定 registry；无 `PROV-*` 进入 shot/node。",
        "- Storyboard：ARC-001 至 ARC-008 全部建立。",
        "",
        "## 需总控知悉的校验器冲突",
        "",
        f"1. 项目配置是带 `value/status` 的 tracked object，而 Step 6 校验器按原始字符串读取；四个实现字段都会被读成 dict/list 包装对象。",
        f"2. 22 张批准实体卡的视觉字段使用 `detail`；共有 {visual_detail_count} 条有效 `detail`，但 `text` 为 {text_key_count} 条。校验器适配器只读 `text`，会丢失实体描述。",
        "3. 契约允许相邻镜头使用 segmented multi-shot node，但当前编译器没有 segmented payload schema，校验器又对任意多镜节点直接报错；本候选因此使用契约默认的一镜一节点。",
        f"4. 已批准 semantic claim 文件本身不是叙事顺序：出现 {len(scene_order_regressions)} 次场景序号倒退和 {len(beat_order_regressions)} 次节拍号倒退；最早在 `CLAIM-000060`（全书结尾）后跳回 `CLAIM-000061`（早期危机）。契约与校验器又强制 shot 维持 claim 文件顺序，Step 6 无权重排。",
        f"5. 校验器要求每个 shot 重复整场 start/end state，同时要求相邻 node 的 end/start 相等。按强制 claim 顺序共有 {len(mismatch_rows)} 个不相等边界（其中 {sum(1 for item in mismatch_details if item['same_scene'])} 个同场、{sum(1 for item in mismatch_details if not item['same_scene'])} 个跨场），无法由 Step 6 在不改上游语义的前提下修复。",
        f"6. 同一逻辑还要求每个 shot 重复整场 dialogue_block_ids；{len(dialogue_duplication_scenes)} 个多 claim 且含对白的场景会在逐 node 任务中重复同一组对白块。",
        "",
        "以上冲突没有通过修改上游批准文件、改写语义或伪造验证结果规避。正式 Step 6 校验将在总控建立唯一 `video_task_package` 待决项并切换 `needs_review` 后执行。",
        "",
        "## 人工审核要点",
        "",
        "请重点检查：动作谓词是否保持批准语义、二维画稿层运动是否克制、实体与服装是否使用稳定 ID、声音层是否只承接批准对白/旁白/音效，以及上述校验器冲突是否需要先修复技能实现。",
        "",
    ]
    review_path = VIDEO_ROOT / "video-package-review.md"
    review_path.write_text("\n".join(review_lines), encoding="utf-8", newline="\n")

    decision_by_item = {
        item.get("review_item"): item
        for item in state["pending_decisions"]
        if isinstance(item, dict) and item.get("review_item")
    }
    screenplay_decision = decision_by_item["screenplay"]
    entity_decision = decision_by_item["entity_bible"]
    screenplay_approval = {
        "step": 4,
        "review_item": "screenplay",
        "path": screenplay_decision["artifact"]["path"],
        "sha256": screenplay_decision["artifact"]["sha256"],
        "decision_id": screenplay_decision["decision_id"],
    }
    entity_approval_artifacts = entity_decision["resolution"]["approved_artifacts"]
    review_sidecar = {
        "review_item": "video_task_package",
        "screenplay_approval": screenplay_approval,
        "entity_approval_artifacts": entity_approval_artifacts,
        "semantic_action_claims_sha256": sha256_file(PACKAGE_ROOT / "04-screenplay/data/semantic-action-claims.jsonl"),
        "entity_registry_sha256": sha256_file(PACKAGE_ROOT / "05-entity-bible/data/entity-registry.json"),
        "entity_cards_sha256": sha256_file(PACKAGE_ROOT / "05-entity-bible/data/provisional-entity-cards.jsonl"),
        "scene_backfill_sha256": sha256_file(PACKAGE_ROOT / "05-entity-bible/data/scene-entity-backfill.jsonl"),
        "shot_index_sha256": sha256_file(VIDEO_ROOT / "data/shot-index.jsonl"),
        "node_index_sha256": sha256_file(VIDEO_ROOT / "data/node-index.jsonl"),
        "node_manifests": node_manifests,
        "storyboards": storyboards,
        "review_markdown": {
            "path": "06-video-task-package/video-package-review.md",
            "sha256": sha256_file(review_path),
        },
    }
    write_json(VIDEO_ROOT / "data/video-package-review.json", review_sidecar)

    candidate_hashes = {
        "video_package_review_md": sha256_file(review_path),
        "video_package_review_json": sha256_file(VIDEO_ROOT / "data/video-package-review.json"),
        "shot_index": sha256_file(VIDEO_ROOT / "data/shot-index.jsonl"),
        "node_index": sha256_file(VIDEO_ROOT / "data/node-index.jsonl"),
        "continuity": sha256_file(VIDEO_ROOT / "data/continuity.jsonl"),
        "node_manifest_set": sha256_bytes(
            json.dumps(node_manifests, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ),
        "storyboard_set": sha256_bytes(
            json.dumps(storyboards, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ),
        "compiled_task_set": sha256_bytes(
            json.dumps(compiled_hashes, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ),
        "video_node_task_set": sha256_bytes(
            json.dumps(task_hashes, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ),
    }
    evidence = {
        "phase": 1,
        "status": "candidate_ready_official_validation_gated",
        "input_hash_verification": input_evidence,
        "coverage": {
            "approved_claims": len(claims),
            "shots": len(shot_rows),
            "nodes": len(node_rows),
            "arcs": len(storyboards),
            "scenes": len({row["scene_id"] for row in shot_rows}),
            "stable_entities": len(stable_by_id),
            "temporary_entity_references": sum(
                1 for row in shot_rows for entity_id in row["entity_ids"] if str(entity_id).startswith("PROV-")
            ),
            "claim_order_exact": [row["claim_id"] for row in shot_rows] == expected_claim_ids,
            "one_shot_per_node": all(len(row["shot_ids"]) == 1 for row in node_rows),
        },
        "risk_levels": dict(Counter(row["risk_level"] for row in node_rows)),
        "candidate_hashes": candidate_hashes,
        "validator_risks": {
            "semantic_claim_order_not_narrative": {
                "scene_sequence_regression_count": len(scene_order_regressions),
                "beat_sequence_regression_count": len(beat_order_regressions),
                "scene_sequence_regressions": scene_order_regressions,
                "beat_sequence_regressions": beat_order_regressions,
                "minimal_repro": scene_order_regressions[0] if scene_order_regressions else None,
                "expected_effect": "contract-required shot order jumps backward in the approved story chronology",
                "earliest_owner_of_fix": "Step 4 semantic-action-claims ordering or Step 6 order contract",
            },
            "tracked_project_config_raw_read": {
                "repro": {
                    "release_brief.platforms_type": type(config["release_brief"]["platforms"]).__name__,
                    "visual_brief.aspect_ratio_type": type(config["visual_brief"]["aspect_ratio"]).__name__,
                    "visual_brief.resolution_type": type(config["visual_brief"]["resolution"]).__name__,
                    "production_brief.generation_method_type": type(config["production_brief"]["generation_method"]).__name__,
                },
                "candidate_uses_confirmed_values": project_view,
                "expected_validator_effect": "video package project realization settings incomplete; compiled output mismatch",
            },
            "entity_card_detail_text_mismatch": {
                "approved_card_count": len(cards),
                "visual_detail_objects_with_detail": visual_detail_count,
                "visual_detail_objects_with_text": text_key_count,
                "affected_compiled_nodes": len(node_rows),
                "expected_validator_effect": "entity descriptions omitted from validator reconstruction; compiled output mismatch",
            },
            "segmented_multi_shot_unsupported": {
                "candidate_policy": "default_single_shot_nodes",
                "contract_allows_segmented_multi_shot": True,
                "compiler_has_segmented_payload_schema": False,
                "validator_rejects_len_owned_shots_not_one": True,
            },
            "scene_state_vs_node_chain": {
                "transition_count": len(node_rows) - 1,
                "mismatch_count": len(mismatch_rows),
                "same_scene_mismatch_count": sum(1 for item in mismatch_details if item["same_scene"]),
                "cross_scene_mismatch_count": sum(1 for item in mismatch_details if not item["same_scene"]),
                "examples": mismatch_examples,
                "expected_validator_effect": "adjacent node state mismatch",
                "earliest_owner_of_fix": "Step 4 scene/claim state granularity or Step 6 validator contract",
            },
            "scene_dialogue_repeated_per_shot": {
                "affected_scene_count": len(dialogue_duplication_scenes),
                "examples": dialogue_duplication_scenes[:8],
                "expected_effect": "whole-scene dialogue IDs repeat in each one-shot node",
                "earliest_owner_of_fix": "Step 4 claim-to-dialogue mapping or Step 6 validator contract",
            },
        },
        "official_validation": {
            "run": False,
            "reason": "controller gate requires step_06=needs_review and exactly one pending video_task_package decision before official validation",
        },
    }
    write_json(TASK_ROOT / "phase-1-evidence.json", evidence)


if __name__ == "__main__":
    main()
