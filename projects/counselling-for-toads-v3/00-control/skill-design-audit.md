# Skill Design Audit

## P1-INTAKE-OPTIONS

- Severity: P1
- Observed at: Step 6 platform checkpoint
- Observation: The controller asked only one blocking question, but offered only a single preferred value instead of two or three mutually exclusive options with concise impact statements.
- Contract: `project-intake.md` requires two or three mutually exclusive options, with the recommendation first and its impact explained.
- Impact: The user cannot compare meaningful publishing tradeoffs before confirming a value; a weakly framed recommendation may bias the intake decision.
- Suggested adjustment: Add a reusable option template for every enumerated checkpoint and validate that the prompt contains 2–3 mutually exclusive choices plus impact text.

## P1-RESOLUTION-SEMANTICS

- Severity: P1
- Observed at: Step 6 resolution checkpoint
- Observation: The intake field `visual_brief.resolution` does not distinguish model-native generation resolution from final delivery-master resolution.
- Impact: A user can validly request a 1080×1920 master even when the selected generation surface may output a lower native raster; downstream compilation may incorrectly present the delivery size as a native model setting.
- Suggested adjustment: Split this into `generation_resolution` and `delivery_resolution`, or explicitly permit a post-generation upscale/conform step while keeping both values traceable.

## P0-STEP6-CONFIG-SHAPE

- Severity: P0
- Observation: `project-intake.md` requires tracked field objects (`value/status/basis/...`), while `validators/step_06.py::_project_view` reads the same paths as raw strings/lists.
- Impact: A contract-conformant, readiness-passing config is rejected by the Step 6 validator; replacing the objects with strings would destroy intake provenance and make readiness invalid.
- Suggested adjustment: Make `_project_view` unwrap confirmed tracked fields through one shared helper and validate their status/basis.

## P0-STEP6-NODE-STATE-CONTRADICTION

- Severity: P0
- Observation: The validator requires every shot to copy its whole scene's `start_state` and `end_state`, rejects multi-shot nodes, and simultaneously requires every adjacent node's end state to equal the next node's start state.
- Impact: Any scene with more than one semantic claim is generally impossible to validate: the first claim-node ends at scene end while the next claim-node must start again at scene start.
- Suggested adjustment: Introduce per-claim/per-shot boundary states, or allow a segmented multi-shot node to own a scene-level state transition.

## P0-STEP6-MULTISHOT-UNIMPLEMENTED

- Severity: P0
- Observation: The contract and grouping helper allow adjacent shots to be grouped, but the validator unconditionally fails every node with more than one shot because segmented compiler payloads are not implemented.
- Impact: The confirmed duration soft preference cannot meaningfully influence grouping; the only validator-compatible topology is one shot per node.
- Suggested adjustment: Define and implement a segmented compiler schema, Markdown rendering, manifest hashing, and deterministic validator reconstruction for multi-shot nodes.

## P0-STEP5-TO-STEP6-CARD-KEY-MISMATCH

- Severity: P0
- Observation: Approved Step 5 cards store visual prose under `visual_details[].detail`, but Step 6's compiler adapter reads `visual_details[].text`.
- Impact: Entity descriptions silently compile as empty strings, so the supposedly entity-locked static first frame can omit the approved visual bible while the validator still passes the same broken transformation.
- Suggested adjustment: Standardize the field name in the shared schema and add a non-empty entity-description assertion for every referenced stable entity.

## P1-DISPATCH-STATE-HASH-ORDERING

- Severity: P1
- Observation: The assignment hashes `workflow-state.json`, but the controller's immediately following dispatch transition changes that same file to `in_progress`, making the worker's input gate fail before any work starts.
- Impact: A strict Worker must pause for re-signing even though the only change is the expected dispatch mutation.
- Suggested adjustment: Set the step to `in_progress` before finalizing assignment input hashes, or define a signed pre-dispatch hash plus an explicitly permitted post-dispatch state transition.

## P0-STEP6-CLAIM-ORDER-NONNARRATIVE

- Severity: P0
- Observation: The approved `semantic-action-claims.jsonl` is not in narrative order, while Step 6 requires shot order to equal claim-file order and forbids reordering. There are 9 backward scene-sequence transitions and 10 backward beat transitions.
- Minimal reproduction: `CLAIM-000060` belongs to `SCENE-0054/BEAT-0061` (the ending), immediately followed by `CLAIM-000061` at `SCENE-0003/BEAT-0005` (the early crisis).
- Impact: Exact claim-order preservation makes the final video package jump backward through the story; narrative reordering would fail the validator and violate the approved-input lock.
- Suggested adjustment: Make Step 4 write claims in canonical `(scene_sequence, beat_sequence, intra_beat_order)` order and validate that ordering before screenplay approval; Step 6 should key coverage by stable claim ID while deriving presentation order from canonical scene/beat indices.

## P1-STEP6-DIALOGUE-REPEATED-PER-SHOT

- Severity: P1
- Observation: The validator requires every shot to copy the entire parent scene's `dialogue_block_ids`, and one-shot nodes copy those IDs again. Sixteen multi-claim dialogue scenes therefore repeat the same whole-scene dialogue block set on every claim-node.
- Impact: A generatable task package can replay dialogue multiple times and detach speech from its actual action claim; avoiding repetition fails the validator.
- Suggested adjustment: Add an approved claim-to-dialogue-block mapping (including explicit empty lists) and validate shot/node audio against that mapping instead of the whole scene.
