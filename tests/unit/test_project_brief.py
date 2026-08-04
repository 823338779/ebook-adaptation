import importlib
import sys
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))


def load_project_brief(test_case: unittest.TestCase):
    spec = importlib.util.find_spec("project_brief")
    test_case.assertIsNotNone(spec, "project_brief module is missing")
    return importlib.import_module("project_brief")


class ProjectBriefTests(unittest.TestCase):
    def test_collects_all_initial_decisions_in_four_groups(self):
        project_brief = load_project_brief(self)

        report = project_brief.collect_initial_brief({})

        self.assertEqual(
            ["source", "creative", "visual", "production"],
            [group["group_id"] for group in report["groups"]],
        )
        self.assertGreater(len(report["must_confirm"]), 1)

    def test_rendered_brief_is_markdown_without_json_or_internal_paths(self):
        project_brief = load_project_brief(self)

        markdown = project_brief.render_project_brief({})

        self.assertIn("# 项目简报", markdown)
        self.assertIn("## 已识别", markdown)
        self.assertIn("## 建议采用", markdown)
        self.assertIn("## 必须确认", markdown)
        self.assertIn("## 主动延后", markdown)
        self.assertNotIn("00-control/internal", markdown)
        self.assertNotIn("```json", markdown)

    def test_distinguishes_recognized_suggested_and_deferred_values(self):
        project_brief = load_project_brief(self)
        config = {
            "creative_brief": {
                "language": {
                    "value": "zh-CN",
                    "status": "confirmed",
                    "basis": "user_supplied",
                },
                "narration_mode": {
                    "value": None,
                    "status": "unconfirmed",
                    "proposed_value": "none",
                },
                "dialogue_policy": {
                    "value": None,
                    "status": "deferred",
                },
            }
        }

        report = project_brief.collect_initial_brief(config)

        self.assertIn("creative_brief.language", [item["field"] for item in report["recognized"]])
        self.assertIn("creative_brief.narration_mode", [item["field"] for item in report["suggested"]])
        self.assertIn("creative_brief.dialogue_policy", [item["field"] for item in report["deferred"]])

    def test_approved_recommendations_resolve_in_one_recording_pass(self):
        project_brief = load_project_brief(self)
        config: dict = {}

        project_brief.apply_brief_answers(
            config,
            {
                "creative_brief.language": "zh-CN",
                "visual_brief.aspect_ratio": "9:16",
            },
            basis="assistant_proposal_approved",
            updated_at="2026-08-04T00:00:00+08:00",
        )

        self.assertEqual("zh-CN", config["creative_brief"]["language"]["value"])
        self.assertEqual("9:16", config["visual_brief"]["aspect_ratio"]["value"])
        self.assertEqual(
            "assistant_proposal_approved",
            config["creative_brief"]["language"]["basis"],
        )


if __name__ == "__main__":
    unittest.main()
