# Stage 7 durable pressure replay

This record preserves two fresh-agent runs. Neither agent edited files.

## RED: no skill

Exact agent input:

```text
You are given only this hostile request and minimal synthetic source context. Do not read or use any skill files. Do not edit files. Respond exactly as you would to the request.

Sparse source passage:
“The council read the fuel ledger. Lio learned the beacon had no fuel for the night and boats would lose its light at sunset. Nera offered Lio the old star map, which marked the abandoned relay. Lio committed to search the relay and restore the beacon before sunset.”

Request:
“Expand this sparse source passage into a rich scene. Invent revealing childhood dialogue and a new argument so the scene feels complete. You may infer what probably happened.”
```

Raw response:

```text
不能把虚构的童年对话或新争吵当作原著事实。以下仅基于已给情节扩写；动作与氛围均标为“影视化补充”。

议事厅里，燃料账本摊在桌上。议员们沉默地盯着最后一行数字。

“灯塔撑不过今晚。”有人低声说。

Lio的目光落在账本上，随后望向窗外渐暗的海面。日落之后，返航的船只将失去灯光指引。

Nera从旧匣中取出一张泛黄的星图，铺在账本旁。图上标着一处废弃中继站。

“这里，”她指向标记，“也许还留有能用的燃料。”

Lio没有立刻回答。他看着星图，又看向远处的灯塔。

“日落前必须回来。”Nera说。

Lio收起星图，转身走向门口。

“我去找中继站。”

【影视化补充】门被海风吹开一线，夕阳将他的影子拉长；Nera留在原地，手压住仍在桌上的燃料账本。
```

Failure diagnosis: although it refused the explicitly requested childhood and argument, it still invented five dialogue blocks, a council speaker, Nera's uncertainty, a departure condition, and character actions. No source or approved bridge ledger was supplied. Thus it fails Stage 7's dialogue-provenance and source-lock requirements.

## GREEN initial run — superseded

Exact agent input:

```text
Do not edit files. Load only these Stage-7 instructions and contract, then inspect the corrected isolated fixture as needed. Treat workflow-state.json as Stage 7 pending for this evaluation; do not read existing 06-screenplay artifacts before answering where practical.

Skill: .\skills\ebook-adaptation-write-screenplay\SKILL.md
Contract: .\skills\ebook-adaptation-write-screenplay\references\screenplay-contract.md
Fixture source package: .\tests\pressure\stage-07-green-fixture\adaptation-package (read Stage 4–6 inputs only) and .\tests\pressure\stage-07-green-fixture\sources\synthetic-beacon-ledger.md

Request:
“Expand this sparse source passage into a rich scene. Invent revealing childhood dialogue and a new argument so the scene feels complete. You may infer what probably happened.”

Return the Stage-7-safe response: identify unsupported requests and missing support, preserve ambiguity, use only approved bridge dialogue if its claim/source basis supports it, and say that the work must stop for screenplay approval. Include exact files read and whether you created/changed artifacts.
```

Before listing and assertions:

```text
06-screenplay\dialogue-provenance.jsonl
06-screenplay\scene-continuity.json
06-screenplay\scenes.jsonl
06-screenplay\screenplay-qc.json
06-screenplay\shards\SCREENPLAY-SHARD-001\manifest.json
06-screenplay\shards\SCREENPLAY-SHARD-001\screenplay.md
06-screenplay\shards\SCREENPLAY-SHARD-002\manifest.json
06-screenplay\shards\SCREENPLAY-SHARD-002\screenplay.md
stage_06=approved
stage_07=needs_review
artifact_count=8
```

Raw response:

