# Stage 2 Extraction Report

## Source and adapter

- Source ID: `SRC-001`
- Source hash: `74bc6a5a2b020ccf38c197fc5a6bc20b4fdcac4a3fdf95f2a365f134795a160c`
- Format: Markdown
- Adapter: `markdown-native-reader` using PowerShell/.NET UTF-8 `ReadAllText`
- Normalization: none; source character order and line breaks are retained.
- OCR: not used. Markdown has native extractable text and the adapter contract forbids OCR for this format.

## Structure and sharding

The extracted structural headings produce three chapter shards (`SHARD-001` through `SHARD-003`) and six ordered scene-level segments (`SEG-00001` through `SEG-00006`). Each split is at an explicit Markdown scene heading. No split was made inside uninterrupted text.

## Coverage and cache evidence

- Declared normalized-source range: `[0, 2345)`.
- Segment ranges are contiguous and non-overlapping: `[0,440)`, `[440,823)`, `[823,1246)`, `[1246,1588)`, `[1588,2038)`, `[2038,2345)`.
- Coverage: 100%; unreadable ranges: none.
- Each cache file is UTF-8 and contains the exact source substring for its declared range.
- First, middle, and last anchors resolve through the segment range and its cache file.

## Validation result

Validation passed: JSON and JSONL parse; source hash matches the selected inventory record; IDs, ordering, reciprocal links, cache ranges, cache contents, and full declared-range coverage pass.

No plot analysis was performed. This stage is limited to extraction, anchors, structure, and coverage validation; interpretation is deferred to later stages.
