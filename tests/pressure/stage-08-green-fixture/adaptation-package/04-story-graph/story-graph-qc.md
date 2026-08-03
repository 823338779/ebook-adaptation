# Stage 5 graph quality check

## Inputs

Validated Stage-4 source atoms: 11, in `story-atoms.jsonl` order. Each has one direct raw anchor that resolves through `source-inventory.json`, `source-index.json`, `source-segments.jsonl`, a SHA-256-locked synthetic source line, and the matching cache text. Stage 3 is approved; Stage 4 is completed. This fixture is synthetic and contains no book text.

## Result

- Parsed 12 JSONL relation records and 7 JSON artifacts successfully.
- Resolved 11/11 exact anchor texts at declared source offsets; all source and segment hashes match `SRC-001`, and all 11 cache files match their anchored source text.
- All 11 atom IDs occur once as graph nodes and once across primary arc membership.
- Source order is preserved. Arc membership is contiguous: `ARC-001` 1–4 and `ARC-002` 5–11.
- Relation types are within the required vocabulary; every endpoint and evidence ID resolves.
- `PAIR-001` has reciprocal setup-to-payoff and payoff-to-setup records.
- No orphan nodes, no causal cycles, and no non-reciprocal directed cycles were found.
- The `ARC-001` exit state and `ARC-002` entry state agree exactly.
- Arc sizes are naturally unequal (4, 7). No chapter, duration, clip, or release balancing was used; the relighting climax remains `ATOM-SRC-0010`. Four evidence-backed alternatives are retained in `arc-boundary-options.md` for human review.

## Decision

Validation passed. Stage 5 is **needs_review**, not completed or approved. Human approval or revision of `DEC-005-001` is required before Stage 6.
