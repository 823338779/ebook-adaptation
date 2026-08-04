import re
import unittest
from pathlib import Path


ROOT = Path(__file__).parents[2]
SKILLS = ROOT / "skills"
EXPECTED_WORKERS = {
    "ebook-adaptation-prepare-source",
    "ebook-adaptation-understand-story",
    "ebook-adaptation-design-story",
    "ebook-adaptation-write-screenplay",
    "ebook-adaptation-build-entity-bible",
    "ebook-adaptation-build-video-package",
}


class OrchestrationContractTests(unittest.TestCase):
    def test_installable_skill_set_is_controller_plus_six_workers(self):
        actual = {path.name for path in SKILLS.iterdir() if (path / "SKILL.md").exists()}
        self.assertEqual({"ebook-adaptation", *EXPECTED_WORKERS}, actual)

    def test_controller_loads_all_runtime_contracts(self):
        text = (SKILLS / "ebook-adaptation" / "SKILL.md").read_text(encoding="utf-8")
        for name in (
            "project-intake.md",
            "artifact-layout.md",
            "subagent-protocol.md",
            "common-contract.md",
            "user-response-contract.md",
            "self-contained-markdown-contract.md",
        ):
            self.assertIn(name, text)

    def test_controller_routes_exactly_six_workers(self):
        text = (SKILLS / "ebook-adaptation" / "SKILL.md").read_text(encoding="utf-8")
        routed = set(re.findall(r"`(ebook-adaptation-[a-z-]+)`", text))
        self.assertEqual(EXPECTED_WORKERS, routed)

    def test_controller_declares_v4_and_legacy_read_only_boundaries(self):
        text = (SKILLS / "ebook-adaptation" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("layout v4", text)
        self.assertIn("v2/v3 只读", text)
        self.assertIn("v3 → v4", text)

    def test_public_layout_is_markdown_and_machine_layout_is_converged(self):
        layout = (SKILLS / "ebook-adaptation" / "references" / "artifact-layout.md").read_text(encoding="utf-8")
        public_part, internal_part = layout.split("00-control/internal/", 1)
        self.assertNotRegex(public_part, r"\.jsonl?\b")
        for path in (
            "01-source/chapters/CH-*/chapter-source.md",
            "02-story/chapters/CH-*/chapter-story.md",
            "03-foundation/chapters/CH-*/chapter-foundation.md",
            "04-screenplay/chapters/CH-*/chapter-screenplay.md",
            "05-entity-bible/entity-bible.md",
            "06-video-package/nodes/NODE-*/video-node-task.md",
        ):
            self.assertIn(path, public_part)
        self.assertIn("workflow-state.json", internal_part)
        self.assertIn("compiled-tasks/", internal_part)

    def test_worker_contracts_name_only_their_v4_primary_markdown(self):
        expected = {
            "ebook-adaptation-prepare-source": "chapter-source.md",
            "ebook-adaptation-understand-story": "chapter-story.md",
            "ebook-adaptation-design-story": "chapter-foundation.md",
            "ebook-adaptation-write-screenplay": "chapter-screenplay.md",
            "ebook-adaptation-build-entity-bible": "entity-bible.md",
            "ebook-adaptation-build-video-package": "video-node-task.md",
        }
        for worker, primary in expected.items():
            text = (SKILLS / worker / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn(primary, text, worker)
            self.assertIn("layout v4", text, worker)


if __name__ == "__main__":
    unittest.main()
