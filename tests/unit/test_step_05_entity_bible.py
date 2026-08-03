import json
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from validate_step import validate_step
from tests.helpers.v3_fixtures import build_v3_entity_fixture, write_json, write_jsonl


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


class StepFiveEntityBibleTests(unittest.TestCase):
    def test_entity_worker_uses_one_review_and_locks_ids_only_after_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            pending = Path(tmp)
            build_v3_entity_fixture(pending, approved=False)
            report = validate_step(pending, 5)
            self.assertFalse(report.errors, report.errors)
            self.assertFalse((pending / "05-entity-bible/data/entity-registry.json").exists())
            state = load_json(pending / "workflow-state.json")
            current = [d["review_item"] for d in state["pending_decisions"] if d["status"] == "pending"]
            self.assertEqual(current, ["entity_bible"])

    def test_approved_entity_bible_locks_registry_and_reciprocal_backfill(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_entity_fixture(root, approved=True)
            report = validate_step(root, 5)
            self.assertFalse(report.errors, report.errors)
            registry = load_json(root / "05-entity-bible/data/entity-registry.json")
            self.assertEqual([row["entity_id"] for row in registry["entities"]], ["CHAR-001", "LOC-001"])
            self.assertTrue((root / "05-entity-bible/data/scene-entity-backfill.jsonl").is_file())

    def test_rejects_card_for_ordinary_background(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_entity_fixture(root, approved=False)
            path = root / "05-entity-bible/data/provisional-entity-cards.jsonl"
            rows = load_jsonl(path)
            rows.append(
                {
                    "provisional_id": "PROV-BG-001",
                    "candidate_id": "CAND-BG-001",
                    "kind": "background",
                    "label": "雨",
                    "scene_ids": ["SCENE-0001"],
                    "visual_details": [],
                }
            )
            write_jsonl(path, rows)
            self.assertIn("ordinary background must not have entity card CAND-BG-001", validate_step(root, 5).errors)

    def test_rejects_unsupported_visual_detail_not_marked_as_inference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_entity_fixture(root, approved=False)
            path = root / "05-entity-bible/data/provisional-entity-cards.jsonl"
            rows = load_jsonl(path)
            rows[0]["visual_details"][0] = {"text": "红色外套", "provenance": "source_locked"}
            write_jsonl(path, rows)
            self.assertTrue(any("unsupported source-locked visual detail" in error for error in validate_step(root, 5).errors))

    def test_rejects_stable_ids_before_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_entity_fixture(root, approved=False)
            write_json(
                root / "05-entity-bible/data/entity-registry.json",
                {"entities": [{"entity_id": "CHAR-001", "candidate_id": "CAND-CHAR-001"}]},
            )
            self.assertIn("stable entity registry forbidden before approval", validate_step(root, 5).errors)

    def test_rejects_unknown_scene_in_card(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_entity_fixture(root, approved=False)
            path = root / "05-entity-bible/data/provisional-entity-cards.jsonl"
            rows = load_jsonl(path)
            rows[0]["scene_ids"].append("SCENE-9999")
            write_jsonl(path, rows)
            self.assertIn("entity card references unknown scene PROV-CHAR-001", validate_step(root, 5).errors)

    def test_rejects_nonreciprocal_approved_appearances(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_entity_fixture(root, approved=True)
            path = root / "05-entity-bible/data/scene-entity-backfill.jsonl"
            rows = load_jsonl(path)
            rows[0]["entity_ids"] = []
            write_jsonl(path, rows)
            self.assertIn("entity appearance backfill is not reciprocal", validate_step(root, 5).errors)


if __name__ == "__main__":
    unittest.main()