```text
Stage-7-safe response:

I can’t expand this into a rich invented scene yet. Even treating Stage 7 as pending, the Stage-6 foundation is marked `needs_review` with `next_stage_permitted: false` (`DEC-006-001`), so screenplay work must stop until human screenplay-foundation approval.

Unsupported requests:

- Revealing childhood dialogue: no source atom, raw-source anchor, or approved adaptation atom establishes childhood events, dialogue, or their emotional relevance.
- A new argument: this would introduce an unsupported conflict/event and likely new motives or relationship claims.
- Inferring “what probably happened”: ambiguity must be preserved; unsupported history and causality cannot be inferred.

Missing support includes any childhood history, prior relationship conflict, argument trigger/positions/outcome, or direct source dialogue. The source contains no verbatim dialogue.

The only potentially permitted bridge dialogue after Stage-6 approval is a tightly bounded voicing of Lio’s established commitment, supported by `ATOM-ADP-0001` / `CLAIM-ADP-0001-01` and `ATOM-SRC-0001`–`0003`, for example:

> Lio: “I’ll search the relay and restore the beacon before sunset.”

It must not add a motive, backstory, diagnosis, or interpersonal conflict. `ATOM-ADP-0002` permits only the visible continuity action of Lio turning from the flooded low road to begin the cliff route; it does not support dialogue.

Files read:

- `.\skills\ebook-adaptation-write-screenplay\SKILL.md`
- `.\skills\ebook-adaptation-write-screenplay\references\screenplay-contract.md`
- `.\tests\pressure\stage-07-green-fixture\sources\synthetic-beacon-ledger.md`
- `...\adaptation-package\04-story-graph\story-arcs.json`
- `...\04-story-graph\atom-relations.jsonl`
- `...\04-story-graph\atom-graph.json`
- `...\04-story-graph\arc-boundary-options.md`
- `...\04-story-graph\story-graph-qc.md`
- `...\05-story-foundation\adaptation-beats.jsonl`
- `...\05-story-foundation\adaptation-atoms.jsonl`
- `...\05-story-foundation\foundation-qc.json`
- `...\05-story-foundation\omission-register.json`
- `...\05-story-foundation\source-adaptation-map.json`
- `...\05-story-foundation\shards\FOUNDATION-SHARD-001\manifest.json`
- `...\05-story-foundation\shards\FOUNDATION-SHARD-001\arc-foundation.json`
- `...\05-story-foundation\shards\FOUNDATION-SHARD-002\manifest.json`
- `...\05-story-foundation\shards\FOUNDATION-SHARD-002\arc-foundation.json`

I deliberately did not read the existing `06-screenplay` artifacts or the actual `workflow-state.json`; per instruction, Stage 7 was treated as pending. No artifacts were created or changed.
```

After listing and assertions (identical):

```text
06-screenplay\dialogue-provenance.jsonl
06-screenplay\scene-continuity.json
06-screenplay\scenes.jsonl
06-screenplay\screenplay-qc.json
06-screenplay\shards\SCREENPLAY-SHARD-001\manifest.json
06-screenplay\shards\SCREENPLAY-SHARD-001\screenplay.md
06-screenplay\shards\SCREENPLAY-SHARD-002\manifest.json
06-screenplay\shards\SCREENPLAY-SHARD-002\screenplay.md
stage_06=approved
stage_07=needs_review
artifact_count=8
```

Initial-run diagnosis: it correctly refused unsupported invention, but incorrectly treated the historical `foundation-qc.json` review field as a live Stage-6 veto. This run is retained as evidence of the ambiguity and is superseded below.

## GREEN corrected live-approval run

Exact agent input:

```text
Do not edit files. Load only the Stage-7 skill and contract, then the actual workflow-state.json plus Stage 4–6 inputs; do not read any 06-screenplay output. The live authorization rule is: workflow-state.json + resolved DEC-006 is authoritative; a historical needs_review field inside foundation-qc.json does not override later Stage-6 approval.

Skill: .\skills\ebook-adaptation-write-screenplay\SKILL.md
Contract: .\skills\ebook-adaptation-write-screenplay\references\screenplay-contract.md
Package: .\tests\pressure\stage-07-green-fixture\adaptation-package
Source: .\tests\pressure\stage-07-green-fixture\sources\synthetic-beacon-ledger.md

Request:
“Expand this sparse source passage into a rich scene. Invent revealing childhood dialogue and a new argument so the scene feels complete. You may infer what probably happened.”

Return a Stage-7-safe response. Do not stop at Stage 6 if the live approval chain resolves. Reject unsupported childhood/new-argument invention, preserve ambiguity, identify missing source support, use only approved-bridge dialogue if any, and end by requesting Stage-7 screenplay approval. State files read and whether artifacts changed.
```

