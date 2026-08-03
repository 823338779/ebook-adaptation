# Stage-3 Source Story Analysis Contract

Use this contract only after a complete Stage-2 index exists. Stage 3 is source-lock analysis, not adaptation development.

## Inputs and raw-anchor shape

Read every record in the manifest-declared Stage-2 segments file and the cache file it names, in listed order. Layout v2 uses `01-source-ingestion/segments/source-segments.jsonl`; legacy packages may retain `source-segments.jsonl`. Retain the Stage-2 `source_id`, SHA-256, format, source anchor, cache path, and an exact local text locator in each source anchor:

```json
{
  "source_id": "SRC-001",
  "source_sha256": "...",
  "segment_id": "SEG-00001",
  "source_anchor": {"heading_path": ["..."], "line": 1, "character": 0},
  "cache_path": "01-source-ingestion/cache/SHARD-001/SEG-00001.txt",
  "text_locator": {"line_start": 5, "line_end": 5, "exact_text": "short source phrase"}
}
```

`exact_text` must occur in the named UTF-8 cache file and the segment must match its stage-2 source metadata. A key conclusion or event needs one or more valid raw anchors; an aggregate citation is supplemental, never sufficient.

## Required artifacts

Place artifacts in `02-story-analysis/` beneath the adaptation-package root:

| Artifact | Required purpose |
| --- | --- |
| `analysis-manifest.json` | Ordered, complete segment coverage; shard list; artifact paths; coverage and anchor validation results. Each segment occurs exactly once. |
| `shards/ANALYSIS-SHARD-*/manifest.json` | Scope, ordered included segments, predecessor/successor, raw input paths, output paths, status, and validation. |
| `segment-findings/SEG-*.json` | Raw-grounded observations and candidate facts for one segment; no adaptation language. |
| `chapter-fact-cards/CH-*.json` | Facts, events, POV, chronology, aliases, and unresolved questions for one chapter. Include `raw_anchors` on the card itself sufficient for every listed fact/event, as well as segment-finding provenance; a fact/event ID or lower-level file reference alone is insufficient. |
| `story-model.json` | Whole-work premise only if supported, event register, causal links, themes, POV model, chronology model, open ambiguities, and provenance. |
| `timeline.json` | Source-order versus story-time sequence, relations (`before`, `after`, `simultaneous`, `unknown`), evidence, and unresolved ordering. |
| `character-arcs.json` | Analysis-local actors, observed state changes, limits of evidence, and no visual/entity IDs. |
| `relationship-map.json` | Supported ties, directionality, evidence, alternatives, and unknown relationships. |
| `plot-thread-register.json` | Initiation, development, closure or unresolved status, with anchors. |
| `alias-registry.json` | Supported aliases, evidence, confidence, and deliberately unresolved identity candidates. |
| `source-conflicts.json` | Conflicting source claims or edition/index discrepancies; do not resolve without evidence. |
| `02-story-analysis-report.md` | Inputs, sequential-reading evidence, validation evidence, findings, ambiguities, conflicts, and exact review request. |

Use only analysis-local stable IDs: `FACT-*`, `EVENT-*`, `ACTOR-*`, `REL-*`, `THREAD-*`, `CONFLICT-*`, and `QUESTION-*`. Do not emit `ATOM-*`, `ARC-*`, `BEAT-*`, `SCENE-*`, `SHOT-*`, `CHAR-*`, `LOC-*`, `PROP-*`, `COSTUME-*`, `STYLE-*`, or asset IDs.

## Finding schema rules

All factual records need `finding_id`, `classification`, `claim`, `raw_anchors`, `source_segments`, and `confidence`. Source-inferred records also need `inference_reason` and `alternatives`. Ambiguous records need `ambiguity`, `alternatives`, and `review_question`. `project_override` is a permitted vocabulary value for compatibility but is prohibited as Stage-3 output.

Maintain distinct fields for source order, story-time position, narrator/POV evidence, and inferred chronology. Do not treat a chapter heading, location change, or an object state as evidence of a character motive, causal link, or elapsed duration unless the raw text says so.

## Validation and transition

Validate JSON/JSONL parsing; unique IDs; exact-once ordered segment coverage; shard links; chapter membership; raw anchor resolution; key-event anchor count; classification vocabulary; no `project_override`; alias evidence; and no forbidden adaptation/visual IDs or terms. Record failed checks and stop as `blocked`.

If every check passes, return a `candidate_ready` handoff naming `source_understanding` as the proposed decision and retaining ambiguity questions. The Main Agent validates, promotes, updates state/manifest, and requests approval. Approval is external; no downstream artifact may be created.
