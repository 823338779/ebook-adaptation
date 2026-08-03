import sys
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from decision_index import validated_decision_index


class DecisionIndexTests(unittest.TestCase):
    def test_rejects_duplicate_ids_instead_of_last_write_wins(self):
        records = [{"decision_id": "DEC-V3-001"}, {"decision_id": "DEC-V3-001"}]
        with self.assertRaisesRegex(ValueError, "duplicate decision_id"):
            validated_decision_index(records)

    def test_rejects_non_record_and_non_scalar_id(self):
        for records in (["bad"], [{"decision_id": []}], [{"decision_id": ""}]):
            with self.subTest(records=records), self.assertRaises(ValueError):
                validated_decision_index(records)

    def test_accepts_unique_well_formed_records(self):
        records = [{"decision_id": "DEC-V3-001"}, {"decision_id": "DEC-V3-002"}]
        self.assertEqual(
            {"DEC-V3-001": records[0], "DEC-V3-002": records[1]},
            validated_decision_index(records),
        )


if __name__ == "__main__":
    unittest.main()
