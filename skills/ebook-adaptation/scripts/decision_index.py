"""Validate workflow decisions before exposing them as an index."""

from __future__ import annotations

import re


DECISION_ID_PATTERN = re.compile(r"^DEC-[A-Z0-9][A-Z0-9-]*$")


def validated_decision_index(records: object) -> dict[str, dict]:
    """Return a decision index only after every record and ID is valid."""
    if not isinstance(records, list):
        raise ValueError("decision records must be a list")

    validated: list[tuple[str, dict]] = []
    seen: set[str] = set()
    for position, record in enumerate(records):
        if not isinstance(record, dict):
            raise ValueError(f"malformed decision record at index {position}")
        decision_id = record.get("decision_id")
        if not isinstance(decision_id, str):
            raise ValueError(f"decision_id must be a scalar string at index {position}")
        if not decision_id or decision_id.strip() != decision_id:
            raise ValueError(f"missing or blank decision_id at index {position}")
        if DECISION_ID_PATTERN.fullmatch(decision_id) is None:
            raise ValueError(f"malformed decision_id {decision_id}")
        if decision_id in seen:
            raise ValueError(f"duplicate decision_id {decision_id}")
        seen.add(decision_id)
        validated.append((decision_id, record))

    return {decision_id: record for decision_id, record in validated}