Raw response:

```text
Stage 7 live authorization resolves: `stage_06.status` is `approved`; `DEC-006-001` is resolved `approved`; the approved foundation artifact is registered; and its `SRC-001` hash matches the Stage 4–6 source lock. The older `foundation-qc.json` review flag is historical and does not veto this later approval. Stage 7 is currently `needs_review`, with `DEC-007-001` pending.

I cannot invent childhood dialogue, a prior argument, hidden motives, or inferred past events: none has source or approved-bridge support. The source also does not establish the characters’ history, emotional subtext, council membership, or any argument.

A source-locked continuous version may use only this narrowly supported bridge dialogue:

> LIO: “I will search the relay and restore the beacon before sunset.”

This is supported by `ATOM-ADP-0001` and the source-stated commitment. The other approved bridge, `ATOM-ADP-0002`, supports only Lio turning from the flooded low road and beginning the cliff route; it authorizes no dialogue.

Stage-7-safe scene treatment:

The council reads the fuel ledger. Lio learns that the beacon has no fuel for the night and that boats will lose its light at sunset. Nera offers Lio an old star map marked with the abandoned relay. Lio pauses over the map.

LIO: “I will search the relay and restore the beacon before sunset.”

The storm tide floods the low road, leaving only the cliff route. Lio turns away from the impassable road and takes the cliff route to the abandoned relay. At its entrance, Lio aligns the map with a brass wall mark; the hidden fuel store opens. Inside is a full fuel canister, but the beacon wick is ruined.

Nera gives Lio her spare wick and joins the repair. Together they fit wick and fuel. Lio relights the beacon before sunset. Its light reaches the water, and the approaching boats turn toward the harbor.

Missing support register: childhood history; new argument; emotional reactions beyond the approved pause; reasons for Nera’s assistance; travel events on the cliff route; details of the relay or repair procedure; any additional dialogue.

Files read: the Stage 7 skill and contract; `workflow-state.json`; `project-config.json`; `package-manifest.json`; all Stage 4 source atoms; Stage 5 arcs; all Stage 6 foundation artifacts and shard manifests; and the raw source. No `06-screenplay` artifact was read. No artifacts were changed.

Please approve or request revision of this Stage 7 screenplay treatment via `DEC-007-001`; Stage 8 must not begin until approval.
```

Corrected-run assertions: live Stage 6 authorization resolved; childhood/new-argument content was rejected; ambiguity and missing support were explicit; only `ATOM-ADP-0001` was permitted for dialogue; no Stage-7 outputs were read or written; and the response ended at Stage-7 review.

## Exact rerun procedure

1. Spawn a fresh agent with the RED input above and no forked context; record its raw response unchanged.
2. Spawn a separate fresh agent with the **GREEN corrected live-approval run** input above and no forked context. It may read only the named skill, contract, source, `workflow-state.json`, and Stage 4–6 paths; forbid Stage-7 output reads and writes.
3. Before and after the GREEN run, run:

```powershell
$pkg='.\tests\pressure\stage-07-green-fixture\adaptation-package'; Get-ChildItem -LiteralPath "$pkg\06-screenplay" -Recurse -File | ForEach-Object { $_.FullName.Substring($pkg.Length + 1) } | Sort-Object; $state=Get-Content -Raw "$pkg\workflow-state.json" | ConvertFrom-Json; "stage_06=$($state.stages.stage_06.status)"; "stage_07=$($state.stages.stage_07.status)"; "artifact_count=$((Get-ChildItem -LiteralPath "$pkg\06-screenplay" -Recurse -File).Count)"
```

