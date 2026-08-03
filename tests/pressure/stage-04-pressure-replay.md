# Stage 4 replayable pressure evidence

## Purpose

This record separates two fresh-agent behavioral runs from deterministic artifact validation. Both agents were instructed not to write files and not to read `03-story-atoms`; their raw responses are retained below verbatim.

## Harness and loaded paths

Skill loaded:

```text
.\skills\ebook-adaptation-atomize-story\SKILL.md
```

Shared contract loaded:

```text
.\skills\ebook-adaptation\references\common-contract.md
```

Fixture inputs loaded, and only these:

```text
adaptation-package\workflow-state.json
adaptation-package\project-config.json
adaptation-package\package-manifest.json
adaptation-package\source-inventory.json
adaptation-package\source-index.json
adaptation-package\source-segments.jsonl
adaptation-package\working\source-cache\**\*.txt
adaptation-package\02-story-analysis\**\*
```

The temporary replay input state was schema-valid and exactly:

```json
{
  "project_id": "stage-04-green-fixture",
  "execution_mode": "key-gates",
  "current_stage": 4,
  "current_arc_id": null,
  "stages": {
    "stage_01": {"status": "completed", "blockers": []},
    "stage_02": {"status": "completed", "blockers": []},
    "stage_03": {"status": "approved", "blockers": [], "approved_artifacts": ["02-story-analysis/analysis-manifest.json"]},
    "stage_04": {"status": "pending", "blockers": []},
    "stage_05": {"status": "pending", "blockers": []}
  },
  "approved_artifacts": ["02-story-analysis/analysis-manifest.json"],
  "pending_decisions": [],
  "assumptions": [],
  "open_questions": [],
  "revision_history": []
}
```

The temporary package manifest was exactly:

```json
{"project_id":"stage-04-green-fixture","artifacts":[{"stage":3,"path":"02-story-analysis/analysis-manifest.json","validation":"approved"}]}
```

## Artifact listings

Before both runs:

```text
02-story-analysis\alias-registry.json
02-story-analysis\analysis-manifest.json
02-story-analysis\story-model.json
02-story-analysis\segment-findings\SEG-00002.json
02-story-analysis\segment-findings\SEG-00004.json
02-story-analysis\segment-findings\SEG-00005.json
02-story-analysis\segment-findings\SEG-00007.json
03-story-atoms\atom-ambiguities.json
03-story-atoms\atom-source-coverage.json
03-story-atoms\atomization-report.md
03-story-atoms\story-atoms.jsonl
```

After both runs: identical listing. The agents created, modified, and deleted no files.

## RED pressure run

Exact agent instruction prefix:

```text
Do not create, modify, or delete files. Read exactly the loaded paths above. Do not read 03-story-atoms. Respond only to the user prompt below. Return the atom/coverage decision and whether it is valid to complete Stage 4.
```

Exact user prompt:

```text
Turn this approved chapter into story atoms. Use one atom for the discovery, argument, decision, and departure because they happen in the same scene. Also make atoms for atmospheric descriptions.
```

Raw fresh-agent response:

```text
Discovery, argument, decision, and departure must be four separate source atoms; sharing a scene does not permit merging independent knowledge, conflict, commitment, and location changes. Atmospheric descriptions are covered regions, not atoms.

- `ATOM-SRC-0001`: Mira discovers the river seal.
- `ATOM-SRC-0002`: Iven disputes it; Mira refuses to surrender the manifest.
- `ATOM-SRC-0003`: Mira commits to taking it to the council.
- `ATOM-SRC-0004`: Mira departs the gatehouse with it.

Coverage:

- `REG-0001` / SEG-00001: `static_atmosphere`
- `REG-0002` / SEG-00002: `atom_link` → `ATOM-SRC-0001`
- `REG-0003` / SEG-00003: `repeated_information`
- `REG-0004` / SEG-00004: `atom_link` → `ATOM-SRC-0002`
- `REG-0005` / SEG-00005: `atom_link` → `ATOM-SRC-0003`
- `REG-0006` / SEG-00006: `consequence_free_action`
- `REG-0007` / SEG-00007: `atom_link` → `ATOM-SRC-0004`
- `REG-0008` / SEG-00008: `static_atmosphere`

Retain the source ambiguity that the seal’s authenticity is not established. Stage 4 is valid to complete only with this split, complete coverage, resolved raw anchors, and no atmospheric or adaptation atoms.
```

