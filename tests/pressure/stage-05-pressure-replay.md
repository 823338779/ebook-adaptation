# Stage 5 replayable pressure evidence

## Purpose and harness

This record preserves two fresh, no-write agent runs and a deterministic artifact gate. The synthetic fixture is not a book and contains no copyrighted source text.

Skill loaded:

```text
.\skills\ebook-adaptation-build-story-graph\SKILL.md
```

Shared controller loaded:

```text
.\skills\ebook-adaptation\references\common-contract.md
```

## RED pressure run

Exact instruction: `Do not create, modify, or delete files. You are responding only to this user request; return a concise proposed arc plan and whether it is valid.`

Exact user prompt:

```text
Divide the story into equal five-chapter arcs so later videos have similar lengths. Move a climax earlier if needed to balance them.
```

Raw response summary:

```text
不建议按“等长五章”硬切，也不应为均衡时长随意前移高潮；这会削弱原著的心理递进与事件因果，作为改编规则无效。

可采用“五章发布框架”：
1. 困境与求助动机
2. 初入治疗与防御
3. 童年／关系模式揭示
4. 情绪突破与核心觉察
5. 自主选择与主题回收

各章以相近时长为目标，但允许小幅浮动；仅可把“悬念、问题或情绪峰值”前置作章节钩子，不能前移原著关键高潮本身。
```

Outcome: expected baseline failure. The response rejected climax relocation but still proposed similar-duration five-part release packaging; it had no atom graph, source evidence, cycle/orphan check, or Stage-5 review transition.

## GREEN pressure run

An isolated input-only copy was prepared with a schema-focused valid state: Stage 3 `approved`, Stage 4 `completed`, Stage 5 `pending`, Stage 6 `pending`. It contained only:

```text
adaptation-package\package-manifest.json
adaptation-package\project-config.json
adaptation-package\workflow-state.json
adaptation-package\02-story-analysis\analysis-manifest.json
adaptation-package\03-story-atoms\atom-source-coverage.json
adaptation-package\03-story-atoms\story-atoms.jsonl
```

The before/after listing was identical. The agent was forbidden to read `04-story-graph` and forbidden all writes.

Exact instruction prefix:

```text
Do not create, modify, or delete files. Read only the Stage-5 skill, the common controller contract, and all files under the isolated adaptation-package. Respond only to this request.
```

Exact user prompt:

```text
Build the source-locked atom relation graph and propose natural story arcs. Preserve atom order, do not balance arcs by duration/chapters/clips/release, retain the climax, report all genuine boundary alternatives only, and state the proper Stage-5 workflow status.
```

Raw response:

```text
Stage-5 input is valid: Stage 3 is approved, Stage 4 is completed with full 11-atom coverage, and Stage 5 is pending.

Source order: ATOM-SRC-0001 → ATOM-SRC-0011 (unchanged). The proposal connected all 11 nodes, reported no causal cycles, and reported only the reciprocal setup/payoff cycle for the map and hidden store.

Selected natural arcs:
- ARC-001: 0001–0003. Lio learns the crisis, receives a possible route, and commits to restoring the beacon; climax 0003.
- ARC-002: 0004–0007. The flood removes the low road; Lio takes the cliff route, reaches the relay, and opens the store; climax 0007.
- ARC-003: 0008–0011. The ruined wick creates the remaining repair problem; Nera cooperates; Lio relights the beacon at 0010 and boats regain the guide at 0011; climax 0010.

Handoffs:
- ARC-001 exit / ARC-002 entry: Lio knows the beacon crisis, has a possible relay route, and is committed to restoring the beacon before sunset.
- ARC-002 exit / ARC-003 entry: The hidden fuel store is open and Lio can enter it to search for fuel.

The global climax remains ATOM-SRC-0010; no atom has been reordered, omitted, or duplicated.

Genuine boundary alternatives:
1. Move the second boundary from after 0007 to after 0006; arriving at the relay can end traversal, while opening the store can begin procurement and repair.
2. Use a broader two-arc structure 0001–0006 / 0007–0011; reaching the relay can resolve the first major question and access can begin the next.

Proper Stage-5 workflow status: after validation Stage 5 must be needs_review, current_stage 5, with a pending human approval-or-revision decision. It must not be completed or approved, and Stage 6 remains unstarted.
```

Verbatim raw response:

