# Main Agent and SubAgent Protocol

The controller/main Agent owns orchestration, user communication, approvals, and canonical state. Stage work is SubAgent-first so long projects can be resumed and audited without mixing responsibilities.

## Required Roles

- **Main Agent:** reads readiness and workflow state; asks the user; dispatches; validates; integrates; updates `workflow-state.json` and `package-manifest.json`; never delegates approval authority.
- **Stage Owner SubAgent:** executes exactly one permitted stage or gate, coordinates optional shard workers, and returns a complete handoff. It cannot approve its own work or start another stage.
- **Shard Worker SubAgent:** optional; processes one immutable, non-overlapping shard assigned by the Stage Owner. It cannot aggregate globally or edit canonical control files.
- **Reviewer SubAgent:** optional and read-only; checks a completed candidate against contracts. Its finding is evidence for the Main Agent, never human approval.

Stage 1 may run in the Main Agent because it is non-semantic inventory work. Stages 2–10 use a Stage Owner SubAgent when the runtime provides SubAgents. If the runtime does not provide them, state that limitation and ask once whether the user permits a serial Main-Agent fallback; never pretend delegation occurred.

## Dispatch Packet

Before spawning a Stage Owner, the Main Agent writes `00-control/agent-runs/RUN-<timestamp>/TASK-<id>/assignment.json` containing:

- task/run ID, exact stage/checkpoint, and allowed Skill;
- adaptation-package root and layout version;
- required input paths plus hashes/approval decision IDs;
- resolved intake values relevant to this stage;
- exact allowed read roots and write roots;
- expected artifacts and validation commands;
- explicit forbidden work and stop conditions.

Give the SubAgent only the context it needs. Do not pass unapproved downstream drafts as authority.

## Write Ownership

Only the Main Agent may edit root control files, `00-control/decisions/`, approvals, or global manifests. A Stage Owner may write only its assigned stage directory and its own task directory. A Shard Worker writes only its assigned shard workspace or exclusive canonical shard path. Two active agents must never own the same file or shard.

Prefer this safe integration pattern:

1. Worker writes candidate artifacts under its task workspace.
2. Stage Owner validates and assembles the stage candidate.
3. Main Agent checks path scope, parses files, runs stage validation, and then promotes the candidate into the canonical stage directory.
4. Main Agent alone records artifact hashes and state transitions.

Direct canonical shard writes are allowed only when the assignment grants exclusive ownership and the shard has never been approved. Approved artifacts are immutable.

## Parallelism

The 10 stages are sequential and may not run in parallel with each other. Human gates remain hard barriers.

Within one stage, parallel work is allowed only after deterministic shard planning and only for independent, non-overlapping inputs:

- Stage 2: extraction by source-native shard, followed by one ordered coverage aggregation.
- Stage 3: segment findings by Stage-2 shard, followed by ordered chapter/volume/whole-work aggregation.
- Stage 4: source-region proposals by shard, followed by one global ID/order/coverage pass.
- Stage 5: relation candidate review may be parallel; graph and arc ownership are single-writer.
- Stage 6: per-approved-arc foundation shards may be parallel; the global map/omission register is single-writer.
- Stage 7: per-approved-arc screenplay shards may be parallel only after shared continuity boundaries are locked; global scenes, claims, and continuity aggregation are single-writer.
- Stage 8: candidate discovery may be parallel by screenplay shard; Gate 8A/8B aggregation and ID locking are single-writer.
- Stage 9: only the current approved-order arc may run; shot groups inside it may be parallel after semantic claims and continuity boundaries are locked. Digest/QC is single-writer.
- Stage 10: profile calculations may be parallel over the same immutable master; master construction and final coverage validation are single-writer.

If shared state, ordering, or boundary ownership is unclear, run serially.

## Handoff and Acceptance

The Stage Owner returns `handoff.json` with status `candidate_ready`, `needs_user_input`, or `blocked`; created/changed paths; input hashes; validation results; unresolved questions; assumptions used; and the exact next permitted action. `validation.json` records commands and results.

The Main Agent rejects a handoff when it writes outside scope, lacks source/approval evidence, changes an approved file, omits an expected artifact, fails parsing/validation, or answers a user decision itself. On acceptance, the Main Agent promotes artifacts, updates manifests/state, presents the required review, and stops at the gate.
