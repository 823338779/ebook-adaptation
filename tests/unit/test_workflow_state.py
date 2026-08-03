import sys
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from workflow_state import assert_stage_allowed, mark_downstream_stale, set_stage_status


class WorkflowStateTests(unittest.TestCase):
    def test_review_gate_blocks_next_stage(self):
        state = {"stages": {"stage_03": {"status": "needs_review"}}}
        with self.assertRaisesRegex(ValueError, "stage 3 requires approval"):
            assert_stage_allowed(state, 4)

    def test_approved_gate_allows_next_stage(self):
        state = {"stages": {"stage_03": {"status": "approved"}}}
        assert_stage_allowed(state, 4)

    def test_upstream_revision_marks_downstream_stale(self):
        state = {"stages": {f"stage_{n:02d}": {"status": "approved"} for n in range(1, 11)}}
        updated = mark_downstream_stale(state, 6)
        self.assertEqual(updated["stages"]["stage_06"]["status"], "approved")
        self.assertEqual(updated["stages"]["stage_07"]["status"], "revision_required")
        self.assertEqual(updated["stages"]["stage_10"]["status"], "revision_required")

    def test_stage_status_rejects_unknown_value(self):
        with self.assertRaisesRegex(ValueError, "invalid stage status"):
            set_stage_status({"stages": {}}, 1, "done")
