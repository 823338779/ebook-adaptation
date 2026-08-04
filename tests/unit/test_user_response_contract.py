from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).parents[2]
SKILLS = ROOT / "skills"
WORKERS = (
    "ebook-adaptation-prepare-source",
    "ebook-adaptation-understand-story",
    "ebook-adaptation-design-story",
    "ebook-adaptation-write-screenplay",
    "ebook-adaptation-build-entity-bible",
    "ebook-adaptation-build-video-package",
)


def controller_skill_text() -> str:
    return (SKILLS / "ebook-adaptation" / "SKILL.md").read_text(encoding="utf-8")


class UserResponseContractTests(unittest.TestCase):
    def test_controller_requires_one_consolidated_brief_and_auto_advance(self):
        text = controller_skill_text()
        self.assertIn("一次性项目简报", text)
        self.assertIn("自动推进到下一个审核点", text)
        self.assertNotIn("每轮只询问一个决策主题", text)

    def test_controller_loads_user_response_contract(self):
        self.assertIn("user-response-contract.md", controller_skill_text())

    def test_every_worker_declares_disk_input_and_self_contained_markdown_output(self):
        for worker in WORKERS:
            text = (SKILLS / worker / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("从磁盘读取", text, worker)
            self.assertIn("自包含 Markdown", text, worker)

    def test_public_layout_has_no_json_paths(self):
        layout = (SKILLS / "ebook-adaptation" / "references" / "artifact-layout.md").read_text(encoding="utf-8")
        public_part, internal_part = layout.split("00-control/internal/", 1)
        self.assertNotRegex(public_part, r"\.jsonl?\b")
        self.assertIn("workflow-state.json", internal_part)

    def test_normal_replies_forbid_machine_records(self):
        response = (
            SKILLS / "ebook-adaptation" / "references" / "user-response-contract.md"
        )
        self.assertTrue(response.is_file())
        text = response.read_text(encoding="utf-8")
        for forbidden in ("JSON 正文", "内部路径", "哈希", "堆栈"):
            self.assertIn(forbidden, text)

    def test_all_agent_metadata_mentions_v4_markdown_flow(self):
        for skill in ("ebook-adaptation", *WORKERS):
            text = (SKILLS / skill / "agents" / "openai.yaml").read_text(encoding="utf-8")
            self.assertIn("layout v4", text, skill)
            self.assertIn("Markdown", text, skill)


if __name__ == "__main__":
    unittest.main()
