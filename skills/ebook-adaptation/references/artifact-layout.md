# Adaptation Package Layout

Every generated file has one canonical home. Do not drop temporary JSON, draft Markdown, logs, prompts, or review notes beside unrelated artifacts.

## Canonical Tree

```text
<adaptation-package>/
├── project-config.json
├── source-inventory.json
├── workflow-state.json
├── package-manifest.json
├── 00-project-brief.md
├── 00-control/
│   ├── decisions/
│   ├── reviews/
│   └── agent-runs/
│       └── RUN-<timestamp>/
│           └── TASK-<id>/
│               ├── assignment.json
│               ├── handoff.json
│               └── validation.json
├── 01-source-ingestion/
│   ├── index/source-index.json
│   ├── structure/source-structure.json
│   ├── segments/source-segments.jsonl
│   ├── cache/<source-or-shard>/...
│   ├── shards/<shard>/manifest.json
│   └── reports/extraction-report.md
├── 02-story-analysis/
│   ├── manifests/
│   ├── segment-findings/
│   ├── chapter-facts/
│   ├── models/
│   ├── registers/
│   └── reports/
├── 03-story-atoms/
├── 04-story-graph/
├── 05-story-foundation/
│   └── shards/
├── 06-screenplay/
│   └── shards/
├── 07-entity-assets/
├── 08-storyboard/
│   ├── change-requests/
│   └── shards/
└── 09-release/
    ├── profiles/
    ├── suggestions/
    └── reports/
```

The five root files are deliberate entry/control artifacts, not a general output area. Stage 1 may create them. All later artifacts go in the owning numbered stage directory. `package-manifest.json` is the authoritative path index; consumers resolve paths from it rather than searching the whole project.

## Placement Rules

- Keep canonical machine-readable records in the stage root when they are cross-shard indexes; put shard-specific records inside that shard.
- Put human reports under the stage's `reports/` directory unless an existing locked contract gives the report a canonical stage-root path.
- Put raw extraction cache only under `01-source-ingestion/cache/`; never mix it with analysis or project source files.
- Put transient SubAgent assignments, handoffs, and validation records only under `00-control/agent-runs/`. They are not creative artifacts and must not be added to a stage's approved-artifact set.
- Put review exports and decision attachments under `00-control/reviews/` and `00-control/decisions/`; the authoritative decision status remains in `workflow-state.json`.
- Never create `final.json`, `result.json`, `output.md`, numbered copies, or timestamped drafts in a stage directory. Use stable IDs and manifest versions.
- A retry writes a new versioned artifact or an isolated agent-run file; it never overwrites an approved artifact.
- Each stage Skill declares its allowed write roots. Writing outside them is a validation failure.

## Compatibility

For an existing package that uses the earlier flat Stage-2 files (`source-index.json`, `source-structure.json`, `source-segments.jsonl`, `01-extraction-report.md`, or `working/source-cache/`), read them in place and do not move them silently. Record `layout_version: 1-legacy` and offer an explicit, reversible migration. New packages use `layout_version: 2` and the tree above.
