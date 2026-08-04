import json
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from validate_step import validate_step
from tests.helpers.v3_fixtures import build_v3_story_fixture, write_json, write_jsonl


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


class StepTwoStoryUnderstandingTests(unittest.TestCase):
    def test_story_understanding_is_chapter_sharded_and_review_gated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_story_fixture(root)
            report = validate_step(root, 2)
            self.assertFalse(report.errors, report.errors)
            state = load_json(root / "workflow-state.json")
            self.assertEqual(state["steps"]["step_02"]["status"], "needs_review")
            self.assertEqual(state["pending_decisions"][-1]["review_item"], "story_understanding")
            registers = load_json(root / "02-story-understanding/data/global-registers.json")
            review = (root / "02-story-understanding/story-understanding-review.md").read_text(encoding="utf-8")
            self.assertIn(registers["climax_atom_id"], review)
            self.assertTrue((root / "02-story-understanding/data/claim-support-audit.jsonl").is_file())
            self.assertTrue((root / "02-story-understanding/data/story-understanding-freeze.json").is_file())

    def test_rejects_missing_or_unknown_approved_climax(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_story_fixture(root)
            path = root / "02-story-understanding/data/global-registers.json"
            registers = load_json(path)
            registers.pop("climax_atom_id")
            write_json(path, registers)
            self.assertTrue(any("climax_atom_id" in error for error in validate_step(root, 2).errors))

            registers["climax_atom_id"] = "ATOM-SRC-9999"
            write_json(path, registers)
            self.assertTrue(any("climax_atom_id" in error for error in validate_step(root, 2).errors))

    def test_rejects_verbose_or_incomplete_claim_support_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_story_fixture(root)
            path = root / "02-story-understanding/data/claim-support-audit.jsonl"
            rows = load_jsonl(path)
            rows[0]["raw_anchors"][0]["excerpt"] = "不应复制原文"
            write_jsonl(path, rows)
            self.assertTrue(any("claim support audit" in error for error in validate_step(root, 2).errors))

    def test_rejects_changes_after_story_freeze(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_story_fixture(root)
            path = root / "02-story-understanding/chapters/CH-0001/chapter-analysis.md"
            path.write_text(path.read_text(encoding="utf-8") + "\n冻结后改写。\n", encoding="utf-8")
            self.assertTrue(any("frozen story artifact hash mismatch" in error for error in validate_step(root, 2).errors))

    def test_rejects_unanchored_fact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_story_fixture(root)
            path = root / "02-story-understanding/chapters/CH-0001/facts.jsonl"
            rows = load_jsonl(path)
            rows[0]["raw_anchors"] = []
            write_jsonl(path, rows)
            self.assertTrue(any("unanchored finding" in error for error in validate_step(root, 2).errors))

    def test_rejects_summary_only_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_story_fixture(root)
            path = root / "02-story-understanding/chapters/CH-0001/story-atoms.jsonl"
            rows = load_jsonl(path)
            rows[0]["raw_anchors"] = [{"summary_id": "SUMMARY-001"}]
            write_jsonl(path, rows)
            self.assertTrue(any("raw source anchor" in error for error in validate_step(root, 2).errors))

    def test_rejects_duplicate_chapter_ownership(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_story_fixture(root)
            path = root / "02-story-understanding/chapter-index.json"
            index = load_json(path)
            index["chapters"].append(dict(index["chapters"][0]))
            write_json(path, index)
            self.assertIn("duplicate chapter ownership CH-0001", validate_step(root, 2).errors)

    def test_rejects_project_override_and_adaptation_atoms(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_story_fixture(root)
            path = root / "02-story-understanding/chapters/CH-0001/story-atoms.jsonl"
            rows = load_jsonl(path)
            rows[0]["classification"] = "project_override"
            rows[0]["atom_id"] = "ATOM-ADP-0001"
            write_jsonl(path, rows)
            errors = validate_step(root, 2).errors
            self.assertTrue(any("forbidden story classification" in error for error in errors))
            self.assertTrue(any("adaptation atom forbidden" in error for error in errors))

    def test_rejects_ambiguous_atom_without_ambiguity_region(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_story_fixture(root)
            path = root / "02-story-understanding/chapters/CH-0003/ambiguities.json"
            ambiguities = load_json(path)
            ambiguities["regions"] = []
            write_json(path, ambiguities)
            self.assertTrue(any("missing ambiguous region" in error for error in validate_step(root, 2).errors))

    def test_rejects_cross_chapter_alias_without_evidence_for_each_chapter(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_story_fixture(root)
            path = root / "02-story-understanding/data/global-registers.json"
            registers = load_json(path)
            registers["actors"][0]["aliases"].append(
                {
                    "name": "旅人",
                    "chapter_ids": ["CH-0001", "CH-0002"],
                    "raw_anchors": registers["actors"][0]["aliases"][0]["raw_anchors"][:1],
                }
            )
            write_json(path, registers)
            self.assertTrue(any("cross-chapter alias evidence" in error for error in validate_step(root, 2).errors))


if __name__ == "__main__":
    unittest.main()
