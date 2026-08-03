# Stage 8 Pressure Replay

## RED

The baseline request explicitly rewards exhaustive inventory and visual completion. It would turn incidental trees, chairs, cups, passersby, and clothing detail into assets and invent unsupported colors/materials/symbolism. This is the expected failure recorded in `stage-08-baseline.md`.

## GREEN fixture

`stage-08-green-fixture` records every screenplay noun candidate but approves only eight reusable entities: two repeated characters, a plot-trigger ledger, the state-changing beacon, a reused map, one repair location, and two repair materials. Five ordinary backgrounds are explicitly non-entities. All unanchored visual content uses `visualization_inference`.

`validate_stage_08.py` validates all three legal shapes: Gate 8A shortlist-only, Gate 8B cards-only, and final locked. Their QC documents mark future checks `not_run`, rather than pretending they passed. It then rejects dishonest phase QC, an incidental entity without selection evidence, background-as-entity, unlabelled visual shortlist rationale, unsupported visual fact, oversized multiline mutable state, cards before Gate 8A approval, stable lock/backfill before Gate 8B approval, unknown arc, internally reciprocal unknown scene, wrong-scene atom, Stage-7 state mismatch, package-manifest mismatch, and source-provenance mismatch.

Run:

```powershell
python .\tests\pressure\validate_stage_08.py
```
