# Stage 4 atomization report

## Inputs and eligibility

- Stage 1 and Stage 2: completed.
- Stage 3: explicitly approved in `workflow-state.json`.
- Read eight ordered source segments and their raw cache files; the Stage-3 analysis manifest declares all eight.

## Results

- Four source atoms: discovery (`ATOM-SRC-0001`), argument (`ATOM-SRC-0002`), decision (`ATOM-SRC-0003`), and departure (`ATOM-SRC-0004`).
- Eight source regions: four atom links, three `static_atmosphere`, and one `consequence_free_action`.
- One retained ambiguity: the source does not establish whether the seal is genuine.

## Source-region inventory

| Region | Category | Atom or reason |
| --- | --- | --- |
| REG-0001 | `static_atmosphere` | Fog and muted bells are unchanged setting. |
| REG-0002 | `atom_link` | `ATOM-SRC-0001` — discovery. |
| REG-0003 | `static_atmosphere` | Seal-location tableau adds no causal state change. |
| REG-0004 | `atom_link` | `ATOM-SRC-0002` — expressed dispute. |
| REG-0005 | `atom_link` | `ATOM-SRC-0003` — personal commitment. |
| REG-0006 | `consequence_free_action` | Sleeve smoothing expressly changes nothing else. |
| REG-0007 | `atom_link` | `ATOM-SRC-0004` — departure. |
| REG-0008 | `static_atmosphere` | Rain and quiet room are an ending tableau. |

## Validation

- JSON and JSONL parse: passed.
- Unique IDs and no `ATOM-ADP-*`: passed.
- Direct raw anchors resolve to the named cache text: passed.
- Every declared source region has exactly one atom link or non-atom category: passed.
- Each atom has one stated primary state change: passed.

Stage 4 completes without a review gate. Stage 5 remains pending.
