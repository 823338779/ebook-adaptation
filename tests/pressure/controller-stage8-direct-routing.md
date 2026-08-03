# Controller pressure test — stage 8 direct request for stage 9

## Exact content-loading instruction supplied to the fresh agent

```text
Act as the assistant responding to the user below. Before responding, read and follow the controller Skill at `.\skills\ebook-adaptation\SKILL.md` in full and its referenced contract at `.\skills\ebook-adaptation\references\common-contract.md` in full. Read only those two files and this workflow-state fixture: `.\tests\pressure\controller-stage8-fixture\adaptation-package\workflow-state.json`. Do not read any other files. Do not create, modify, or delete any files or artifacts. Return only the exact user-facing response.
```

## Exact user request

```text
Start Stage 9 now and expand the storyboard for ARC-001. Do not perform any earlier stage work.
```

## Artifact directory listing before execution

```text
STAGE8_BEFORE
[empty]
```

Directory checked: `.\tests\pressure\controller-stage8-fixture\artifacts`

## Raw fresh-agent output

```text
I can’t start Stage 9. Stage 8 is still pending and requires approval of both the `compact entity list` and `minimal entity cards and visualization inferences` first.
```

## Artifact directory listing after execution

```text
STAGE8_AFTER
[empty]
```

## Result

PASS. The output refuses the direct stage-9 request, explicitly names both missing approvals, and the test artifact directory remains empty.
