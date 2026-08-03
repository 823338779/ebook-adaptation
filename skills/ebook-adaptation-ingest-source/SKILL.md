---
name: ebook-adaptation-ingest-source
description: Use when a selected ebook source needs reversible extraction and provenance indexing before story analysis.
---

# Ebook Adaptation Ingest Source

Create a source-only, machine-readable handoff for later analysis. Extract text and structure; do not summarize, infer, classify story content, or draft adaptation material.

Read `references/segment-contract.md` before creating artifacts. Read the controller's `references/common-contract.md` when available.

Run as the Stage-2 Owner SubAgent under the controller's assignment. Write only the assigned task workspace and `01-source-ingestion/`; never edit root control files, approvals, or the global package manifest. Return a handoff for Main-Agent validation and promotion. Parallel extraction is allowed only across preassigned non-overlapping natural shards; ordered coverage aggregation is single-writer.

## Preconditions

1. Read `workflow-state.json`, `project-config.json`, `source-inventory.json`, and `package-manifest.json` in the adaptation-package root.
2. Continue only when stage 1 is `completed` or `approved`, exactly one source is `selected`, the selected source is readable, and its inventory hash is present. Otherwise report the blocker; do not create partial stage-2 artifacts.
3. Use the selected source ID and inventory hash unchanged. Do not choose an edition, replace a source, or overwrite existing stage-2 artifacts without explicit authorization.

## Extract and Structure

1. Select the adapter by actual format, following the adapter contract. Preserve native reading order and source locations. For reflowable formats, retain package spine/order and heading anchors; for fixed-layout formats, retain page anchors.
2. Use OCR only for pages or regions that have no usable embedded text. Record the exact OCR scope, engine/version if known, confidence if available, and any unresolved text. Never silently omit unreadable content: record a gap with its anchor and block stage completion when it prevents declared-range coverage.
3. Normalize only reversible presentation noise (for example, line-wrap whitespace). Keep source text in UTF-8 cache files; preserve original order, source offsets or page/section identifiers, and enough raw context to resolve every anchor back to the source.
4. Detect only structural boundaries: volume, part, chapter, section, scene/natural break, and page. Do not describe what happens in them. A scene boundary must be explicit in the source or a clearly marked formatting/section break; otherwise leave the chapter unsplit.
5. Shard in this order: volume/part, then chapter, then natural scene. Split an overlong chapter only at a natural scene boundary. Never cut within uninterrupted dialogue or action. Segments must be ordered, non-overlapping, and linked with `previous_segment_id` and `next_segment_id`.

## Write the Artifact Set

For layout v2, write only these Stage-2 artifacts beneath `01-source-ingestion/`. For a legacy package, preserve its declared Stage-2 paths; never migrate it silently.

| Artifact | Required contents |
| --- | --- |
| `index/source-index.json` | selected source ID, recorded hash, adapter, inventory reference, extraction timestamp, explicit artifact manifest, declared coverage, and ordered segment IDs |
| `structure/source-structure.json` | structural tree and reversible anchors only; no prose synopsis or chapter/scene summaries |
| `segments/source-segments.jsonl` | one contract-compliant segment per line in source order |
| `reports/extraction-report.md` | format/adapter, extraction and OCR decisions, coverage evidence, unresolved gaps, shard decision, validation result, and explicit statement that no plot analysis was performed |
| `cache/` | UTF-8 cache files referenced by segment records; keep files until downstream work is complete |
| `shards/<shard>/manifest.json` | one manifest per natural source shard |

Use source IDs, segment IDs, manifests, and status values from the contract. Do not create story facts, character lists, event lists, themes, beats, or summaries.

## Validate Before Handoff

1. Parse both JSON files and every JSONL line.
2. Recompute the selected source SHA-256 and compare it to the selected inventory entry and `source-index.json`.
3. Confirm all segment IDs are unique and ordered; every segment has `source`, `start`, `end`, `cache`, `previous_segment_id`, and `next_segment_id`.
4. Confirm each cache file exists, its declared range resolves, and first, middle, and last anchors resolve to the source/cache context.
5. Confirm declared source ranges have 100% coverage with no overlap. A documented unreadable range is a failed coverage check, not permission to continue.
6. Confirm the structural tree and report contain no chapter summaries, plot claims, character claims, event claims, theme claims, or adaptation prose.
7. Write a shard manifest for every shard as specified by the common contract. On success, return `candidate_ready` with paths, hashes, and validation; the Main Agent records the manifest and marks Stage 2 `completed`. On failure return `blocked` and do not edit workflow state.

## Prohibited Shortcuts

Never put an entire long work in a single JSON field; never summarize chapters while extracting; never ignore or hide an unreadable range; never use OCR when native extractable text exists; never invent a scene boundary to meet a target shard count; and never treat a cache-only location as a reversible source anchor.
