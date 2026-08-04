import json
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from validate_step import validate_step
from tests.helpers.v3_fixtures import build_v3_adaptation_fixture, write_json, write_jsonl


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


class StepThreeAdaptationDesignTests(unittest.TestCase):
    def test_cross_chapter_arcs_preserve_source_order_and_auto_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_adaptation_fixture(root)
            report = validate_step(root, 3)
            self.assertFalse(report.errors, report.errors)
            state = load_json(root / "workflow-state.json")
            self.assertEqual(state["steps"]["step_03"]["status"], "completed")
            arc_index = load_json(root / "03-adaptation-design/data/arc-index.json")
            self.assertEqual(arc_index["arcs"][0]["chapter_ids"], ["CH-0001", "CH-0002"])

    def test_arc_manifests_bind_the_matching_story_approval_decision(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_adaptation_fixture(root)
            state_path = root / "workflow-state.json"
            state = load_json(state_path)
            state["pending_decisions"].insert(
                0,
                {
                    "decision_id": "DEC-V3-BASE-001",
                    "topic": "selected_source",
                    "status": "resolved",
                },
            )
            write_json(state_path, state)
            report = validate_step(root, 3)
            self.assertFalse(report.errors, report.errors)

    def test_rejects_story_artifact_changed_after_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_adaptation_fixture(root)
            path = root / "02-story-understanding/chapters/CH-0001/chapter-analysis.md"
            path.write_text(path.read_text(encoding="utf-8") + "\n批准后改写。\n", encoding="utf-8")
            self.assertTrue(any("frozen story artifact hash mismatch" in error for error in validate_step(root, 3).errors))

    def test_rejects_moved_climax(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_adaptation_fixture(root)
            path = root / "03-adaptation-design/data/arc-index.json"
            index = load_json(path)
            index["climax_atom_id"] = "ATOM-SRC-0002"
            write_json(path, index)
            self.assertIn("approved climax moved", validate_step(root, 3).errors)

    def test_rejects_missing_approved_climax_instead_of_guessing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_adaptation_fixture(root)
            path = root / "02-story-understanding/data/global-registers.json"
            registers = load_json(path)
            registers.pop("climax_atom_id")
            write_json(path, registers)
            self.assertIn("approved climax unavailable", validate_step(root, 3).errors)

    def test_rejects_duration_balanced_arc_strategy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_adaptation_fixture(root)
            path = root / "03-adaptation-design/data/arc-index.json"
            index = load_json(path)
            index["arc_strategy"] = "duration_balanced"
            index["target_duration_seconds"] = 60
            write_json(path, index)
            self.assertIn("arcs must follow natural story boundaries", validate_step(root, 3).errors)

    def test_rejects_causal_cycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_adaptation_fixture(root)
            path = root / "03-adaptation-design/data/relation-graph.json"
            graph = load_json(path)
            graph["relations"].append(
                {"relation_id": "REL-999999", "from_atom_id": "ATOM-SRC-0002", "to_atom_id": "ATOM-SRC-0001", "type": "causes"}
            )
            write_json(path, graph)
            self.assertIn("causal cycle detected", validate_step(root, 3).errors)

    def test_rejects_unpaired_setup_payoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_adaptation_fixture(root)
            path = root / "03-adaptation-design/data/relation-graph.json"
            graph = load_json(path)
            graph["relations"] = [row for row in graph["relations"] if row["type"] != "payoff_of"]
            write_json(path, graph)
            self.assertTrue(any("setup/payoff pair incomplete" in error for error in validate_step(root, 3).errors))

    def test_rejects_unsupported_bridge_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_adaptation_fixture(root)
            path = root / "03-adaptation-design/data/bridge-claims.jsonl"
            rows = load_jsonl(path)
            rows[0]["kind"] = "new_story_fact"
            write_jsonl(path, rows)
            self.assertTrue(any("unsupported bridge claim" in error for error in validate_step(root, 3).errors))

    def test_rejects_unmapped_atom(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_adaptation_fixture(root)
            path = root / "03-adaptation-design/data/atom-dispositions.jsonl"
            rows = load_jsonl(path)[1:]
            write_jsonl(path, rows)
            self.assertIn("atom disposition coverage mismatch", validate_step(root, 3).errors)

    def test_rejects_mismatched_adjacent_arc_handoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_adaptation_fixture(root)
            path = root / "03-adaptation-design/arcs/ARC-002/continuity.json"
            continuity = load_json(path)
            continuity["start_state"]["location"] = "unrelated-place"
            write_json(path, continuity)
            self.assertIn("adjacent arc handoff mismatch ARC-001 -> ARC-002", validate_step(root, 3).errors)


if __name__ == "__main__":
    unittest.main()
