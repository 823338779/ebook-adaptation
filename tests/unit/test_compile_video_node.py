import copy
import sys
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from compile_video_node import (
    build_node_sections,
    compile_video_node,
    group_shots_into_nodes,
    render_video_node_task,
    validate_audio_plan,
)


NODE = {
    "node_id": "NODE-000001",
    "shot_ids": ["SHOT-000001"],
    "dialogue_block_ids": ["DIALOGUE-0001"],
    "narration": None,
    "music": None,
    "sfx": ["paper rustle"],
    "start_state": {"manifest": "closed"},
    "end_state": {"manifest": "open"},
    "negative_constraints": ["do not add a second character"],
    "fallback": None,
}
SHOT = {
    "shot_id": "SHOT-000001",
    "action_predicate": "Mira opens the manifest",
    "camera": "locked medium",
    "static_composition": ["medium view of Mira", "composition single-subject"],
    "entity_ids": ["CHAR-001"],
    "negative_constraints": [],
}
SCENE = {"scene_id": "SCENE-0001"}
ENTITIES = {
    "CHAR-001": {
        "description": "red coat",
        "negative_constraints": ["do not change coat color"],
    }
}
PROJECT = {
    "platform": "Douyin",
    "aspect_ratio": "9:16",
    "resolution": "1080x1920",
    "generation_method": "Seedance 2.0",
    "negative_constraints": ["do not invent props"],
}


class CompileVideoNodeTests(unittest.TestCase):
    def test_compiler_keeps_static_dynamic_audio_and_negative_layers_separate(self):
        result = compile_video_node(NODE, SHOT, SCENE, ENTITIES, PROJECT)
        self.assertEqual(result["static_first_frame"], "medium view of Mira; composition single-subject; red coat")
        self.assertEqual(result["dynamic_motion"], "Mira opens the manifest")
        self.assertEqual(result["audio"]["dialogue_block_ids"], ["DIALOGUE-0001"])
        self.assertIn("do not change coat color", result["negative_prompt"])
        self.assertEqual(result["platform"]["aspect_ratio"], "9:16")
        self.assertEqual(
            set(result),
            {"node_id", "static_first_frame", "dynamic_motion", "camera", "audio", "negative_prompt", "continuity", "platform", "fallback"},
        )

    def test_explicit_audio_plan_locks_voice_and_timing(self):
        node = {
            **NODE,
            "estimated_seconds": 8,
            "voice_profiles": {
                "MIRA": {
                    "profile_id": "VOICE-MIRA",
                    "voice_source_id": "voice-mira-v1",
                    "timbre": "warm restrained alto",
                    "speed_ratio": 0.96,
                }
            },
            "speech_cues": [{
                "cue_id": "CUE-001",
                "kind": "dialogue",
                "speaker_id": "MIRA",
                "voice_profile_id": "VOICE-MIRA",
                "dialogue_block_id": "DIALOGUE-0001",
                "start_seconds": 1.0,
                "end_seconds": 4.0,
                "text": "Read this.",
                "delivery": "quiet and measured",
            }],
        }
        audio = validate_audio_plan(node)
        self.assertEqual(audio["voice_profiles"]["MIRA"]["speed_ratio"], 0.96)
        self.assertEqual(audio["speech_cues"][0]["end_seconds"], 4.0)

    def test_audio_plan_rejects_rushed_voice(self):
        node = {
            **NODE,
            "voice_profiles": {
                "MIRA": {
                    "profile_id": "VOICE-MIRA",
                    "voice_source_id": "voice-mira-v1",
                    "timbre": "warm restrained alto",
                    "speed_ratio": 1.2,
                }
            },
            "speech_cues": [],
        }
        with self.assertRaisesRegex(ValueError, "speed_ratio"):
            validate_audio_plan(node)

    def test_soft_duration_changes_only_contiguous_grouping_not_actions(self):
        shots = [
            {"shot_id": "SHOT-000001", "scene_id": "SCENE-0001", "action_predicate": "opens", "estimated_seconds": 3},
            {"shot_id": "SHOT-000002", "scene_id": "SCENE-0001", "action_predicate": "reads", "estimated_seconds": 3},
        ]
        original = copy.deepcopy(shots)
        short = group_shots_into_nodes(shots, preferred_seconds=3)
        long = group_shots_into_nodes(shots, preferred_seconds=6)
        self.assertEqual([node["shot_ids"] for node in short], [["SHOT-000001"], ["SHOT-000002"]])
        self.assertEqual([node["shot_ids"] for node in long], [["SHOT-000001", "SHOT-000002"]])
        self.assertEqual(shots, original)
        self.assertEqual([shot["action_predicate"] for shot in shots], ["opens", "reads"])

    def test_renders_a_complete_markdown_node_from_explicit_inputs(self):
        node = {
            **NODE,
            "goal": "reveal clue",
            "story_position": "chapter opening",
            "static_first_frame": "Mira beside the manifest",
            "camera": "locked medium",
            "handoff": "manifest remains open",
            "negative_prompt": "no extra props",
            "fallback": "keep action and state",
        }
        sections = build_node_sections(
            node,
            [{**SHOT, "shot_id": "SHOT-000001"}],
            {"DIALOGUE-0001": {"text": "Read this."}},
            [{"entity_id": "CHAR-001", "name": "Mira", "description": "red coat"}],
            {"visual_style": "flat graphic noir"},
        )
        self.assertIn("CHAR-001 | Mira | red coat", sections["角色地点与道具"])
        markdown = render_video_node_task(
            node,
            [{**SHOT, "shot_id": "SHOT-000001"}],
            {"DIALOGUE-0001": {"text": "Read this."}},
            [{"entity_id": "CHAR-001", "name": "Mira", "description": "red coat"}],
            {"visual_style": "flat graphic noir"},
        )
        self.assertIn("## 全局画面约束", markdown)
        self.assertIn("## 风险与降级方案", markdown)


if __name__ == "__main__":
    unittest.main()
