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
        for name in ("project-intake.md", "artifact-layout.md", "subagent-protocol.md", "common-contract.md"):
            self.assertIn(name, text)

    def test_controller_routes_exactly_six_workers(self):
        text = (SKILLS / "ebook-adaptation" / "SKILL.md").read_text(encoding="utf-8")
        routed = set(re.findall(r"`(ebook-adaptation-[a-z-]+)`", text))
        self.assertEqual(EXPECTED_WORKERS, routed)

    def test_controller_declares_v3_and_v2_read_only_boundary(self):
        text = (SKILLS / "ebook-adaptation" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("layout v3", text)
        self.assertIn("v2 只读", text)


if __name__ == "__main__":
    unittest.main()
