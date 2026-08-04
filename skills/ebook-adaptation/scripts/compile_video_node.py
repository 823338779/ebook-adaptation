"""把已批准镜头语义确定性编译为单节点视频任务。"""

from __future__ import annotations

from markdown_contract import render_required_sections


def _unique_strings(values: list[object]) -> list[str]:
    result: list[str] = []
    for value in values:
        if isinstance(value, str) and value and value not in result:
            result.append(value)
    return result


def compile_video_node(
    node: dict,
    shot: dict,
    scene: dict,
    entities: dict,
    project: dict,
) -> dict[str, object]:
    """编译单镜头节点；不推导或改写故事语义。"""
    del scene
    static_parts = list(shot.get("static_composition", []))
    negative_parts: list[object] = []
    negative_parts.extend(project.get("negative_constraints", []))
    negative_parts.extend(shot.get("negative_constraints", []))
    negative_parts.extend(node.get("negative_constraints", []))
    for entity_id in shot.get("entity_ids", []):
        entity = entities[entity_id]
        description = entity.get("description")
        if isinstance(description, str) and description:
            static_parts.append(description)
        negative_parts.extend(entity.get("negative_constraints", []))

    static_first_frame = "; ".join(_unique_strings(static_parts))
    negative_prompt = "; ".join(_unique_strings(negative_parts))
    return {
        "node_id": node["node_id"],
        "static_first_frame": static_first_frame,
        "dynamic_motion": shot["action_predicate"],
        "camera": shot["camera"],
        "audio": {
            "dialogue_block_ids": node.get("dialogue_block_ids", []),
            "narration": node.get("narration"),
            "music": node.get("music"),
            "sfx": node.get("sfx", []),
        },
        "negative_prompt": negative_prompt,
        "continuity": {
            "start_state": node["start_state"],
            "end_state": node["end_state"],
        },
        "platform": {
            "name": project["platform"],
            "aspect_ratio": project["aspect_ratio"],
            "resolution": project["resolution"],
            "generation_method": project["generation_method"],
        },
        "fallback": node.get("fallback"),
    }


def _readable(value: object) -> str:
    if value is None:
        return "无"
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "、".join(_readable(item) for item in value) or "无"
    if isinstance(value, dict):
        return "；".join(f"{key}：{_readable(item)}" for key, item in value.items()) or "无"
    return str(value)


def build_node_sections(
    node: dict,
    shots: list[dict],
    screenplay_blocks: dict[str, dict],
    entity_snapshots: list[dict],
    project_view: dict,
) -> dict[str, str]:
    """Build every human-readable section of one standalone node task."""
    entity_text = "\n".join(
        f"- {item['entity_id']} | {item['name']} | {item['description']}"
        for item in entity_snapshots
    ) or "- 无稳定实体"
    action_text = "\n".join(
        f"- {shot['shot_id']}：{shot['action_predicate']}" for shot in shots
    )
    dialogue_text = "\n".join(
        f"- {block_id}：{block['text']}" for block_id, block in screenplay_blocks.items()
    ) or "- 无对白"
    sound_parts = [dialogue_text]
    if node.get("music"):
        sound_parts.append(f"- 音乐：{_readable(node['music'])}")
    if node.get("sfx"):
        sound_parts.append(f"- 音效：{_readable(node['sfx'])}")
    return {
        "节点目标": _readable(node["goal"]),
        "故事位置": _readable(node["story_position"]),
        "角色地点与道具": entity_text,
        "首帧": _readable(node["static_first_frame"]),
        "动作": action_text,
        "摄影机": _readable(node["camera"]),
        "声音与对白": "\n".join(sound_parts),
        "全局画面约束": _readable(project_view["visual_style"]),
        "进入状态": _readable(node["start_state"]),
        "离开状态": _readable(node["end_state"]),
        "相邻节点交接": _readable(node["handoff"]),
        "负面约束": _readable(node["negative_prompt"]),
        "风险与降级方案": _readable(node["fallback"]),
    }


def render_video_node_task(
    node: dict,
    shots: list[dict],
    screenplay_blocks: dict[str, dict],
    entity_snapshots: list[dict],
    project_view: dict,
) -> str:
    """Render one complete public Markdown task without relying on compiled JSON."""
    sections = build_node_sections(
        node,
        shots,
        screenplay_blocks,
        entity_snapshots,
        project_view,
    )
    return f"# 视频节点 {node['node_id']}\n\n" + render_required_sections(
        "video_node_task", sections
    )


def group_shots_into_nodes(shots: list[dict], preferred_seconds: float | None = None) -> list[dict]:
    """按软时长合并相邻同场镜头；不修改输入镜头或动作。"""
    if preferred_seconds is not None and (
        not isinstance(preferred_seconds, (int, float))
        or isinstance(preferred_seconds, bool)
        or preferred_seconds <= 0
    ):
        raise ValueError("preferred_seconds must be positive")

    groups: list[list[dict]] = []
    for shot in shots:
        estimated = shot.get("estimated_seconds", 0)
        if not isinstance(estimated, (int, float)) or isinstance(estimated, bool) or estimated < 0:
            raise ValueError(f"invalid estimated_seconds for {shot.get('shot_id')}")
        if not groups or preferred_seconds is None:
            groups.append([shot])
            continue
        current = groups[-1]
        current_duration = sum(item.get("estimated_seconds", 0) for item in current)
        same_scene = current[-1].get("scene_id") == shot.get("scene_id")
        if same_scene and current_duration + estimated <= preferred_seconds:
            current.append(shot)
        else:
            groups.append([shot])

    return [
        {
            "node_id": f"NODE-{position:06d}",
            "shot_ids": [shot["shot_id"] for shot in group],
            "scene_id": group[0].get("scene_id") if group else None,
            "estimated_seconds": sum(shot.get("estimated_seconds", 0) for shot in group),
            "duration_policy": "soft_preference",
        }
        for position, group in enumerate(groups, start=1)
    ]
