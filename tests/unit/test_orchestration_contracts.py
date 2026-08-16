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
            "anti-compression-contract.md",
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

    def test_workflow_hands_off_to_dreamina_without_generating_media(self):
        controller = (SKILLS / "ebook-adaptation" / "SKILL.md").read_text(encoding="utf-8")
        worker = (
            SKILLS / "ebook-adaptation-build-video-package" / "SKILL.md"
        ).read_text(encoding="utf-8")
        self.assertIn("不得登录即梦、调用 `dreamina`", controller)
        self.assertIn("不调用即梦或生成视频", worker)
        self.assertIn("后续提交和生成不属于本 Skill", worker)
        self.assertNotIn("ebook-adaptation-generate-dreamina-video", controller)

    def test_controller_requires_sharded_subagents_and_source_rereads(self):
        controller = (SKILLS / "ebook-adaptation" / "SKILL.md").read_text(encoding="utf-8")
        protocol = (
            SKILLS / "ebook-adaptation" / "references" / "subagent-protocol.md"
        ).read_text(encoding="utf-8")
        for phrase in ("独立 SubAgent", "磁盘 shard 串行冷启动", "Step 2–6", "覆盖清单"):
            self.assertIn(phrase, controller)
        for phrase in ("source_evidence", "scope_id", "上下文发生压缩", "完整原文证据"):
            self.assertIn(phrase, protocol)

    def test_downstream_workers_explicitly_reread_chapter_source(self):
        for worker in (
            "ebook-adaptation-design-story",
            "ebook-adaptation-write-screenplay",
            "ebook-adaptation-build-entity-bible",
            "ebook-adaptation-build-video-package",
        ):
            text = (SKILLS / worker / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("chapter-source.md", text, worker)
            self.assertIn("回查", text, worker)

    def test_dreamina_prompt_corpus_requires_planned_and_observed_continuity_separation(self):
        contract = (
            SKILLS
            / "ebook-adaptation-build-video-package"
            / "references"
            / "dreamina-prompt-corpus-contract.md"
        ).read_text(encoding="utf-8")
        for phrase in (
            "前镜衔接依据",
            "下一镜交接锚点",
            "已完成动作与后续保留",
            "真实尾态与计划不一致时，以真实尾态为准",
            "跨场景默认使用 `有动机剪切`",
            "不登录平台、不调用 CLI",
        ):
            self.assertIn(phrase, contract)

    def test_anti_compression_contract_has_hard_semantic_gates(self):
        text = (
            SKILLS / "ebook-adaptation" / "references" / "anti-compression-contract.md"
        ).read_text(encoding="utf-8")
        for phrase in (
            "原文区域全覆盖",
            "分片预算",
            "独立遗漏审计",
            "跨阶段追踪图",
            "内容充分性",
            "跨章状态矩阵",
            "原文问题集回归",
            "发布硬门槛",
        ):
            self.assertIn(phrase, text)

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
            "06-video-package/chapters/CH-*/chapter-storyboard.md",
        ):
            self.assertIn(path, public_part)
        self.assertIn("workflow-state.json", internal_part)
        self.assertNotIn("compiled-tasks/", internal_part)

    def test_worker_contracts_name_only_their_v4_primary_markdown(self):
        expected = {
            "ebook-adaptation-prepare-source": "chapter-source.md",
            "ebook-adaptation-understand-story": "chapter-story.md",
            "ebook-adaptation-design-story": "chapter-foundation.md",
            "ebook-adaptation-write-screenplay": "chapter-screenplay.md",
            "ebook-adaptation-build-entity-bible": "entity-bible.md",
            "ebook-adaptation-build-video-package": "chapter-storyboard.md",
        }
        for worker, primary in expected.items():
            text = (SKILLS / worker / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn(primary, text, worker)
            self.assertIn("layout v4", text, worker)


if __name__ == "__main__":
    unittest.main()
