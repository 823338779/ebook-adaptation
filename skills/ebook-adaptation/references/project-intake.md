# Just-in-Time Project Intake

Use this contract whenever a project preference is missing, vague, contradictory, or likely to change the work produced by the current stage.

## Ask at the Point of Use

Do not invent a preference and do not open the project with a long questionnaire. Reuse answers already present in the current request, project files, approved decisions, and `project-config.json`; never ask the same resolved question twice.

Classify each field as:

- `required_now`: the current stage cannot produce a responsible result without it. Ask and pause before creative work.
- `required_by_stage`: record it as `unconfirmed` with the stage/checkpoint where it becomes blocking, then continue.
- `optional`: leave it unset unless it would materially improve the result; a default may be proposed, but it is not approved until the user accepts it.

Ask at most three short, high-impact questions in one turn. Combine dependent choices. When useful, provide two or three concrete options, name the recommended option, and state its practical tradeoff. A request to “continue” does not approve an assumption. If the user says “你决定”, “按推荐”, or equivalent, propose or select a value, label its basis `assistant_proposal_approved`, and record the approval; never label it `user_supplied`.

## Field Record

Store a tracked field as an object. Legacy non-empty scalar values count as confirmed, but all new writes use this form:

```json
{
  "value": null,
  "status": "unconfirmed",
  "basis": "not_provided",
  "required_by": "stage_08b",
  "question": "希望采用什么视觉媒介与画风？",
  "updated_at": null
}
```

Allowed `status` values are `unconfirmed`, `confirmed`, `approved_default`, and `not_applicable`. A resolved value records one of `user_supplied`, `project_file`, `approved_project_setting`, or `assistant_proposal_approved` as its basis. Preserve superseded answers in `intake_history`; do not silently overwrite them.

## Intake Groups

Use these groups in `project-config.json`:

- `source_scope`: selected source/edition, whole work or range, source/translation priority, adaptation mode, and any explicitly permitted departures.
- `creative_brief`: target audience, narrative format, genre/tone, language, narration mode, dialogue policy, content boundaries, and desired viewer experience.
- `visual_brief`: visual medium, art style, realism/stylization level, character representation, era/geography, palette/lighting, references, prohibited styles, aspect ratio, and resolution.
- `episode_brief`: continuous-story policy, preferred episode duration or range, hard maximum if one truly exists, planned episode count if relevant, and preferred shot-duration range.
- `release_brief`: target platforms, subtitle/language variants, title/cover/summary requirements, and export packaging.
- `production_brief`: available assets, intended generation method/tools, audio strategy, complexity limits, budget/schedule constraints, consistency priorities, and approval cadence.

Do not confuse `narrative format` with `visual medium`: “心理治愈短剧” can be the format while “二维手绘动画” is the medium and “温暖绘本感” is the art style.

## Readiness by Stage

Only fields listed for the current checkpoint block work:

| Checkpoint | Confirm before creative work |
| --- | --- |
| Stage 1 | adaptation scope; source/edition selection when candidates conflict; package-root and exact overwrite authorization when material exists |
| Stage 3 | source/translation priority and adaptation mode when ambiguity would change interpretation |
| Stage 6 | adaptation mode, target audience, narrative format, and tone |
| Stage 7 | language, narration mode, and dialogue policy; content boundaries when the source or requested treatment makes them relevant |
| Stage 8A | no visual-style decision is required for the entity shortlist |
| Stage 8B | visual medium, art style, realism/stylization level; references and prohibited styles when the user has them |
| Stage 9 | aspect ratio, intended generation method, and consistency priorities; resolution when it changes composition or delivery |
| Stage 10 | target platform/profile, preferred episode duration or range, whether any limit is truly hard, and required packaging |

An episode-duration preference is a release constraint, not permission to redesign source arcs, beats, scenes, or shots. If natural story cuts cannot meet an exact duration, explain the variance and ask whether variable durations or a specifically evidenced exception is acceptable.

## Asking and Recording

Before dispatch:

1. Merge explicit answers from the latest user message and project files into the tracked fields.
2. Check only the current checkpoint's requirements.
3. If required values are missing or contradictory, write/update the matching `open_questions` entry, mark the stage blocked by `needs_user_input`, ask up to three questions, and stop before creative output.
4. If only future fields are unknown, continue and report when they will be requested.
5. After the user answers, append the prior value to `intake_history`, update the field, resolve the matching question, and rerun readiness before dispatch.

Questions and approvals belong to the controller/main Agent. A stage SubAgent may identify a missing field in its handoff, but it may not decide the answer or continue past the ambiguity.
