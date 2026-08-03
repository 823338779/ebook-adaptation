---
name: ebook-adaptation-analyze-story
description: Use when indexed source segments need source-anchored story analysis before atomization.
---

# Analyze Source Story

Build a source-locked understanding of an indexed work. Read `references/analysis-contract.md` and, when present, the controller's `references/common-contract.md` before creating artifacts.

## Preconditions

1. Read `workflow-state.json`, `project-config.json`, `source-index.json`, `source-structure.json`, and `source-segments.jsonl` from the adaptation-package root.
2. Continue only when stages 1 and 2 are `completed` or `approved`, stage 3 is `pending`, `in_progress`, or an explicitly authorized `revision_required`, and source-index coverage is complete.
3. Resolve every declared cache path and read the raw text of every source segment in source order. Never substitute chapter summaries, extraction reports, prior story models, or a table of contents for raw segment reading.
4. Stop as `blocked` for an unreadable segment, an unresolved anchor, incomplete/overlapping coverage, a changed source hash, or a missing predecessor artifact. Do not create partial conclusions that imply complete coverage.

## Analyze in Ordered Shards

1. Make an analysis shard manifest aligned to natural stage-2 shards (volume, chapter, or explicit scene boundary). Split only an operationally overlong shard at a declared stage-2 natural boundary. Link predecessor/successor shards and process their included segments sequentially.
2. For each segment, write a segment finding record with observations, candidate events, actors/aliases, time/chronology signals, point of view, relationships, open questions, and anchor records. An observation is not a conclusion until it has an anchor.
3. Classify every finding and conclusion exactly as one of `source_direct`, `source_inferred`, `ambiguous`, or `project_override`. Stage 3 must not produce `project_override`; record it as invalid input if encountered.
4. Use `source_direct` only for a claim directly stated or unambiguously enacted in raw text. Use `source_inferred` only for a conservative inference with explicit supporting anchors and an alternative reading. Use `ambiguous` whenever the source is silent or supports competing readings; preserve alternatives and a review question instead of choosing one.
5. Resolve aliases only when raw anchors support identity continuity. Use analysis-local `ACTOR-*` IDs; do not create `CHAR-*`, visual descriptions, entity cards, locations, props, costumes, styles, or asset IDs.

## Aggregate Without Summary Drift

Aggregate only in this order: raw segment findings -> chapter fact cards -> volume/whole-work `story-model.json`. Each aggregate must cite its lower-level artifact and direct raw anchors; each chapter card must carry enough direct raw anchors for every listed fact and event, not only references to segment findings. Never derive a conclusion solely from a chapter card or another summary.

Write the required Stage-3 artifact set and content described in `references/analysis-contract.md`: analysis manifests; segment findings; chapter fact cards; story model; chronology/timeline; character arcs; relationship map; plot-thread register; alias registry; source conflicts; and an analysis report. Record every artifact, stable ID, provenance, and validation result in `package-manifest.json`.

## Validate and Gate

Before handoff, perform every contract validation: parse artifacts; compare segment coverage against `source-index.json`; resolve every key-conclusion/event anchor to its raw cache file and source metadata; check classification values; reject visual IDs and adaptation content; verify alias evidence; and scan for unanchored facts.

On success, mark stage 3 `needs_review`, record the named pending decision (source understanding), preserve open ambiguities, and stop. Do not start stages 4-10, create story atoms, cinematic supplements, scenes, shots, dialogue rewrites, production entities, asset prompts, or adaptation artifacts. Only a user may approve this gate.

## Prohibited Shortcuts

Never analyze chapter summaries in place of raw segments; guess motives, diagnoses, causality, backstory, identities, chronology, or endings; collapse uncertainty to make a cleaner story; cite a cache location without its source metadata; use a higher-level summary as the sole evidence for a fact; or answer adaptation pressure with a montage, beat list, screenplay, shot, dialogue, visual, or asset proposal.
