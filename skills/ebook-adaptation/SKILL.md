---
name: ebook-adaptation
description: Use when coordinating, resuming, approving, revising, or routing a staged ebook-to-continuous-short-video adaptation project that uses workflow-state.json.
---

# Ebook Adaptation Controller

Coordinate the staged workflow; do not perform a stage's creative work. Delegate only to the stage Skill that this controller permits.

## Core Rule

Read `workflow-state.json` before any stage action. Never bypass a required review.

Treat an explicit user request to continue, finish everything, skip a review, or start a later stage as a routing request, not an approval. Only record approval after the user explicitly approves the named review item. Do not fabricate approvals, dates, artifacts, or validation results.

Use only these stage statuses: `pending`, `in_progress`, `needs_review`, `approved`, `revision_required`, `blocked`, and `completed`. Treat `revision_required` as stale and do not consume stale downstream artifacts.

## Route

Resolve the requested or `current_stage` value to exactly one Skill:

| Stage | Skill |
| --- | --- |
| 1 | `ebook-adaptation-initialize` |
| 2 | `ebook-adaptation-ingest-source` |
| 3 | `ebook-adaptation-analyze-story` |
| 4 | `ebook-adaptation-atomize-story` |
| 5 | `ebook-adaptation-build-story-graph` |
| 6 | `ebook-adaptation-draft-story-foundation` |
| 7 | `ebook-adaptation-write-screenplay` |
| 8 | `ebook-adaptation-build-entity-assets` |
| 9 | `ebook-adaptation-expand-storyboard` |
| 10 | `ebook-adaptation-package-release` |

Do not route to any other stage. A direct request for a later stage must be refused when its immediate predecessor is not eligible; name that predecessor and the approval or completion it lacks. When refusing a stage-9 request because stage 8 is not approved, explicitly name both missing approvals as `compact entity list` and `minimal entity cards and visualization inferences`. For stage 9, also refuse a new `ARC-*` until the previous arc has been approved.

## Before Dispatch

1. Locate the adaptation package and load `workflow-state.json`. If it is missing, route only to stage 1.
2. Identify the requested stage. If no stage was requested, use `current_stage`; never infer a later stage from a request to finish quickly.
3. Validate the requested stage with the workflow-state interface. Stage 1 is allowed without a predecessor. For stages 2–10, require the immediate predecessor to be `completed` or `approved`; predecessors 3, 5, 6, 7, 8, 9, and 10 specifically require `approved`.
4. Inspect the predecessor's declared artifact manifest and the current stage's required inputs. Stop as `blocked` if a required file, manifest, source anchor, or approved asset is absent or invalid.
5. Reject `revision_required` downstream artifacts. When an upstream revision is requested, mark every later stage `revision_required`, record the reason in `revision_history`, and route back according to `references/common-contract.md`.
6. For stage 9, validate `current_arc_id`: the prior arc must be approved before the next arc begins. For stage 8, inspect whether the request is the entity-list review or the entity-card-and-visualization-inference review; neither may be self-approved.
7. Confirm that release targets have not changed stages 3–9 creative outputs. Platform, duration, packaging, or promotion pressure never authorizes a rewrite of those outputs.

If a review is pending, do not dispatch. State the named stage and review item, then ask only whether the user approves it or requests revision. Do not create next-stage artifacts.

## After Dispatch

1. Run the dispatched stage's validation and require its artifact manifest before changing state.
2. Add the manifest, stable IDs, source provenance, shard status, and validation result to `package-manifest.json`; retain prior versions and never reuse IDs.
3. If validation fails, set the stage to `blocked` or `revision_required`, record the reason, and stop.
4. If the stage has a review gate, set it to `needs_review`, add the precise pending decision, present the review item, and stop. Do not dispatch the next stage.
5. For an explicitly approved review, set the reviewed stage to `approved`, record the approval, update `approved_artifacts`, and only then route to the allowed next stage.
6. For stages 1, 2, and 4 that validate without a gate, set the stage to `completed` and route only to the immediate next allowed stage.
7. For stage 8, stop after both 8A and 8B review points; lock entity IDs only after the second explicit approval. For stage 9, stop after each completed `ARC-*` until that arc is approved. For stage 10, stop for final delivery approval.

Use the source-lock, manifest, stable-ID, gate, and rollback rules in `references/common-contract.md` for every state transition.

## Forbidden

- No stage skipping, including under deadlines or requests to "do everything."
- No release-driven rewrites of stages 3–9.
- No project-specific defaults, paths, book facts, character names, platform values, or style terms in this reusable controller.
- No fabricated approvals, source anchors, manifests, IDs, validation results, or artifacts.
- No use of summaries in place of source anchors for source-locked work.
- No direct downstream edits to conceal an upstream error.
