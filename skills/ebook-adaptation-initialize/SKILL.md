---
name: ebook-adaptation-initialize
description: Use when starting an ebook adaptation or when source scope and package boundaries have not been established.
---

# Initialize Ebook Adaptation

Create a recoverable stage-1 package. Inventory and boundary-setting are the only work in this stage: do not extract, summarize, interpret, or analyze story content.

Read the controller's `references/common-contract.md`, `references/project-intake.md`, `references/artifact-layout.md`, and `references/subagent-protocol.md`. Use layout v2 for new packages. Stage 1 may run in the Main Agent because it performs non-semantic inventory only.

## Safety and Minimum Intake

Before inspecting source contents:

1. Identify every candidate source and the requested adaptation-package root.
2. Gather only non-semantic file facts: absolute path, filename, extension/format, byte size, modification time with timezone, SHA-256, structural readability, and stated or provisional use. Hashing and an archive-integrity check are allowed; opening narrative text is not.
3. Merge basic information already supplied by the user or project files. Do not re-ask it.
4. Confirm the adaptation scope (`whole_source`, a declared chapter/range, or a declared story line). If it is not clear, ask now; do not silently assume the whole source.
5. Record every other unknown preference as a tracked `unconfirmed` field with its `required_by` checkpoint. Video style, art style, audience, narration, aspect ratio, episode duration, platform, and production method are normally future questions and do not block Stage 1.

Ask at most three focused questions in one turn. Edition/translation conflicts, unreadable required sources, ambiguous scope, and overwrite risk are `required_now`. If the user delegates a choice to the Agent, record the accepted proposal as `assistant_proposal_approved`.

Do not select a source because it is newer or has a similar filename. Mark materially different candidate editions, translations, revisions, or incomplete copies as an edition conflict until the user chooses one. If the package root contains material that could be replaced, preserve it and ask for authorization naming the exact paths or scope. A directory's existence alone is not overwrite authorization.

## Write the Initialization Artifacts

Write UTF-8 files only to the canonical layout. At the package root create exactly these five control/entry artifacts:

1. `project-config.json`
2. `source-inventory.json`
3. `workflow-state.json`
4. `package-manifest.json`
5. `00-project-brief.md`

Create `00-control/agent-runs/`, `00-control/decisions/`, and `00-control/reviews/` only when they contain a real record; never add empty placeholder JSON files. Do not create any later-stage directory or artifact during Stage 1.

If one of the five filenames already exists, do not replace it without explicit authorization. When new filenames can be safely added, write blockers into the control package and stop; otherwise report the collision without writing.

### `project-config.json`

Include:

- `project_id` (or `null`), `layout_version: 2`, `adaptation_package_root`, and the tracked groups `source_scope`, `creative_brief`, `visual_brief`, `episode_brief`, `release_brief`, and `production_brief`;
- legacy-compatible summary objects `source_and_adaptation_constraints`, `production_constraints`, and `release_constraints` when required by an existing consumer;
- `agent_execution` with `mode: subagent_required` unless the user explicitly selects another supported mode;
- `question_preferences` (language, maximum questions per turn, and whether recommendations are welcome), `assumptions`, `open_questions`, `intake_history`, and `blockers`.

Every tracked field follows `project-intake.md`. Do not put a project-specific default into an unconfirmed field.

### `source-inventory.json`

Include `sources`, `edition_conflicts`, `unreadable_sources`, and `inventory_timestamp`. Each source has `source_id`, `path`, `filename`, `format`, `size_bytes`, `modified_at`, `sha256`, `readability`, `proposed_use`, and `selection_status`. IDs use deterministic path order. `selection_status` is `candidate`, `selected`, `rejected`, or `blocked`; never use `selected` without an explicit user choice.

### `workflow-state.json`

Set `current_stage` to `1`, `review_mode` to `key-gates`, and `agent_execution.mode` from project config. For legacy compatibility, `execution_mode: key-gates` may also be present. Include stage records `stage_01` through `stage_10`, plus top-level `approved_artifacts`, `pending_decisions`, `assumptions`, `open_questions`, and `revision_history`.

Stage 1 is `blocked` whenever a required-now answer is unresolved. Otherwise it is `completed`, and later stages remain `pending`. Record `needs_user_input` as a blocker reason, not as a stage status.

### `package-manifest.json`

Create the initial authoritative path index with `layout_version: 2`, the five Stage-1 paths, their SHA-256 values except for the manifest's own self-reference, source IDs, current version, and validation status. Later stages must discover inputs from this manifest rather than scattering or searching for files.

### `00-project-brief.md`

Mirror the inventory and decisions for humans. Separate `Confirmed now`, `Unconfirmed and required later`, `Current blockers`, and `Next questions`. State: `No story content was read or analyzed during stage 1.` Do not add plot facts, characters, events, themes, or inferred source content.

## Stop Conditions and Handoff

If blocked, ask for the exact missing decision and stop. Do not route to Stage 2. When all five artifacts validate, the Main Agent marks Stage 1 completed and may prepare the Stage-2 SubAgent assignment.

## Validate Before Reporting

1. Parse all four JSON files.
2. Confirm the five filenames are the only new root artifacts and no later-stage directory was created.
3. Confirm every source has complete non-semantic file facts and no source was selected by recency.
4. Run `scripts/intake_readiness.py --checkpoint stage_01`; unresolved scope must block.
5. Confirm manifest paths resolve, layout version is 2, and SubAgent mode is recorded.
