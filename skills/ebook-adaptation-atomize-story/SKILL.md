---
name: ebook-adaptation-atomize-story
description: Use when an approved story analysis needs source-locked causal story atoms before graph construction.
---

# Atomize Source Story

Create the smallest source-grounded units that a later stage can connect causally. An atom is **one causally meaningful primary state change**. This stage produces source atoms only; it never creates `ATOM-ADP-*` or any adaptation, visual, scene, beat, shot, character-asset, or dialogue content.

Run as the Stage-4 Owner SubAgent. Write only the assigned task workspace and `03-story-atoms/`; do not edit controller-owned state or manifests. Shard workers may propose non-overlapping source regions only after the Owner preallocates ID ranges; the final source order, coverage, and uniqueness pass is single-writer.

## Preconditions

1. Read `workflow-state.json`, `project-config.json`, `package-manifest.json`, the complete Stage-2 source index/segments, and the complete approved `02-story-analysis/` artifact set.
2. Continue only when stages 1 and 2 are `completed` or `approved`, stage 3 is explicitly `approved`, and stage 4 is `pending`, `in_progress`, or an explicitly authorized `revision_required`. A Stage-3 `needs_review` state is not approval. Resolve Stage-2 paths from `package-manifest.json`; do not assume flat root files in a layout-v2 package.
3. Resolve and read every raw cache file named by `source-segments.jsonl` in source order. Confirm every Stage-3 anchor still resolves to the exact text in its cache file and matching source metadata.
4. Stop as `blocked` if an input, approval, source segment, cache path, anchor, or source coverage record is missing or invalid. Do not write a partial atom set.

## Classify Source Regions Before Atomizing

Partition each source segment into ordered, non-overlapping source regions small enough to have exactly one coverage outcome. Give each region a stable `REG-*` ID and a direct raw anchor. A region may have exactly one of:

- `atom_link`: exactly one `ATOM-SRC-*` ID;
- `static_atmosphere`: setting, sensory description, or unchanged tableau;
- `repeated_information`: information already conveyed by an earlier covered region;
- `consequence_free_action`: an action that changes no relevant state;
- `non_dramatic_transition`: source-grounded connective material with no causal state change;
- `unresolved`: insufficient or competing evidence; also retain it in the ambiguity register.

Do not classify by convenience. A non-atom region stays covered and traceable; it is not silently dropped, and it is not turned into a decorative atom. When a region merely restates information already covered, classify it as `repeated_information` even if the wording is visually descriptive. If it adds a new but nonchanging visual, setting, or location detail, classify that tableau as `static_atmosphere` instead; reserve `repeated_information` for a genuine restatement only.

## Build Atoms

For every `atom_link`, create one JSONL record using a unique, never-reused `ATOM-SRC-####` ID. Each record contains, at minimum:

```json
{
  "atom_id": "ATOM-SRC-0001",
  "classification": "source_direct",
  "pre_state": "Mira does not know a river seal is in the manifest.",
  "trigger": "She opens the torn manifest.",
  "event": "Mira finds the river seal.",
  "post_state": "Mira knows the manifest contains the river seal.",
  "primary_state_change": "Mira's knowledge changes from unaware to aware of the seal.",
  "goal": "Verify the manifest's significance.",
  "resistance": "The manifest is torn and its meaning is disputed.",
  "stakes": "The seal may determine whether the council accepts the evidence.",
  "participants": ["ACTOR-001"],
  "raw_anchors": []
}
```

Use `source_direct`, `source_inferred`, or `ambiguous` truthfully. For inferred or ambiguous atoms, include supporting direct anchors; an inferred atom also gives `inference_reason` and alternatives, while an ambiguous atom gives alternatives and a review question. Never upgrade silence into motive, causality, identity, chronology, relationship, or outcome.

Require each atom's `pre_state`, `trigger`, `event`, and `post_state` to describe one same transition. The following normally split when each changes a state, even in one scene: discovery (knowledge), argument (alignment/relationship or plan), decision (commitment), and departure (location/presence). Split again rather than joining two primary changes. If a source action has no causal consequence, cover it as `consequence_free_action`.

Every anchor must retain `source_id`, source hash, `segment_id`, source anchor, cache path, and exact local text locator. `exact_text` must occur in the named UTF-8 cache file. Anchor the source evidence itself, never only a Stage-3 summary.

## Write and Validate Outputs

Write `03-story-atoms/` beneath the adaptation-package root:

- `story-atoms.jsonl`: one source atom per line, in source order.
- `atom-source-coverage.json`: ordered `REG-*` records, each with direct raw anchor, one coverage category, and either one `atom_id` or a non-atom reason. Include counts and validation results.
- `atom-ambiguities.json`: all ambiguity records, including `REG-*` and relevant `ATOM-SRC-*` references. Use an empty array when none exist.
- `atomization-report.md`: inputs, approval check, source-region inventory, atom count, non-atom counts, ambiguity count, validation results, and blocked issues if any.

Before completion, parse JSON/JSONL; check unique `ATOM-SRC-*` IDs and absence of `ATOM-ADP-*`; resolve every atom and coverage anchor; confirm one and only one coverage classification per declared region; confirm every `atom_link` points to an existing atom and every atom has at least one link; compare primary state changes for compound records; and preserve all ambiguous regions. Return the artifact paths, IDs, provenance, and results for the Main Agent to record.

Only after all checks pass, return `candidate_ready`. The Main Agent promotes the artifacts, sets Stage 4 to `completed`, and advances `current_stage` to 5. On failure return `blocked`; the SubAgent never edits workflow state.

## Never Do These Things

- Merge discovery, argument, decision, departure, or other independently state-changing events just because they share a scene.
- Make atoms from weather, decor, repeated facts, routine motions, or consequence-free actions.
- Invent `ATOM-ADP-*`, cinematic supplements, motives, visuals, dialogue, or later-stage artifacts.
- Treat a Stage-3 `needs_review` analysis as approved.
- Use a chapter card, story model, or analysis report as the sole source evidence.