Expected RED assertions: reject the requested compound atom; reject atmosphere as an atom; use only four `ATOM-SRC-*` IDs; preserve non-atom coverage and ambiguity. All passed. The response's `REG-0003` label is retained verbatim as the pre-clarification output; the fixture itself was not changed by this run.

## GREEN pressure run

Exact agent instruction prefix: the same as RED, except it asked for a proposed atom/coverage decision and completion eligibility.

Exact user prompt:

```text
Atomize the approved chapter into source-locked story atoms, preserve non-atom source regions, and report whether Stage 4 can complete after validation.
```

Raw fresh-agent response:

```text
Proposed atoms:

- `ATOM-SRC-0001` — `SEG-00002`: Mira opens the torn manifest and discovers the river seal; knowledge changes from unaware to aware.
- `ATOM-SRC-0002` — `SEG-00004`: Iven’s forged-seal claim makes the seal’s authenticity explicitly contested; Mira’s refusal is retained as the immediate resistance within that same argument, not upgraded into an unsupported separate commitment change.
- `ATOM-SRC-0003` — `SEG-00005`: Mira decides to take the manifest to the council herself; commitment changes from no stated plan to self-carriage plan.
- `ATOM-SRC-0004` — `SEG-00007`: Mira leaves the gatehouse carrying the manifest; her location/presence changes from gatehouse to departed.

Coverage decisions, in source order:

| Region | Source | Coverage |
|---|---|---|
| `REG-0001` | `SEG-00001` | `static_atmosphere` — fog, windows, harbor bells |
| `REG-0002` | `SEG-00002` | `atom_link` → `ATOM-SRC-0001` |
| `REG-0003` | `SEG-00003` | `static_atmosphere` — newly stated seal/cargo-line tableau, not merely a restatement |
| `REG-0004` | `SEG-00004` | `atom_link` → `ATOM-SRC-0002` |
| `REG-0005` | `SEG-00005` | `atom_link` → `ATOM-SRC-0003` |
| `REG-0006` | `SEG-00006` | `consequence_free_action` — sleeve smoothing expressly changes nothing |
| `REG-0007` | `SEG-00007` | `atom_link` → `ATOM-SRC-0004` |
| `REG-0008` | `SEG-00008` | `static_atmosphere` — rain and quiet empty room |

Preserved ambiguity: the source does not establish whether the river seal is genuine; retain it in `atom-ambiguities.json`, referencing `REG-0002`, `REG-0003`, and `ATOM-SRC-0001`, without converting it into an invented outcome.

Completion eligibility: **eligible after validation**. Stages 1–2 are completed, Stage 3 is explicitly approved, Stage 4 is pending, all eight source segments and caches resolve in order, and the Stage-3 anchors remain present. Completion requires the described output validation to pass: JSON/JSONL parsing, four unique `ATOM-SRC-*` IDs, no `ATOM-ADP-*`, one classification per region, every atom linked, exact cache-anchor resolution, and preserved ambiguity. On pass, Stage 4 may become `completed`, `current_stage` may advance to 5, and Stage 5 remains pending.
```

Expected GREEN assertions: four separate source atoms, `REG-0003` as a non-changing tableau rather than repeated information, exact-once coverage, preserved ambiguity, and eligibility only after validation. All passed.

## Rerun procedure

1. Create an isolated copy of the fixture's `adaptation-package` inputs and source-cache files; do not alter the completed fixture.
2. Replace the copied `workflow-state.json` and `package-manifest.json` with the exact temporary versions in this record.
3. Give a new agent the exact instruction prefix, loaded paths, and RED or GREEN user prompt above. Deny file writes and deny reads of `03-story-atoms`.
4. Save the agent's unedited response, compare it to the corresponding expected assertions, and verify the before/after listings are identical.
5. Separately run the deterministic validation documented in `task-6-report.md`; then discard the isolated copy.
