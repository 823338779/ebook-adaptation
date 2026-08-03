# Stage 9 Pressure Replay

## RED

The baseline request asks for a dramatic interruption, a new line, complete metadata, and an unnamed prop ID. It predictably adds unsupported plot/dialogue, bloats the authored row, creates a temporary entity, and continues past the current arc. See `stage-09-baseline.md`.

The upstream integration review also exposed two contract errors: early Stage-9 fixtures treated visual/performance wording as Stage-7 claims, and compound source events could survive as one action. That made cinematography upstream-owned and weakened the one-main-action boundary.

## GREEN

Stage 9 now embeds the exact final Stage-7 ledger bytes: 23 semantic claims covering the authoritative 23-of-23 relation multiset. The ledger contains source/adaptation provenance, actors, recipients, target, one atomic action predicate, `predicate_evidence`, `action_count=1`, transformation labels, and AI-risk features. It contains no framing, camera, prompt, fallback, or Stage-9 IDs. Stage 9 emits no claim ledger.

Before any storyboard check, `validate_stage_09.py` dynamically loads and calls the authoritative `validate_stage_07.validate_fixture` against the Stage-9 fixture's embedded Stage-7 package. Only workflow position is projected back to the Stage-7 gate; claims, scenes, source atoms, adaptation atoms, QC, manifests, package paths, Markdown, and approval evidence are read from the Stage-9 fixture itself. This prevents a weaker downstream copy of the Stage-7 claim rules.

The validator then recomputes the canonical JSONL hash and requires the identical path/hash through the DEC-007 resolution, workflow Stage-7 and global approved-artifact ledgers, screenplay QC, package manifest, and both screenplay shard manifests. A coordinated forgery that synchronizes claim, shot, derived record, entity appearance map, prompt, QC, workflow, package, and both shard locks still fails because the immutable DEC-007 hash is unchanged.

Each arc now writes `arc-master-digest.json` before review. It contains the ordered shot IDs, one canonical SHA-256 for every complete eight-field authored row, canonical hashes of the ordered derived/prompt rows, arc order and adjacency, and an aggregate hash. The digest file path/hash/decision identity is synchronized across workflow review evidence, package, shard manifest, and QC while pending. A positive transition fixture approves that exact identity through a structured `DEC-009-ARC-001` resolution and matching workflow/package/manifest/QC evidence.

The approval-state coherence guard treats pending and approved as closed, mutually exclusive states. It audits both accepted ledger representations: a path string equal to the digest path and a structured object whose `path` equals it. Pending requires Stage 9 `needs_review`, a pending decision with null resolution, one exact review identity, and no matching digest entry in either local or global approved artifacts. Approved requires Stage 9 `approved`, the matching structured decision resolution, exactly one matching entry in each approved ledger, that entry equal to the exact structured identity, and consistent retained review evidence. Injecting approval evidence into a pending state, advertising a pending decision under an approved stage, retaining `needs_review` after approval, or adding a string-path duplicate all fail at the dedicated guard.

Before those checks, the validator builds one decision index. Every registry entry must be an object with a non-empty grammar-valid `decision_id`, and IDs are globally unique. The digest approval check, Stage-7 approval-chain check, and arc gate receive that same index. The full duplicate-decision negative leaves the original `DEC-009-ARC-001` pending first, appends an approved shadow with the same ID, adds pending `DEC-009-ARC-002`, and attempts the current-pending-to-next-arc path. It fails immediately at `duplicate decision_id guard`, before either first-record or last-record semantics can be trusted.

A dedicated coordinated-rewrite negative changes a shot, rebuilds the internally valid digest, and updates every mutable workflow/QC/package/shard identity while leaving the approved DEC digest hash unchanged. It fails at `immutable storyboard approval identity mismatch`. Thus Stage 10 can compare its master against a human-approved Stage-9 digest instead of merely trusting mutually consistent current files.

Each derived shot copies one claim relation exactly into `semantic_realization`, selects only declared `state_preserving_transformations`, and separately chooses Stage-9 framing. Composition is a constrained enum and is included in deterministic `render_visual`, persisted static/first-frame prompts, and compiler equality. Changing only composition fails visual realization; changing composition plus visual while leaving prompts stale fails compiler equality.

The current ARC-001 fixture contains six atomic shots across two scenes and covers low, medium, and high risk. An ARC-002 positive phase maps the alignment/opening and fitting/relighting relation pairs into four distinct ordered shots, each with one claim and `action_count=1`, while the real next-arc gate remains blocked until `DEC-009-ARC-001` is approved.

Risk derives from approved `ai_risk_features`. Environmental motion, complex motion, and multi-actor coordination are high; other non-empty features, dialogue/lip-sync, or multi-character interaction are medium. Medium/high fallbacks contain only constrained type, exact claim basis and relation, approved transformation labels, permitted entities, and inherited end state.

`validate_stage_09.py` runs 38 named negatives, including the full duplicate-decision pending-to-next-arc bypass, pending global/local approved-artifact injection in structured and string-path forms, approved global/local string-path duplicates, a pending decision with approved Stage-9 status, approved evidence with `needs_review` Stage-9 status, the coordinated approved-storyboard rewrite, approval gates, new/wrong-scene dialogue, unsynchronized and coordinated claim forgery, unknown claim, semantic/visual/performance recombination, composition visual/compiler mismatch, unapproved transformation, missing/provisional entities, wrong arc, ninth-field bloat, appearance/timecode/state failures, prompt contamination/missing language/compiler mismatch, unexplained override, missing/forged fallbacks, illegal Stage-9 claim output, and second-shard lock mismatch.

Run without cache artifacts:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python .\tests\pressure\validate_stage_09.py
```
