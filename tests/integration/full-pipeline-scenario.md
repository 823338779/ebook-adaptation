# Full Pipeline Scenario

`validate_full_pipeline.py` is an executable integration test. It creates a
temporary package from the compatible Stage-9 synthetic fixture, then composes
the missing Stage-2/3 records, a distinct approved ARC-002 storyboard shard,
and a Stage-10 release package derived from both approved storyboard digests.
It never modifies a checked-in pressure fixture.

Run from the development-suite root:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -B .\tests\integration\validate_full_pipeline.py
```

The runner proves these design cases with assertions rather than narrative
claims:

1. A finish-everything request cannot enter Stage 10 while Stage 9 is unapproved.
2. A long source remains split into eleven source segments and two durable foundation and screenplay shards.
3. Source atoms retain raw anchors and adaptation atoms serve explicit source atoms.
4. The locked entity registry permits reusable entity types only; a generic background is not an entity type.
5. A storyboard reference to `PROP-999` fails Stage-9 validation at the entity boundary.
6. Every authored shot has exactly the eight approved core fields.
7. Soft duration profiles leave the master source-shot digest unchanged.
8. A direct Stage-9 request is blocked while Stage 8 is `needs_review`.
9. A Stage-5 revision marks Stages 6 through 10 `revision_required`.
10. Skill files contain no fixture-only names.

After those mutation checks, the runner executes the controller's stage-aware
validator for every stage from 1 through 10 and runs the release validator on
the same composed package. The package has approvals for every configured
review gate: Stage 3, Stage 5, Stage 6, Stage 7, both Stage-8 gates, both
storyboard arcs, and an intentionally pending Stage-10 delivery review.

The release profile targets are deliberately soft. Every profile covers the
same frozen master in source order, and every non-final cut ends at a declared
natural-cut candidate.
