# Stage 8 Entity Contract

## Selection rule

Use a reusable entity only when source-backed screenplay use establishes one or more of: repeated audience recognition, plot-critical function, manipulation, a state change, or a necessary close-up. Record all other screenplay noun candidates as ordinary background/non-entity decisions; no generic set dressing becomes a card merely for completeness.

## Gate 8A shortlist schema

`entity-shortlist.json` contains only `{ "candidates": [...] }`. Each row has exactly `proposed_id`, `name`, `type`, `rationale`, `scene_ids`, `source_anchors`, and `review_status`. Proposed IDs begin `PROPOSED-`; background candidates have `null`. The allowed types are `character`, `location`, `prop`, `costume`, `style`, and `background`.

`rationale` is a controlled selection field, not prose: use one or more `+`-joined reasons from `repeated`, `plot_critical`, `manipulated`, `state_changing`, and `close_up`; use `ordinary_background` for a non-entity; or use `folded_into:PROPOSED-*` when it is a component of an approved parent. Its anchors must evidence the selection. Visual prose is forbidden in this field.

## Gate 8B card schema

Each JSONL card has the seven core fields `identity`, `canonical_description`, `identity_features`, `mutable_states`, `appearances`, `visual_prompt`, and `negative_prompt`. `identity` contains exactly provisional ID, name, and type. `identity_features` contains three to seven short entries. `appearances` contains exactly source atom, arc, and scene IDs; `shot_ids` are forbidden before Stage 9.

Descriptive values use `{ "text": "...", "provenance": "source_locked|visualization_inference", "source_anchors": [...] }`. `source_locked` text must occur in a cited raw anchor. Any visual completion not stated by source is `visualization_inference`; it remains reviewable rather than becoming fact.

Only these optional `type_specific` fields are allowed:

| Type | Allowed fields |
|---|---|
| character | `personality`, `speech_tendency`, `core_relationships`, `prohibited_drift` |
| location | `overall_look`, `spatial_anchors`, `lighting_palette`, `fixed_set` |
| prop | `shape`, `material`, `dramatic_function`, `state_rules` |
| costume | `silhouette`, `color`, `material`, `condition` |
| style | `art_direction`, `palette`, `texture`, `photographic_tendency` |

## Stable registry

Only an approved `DEC-008B-*` permits `entity-registry.json` (`CHAR-*`, `LOC-*`, `PROP-*`, `COSTUME-*`, `STYLE-*`) and `scene-entity-backfill.json`. The registry records its Gate-8B decision and maps every provisional ID to one stable ID; backfill must be reciprocal with card appearances.

## Legal phase shapes

- Gate 8A: `needs_review`, pending `DEC-008A-*`, shortlist and QC only.
- Gate 8B: approved `DEC-008A-*`, pending `DEC-008B-*`, shortlist/cards/QC only.
- Final lock: both decisions approved; registry, backfill, and reference-only resource requirements may be written.

The QC records core shortlist checks as `true` at every phase; card checks are `not_run` at Gate 8A and `true` thereafter; stable-ID, backfill, resource, and final-manifest checks are `not_run` until final lock and `true` only then. Future-phase checks must never be reported `false` or `true` merely because their files do not yet exist.