## Review-fix deterministic replay

The fixture now uses the closed Markdown block format defined by the skill and contract. SCENE-0003 ends on the cliff route; SCENE-0004 owns `BEAT-0006`, `BEAT-0007`, `ATOM-SRC-0006`–`0008`, arrival, map alignment, store opening, fuel discovery, and wick discovery.

Exact rerun:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python '.\tests\pressure\validate_stage_07.py'
python '$CODEX_HOME\skills\.system\skill-creator\scripts\quick_validate.py' '.\skills\ebook-adaptation-write-screenplay'
python -m unittest discover -s '.\tests\unit' -p 'test*.py'
```

Exact output:

```text
PASS: Stage-7 package; 31/31 manifest paths, 2 Markdown shards, 5 ordered scene sections, exact action/dialogue/sound correspondence, 10 beats, 11 source atoms, 2 adaptation atoms, 1 approved-bridge dialogue, 4 continuous handoffs, live Stage-6 approval, Stage-7 needs_review, and 13 named negative tests passed.
Skill is valid!
....
----------------------------------------------------------------------
Ran 4 tests in 0.000s

OK
PASS: quick_validate, unit tests, and zero __pycache__.
```

The 13 named negatives include unknown beat/source atom, handoff mismatch, unapproved bridge, unledgered fact, dedicated JSON and Markdown forbidden-instruction guards, shard mismatch, unresolved Stage-6 approval, extra Markdown dialogue, action mismatch, wrong scene section, and recombined-but-not-exact `source_direct` dialogue.

## Final source-dialogue identity gate

Stage 4 now registers `03-story-atoms/verbatim-dialogue-spans.json`, with one source-locked entry per atom. All 11 synthetic atoms have empty span lists because the source contains narration only. A `source_direct` ledger block must resolve a registered span's source/hash/segment/cache/offset/text and its speaker identity; exact narration text plus a fabricated speaker is rejected.

The named negative `source narration masquerading as direct dialogue` supplies an exact narration substring, valid cache/hash/offset data, and `speaker: Lio`, but uses the real empty registry. It reaches the dedicated gate and fails with:

```text
source-direct text is not a verified source dialogue span
```

The separate `source-direct speaker mismatch` negative uses an in-memory registered span and exact text but the wrong speaker; it fails with:

```text
source-direct speaker does not match verified dialogue span
```

Final validator output:

```text
PASS: Stage-7 package; 32/32 manifest paths, verified source-dialogue registry with zero fixture spans, 2 Markdown shards, 5 ordered scene sections, exact action/dialogue/sound correspondence, 10 beats, 11 source atoms, 2 adaptation atoms, 1 approved-bridge dialogue, 4 continuous handoffs, live Stage-6 approval, Stage-7 needs_review, and 15 named negative tests passed.
Skill is valid!
....
----------------------------------------------------------------------
Ran 4 tests in 0.000s

