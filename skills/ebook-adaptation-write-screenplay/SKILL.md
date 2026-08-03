---
name: ebook-adaptation-write-screenplay
description: Use when an approved source-locked story foundation needs a continuous scene screenplay before entity planning.
---

# Write Continuous Screenplay

Turn the approved foundation into readable scene action, dialogue, sound, and continuous handoffs. This stage stops after the screenplay package is ready for human review.

Run as the Stage-7 Owner SubAgent. Write only the assigned task workspace and `06-screenplay/`; do not edit controller-owned state, approvals, or manifests. Per-arc scene drafts may be parallel only after shared handoffs and ID ranges are locked; global scene order, action claims, dialogue provenance, continuity, QC, and handoff are single-writer.

## Preconditions

1. Read `workflow-state.json`, `project-config.json`, `package-manifest.json`, all Stage-4 source atoms, the approved Stage-5 arcs, and every Stage-6 foundation artifact, including every shard manifest. The live authorization source is `workflow-state.json` plus resolved `DEC-006-001`: continue only if `stage_06.status` is `approved`, the decision resolution is `approved`, its registered artifact path and source hash resolve, and Stage 7 is `pending`, `in_progress`, or authorized `revision_required`. A prior Stage-6 QC record's embedded `needs_review` / `next_stage_permitted: false` is historical generation-time evidence and never overrides this later explicit approval.
2. For each scene, re-read the exact raw source anchors for every referenced `ATOM-SRC-*`. Re-read the claim ledger and source basis for every referenced `ATOM-ADP-*`. Do not write from a prior summary alone.
3. Source priority is explicit: raw source and its anchors first; then approved source atoms; then approved Stage-5 arc/foundation state; then only a closed, approved Stage-6 adaptation atom. Where these are silent, preserve ambiguity, omit the assertion, and record missing support.
4. Run Stage-7 intake readiness before writing. Confirm language, narration mode, and dialogue policy. Confirm content boundaries when the source or requested treatment makes them relevant. If a required choice is missing or contradictory, return `needs_user_input`; do not infer a preference from platform conventions.

## Write the Package

Create `06-screenplay/` with:

- `shards/SCREENPLAY-SHARD-###/screenplay.md` and `manifest.json`, one shard per approved `ARC-###`;
- `scenes.jsonl`, one ordered `SCENE-####` record per scene;
- `dialogue-provenance.jsonl`, one record per dialogue block;
- `scene-continuity.json`, with structured start/end states for each scene plus each handoff;
- `approved-action-claims.jsonl`, the locked scene-level action-relation input for Stage 9;
- `screenplay-qc.json`, including counts, source hashes, validation, missing-support register, and review decision.

Each scene must cite one or more approved `BEAT-####`, all supporting `ATOM-SRC-####`, any needed approved `ATOM-ADP-####`, and re-read raw anchors. Give it exactly one scene goal, conflict, observable action, dialogue blocks, sound, and a next-scene handoff. A scene may combine only adjacent foundation beats without losing causal order. Shard manifests must declare arc, ordered scene/beat/source/adaptation inventories, predecessor/successor, source provenance, paths, counts, and validation.

Write each shard `screenplay.md` in this closed format, with no prose outside the declared blocks:

```text
# ARC ARC-001
## SCENE SCENE-0001
ACTION: exact `observable_action` from scenes.jsonl
DIALOGUE: NONE
SOUND: exact `sound` from scenes.jsonl
```

For dialogue, replace `DIALOGUE: NONE` with one ordered line per ledger block: `DIALOGUE: DIALOGUE-0001 | Speaker | exact ledger text`. Preserve manifest/global scene order. Every action, dialogue, and sound line must match the JSONL record exactly; never add decorative prose.

Before writing claims, derive a complete expected atomic-relation inventory from every approved observable source action and every approved Stage-5 adaptation action supplement. The derivation plan must explicitly cover every source and adaptation atom, assign each relation a stable `relation_id`, identify its approved field, preserve scene/actor/recipient/target ownership, and split a compound approved field only through a declared clause operation over that exact field. Subject inheritance may normalize an elided second clause, but it may not add a fact. Do not replace an observable action such as finding fuel or learning that a wick is ruined with an abstract state summary.

Write action claims using only scene/source/adaptation ownership, raw-anchor references, screenplay-level actor/recipient/target names, action predicates, approved state-preserving transformation categories, and AI risk features. Every claim has exactly one `predicate_evidence` object (`atom_id`, `relation_id`, `field`) and literal integer `action_count: 1`. A predicate cannot self-authorize: it must equal the predicate derived for that approved relation. The actor, recipient, and target relation must match the same inventory record. Do not accept raw-anchor prose, free paraphrase, token overlap, or the claim's `action_count` alone as predicate proof. If one source atom contains multiple approved atomic relations, emit multiple claims with distinct relation IDs. Natural-language `and` is not itself an error; the structural rule is one evidence relation and one main action per claim. Do not assign Stage-8 entity IDs or Stage-9 realization details. Reject shot size, view, lens, camera, framing, composition, cut, transition, prompt, or release language anywhere in a claim.

Use concise continuous screenplay action. Dialogue blocks may be `source_direct` only when the cited source atom explicitly registers a `verbatim_dialogue_span` for that complete line and speaker, and the span resolves through source ID, hash, segment, cache path, and character offsets. Exact source wording alone is insufficient when the passage is narration or the registered speaker differs. Use `approved_bridge` only when an existing approved adaptation atom and its claim/source basis support the line. Record every line in `dialogue-provenance.jsonl`. If a desired line would create a new fact, motive, history, diagnosis, relationship claim, or event, omit it and add a specific missing-support record; do not infer it.

## Continuity and Validation

Represent every start/end state as a structured object. The prior scene's `end_state` must equal the next scene's `start_state`; additionally validate the ARC boundary handoff against the approved arc exit/entry state. Validate all IDs, reciprocal scene/beat/source/adaptation maps, scene order, paths, counts, source hashes, raw anchors, dialogue provenance, one-main-action predicate evidence, exact predicate semantic identity and actor-action-target relation, exact expected-relation multiset coverage, and shard inventories. Require every expected relation exactly once. Reject missing, duplicate, extra, or unapproved relations; a scene that references an unknown beat/atom; a bridge dialogue line that cites a missing/unapproved adaptation atom; a claim with `action_count` other than integer `1`; unledgered dialogue fact; forbidden field; or manifest mismatch.

The action-claim ledger uses only Stage-7 semantic names/aliases and approved source relations; never require or introduce Stage-8 stable entity IDs. Lock its SHA-256 identity in Stage-7 QC, both shard manifests, package state, and resolved DEC-007 evidence. Later stages may not alter it.

Do not write shot sizes, camera direction, framing, image/video generation prompts, clip or release slicing, durations, hooks, recaps, previews, or platform strategy. Those belong to later stages.

On generation success return `candidate_ready` with the proposed screenplay review. The Main Agent validates and promotes, sets Stage 7 to `needs_review`, and adds the pending decision. After real approval, only the Main Agent records exact ledger path/hash/decision ID in DEC-007's resolved evidence, workflow approved-artifact objects, QC, package manifest, and every shard manifest. A later hash requires a new approval. On failure return `blocked`.
