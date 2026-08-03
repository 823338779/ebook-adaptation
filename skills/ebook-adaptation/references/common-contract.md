# Common Controller Contract

Apply this contract to every stage Skill and every controller transition.

Also apply `project-intake.md`, `artifact-layout.md`, and `subagent-protocol.md`. The first controls when to ask the user, the second owns all output paths, and the third owns Agent responsibilities and promotion of candidate artifacts.

## Workflow State

The adaptation package root contains `project-config.json`, `source-inventory.json`, `workflow-state.json`, and `package-manifest.json`. Read `workflow-state.json` before work. Its stage statuses are exactly `pending`, `in_progress`, `needs_review`, `approved`, `revision_required`, `blocked`, and `completed`.

New packages record `layout_version: 2`, `review_mode: key-gates`, and `agent_execution.mode: subagent_required`. Read the legacy `execution_mode: key-gates` as `review_mode` for existing packages. The Main Agent alone updates control files and approval evidence; stage workers submit candidate artifacts through the SubAgent protocol.

`current_stage` identifies the next candidate stage; it is not permission to bypass its predecessor. A review-gate predecessor must be `approved`, not merely `completed` or `needs_review`. The review gates are stage 3, 5, 6, 7, 8, 9, and 10. Stage 9 additionally requires the prior `current_arc_id` to be approved before a different arc can begin.

`pending_decisions` is the complete decision history despite its legacy name. Before converting it to a lookup, validate every item as a record whose `decision_id` is a scalar string, non-blank, format-valid, and globally unique. Type-check before regex, membership, or hashing; JSON arrays, objects, numbers, booleans, and null cannot be decision keys. A duplicate ID is ambiguous authority, not a later update: reject it and never let the last record shadow an earlier approval. All gates and approval-evidence consumers in one validation run must share the same validated decision index.

| Stage | Gate or automatic result |
| --- | --- |
| 1 | Automatically proceed to 2 after validation if unblocked. |
| 2 | Automatically proceed to 3 after source-quality validation. |
| 3 | Human review: source understanding. |
| 4 | Automatically proceed to 5 after validation if unblocked. |
| 5 | Human review: causal graph and story arcs. |
| 6 | Human review: continuous story foundation. |
| 7 | Human review: complete scene screenplay. |
| 8 | Two human reviews: compact entity list, then minimal entity cards and visualization inferences; lock assets only after the second approval. |
| 9 | Human review after each completed story arc; approve the arc before the next arc. |
| 10 | Human review: final delivery. |

## Source Provenance and Source Lock

Stages 3–9 operate in source-lock mode unless the user explicitly authorizes a recorded free-adaptation scope. Every key conclusion, atom, beat, scene, and shot must cite a source anchor or an approved adaptation supplement. Read the corresponding source before writing scenes. Preserve ambiguity when the source is silent; submit a question instead of inventing people, relationships, motives, key events, crises, diagnoses, past histories, or endings.

Use source classifications `source_direct`, `source_inferred`, `ambiguous`, and `project_override`. Stage 3 produces no adaptation supplements. An `ATOM-ADP-*` supplement may cover only movement/entry/exit, time passage, externalized interiority, necessary dialogue reaction, an already-mentioned prop's appearance, or a continuity transition. It must name its source atoms, reason, and deviation risk; it cannot independently change a character's goal, knowledge, relationship, or event outcome.

## Stable IDs

Assign IDs once and never recycle them:

| Object | ID format |
| --- | --- |
| Source | `SRC-001` |
| Text segment | `SEG-00001` |
| Source story atom | `ATOM-SRC-0001` |
| Adaptation supplement atom | `ATOM-ADP-0001` |
| Story arc | `ARC-001` |
| Story beat | `BEAT-0001` |
| Scene | `SCENE-0001` |
| Shot | `SHOT-000001` |
| Character | `CHAR-001` |
| Location asset | `LOC-001` |
| Prop | `PROP-001` |
| Costume | `COSTUME-001` |
| Style | `STYLE-001` |
| Voice, music, sound effect | `VOICE-001`, `MUSIC-001`, `SFX-001` |
| Release clip | `CLIP-001` |

## Shards and Manifests

Shard long work by volume, chapter, scene, and story arc; split an overlong chapter only at a natural scene or narrative boundary, never within dialogue or continuous action. Every shard has a `manifest.json` with shard ID, processing scope, start/end source anchors, predecessor/successor shards, file paths, processing status, inclusion in its parent aggregate, and validation results.

Aggregate only through `text segments → chapter facts → volume models → whole-book model`. Each higher level cites its lower-level files and source anchors; do not create summaries from summaries alone. Record every validated stage artifact in `package-manifest.json` with its ID references, provenance, version, and validation result.

Preallocate stable ID ranges before parallel shard work. No two active Agents may append to the same JSONL or own the same path. Global aggregates, registries, digests, and manifests are single-writer artifacts.

## Rollback Routing

Return to the earliest stage that owns the defect, then rerun that stage and all affected downstream validations. Mark all later stages `revision_required`; do not patch downstream artifacts to hide an upstream fault.

| Defect | Return stage |
| --- | --- |
| Source extraction or anchor error | 2 |
| Source understanding, character, relationship, or theme error | 3 |
| Atom granularity or omission | 4 |
| Causal relation or story-arc error | 5 |
| Compression, merge, reordering, or supplement error | 6 |
| Scene, action, or dialogue error | 7 |
| Entity canonical description or visualization-inference error | 8 |
| Shot scale, composition, splitting, or duration error | 9 |
| Release-cut error | 10 |
