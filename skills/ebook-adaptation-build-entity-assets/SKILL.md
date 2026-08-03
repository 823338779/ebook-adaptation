---
name: ebook-adaptation-build-entity-assets
description: Use when a source-locked adaptation has an approved continuous screenplay and needs a concise, human-approved inventory of reusable characters, locations, props, costumes, or style assets before any storyboard work.
---

# Build Concise Entity Assets

Create only the assets whose identity must remain stable for the audience. This is a two-gate review stage: a shortlist first, then minimal cards; it never writes storyboards.

Run as the Stage-8 Owner SubAgent. Write only the assigned task workspace and `07-entity-assets/`; do not edit controller-owned state, approvals, or manifests. Gate 8A candidate discovery may use read-only shard workers but shortlist deduplication is single-writer. After 8A approval, card candidates may be parallel by entity; stable ID locking, registry/backfill, QC, and handoff are single-writer.

## Preconditions

1. Read `workflow-state.json`, `package-manifest.json`, `project-config.json`, approved Stage-7 screenplay records/shards/QC, the Stage-6 foundation and every cited Stage-4 source atom/raw anchor. Re-read raw text for every entity assertion.
2. Continue only when `stage_07.status` is `approved`, resolved `DEC-007-*` approves the screenplay, and Stage 8 is `pending`, `in_progress`, or an authorized revision. A Stage-7 QC record created before later approval is historical evidence, not a live veto.
3. Require paths, hashes, scene/arc/atom IDs, and screenplay handoffs to resolve. On failure return `blocked`; do not write partial cards, stable IDs, scene backfill, or workflow state.

## Gate 8A — Shortlist Only

Scan screenplay nouns and record a decision for every candidate. Entityize only an object that is repeated and audience-recognizable, or is plot-critical, manipulated, state-changing, or needs a close-up. Ordinary trees, chairs, cups, passersby, incidental clothing details, and generic background stay non-entities unless one of those criteria is evidenced.

Gate 8A does not require a confirmed visual style. Do not block noun/entity selection merely because video style, art style, or realism has not yet been chosen.

Write `07-entity-assets/entity-shortlist.json`. Its root contains only `candidates`; each candidate has exactly these fields:

| Field | Required value |
|---|---|
| `proposed_id` | A provisional `PROPOSED-*` ID for an entity; `null` for non-entity background |
| `name`, `type` | Concise name and one allowed type |
| `rationale` | Controlled selection reason(s): `repeated`, `plot_critical`, `manipulated`, `state_changing`, `close_up`, `ordinary_background`, or `folded_into:PROPOSED-*` |
| `scene_ids` | Every screenplay scene where it matters |
| `source_anchors` | Exact Stage-4 anchors supporting the decision |
| `review_status` | `proposed` before Gate 8A approval, or the recorded final review result |

`rationale` is not visual description: colors, materials, symbolism, personality, clothing, or other visual facts are forbidden at Gate 8A. A non-entity that belongs to a selected parent (for example, a fixed part of a selected location) uses `folded_into:PROPOSED-*` rather than falsely calling a state-changing component ordinary background.

Do not output cards, stable `CHAR-*` / `LOC-*` / `PROP-*` IDs, asset registry, scene entity references, visual prompts, or storyboard data in this gate. Return `candidate_ready` for Gate 8A; the Main Agent sets Stage 8 to `needs_review` and creates `DEC-008A-*`.

## Gate 8B — Minimum Cards Only

Run only after the live Stage-8 decision records `DEC-008A-*` as approved. Build one `entity-cards.jsonl` record for each and only each approved shortlist entry. Keep provisional IDs: stable IDs still do not exist.

Before writing any card or visual prompt, run Stage-8B intake readiness. Confirm visual medium, art style, and realism/stylization level; incorporate user-supplied references and prohibited styles when present. If unclear, return `needs_user_input` with focused options. Do not make a visualization inference merely to avoid asking for the project's basic art direction.

Each card has exactly these seven core fields; add `type_specific` only for the fields in [entity-contract.md](references/entity-contract.md):

1. `identity` — provisional ID, name, and type;
2. `canonical_description` — one sentence;
3. `identity_features` — three to seven concise stable features;
4. `mutable_states` — only supported allowed changes;
5. `appearances` — source atom, arc, and scene IDs only;
6. `visual_prompt` — a compact image-generation description;
7. `negative_prompt` — targeted drift prevention.

Every visual attribute absent from source must carry `provenance: visualization_inference` with the closest source anchors. Do not turn inferred colors, material, age, symbolism, psychology, history, costume, or relationships into source facts. Preserve ambiguity where no safe visual inference exists.

After cards and `entity-qc.json` validate, return `candidate_ready` for Gate 8B. The Main Agent sets Stage 8 to `needs_review` and creates `DEC-008B-*`. Do not start Stage 9.

## Lock Only After the Second Approval

On a later invocation, continue only if `DEC-008B-*` is approved. Then create `entity-registry.json` with stable IDs, `scene-entity-backfill.json`, `resource-requirements.json` (references only, never generated media), and a final QC record. Backfill is bidirectional. Return these locked candidates to the Main Agent, which records the approved Stage-8 state; only then may Stage 9 consume them.

## Validate

Parse all JSON/JSONL. Verify:

- Stage-7 approval is live, both Gate-8 decisions are present at their respective boundary, and no lock/backfill exists before Gate 8B approval;
- every screenplay noun candidate gets a Gate-8A decision, but ordinary background has no entity card;
- shortlist records use only their seven permitted fields; cards have their seven core fields plus only approved type fields;
- proposed/stable IDs are unique and stable IDs are created only after the second approval;
- every arc and scene exists; each cited scene belongs to a cited arc; each cited source atom is actually carried by a cited screenplay scene and its mapped foundation beat; card/registry/backfill appearances are reciprocal; and no `SHOT-*` or shot appearance exists before Stage 9;
- Gate 8A is legally shortlist-only, Gate 8B is legally cards-only, stable registry/resource/backfill files are absent until the second approval, and QC marks future-phase checks `not_run` rather than passed or failed;
- every unsupported visual detail is visibly labeled `visualization_inference`; and
- manifests and QC counts agree.

## Never Do These Things

- Make a separate entity for every background object, decorative detail, or one-off noncritical object.
- Invent a color, material, trauma, diagnosis, motive, relationship, past event, symbolism, or visual fact without labeling it as `visualization_inference`.
- Lock IDs, backfill screenplay scenes, generate a resource image, or proceed to storyboard work before the required human decision.
- Add shots, timing, camera/framing, platform/release structure, or image/video generation work.
