"""把已批准镜头语义确定性编译为单节点视频任务。"""

from __future__ import annotations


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
