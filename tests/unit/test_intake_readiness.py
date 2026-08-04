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
    def test_step_zero_returns_all_current_decision_topics(self):
        report = MODULE.check_readiness({}, "step_00")
        self.assertFalse(report["ready"])
        self.assertEqual(len(report["questions"]), 4)
        self.assertEqual(report["questions"][0]["field"], "project.package_root")
        self.assertEqual(report["remaining_question_count"], 0)

    def test_later_checkpoints_still_return_one_blocking_question(self):
        report = MODULE.check_readiness({}, "step_06", max_questions=99)
        self.assertEqual(len(report["questions"]), 1)
        self.assertEqual(
            report["remaining_question_count"],
            len(report["missing_required"]) - 1,
        )

    def test_record_answer_preserves_basis_and_history(self):
        config = {
            "source_scope": {
                "adaptation_mode": {
                    "value": "strict",
                    "status": "confirmed",
                    "basis": "user_supplied",
                }
            },
            "intake_history": [],
        }
        MODULE.record_answer(
            config,
            "source_scope.adaptation_mode",
            "approved_flexible",
            "assistant_proposal_approved",
            "2026-08-03T00:00:00+08:00",
        )
        self.assertEqual(
            config["source_scope"]["adaptation_mode"]["basis"],
            "assistant_proposal_approved",
        )
        self.assertEqual(len(config["intake_history"]), 1)
        self.assertEqual(
            config["intake_history"][0]["previous"]["value"],
            "strict",
        )

    def test_record_answer_creates_intermediate_groups_without_touching_other_fields(self):
        config = {"project_id": "BOOK-001"}
        MODULE.record_answer(
            config,
            "visual_brief.aspect_ratio",
            "9:16",
            "user_supplied",
            "2026-08-03T00:00:00+08:00",
        )
        self.assertEqual(config["project_id"], "BOOK-001")
        self.assertEqual(config["visual_brief"]["aspect_ratio"]["value"], "9:16")
        self.assertEqual(config["intake_history"], [])

    def test_future_visual_unknowns_do_not_block_screenplay(self):
        config = {
            "creative_brief": {
                "language": "zh-CN",
                "narration_mode": "third_person",
                "dialogue_policy": "source_first",
            },
            "visual_brief": {"art_style": field()},
        }
        self.assertTrue(MODULE.check_readiness(config, "step_04")["ready"])

    def test_legacy_nonempty_scalars_remain_resolved(self):
        config = {
            "visual_brief": {"visual_medium": "2D animation", "art_style": "ink", "realism_level": "stylized"}
        }
        self.assertTrue(MODULE.check_readiness(config, "step_05")["ready"])


if __name__ == "__main__":
    unittest.main()
