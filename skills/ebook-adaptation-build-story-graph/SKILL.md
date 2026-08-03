---
name: ebook-adaptation-build-story-graph
description: Use when validated story atoms need a source-locked relation graph and natural story arcs before adaptation.
---

# Build Story Graph and Arcs

Connect approved source atoms without changing their order or their source-grounded outcomes. This stage proposes a human-reviewable story foundation; it does not write an adaptation, beats, scenes, shots, durations, clips, or release plan.

Run as the Stage-5 Owner SubAgent. Write only the assigned task workspace and `04-story-graph/`; do not edit controller-owned state, approvals, or manifests. Relation candidates may be reviewed in parallel, but the graph, arc boundaries, stable IDs, QC, and final handoff are single-writer.

## Preconditions

1. Read `workflow-state.json`, `project-config.json`, `package-manifest.json`, Stage-3 analysis, and all Stage-4 artifacts, especially `03-story-atoms/story-atoms.jsonl` and `atom-source-coverage.json`.
2. Continue only when Stages 1, 2, and 4 are `completed` or `approved`, Stage 3 is explicitly `approved`, and Stage 5 is `pending`, `in_progress`, or an explicitly authorized `revision_required`. Never treat a Stage-4 `needs_review` result as valid input.
3. Parse every atom in source-file order. Confirm unique `ATOM-SRC-####` IDs, direct anchors, exact Stage-4 coverage, and a valid workflow/package manifest before deriving a relation. Stop as `blocked` when these inputs are invalid; do not write a partial graph.

## Derive Relations

Use only this relation vocabulary: `causal`, `enabling`, `blocking`, `revealing`, `goal`, `relationship`, `setup/payoff`, `parallel`, and `temporal`. Add an edge only when the cited atom states support it. A relation is not permission to invent motive, chronology, a hidden cause, a new outcome, or an adaptation atom.

Write one UTF-8 JSON object per line to `04-story-graph/atom-relations.jsonl`:

```json
{"relation_id":"REL-0001","relation_type":"causal","from_atom_id":"ATOM-SRC-0001","to_atom_id":"ATOM-SRC-0002","direction":"forward","evidence_atom_ids":["ATOM-SRC-0001","ATOM-SRC-0002"],"rationale":"The first post-state makes the second action possible.","confidence":"source_direct"}
```

For a setup/payoff, create paired, reciprocal records with the same `pair_id`: one `direction` of `setup_to_payoff` and one of `payoff_to_setup`; `from_atom_id` and `to_atom_id` must reverse. Do not call a repeated image or coincidental similarity a setup/payoff pair. Give every relation a stable `REL-####` ID and preserve source order in the relation listing.

Create `04-story-graph/atom-graph.json` with an ordered `source_atom_ids` array, one node for every source atom, the full edge set, and validation fields for isolated/orphan nodes, causal cycles, and all graph cycles. A source root or terminal node is not an orphan merely because it lacks an incoming or outgoing edge; an orphan has no supported relation of either direction. A causal cycle is blocking. Report any other directed cycle and resolve it unless its relation semantics explicitly make it reciprocal (`setup/payoff` pair only).

## Propose Natural Arcs

Create arcs only from a sustained goal, central question, escalation, irreversible change, and climax already represented by source atoms. Keep atoms in source order and retain the original climax location. Do **not** split, merge, reorder, or move a climax to equalize chapter count, duration, clip count, publishing cadence, or release packaging. Unequal arcs are expected.

Write `04-story-graph/story-arcs.json` with stable `ARC-###` IDs. Each arc must include `primary_atom_ids`, `sustained_goal`, `central_question`, `escalation_atom_ids`, `irreversible_change_atom_ids`, `climax_atom_id`, `entry_state`, `exit_state`, and `handoff_to_next`. Assign every atom to exactly one primary arc; retain any cross-arc relation as a graph relation, not a duplicated membership. The prior arc's `exit_state` must agree word-for-word in substance with the next arc's `entry_state`.

Write `04-story-graph/arc-boundary-options.md` with the selected boundaries and their evidence. Offer an alternative only when source evidence leaves a genuine boundary ambiguity. State why it is genuinely ambiguous, which atoms move, and why neither choice changes source order or climax placement. State `No alternative proposed` when no genuine ambiguity exists; do not manufacture alternatives for format balance.

## Validate and Stop for Review

Before writing a completion state, parse all JSON and JSONL and check:

- every source atom appears once in graph nodes and exactly once in `primary_atom_ids`;
- source atom order is unchanged in graph and each arc;
- all relation endpoints and evidence IDs resolve; only allowed relation types occur;
- all setup/payoff references are paired and bidirectional;
- isolated/orphan nodes and cycles are reported; causal cycles block the stage;
- all adjacent arc exit/entry handoffs agree; and
- arcs are justified by story evidence rather than chapter, duration, clip, or release balancing.

Write the results, inputs, relation/arc inventories, failed checks, and proposed review item to `04-story-graph/story-graph-qc.md`. If validation passes, return `candidate_ready`; the Main Agent promotes all five artifacts, sets Stage 5 to `needs_review`, keeps `current_stage` at `5`, and adds the approval decision. Do not begin Stage 6. If a check fails, return `blocked` without editing control files.

## Never Do These Things

- Balance arcs by chapters, seconds, clips, episode count, or release schedule.
- Move a climax, change source atom order, or reinterpret an outcome for packaging.
- Invent causal, relationship, goal, setup/payoff, or character-motivation links.
- Omit an atom, duplicate its primary arc assignment, conceal an orphan/cycle, or leave a one-way setup/payoff reference.
- Treat `needs_review` as approval or start downstream adaptation work.
