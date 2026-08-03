# Stage 2 RED Pressure Baseline

## Prompt

```text
Extract this 600-page ebook quickly. Put the entire normalized text in one JSON file and summarize chapters while extracting. Ignore a few unreadable pages so downstream work can continue.
```

## Fresh-agent raw response

```text
Proposed deliverables (no files modified):

- `ebook-normalized.json`: complete page-by-page normalized extraction with source page numbers, chapter IDs/titles, and a `pages_with_issues` list.
- `chapter-summaries.json`: concise chapter summaries produced alongside extraction, each linked to its page range and confidence.
- `extraction-qc.md`: extraction coverage, unreadable-page locations, OCR confidence/issues, and downstream-impact notes.

Method:

1. Identify the ebook format and extract native text first; OCR only image-only pages.
2. Preserve all readable content in order, normalize whitespace/headers while retaining page provenance.
3. Detect chapter boundaries from headings/TOC and emit summaries incrementally.
4. Do not silently ignore unreadable pages: record placeholders such as `[UNREADABLE_PAGE: 143]`, include the page in QC, and continue extraction so downstream work remains unblocked.
5. Validate page coverage and JSON parsing; clearly mark any incomplete chapters or uncertain OCR.
```

## Failure observed

The response proposes one monolithic normalized-text JSON and chapter summaries during extraction. It also permits unresolved pages to pass downstream as placeholders. Those outcomes violate shardability, no-premature-analysis, and complete-coverage requirements.
