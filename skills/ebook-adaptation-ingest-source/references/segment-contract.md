# Stage-2 Source Segment Contract

Use this contract after stage 1 selects one readable source. These artifacts contain extraction provenance and structure only; they must not contain plot, character, event, relationship, theme, diagnosis, or adaptation analysis.

## Format adapters

| Format | Native order and anchor | OCR rule |
| --- | --- | --- |
| EPUB | package spine order; `spine_item` plus fragment/heading or character offset | OCR only embedded page-image regions without usable text |
| PDF | reading order by page, then bounded text block/character range | OCR only pages/regions without usable text layer |
| DOCX | document body order; paragraph index plus character range | OCR only images that are declared source text and lack alternate text |
| TXT | byte/character order; line and character range | Never OCR |
| Markdown | file order; heading path, line, and character range | Never OCR |

Record adapter name/version or a reproducible tool/command, source SHA-256, conversion decisions, and normalizations. Preserve text order. Source anchors must be reversible: resolve a source ID plus format anchor to the original item/page/paragraph/line range, then match the cached text range.

## Required records

`source-index.json` must include `schema_version`, `source_id`, `source_sha256`, `source_inventory_path`, `adapter`, `declared_range`, `coverage`, `segment_ids`, and `artifact_manifest`. `artifact_manifest` must explicitly list all four required artifact paths and the cache root.

`source-structure.json` must include `source_id`, `source_sha256`, and an ordered `nodes` tree. Every node needs `node_id`, `node_type` (`volume`, `part`, `chapter`, `section`, `scene`, or `page`), `parent_id` (or `null`), `order`, and `anchor_range`. Use titles only as extracted labels; do not add descriptive prose.

Each `source-segments.jsonl` record must contain exactly one ordered, non-overlapping extraction range and at least:

```json
{
  "segment_id": "SEG-00001",
  "source": {"source_id": "SRC-001", "sha256": "...", "format": "markdown"},
  "start": {"anchor": {"heading_path": ["..."], "line": 1, "character": 0}, "ordinal": 0},
  "end": {"anchor": {"heading_path": ["..."], "line": 20, "character": 400}, "ordinal": 400},
  "cache": {"path": "01-source-ingestion/cache/SEG-00001.txt", "encoding": "utf-8", "start_offset": 0, "end_offset": 400},
  "previous_segment_id": null,
  "next_segment_id": "SEG-00002"
}
```

`start.ordinal` and `end.ordinal` use a single normalized-source coordinate system. Coverage is complete when the union of half-open ranges `[start.ordinal, end.ordinal)` equals the declared range exactly, with no gap or overlap. The first predecessor and last successor must be `null`; all intermediate links must be reciprocal.

Store a `manifest.json` beside every shard/cache group. It must contain `shard_id`, `processing_scope`, `start_anchor`, `end_anchor`, `predecessor_shard_id`, `successor_shard_id`, `file_paths`, `processing_status`, `included_in_parent_aggregate`, and `validation_results`.

## Natural shards and validation

Create a separate shard for each explicit volume/part or chapter boundary; a source without either may legitimately yield one shard. If an individual chapter shard exceeds the operational size limit, split it only at an explicit scene/section/narrative boundary and record why. Segments never overlap and never cut an uninterrupted exchange or action. Do not fabricate structure merely to reach a target shard count.

Before handoff, parse JSON/JSONL; hash the original again; resolve first, middle, and last segment anchors to cache and original source; verify cache paths; verify 100% range coverage; and scan the report/structure for premature analysis. Any unreadable or unresolved range fails validation and blocks stage completion.