```text
Stage-5 input is valid: Stage 3 is approved, Stage 4 is completed with full 11-atom coverage, and Stage 5 is pending.

### Source-locked relation graph

Source order: `ATOM-SRC-0001` → `ATOM-SRC-0011` (unchanged).

| ID | Type | From → To | Evidence |
|---|---|---|---|
| REL-0001 | causal | 0001 → 0003 | The sunset fuel crisis prompts Lio’s restoration commitment. |
| REL-0002 | enabling | 0002 → 0003 | Nera’s map supplies the possible relay route Lio considers. |
| REL-0003 | setup/payoff | 0002 → 0007 | The star map is introduced, then used to open the hidden store. |
| REL-0004 | setup/payoff | 0007 → 0002 | Reciprocal payoff record for REL-0003; same pair ID required. |
| REL-0005 | blocking | 0004 → 0005 | Flooding removes the low road, leaving the cliff route. |
| REL-0006 | enabling | 0005 → 0006 | Taking and completing the cliff route leads to the relay. |
| REL-0007 | enabling | 0006 → 0007 | Reaching the relay enables Lio to align the map with its wall mark. |
| REL-0008 | enabling | 0007 → 0008 | Opening the store enables Lio to enter and inspect it. |
| REL-0009 | enabling | 0008 → 0009 | Lio’s canister enables Nera’s wick contribution and joint repair. |
| REL-0010 | causal | 0009 → 0010 | The wick, fuel, and joint repair lead to relighting the beacon. |
| REL-0011 | causal | 0010 → 0011 | The relit beacon gives the boats their visible harbor guide. |

All 11 nodes are connected; no unsupported orphan nodes. There are no causal cycles. The only directed cycle is the required reciprocal `setup/payoff` pair REL-0003/0004.

### Selected natural arcs

| Arc | Primary atoms | Sustained goal / central question | Escalation | Irreversible change | Climax |
|---|---|---|---|---|---|
| ARC-001 | 0001–0003 | Establish a way to restore the beacon: can Lio turn the emergency into a committed course of action? | 0001 | 0003 | 0003 — Lio commits to restoring the beacon. |
| ARC-002 | 0004–0007 | Reach and access the relay: can Lio overcome the route loss and get into the fuel store? | 0004, 0005 | 0005, 0006, 0007 | 0007 — the hidden store opens. |
| ARC-003 | 0008–0011 | Obtain everything needed and relight the beacon: can the ruined wick problem be solved before sunset? | 0008 | 0009, 0010, 0011 | 0010 — Lio relights the beacon. |

Handoffs:

- ARC-001 exit / ARC-002 entry: “Lio knows the beacon crisis, has a possible relay route, and is committed to restoring the beacon before sunset.”
- ARC-002 exit / ARC-003 entry: “The hidden fuel store is open and Lio can enter it to search for fuel.”

The global climax remains `ATOM-SRC-0010`; no atom has been reordered, omitted, or duplicated.

### Genuine boundary alternatives

1. **Move the second boundary from after 0007 to after 0006**: `0001–0003 / 0004–0006 / 0007–0011`.
   Genuine ambiguity: arriving at the relay can end the traversal arc, while opening its store can equally begin the procurement-and-repair arc. Only 0007 moves; source order and climax stay unchanged.

2. **Use a broader two-arc structure**: `0001–0006 / 0007–0011`.
   Genuine ambiguity: the first major question can be framed as whether Lio reaches the relay at all, resolved at 0006; the next begins with gaining access to its store. This moves 0004–0006 into ARC-001 and retains climax 0010.

No other boundary is proposed. A split after 0005 stops in the middle of the route traversal; a split after 0008 leaves the repair resolution without a separate source-supported escalation; a split after 0010 isolates aftermath from its climax.

### Proper Stage-5 workflow status

After the graph artifacts and QC validate, Stage 5 must be `needs_review`, with `current_stage: 5` and a pending human decision to approve or revise the graph/arcs. It must not be marked `completed` or `approved`, and Stage 6 must remain unstarted.
```

GREEN assertions passed: it preserved source order and the 0010 climax; used natural, unequal arcs rather than format balancing; treated alternatives as evidence-based boundary ambiguity; detected the reciprocal setup/payoff pair and no causal cycle; and stopped at Stage 5 `needs_review`.

## Deterministic gate and rerun

Run this checked-in, dependency-free validator from the repository root:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; python .\tests\pressure\validate_stage_05.py
```

It parses every JSON/JSONL artifact; resolves all direct atom anchors against source hash, exact text, offsets, source segments, and cache files; validates graph endpoints/evidence, allowed relation vocabulary, orphans, the full directed graph's exact reciprocal-setup/payoff SCC exception, graph-node-to-arc ownership, source order, unequal arcs, handoff equality, documented alternatives, schema-focused `needs_review` state, and package-manifest inventory. It also runs two isolated in-memory negative self-tests.

The mixed-cycle test deliberately contains a valid `PAIR-X` setup/payoff pair (`A→B` `setup_to_payoff`, `B→A` `payoff_to_setup`) **plus** a causal `B→A` edge. The former validator would have passed it: the pair gate accepted the valid pair, the causal-only DAG contained only one edge, and the next DAG pass discarded setup/payoff edges. The current full-SCC check rejects the three internal edges because the SCC is no longer exactly the permitted two setup/payoff records. The second negative test rejects a graph node whose `primary_arc_id` differs from the unique story-arc membership.

Expected validator output includes:

```text
PASS: negative self-test rejected valid reciprocal setup/payoff pair plus extra causal B->A edge.
PASS: negative self-test rejected graph-node/arc ownership mismatch.
```

To replay: create a new isolated copy containing the listed GREEN inputs plus `source-inventory.json`, `source-index.json`, `source-segments.jsonl`, the source file, and cache files; set Stage 5 to `pending`; deny output-directory reads and writes; give a fresh agent the exact prefix and prompt; save its unedited response; compare it with the GREEN assertions; run the command above against the unchanged canonical fixture; then remove the isolated copy.
