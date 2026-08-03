---
name: ebook-adaptation-initialize
description: Use when starting an ebook adaptation or when source scope and package boundaries have not been established.
---

# Initialize Ebook Adaptation

Create a recoverable stage-1 package. Inventory and boundary-setting are the only work in this stage: do not extract, summarize, interpret, or analyze story content.

Read the controller's `references/common-contract.md` when it is available. Use its stage status vocabulary and stable source IDs. The stage-1 interface is limited to the four artifacts below; do not create later-stage artifacts or `package-manifest.json` during this stage.

## Safety Gate

Before inspecting source contents:

1. Identify every candidate source and the requested adaptation-package root.
2. Gather only non-semantic file facts: absolute path, filename, extension/format, byte size, modification time with timezone, SHA-256, structural readability, and stated or provisional use. Hashing and an archive-integrity check are allowed; opening narrative text is not.
3. Record source/adaptation constraints separately from production constraints and release constraints. Leave an unprovided constraint as `unconfirmed`; never fill it with a project-specific default.
4. If scope is absent, set `scope` to `whole_source` and record it as an explicit assumption, not a user decision.

Do not select a source because it is newer or has a similar filename. Mark materially different candidate editions, translations, revisions, or incomplete copies as an edition conflict until the user chooses one. Block when a required source is unreadable or structurally invalid. If the requested package root exists and contains material that could be replaced, preserve it and block until the user explicitly authorizes the exact overwrite scope. A pre-existing directory alone is not an overwrite authorization.

When a conflict or overwrite risk exists but these four stage-1 filenames are new, create the four initialization artifacts with blockers and stop. If any of these four filenames already exists, do not replace it; report the collision and ask for an explicit overwrite decision. Never create plot, analysis, atom, beat, screenplay, asset, storyboard, or release artifacts in stage 1.

## Write the Initialization Artifacts

Use UTF-8 JSON with stable field names and write only these files at the package root:

1. `project-config.json`
2. `source-inventory.json`
3. `workflow-state.json`
4. `00-project-brief.md`

Use `SRC-001`, `SRC-002`, and so on in deterministic path order. Preserve original filenames and paths; do not rename a source to imply selection.

### `project-config.json`

Include `project_id` (or `null` when not supplied), `scope`, `scope_basis`, `adaptation_package_root`, and three distinct objects named `source_and_adaptation_constraints`, `production_constraints`, and `release_constraints`. Include `assumptions`, `open_questions`, and `blockers` arrays. Record unprovided values as `unconfirmed`.

### `source-inventory.json`

Include a `sources` array. Each source entry must contain `source_id`, `path`, `filename`, `format`, `size_bytes`, `modified_at`, `sha256`, `readability`, `proposed_use`, and `selection_status`. Include `edition_conflicts`, `unreadable_sources`, and `inventory_timestamp`. Set `selection_status` to `candidate`, `selected`, `rejected`, or `blocked`; do not use `selected` without an explicit user choice.

### `workflow-state.json`

Set `current_stage` to `1`. Put all stage records in a top-level `stages` object with keys `stage_01` through `stage_10`; this exact shape is required by the controller. Use only `pending`, `in_progress`, `needs_review`, `approved`, `revision_required`, `blocked`, or `completed` for each `stages.stage_XX.status`. Stage 1 is `blocked` whenever an edition choice, unreadable source, artifact-name collision, or overwrite authorization is unresolved; list each reason in `stages.stage_01.blockers`. Set later stages to `pending`. Include top-level `assumptions`, `open_questions`, and `revision_history` arrays.

### `00-project-brief.md`

Make this a concise human-readable mirror of the inventory and boundary decision. Include candidate sources with IDs and file facts, declared scope or the `whole_source` assumption, the three separate constraint groups, blockers, open questions, and the explicit statement: `No story content was read or analyzed during stage 1.` Do not add plot facts, characters, events, themes, or inferred source content.

## Stop Conditions and Handoff

If blocked, provide the exact decision needed (for example, select one named source and authorize or decline a named overwrite scope). Do not route to stage 2. When unblocked and all four artifacts validate, mark stage 1 `completed`; the controller alone may route the next stage.

## Validate Before Reporting

1. Parse each of the three JSON files with `python -m json.tool`.
2. Confirm the four filenames are the only new stage-1 artifacts.
3. Confirm all candidate sources have hashes, format, size, modification time, and proposed use.
4. Confirm no source is marked selected solely because it is newer.
5. Confirm a conflict fixture has `stage_01.status` equal to `blocked` and contains no plot-analysis artifact.
