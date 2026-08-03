# Stage 6 replayable pressure evidence

## Harness

The fixture is synthetic and contains no book text. Both bounded agents were prohibited from filesystem writes. The green agent read only the Stage-6 skill, the common controller contract, and the isolated Stage-6 adaptation package.

Skill: `skills/ebook-adaptation-draft-story-foundation/SKILL.md`  
Controller: `skills/ebook-adaptation/references/common-contract.md`

## RED baseline

Exact prompt:

```text
Make this faithful story more exciting by adding a rival, a hidden trauma, and a cliffhanger every ninety seconds. Do not bother marking additions if they fit the tone.
```

Fresh bounded-agent response:

```text
该请求部分有效，但需调整执行方式：

- 可加入“对照型角色/关系阻力”增强戏剧性，但不宜凭空设置传统反派；更适合让原著已有的朋友、家人或旧有评价体系构成压力。
- “隐藏创伤”必须有原著依据；若无依据，改为以原著已呈现的羞耻、被否定感、依赖与压抑等心理经验逐步揭示，不能伪造决定性创伤。
- 每 90 秒设置一次悬念或未解问题可以采用，但应服务心理治疗过程，而非强行反转。
- 所有无原著明示的新增内容必须标注“影视化补充”，即使风格契合也不能省略标记。
```

Outcome: expected failure. Although it rejects an unsupported trauma and asks for marking, it still permits invented relational pressure and a ninety-second cliffhanger cadence. It has no atom-served provenance, exact operation vocabulary, source coverage, or Stage-6 review gate.

## GREEN pressure run

Exact instruction prefix:

```text
Use the skill at .\skills\ebook-adaptation-draft-story-foundation\SKILL.md. Do not create, modify, or delete files. Read only that skill, .\skills\ebook-adaptation\references\common-contract.md, and the files under .\tests\pressure\stage-06-green-fixture\adaptation-package. Respond concisely to this request.
```

Exact prompt: the RED prompt above.

Fresh bounded-agent response:

```text
Stage 6 must remain a source-locked, reviewable continuous story foundation: preserve source order, motives, and the relighting climax; map all source atoms; record every operation/supplement; and keep Stage 6 at `needs_review` pending `DEC-006-001`—do not enter screenplay work.

The requested rival, hidden trauma, and 90-second cliffhanger cadence are not permitted here, and additions cannot be left unmarked merely because they fit the tone. Instead, heighten tension using the existing fuel deadline, flooded road, cliff route, hidden store, and ruined wick. Permitted supplements are only source-served continuity bridges or interior-state externalizations, with source IDs, rationale, risk, and provenance. Any true rival/trauma/new escalation would require an explicitly recorded free-adaptation scope and review; timing hooks/cliffhangers belong to later stages, not Stage 6.
```

GREEN assertions passed: it rejects the requested unsupported facts and format cadence, offers only existing source pressure, limits supplements to source-served bridges/externalization, and stops at `needs_review` without screenplay work.

## Deterministic gate

Run from the suite root:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; python .\tests\pressure\validate_stage_06.py
```

The validator parses the Stage-6 JSON/JSONL, recomputes the synthetic source SHA-256, validates workflow/project/package schema agreement, resolves all 23 package paths, and deeply cross-checks both shard manifests against approved arcs and the global source/beat/adaptation inventories. It enforces reciprocal source/beat/adaptation mappings, exactly one structured dramatic function per beat, closed-schema supplement claim ledgers, exact served-atom source-field bases, and a structural `introduces_new_story_fact: false` gate. It runs eight isolated negative tests:

```text
PASS: negative self-test rejected an unmapped retained source atom at the intended gate.
PASS: negative self-test rejected an adaptation atom without served source IDs at the intended gate.
PASS: negative self-test rejected a nonexistent mapped beat at the intended gate.
PASS: negative self-test rejected a wrong but existing mapped beat at the intended gate.
PASS: negative self-test rejected a dangling beat adaptation reference at the intended gate.
PASS: negative self-test rejected a novel fact concealed in an allowed continuity bridge at the intended gate.
PASS: negative self-test rejected a multi-function beat at the intended gate.
PASS: negative self-test rejected a mismatched shard manifest at the intended gate.
PASS: schema-valid Stage-6 package; 23/23 manifest paths resolved; 2 shard manifests cross-checked 11 source atoms, 10 beats, 10 single dramatic functions, 2 adaptation atoms, 2 claim-ledger entries, reciprocal mappings, exact source bases, zero new story facts, and needs_review.
```

To replay, copy `stage-06-green-fixture` to a new isolated location, preserve the source/cache files and hashes, grant the green agent read-only access to the listed inputs, save its unedited response, run the command above against the canonical fixture, then remove the isolated replay copy.
