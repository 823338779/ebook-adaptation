---
name: ebook-adaptation-draft-story-foundation
description: Use when an approved story graph needs a source-locked continuous foundation before screenplay work.
---

# Draft Continuous Story Foundation

Turn an approved source story graph into a reviewable sequence of adaptation beats. This is still planning, not a screenplay: do not write scenes, dialogue, shot lists, durations, hooks, recaps, previews, or release/platform structure.

Run as the Stage-6 Owner SubAgent. Write only the assigned task workspace and `05-story-foundation/`; do not edit controller-owned state, approvals, or manifests. Per-arc drafting may be parallel only with preallocated IDs and locked entry/exit boundaries; the global source map, omission register, QC, and handoff are single-writer.

## Preconditions

1. Read `workflow-state.json`, `project-config.json`, `package-manifest.json`, every Stage-4 atom and coverage artifact, and the complete approved Stage-5 graph, arcs, and QC record. Read the raw source/cache for every atom being retained, compressed, merged, reordered, omitted, deferred, or served by a supplement.
2. Continue only when Stages 1, 2, and 4 are `completed` or `approved`, Stage 3 is `approved`, Stage 5 is explicitly `approved`, and Stage 6 is `pending`, `in_progress`, or an explicitly authorized `revision_required`. A Stage-5 `needs_review` result is not approval.
3. Confirm source hashes, atom IDs, source order, climax location, source provenance, and Stage-5 arc membership. Stop as `blocked` without partial output if an input, hash, approval, or manifest is invalid.
4. Run Stage-6 intake readiness before drafting. Confirm adaptation mode, target audience, narrative format, and tone. These choices guide presentation but never authorize unsupported plot changes. If any is missing or contradictory, return `needs_user_input` with up to three focused questions and write no creative artifacts.

## Source-Locked Operations

Use only these operation values, exactly: `direct`, `compress`, `merge`, `reorder`, `externalize`, `omit`, and `defer`.

- Use `direct` for a source atom retained without transformation.
- Use `compress`, `merge`, or `reorder` only with the affected source atom IDs, a source-grounded rationale, an explicit fidelity risk, and a record showing motives, causal order, and the source climax remain intact. Do not reorder merely for pacing or format.
- Use `omit` or `defer` only in `omission-register.json`, with an explicit reason, consequence, source provenance, and a human-review question where it could change understanding. Every non-retained source atom must appear there.
- Create `ATOM-ADP-####` only for an implied movement/entry/exit, elapsed time, internal-state externalization, or continuity bridge. It must name `served_source_atom_ids`, reciprocal `beat_ids`, one allowed operation (normally `externalize`), a rationale, fidelity risk, provenance, and a structural `claims` ledger. Give every claim a stable `CLAIM-ADP-####-##` ID, its complete `claim_text`, exactly one class from `implied_movement`, `elapsed_time`, `internal_state_externalization`, or `continuity_link`, served source IDs, an exact resolvable source-field basis for each served atom, `introduces_new_story_fact: false`, and a risk. Require the atom description to equal its ordered claim texts so no assertion can hide outside the ledger. Do not use prose or keyword screening as the fact gate. Reject any unledgered claim field or claim that introduces a new story fact, even when its supplement type is otherwise allowed.

## Build the Foundation

1. Shard by approved `ARC-###`; never split a continuous source action arbitrarily. Write one `05-story-foundation/shards/FOUNDATION-SHARD-###/manifest.json` per shard. Each manifest records its arc, included source/beat/adaptation IDs, ordered source range, predecessor/successor, source hash, paths, status, and validation result.
2. Write `adaptation-beats.jsonl` in source order. Give each `BEAT-####` a single-element `dramatic_functions` array. Its only object contains exactly one allowed `function_type` plus nonempty `target` and `effect`; never encode zero, multiple, unknown, or free-form functions. Also record source coverage, optional adaptation coverage, entry/exit state, operations, and provenance. A beat may cover multiple directly related atoms, but may not conceal a goal, motive, order, or climax change.
3. Write `adaptation-atoms.jsonl` only when an allowed bridge is necessary. Do not manufacture one for decoration.
4. Write `source-adaptation-map.json` with one record for every Stage-4 source atom. Mark it retained, omitted, or deferred; list its beat IDs and operation. Every mapped beat ID must resolve, and the beat must reciprocally contain that source atom. Every beat source ID must likewise resolve and map back to that beat. Resolve adaptation IDs in the same direction: a beat's adaptation IDs must exist and every adaptation atom's `beat_ids` must point back to beats that contain it.
5. Write `omission-register.json`, including an empty `entries` array when no source atom is omitted/deferred. Never silently discard an atom.

## Validate and Stop

Parse all JSON/JSONL and verify:

- IDs are unique and stable; source order, Stage-5 arc order, motives, and the source climax are preserved unless an explicit approved transformation proves otherwise;
- all operations are in the exact permitted vocabulary;
- every beat has exactly one structured, allowed dramatic function plus reciprocal source/adaptation coverage;
- every retained source atom maps to one or more existing beats and maps back from those beats; every omission/defer has an explicit reason and consequence;
- every adaptation atom has reciprocal beat IDs plus nonempty served source IDs, allowed bridge type, operation, rationale, fidelity risk, source-hash provenance, and a closed-schema claim ledger whose exact source-field bases resolve against served atoms and whose `introduces_new_story_fact` values are all false;
- no supplement contains unsupported rival, trauma, diagnosis, history, motive, relationship, or factual event; and
- every path in each shard manifest and `package-manifest.json` resolves within the package; required schemas, IDs, counts, predecessor/successor links, arc ownership, global beat/adaptation/source inventories, and arc-foundation content agree exactly; and workflow state resolves.

Write `foundation-qc.json` with inputs, counts, validation results, blocked issues, and the proposed review item. On success, return `candidate_ready`; the Main Agent promotes the artifacts, sets Stage 6 to `needs_review`, and adds the decision. Do not start Stage 7. On failure return `blocked` without editing control files.

## Never Do These Things

- Add a rival, hidden trauma, invented diagnosis, new fact, or unsupported escalation because it fits the tone.
- Force cliffhangers, hooks, recaps, previews, clip durations, platform timing, episode balancing, or release structure.
- Change a character's motive, a causal order, or the source climax without an explicitly approved and recorded transformation.
- Leave a retained atom unmapped, an omission unexplained, or an adaptation atom without served source IDs and provenance.
