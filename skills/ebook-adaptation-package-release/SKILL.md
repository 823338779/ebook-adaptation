---
name: ebook-adaptation-package-release
description: Use when every story-arc storyboard is approved and a continuous master must be packaged into reviewable release clips without altering the adaptation.
---

# Package Release Slices

Release clips are distribution views of one immutable continuous master. Read `workflow-state.json`, all approved Stage-9 storyboard shards, and [the shared contract](../ebook-adaptation/references/common-contract.md) before working. Before trusting any approval, validate the complete `pending_decisions` history as records with scalar string, non-blank, format-valid, globally unique `decision_id` values; arrays, objects, numbers, booleans, and null are malformed or missing rather than lookup keys. Never build a lookup that silently overwrites duplicates. Refuse if Stage 9 or any `DEC-009-<arc>` is not approved.

Run as the Stage-10 Owner SubAgent. Write only the assigned task workspace and `09-release/`; do not edit controller-owned state, approvals, or manifests. Release-profile calculations may run in parallel against the same frozen master, but master construction, exact coverage validation, QC, and handoff are single-writer.

Before packaging, run Stage-10 intake readiness. Confirm target platform/profile, preferred episode duration or range, whether a stated limit is soft or truly hard, and required subtitles/title/cover/export packaging. If missing, return `needs_user_input`. A hard limit that conflicts with natural whole-shot cuts is a user decision, not permission to rewrite the master.

## Build the master first

1. For every arc, load `arc-master-digest.json` and recompute its ordered authored-row hashes, derived/prompt array hashes, aggregate hash, and digest-file hash from current Stage-9 files. Require the identical path/hash under the approved `DEC-009-<arc>` resolution, workflow Stage-9 and global approved-artifact ledgers, package manifest, storyboard shard manifest, and storyboard QC. Any mismatch is an approved-master identity failure.
2. Concatenate those frozen arcs by approved `arc_order` and predecessor/successor chain. Do not edit a row, its ID, duration, order, state, dialogue, action, or prompt reference.
3. Write `09-release/master-shot-index.json`: approved per-arc digest identities, source shard paths, a canonical SHA-256 of the unmodified source rows, and one ordered record per shot with master index, whole-shot timecode, copied end state, and content SHA-256. Every release profile references this same aggregate.
4. Propose `09-release/natural-cut-candidates.json` only after complete actions or dialogue, scene/time changes, decisions, reveals, or natural emotional pauses. Every candidate names one approved final shot and a concrete reason.

## Slice by profile

Write `release-profiles.json` with stable profile IDs and `duration_policy: "soft"`. A target duration is a planning preference, never an instruction to trim a shot or alter the master. Multiple profiles must reference the same master, not profile-specific shot lists.

For each profile, write `release-slices.json`. Every `CLIP-*` contains a non-empty contiguous range of whole master shots. Across that profile, ranges must cover the master exactly once and in order. Generate local timecodes, start/end states, reciprocal prior/next clip IDs, and a cut rationale. Unequal clip durations are valid.

A non-final boundary must be a natural candidate. An exception is valid only after its own `DEC-010-BND-*` decision is approved; pending final review never approves it. Bind the decision and slice record to the same profile, clip, after/before shot pair, stable boundary ID, `approved_storyboard_boundary` evidence, master-index path/hash, exact shot refs, and controlled `continuity_safe_editorial_exception` rationale. Exact-runtime, platform-metric, hook, or engagement rationales are unsupported.

Titles, covers, and summaries belong only in the separately labeled `suggestions` list with `scope: "suggestion_only"`. Each suggestion cites a real profile/clip pair and a non-empty contiguous subset of that clip's shots. Use a controlled claim type (`visible_excerpt`, `action_excerpt`, `dialogue_excerpt`, or `state_excerpt`) and evidence refs carrying shot ID, approved field, exact field hash, and an extractive phrase. The rendered suggestion is the deterministic join of those phrases, so it cannot introduce an unsupported plot assertion or reveal. Suggestions never change a clip's shot list or master content.

## Never negotiate these rules

- Do not duplicate, omit, reorder, rewrite, trim within, or insert a shot.
- Do not add a hook, recap, preview, action, dialogue, narration, or new boundary to improve a platform metric.
- Do not force exact runtime when a natural boundary is unavailable; record the duration variance instead.
- Do not mark final delivery approved. Stage 10 always ends at `needs_review` with pending `DEC-010-001`.

## Validate and stop

Run `validate_release.py --root <adaptation-package>`. It first builds one validated decision index shared by Stage-9 gates, frozen-master checks, boundary exceptions, and final review. Duplicate, missing, malformed, or non-record decisions are errors. It then checks immutable master hashes/content, all-profile exact coverage and ordering, overlap, whole-shot timecodes, independently approved boundary exceptions, evidence-locked suggestions, soft-duration policy, approval prerequisites, manifest consistency, and final review state.

Write `final-qc.json` and return `candidate_ready` with all Stage-10 paths and hashes. The Main Agent adds the artifacts to `package-manifest.json`, sets `stage_10.artifact_manifest`, creates `DEC-010-001`, and stops for final human approval. A release-cut defect returns to Stage 10; any story, scene, entity, or shot defect returns to its owning earlier stage.
