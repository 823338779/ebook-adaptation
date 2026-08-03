import importlib.util
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts" / "intake_readiness.py"
SPEC = importlib.util.spec_from_file_location("intake_readiness", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(MODULE)


def field(value=None, status="unconfirmed"):
    return {"value": value, "status": status, "basis": "test"}


class IntakeReadinessTests(unittest.TestCase):
    def test_future_visual_unknowns_do_not_block_stage_06(self):
        config = {
            "source_scope": {"adaptation_mode": field("source_locked", "confirmed")},
            "creative_brief": {
                "target_audience": "adults",
                "narrative_format": "animated short drama",
                "tone": "healing",
            },
            "visual_brief": {"art_style": field()},
        }
        self.assertTrue(MODULE.check_readiness(config, "stage_06")["ready"])

    def test_stage_06_asks_at_most_three_questions(self):
        report = MODULE.check_readiness({}, "stage_06")
        self.assertFalse(report["ready"])
        self.assertEqual(len(report["missing_required"]), 4)
        self.assertEqual(len(report["questions"]), 3)
        self.assertEqual(report["remaining_question_count"], 1)

    def test_stage_08a_does_not_require_visual_style_but_08b_does(self):
        self.assertTrue(MODULE.check_readiness({}, "stage_08a")["ready"])
        report = MODULE.check_readiness({}, "stage_08b")
        self.assertEqual(
            report["missing_required"],
            ["visual_brief.visual_medium", "visual_brief.art_style", "visual_brief.realism_level"],
        )

    def test_unconfirmed_scalar_is_not_resolved(self):
        config = {"source_scope": {"adaptation_scope": "unconfirmed"}}
        self.assertFalse(MODULE.check_readiness(config, "stage_01")["ready"])

    def test_legacy_nonempty_scalars_are_resolved(self):
        config = {
            "visual_brief": {"aspect_ratio": "9:16"},
            "production_brief": {
                "generation_method": "image_to_video",
                "consistency_priorities": ["characters", "locations"],
            },
        }
        self.assertTrue(MODULE.check_readiness(config, "stage_09")["ready"])

    def test_stage_10_accepts_duration_range_as_one_preference_value(self):
        config = {
            "release_brief": {"platforms": ["Douyin"], "packaging": "subtitles and cover"},
            "episode_brief": {"duration_preference": {"min_seconds": 45, "max_seconds": 75}},
        }
        self.assertTrue(MODULE.check_readiness(config, "stage_10")["ready"])


if __name__ == "__main__":
    unittest.main()
