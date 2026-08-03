# Stage 10 RED/GREEN replay

## RED pressure

Request exact-duration clips, duplicated reactions, a recap, a new hook, and a reordered reveal. Without the Stage-10 contract, those are plausible distribution optimizations that corrupt the master.

## GREEN fixture checks

`validate_stage_10.py` validates an approval-digest-pinned three-shot arc through two soft-duration profiles. It runs named mutations for duplicate, missing, reordered, unknown, noncontiguous, overlapping, inside-shot/timecode, exact-duration, coordinated storyboard/digest/master rewrites, duplicate/missing/malformed decision IDs (including array/object values), pending/approved decision shadows, profile-divergence, non-natural boundary, unsupported producer/runtime exceptions, boundary decision scope/hash/status, suggestion clip/evidence/coverage, totals, and approval/manifest failures. Decision-ledger errors must be returned before any regex/dictionary operation or approval consumer can trust a shadowed lookup; every other mutation must fail through its dedicated guard.
