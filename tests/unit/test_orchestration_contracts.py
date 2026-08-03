import unittest
from pathlib import Path


ROOT = Path(__file__).parents[2]
SKILLS = ROOT / "skills"


class OrchestrationContractTests(unittest.TestCase):
    def test_controller_loads_all_three_runtime_contracts(self):
        text = (SKILLS / "ebook-adaptation" / "SKILL.md").read_text(encoding="utf-8")
        for name in ("project-intake.md", "artifact-layout.md", "subagent-protocol.md"):
            self.assertIn(name, text)
        self.assertIn("only writer", text)

    def test_every_non_initial_stage_declares_stage_owner_subagent(self):
        stage_dirs = [
            "ebook-adaptation-ingest-source",
            "ebook-adaptation-analyze-story",
            "ebook-adaptation-atomize-story",
            "ebook-adaptation-build-story-graph",
            "ebook-adaptation-draft-story-foundation",
            "ebook-adaptation-write-screenplay",
            "ebook-adaptation-build-entity-assets",
            "ebook-adaptation-expand-storyboard",
            "ebook-adaptation-package-release",
        ]
        for directory in stage_dirs:
            with self.subTest(directory=directory):
                text = (SKILLS / directory / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn("Owner SubAgent", text)
                self.assertIn("Main Agent", text)

    def test_storyboard_change_request_uses_entity_stage_directory(self):
        text = (SKILLS / "ebook-adaptation-expand-storyboard" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("07-entity-assets/change-requests/", text)
        self.assertNotIn("08-entity-assets/change-requests", text)

    def test_layout_centralizes_agent_run_files(self):
        text = (SKILLS / "ebook-adaptation" / "references" / "artifact-layout.md").read_text(encoding="utf-8")
        self.assertIn("00-control/agent-runs/", text)
        self.assertIn("01-source-ingestion/", text)
        self.assertIn("All later artifacts go in the owning numbered stage directory", text)


if __name__ == "__main__":
    unittest.main()