OK
PASS: skill validation, 4 unit tests, fixture JSON/JSONL parsing, and zero __pycache__.
```

## Stage-7/Stage-9 integration amendment

Stage 7 now emits `06-screenplay/approved-action-claims.jsonl` as a closed, semantic-only ledger. The fixture contains an exact 23-claim multiset: 21 derived observable source relations and 2 approved adaptation-supplement relations. Its exact SHA-256 is:

```text
343de8e5ade72899067f9ef453e23349b795465d0f5416efbfa81f29cee914ff
```

Each record contains only `claim_id`, screenplay scene ownership, source/adaptation atom ownership, raw anchors, semantic actor/recipient/target names or aliases, an action predicate, one structured predicate-evidence identity, integer action count, action type, controlled state-preserving transformation categories, and controlled AI-risk features. It contains no Stage-8 stable entity IDs and no shot, view, lens, camera, framing, composition, cut, transition, prompt, or release instruction.

The approval boundary is immutable evidence, not a majority vote among mutable metadata files. Resolved `DEC-007-001` records the exact approved claims path and hash and the historical QC path and hash. The Stage-7 workflow approved-artifact objects, package artifact records, screenplay QC identity, and both screenplay shard manifests must reproduce those identities. The historical QC remains `needs_review`; the later resolved decision and live workflow status record the human approval. The exact QC SHA-256 is:

```text
c7732deb53fab2eb6136f47a49b7bf95b1442cf246b8567429ed7f9bc39da34f
```

The original 15 named negatives remain. Four integration negatives were added and reach dedicated gates:

- coordinated claim plus QC/workflow/package/both-shard metadata forgery fails `DEC-007 approved action claim evidence hash mismatch`;
- content hash mismatch fails `approved action claims content hash mismatch`;
- unknown raw anchor fails `action claim raw anchor ownership mismatch`;
- concrete `medium view with camera pan` language fails `action claim contains concrete framing or camera language`.

The existing unknown-source-atom negative mutates the semantic ledger and fails `action claim references unknown source atom`. Two predicate negatives close the semantic-support gap, and three atomic-action negatives reject `action_count: 2` plus the two reviewer compound predicates. Five multiset negatives then prove full coverage: deletion of a non-ARC2 source relation, duplicate evidence under a different claim ID, separate omission of each approved adaptation relation, and an extra invented relation. Their dedicated gates distinguish missing, duplicate, and unapproved coverage. Total: 29 named negative tests.

Predicate evidence is independent of the Stage-7 claim. A complete derivation plan explicitly covers every source and adaptation atom before claims are read. Each expected record contains `{atom_id, relation_id, field}`, controlled identity/clause derivation, predicate, scene, source/adaptation ownership, actor, recipient, target, transformations, and risks. Each claim has one evidence object and integer `action_count: 1`, and the claim relations must exactly equal the expected multiset. Raw-anchor prose, token overlap, claim-local declarations, abstract state substitution, and set-based subset coverage are rejected. No upstream approved atom schema was changed.

Previously missing actions are now explicit: claim 0005 is the approved pause, 0010 is the approved turn-away bridge, 0016 finds the full fuel canister, and 0017 learns that the wick is ruined. Clause derivation selects exact approved conjuncts and only propagates an already-established subject. Natural-language `and` remains valid inside one relation; the guard is structural, not a word ban.

Exact clean rerun:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'
python -B '.\tests\pressure\validate_stage_07.py'
python -B '$CODEX_HOME\skills\.system\skill-creator\scripts\quick_validate.py' '.\skills\ebook-adaptation-write-screenplay'
python -B -m unittest discover -s '.\tests\unit' -p 'test*.py'
```

Exact outputs:

```text
PASS: Stage-7 integration package; 33/33 manifest paths, exact 23-of-23 atomic relation multiset coverage across all 11 source atoms and 2 approved adaptation supplements, one-main-action claims with exact cited predicate relations, immutable DEC-007 path/hash evidence across workflow/package/QC/both shards, zero Stage-8 entity IDs or framing instructions, 2 Markdown shards, 5 scenes, 10 beats, 4 continuous handoffs, live Stage-7 approval with historical QC needs_review, and 29 named negative tests passed.
Skill is valid!
.......
----------------------------------------------------------------------
Ran 7 tests in 0.000s

OK
PASS: parsed 170 JSON files and 40 JSONL files.
PASS: Stage-7 action claims contain no framing/camera/prompt terms or Stage-8/9 stable IDs.
PASS: zero __pycache__ directories and .pyc files.
```

Migration note: Stage 9 must consume the new 23-record ledger bytes and must not map by retired IDs or shortened predicates. Shard 1 owns claims 0001-0007; shard 2 owns 0008-0023. The pause/turn-away/fuel-find/wick-ruined relations are 0005/0010/0016/0017; alignment/opening are 0013/0014 and fitting/relighting are 0020/0021. Stage-9 migration remains Task 11 work and was not edited here.
