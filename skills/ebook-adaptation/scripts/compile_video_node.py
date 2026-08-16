"""把已批准镜头语义确定性编译为单节点视频任务。"""

from __future__ import annotations

from markdown_contract import render_required_sections


MIN_SPEECH_SPEED_RATIO = 0.85
MAX_SPEECH_SPEED_RATIO = 1.10
MIN_NARRATION_DIALOGUE_GAP_SECONDS = 0.40
TARGET_NARRATION_DIALOGUE_GAP_SECONDS = 0.50
REQUIRED_VOICE_PROFILE_FIELDS = {
    "profile_id",
    "voice_source_id",
    "timbre",
    "speed_ratio",
}
REQUIRED_SPEECH_CUE_FIELDS = {
    "cue_id",
    "kind",
    "speaker_id",
    "voice_profile_id",
    "start_seconds",
    "end_seconds",
    "text",
    "delivery",
}


def _unique_strings(values: list[object]) -> list[str]:
    result: list[str] = []
    for value in values:
        if isinstance(value, str) and value and value not in result:
            result.append(value)
    return result


def _nonempty_string(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def has_explicit_audio_plan(value: dict) -> bool:
    """Return whether a node or compiled audio object opts into the v4 voice contract."""
    return "voice_profiles" in value or "speech_cues" in value


def _legacy_audio(node: dict) -> dict[str, object]:
    """Keep pre-audio-contract compilation byte-compatible for migration inputs."""
    return {
        "dialogue_block_ids": list(node.get("dialogue_block_ids", [])),
        "narration": node.get("narration"),
        "music": node.get("music"),
        "sfx": node.get("sfx", []),
    }


def validate_audio_plan(node: dict, *, require_timed_speech: bool = True) -> dict[str, object]:
    """Validate and normalize the node-level voice identity and speech timeline."""
    dialogue_block_ids = node.get("dialogue_block_ids", [])
    narration = node.get("narration")
    voice_profiles = node.get("voice_profiles", {})
    speech_cues = node.get("speech_cues", [])
    duration = node.get("estimated_seconds")

    if not isinstance(dialogue_block_ids, list) or any(
        not _nonempty_string(item) for item in dialogue_block_ids
    ):
        raise ValueError("dialogue_block_ids must be non-empty strings")
    if narration is not None and not _nonempty_string(narration):
        raise ValueError("narration must be a non-empty string or null")
    if not isinstance(voice_profiles, dict) or not isinstance(speech_cues, list):
        raise ValueError("voice_profiles must be an object and speech_cues must be a list")
    if duration is not None and (
        not isinstance(duration, (int, float))
        or isinstance(duration, bool)
        or duration <= 0
    ):
        raise ValueError("estimated_seconds must be positive when audio timing is present")

    normalized_profiles: dict[str, dict[str, object]] = {}
    profile_ids: set[str] = set()
    for speaker_id, profile in voice_profiles.items():
        if not _nonempty_string(speaker_id) or not isinstance(profile, dict):
            raise ValueError("each voice profile requires a stable speaker_id and object value")
        missing = REQUIRED_VOICE_PROFILE_FIELDS - set(profile)
        if missing:
            raise ValueError(f"voice profile {speaker_id} missing {sorted(missing)}")
        if any(not _nonempty_string(profile.get(field)) for field in (
            "profile_id", "voice_source_id", "timbre"
        )):
            raise ValueError(f"voice profile {speaker_id} has an empty identity field")
        speed_ratio = profile.get("speed_ratio")
        if (
            not isinstance(speed_ratio, (int, float))
            or isinstance(speed_ratio, bool)
            or not MIN_SPEECH_SPEED_RATIO <= float(speed_ratio) <= MAX_SPEECH_SPEED_RATIO
        ):
            raise ValueError(
                f"voice profile {speaker_id} speed_ratio must be between "
                f"{MIN_SPEECH_SPEED_RATIO:.2f} and {MAX_SPEECH_SPEED_RATIO:.2f}"
            )
        profile_id = str(profile["profile_id"])
        if profile_id in profile_ids:
            raise ValueError(f"duplicate voice profile id {profile_id}")
        profile_ids.add(profile_id)
        normalized_profiles[str(speaker_id)] = dict(profile)

    normalized_cues: list[dict[str, object]] = []
    cue_ids: set[str] = set()
    cue_dialogue_ids: list[str] = []
    narration_cue_count = 0
    previous: dict[str, object] | None = None
    for cue in speech_cues:
        if not isinstance(cue, dict):
            raise ValueError("each speech cue must be an object")
        missing = REQUIRED_SPEECH_CUE_FIELDS - set(cue)
        if missing:
            raise ValueError(f"speech cue missing {sorted(missing)}")
        if any(not _nonempty_string(cue.get(field)) for field in (
            "cue_id", "kind", "speaker_id", "voice_profile_id", "text", "delivery"
        )):
            raise ValueError("speech cue identity, text, and delivery fields cannot be empty")
        cue_id = str(cue["cue_id"])
        if cue_id in cue_ids:
            raise ValueError(f"duplicate speech cue id {cue_id}")
        cue_ids.add(cue_id)
        kind = cue["kind"]
        if kind not in {"narration", "dialogue"}:
            raise ValueError(f"invalid speech cue kind {kind}")
        speaker_id = str(cue["speaker_id"])
        profile = normalized_profiles.get(speaker_id)
        if profile is None or cue["voice_profile_id"] != profile["profile_id"]:
            raise ValueError(f"speech cue {cue_id} does not match its locked voice profile")
        start = cue.get("start_seconds")
        end = cue.get("end_seconds")
        if any(
            not isinstance(value, (int, float)) or isinstance(value, bool)
            for value in (start, end)
        ) or float(start) < 0 or float(end) <= float(start):
            raise ValueError(f"speech cue {cue_id} has an invalid time range")
        if duration is not None and float(end) > float(duration):
            raise ValueError(f"speech cue {cue_id} exceeds node duration")
        if previous is not None:
            previous_end = float(previous["end_seconds"])
            if float(start) < previous_end:
                raise ValueError(f"speech cue {cue_id} overlaps the previous voice")
            if kind != previous["kind"] and (
                float(start) - previous_end < MIN_NARRATION_DIALOGUE_GAP_SECONDS
            ):
                raise ValueError(
                    f"speech cue {cue_id} needs at least "
                    f"{MIN_NARRATION_DIALOGUE_GAP_SECONDS:.2f}s between narration and dialogue"
                )
        if kind == "dialogue":
            dialogue_block_id = cue.get("dialogue_block_id")
            if not _nonempty_string(dialogue_block_id):
                raise ValueError(f"dialogue cue {cue_id} requires dialogue_block_id")
            cue_dialogue_ids.append(str(dialogue_block_id))
        else:
            narration_cue_count += 1
        normalized_cues.append(dict(cue))
        previous = cue

    if require_timed_speech and (dialogue_block_ids or narration):
        if not normalized_profiles or not normalized_cues:
            raise ValueError("spoken nodes require locked voice profiles and timed speech cues")
    if (require_timed_speech or normalized_cues) and cue_dialogue_ids != dialogue_block_ids:
        raise ValueError("dialogue speech cues must exactly cover dialogue_block_ids in order")
    if (require_timed_speech or normalized_cues) and bool(narration) != bool(narration_cue_count):
        raise ValueError("narration text and narration speech cues must appear together")

    return {
        "dialogue_block_ids": list(dialogue_block_ids),
        "narration": narration,
        "voice_profiles": normalized_profiles,
        "speech_cues": normalized_cues,
        "timing_policy": {
            "speech_speed_ratio_min": MIN_SPEECH_SPEED_RATIO,
            "speech_speed_ratio_max": MAX_SPEECH_SPEED_RATIO,
            "narration_dialogue_gap_min_seconds": MIN_NARRATION_DIALOGUE_GAP_SECONDS,
            "narration_dialogue_gap_target_seconds": TARGET_NARRATION_DIALOGUE_GAP_SECONDS,
            "overflow_action": "split_or_extend_never_rush",
        },
        "duration_seconds": duration,
        "music": node.get("music"),
        "sfx": node.get("sfx", []),
    }


def validate_compiled_audio_plan(audio: dict) -> dict[str, object]:
    """Revalidate a compiled audio object without trusting stored policy fields."""
    if not isinstance(audio, dict):
        raise ValueError("compiled audio must be an object")
    source = dict(audio)
    source["estimated_seconds"] = audio.get("duration_seconds")
    return validate_audio_plan(source)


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
    audio = (
        validate_audio_plan(node, require_timed_speech=False)
        if has_explicit_audio_plan(node)
        else _legacy_audio(node)
    )
    return {
        "node_id": node["node_id"],
        "static_first_frame": static_first_frame,
        "dynamic_motion": shot["action_predicate"],
        "camera": shot["camera"],
        "audio": audio,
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
    has_audio_plan = has_explicit_audio_plan(node)
    audio = (
        validate_audio_plan(node, require_timed_speech=False)
        if has_audio_plan
        else _legacy_audio(node)
    )
    sound_parts = [dialogue_text]
    if node.get("narration"):
        sound_parts.append(f"- 旁白：{node['narration']}")
    if has_audio_plan:
        sound_parts.append(f"- 稳定音色配置：{_readable(audio['voice_profiles'])}")
        sound_parts.append(f"- 发声时间轴：{_readable(audio['speech_cues'])}")
        sound_parts.append(f"- 时序与语速规则：{_readable(audio['timing_policy'])}")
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
