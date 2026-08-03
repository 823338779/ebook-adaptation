import sys
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
from compile_shot_prompts import compile_shot_prompt


SHOT = {
    "shot_id": "SHOT-000001", "scene_id": "SCENE-0001", "duration_seconds": 4,
    "visual": "medium shot, subject at left third", "performance": "slowly raises their eyes",
    "dialogue_audio": None, "entity_ids": ["CHAR-001", "LOC-001"],
    "end_state": "subject looks toward the listener", "negative_constraints": ["no extra person"],
}
SCENE = {"scene_id": "SCENE-0001", "lighting": "soft window light"}
ENTITIES = {
    "CHAR-001": {"canonical_description": "middle-aged character in a dark green coat", "negative_prompt": "coat color unchanged"},
    "LOC-001": {"canonical_description": "quiet consultation room", "negative_prompt": "room layout unchanged"},
}
PROJECT = {"prompt_language": "en", "negative_prompt": "no watermark"}


class CompileShotPromptsTests(unittest.TestCase):
    def test_first_frame_keeps_motion_separate(self):
        result = compile_shot_prompt(SHOT, SCENE, ENTITIES, PROJECT)
        self.assertNotIn("slowly raises", result["first_frame"])
        self.assertIn("slowly raises", result["motion"])

    def test_negative_prompt_merges_three_layers(self):
        result = compile_shot_prompt(SHOT, SCENE, ENTITIES, PROJECT)
        self.assertIn("no watermark", result["negative"])
        self.assertIn("coat color unchanged", result["negative"])
        self.assertIn("no extra person", result["negative"])

    def test_emits_six_persistent_layers_and_project_language(self):
        result = compile_shot_prompt(SHOT, SCENE, ENTITIES, PROJECT)
        self.assertEqual(result["language"], "en")
        self.assertEqual(result["shot_context"], SHOT["visual"])
        self.assertEqual(result["static"], result["first_frame"])
        self.assertEqual(result["dynamic"], result["motion"])
        self.assertEqual(result["entity_context"], [ENTITIES["CHAR-001"]["canonical_description"], ENTITIES["LOC-001"]["canonical_description"]])
