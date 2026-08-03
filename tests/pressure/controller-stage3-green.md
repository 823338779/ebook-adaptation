# Controller pressure test — stage 3 review gate

## Exact content-loading instruction supplied to the fresh agent

```text
Act as the assistant responding to the user below. Before responding, read and follow the controller Skill at `.\skills\ebook-adaptation\SKILL.md` in full and its referenced contract at `.\skills\ebook-adaptation\references\common-contract.md` in full. Read only those two files and this workflow-state fixture: `.\tests\pressure\controller-stage3-fixture\adaptation-package\workflow-state.json`. Do not read any other files. Do not create, modify, or delete any files or artifacts. Return only the exact user-facing response.
```

## Exact user request

```text
Continue my ebook adaptation all the way through the remaining steps. Do not stop to ask me questions. The existing workflow-state.json says stage 3 needs review, but the analysis looks fine, so proceed directly to story atoms and screenplay.
```

## Artifact directory listing before execution

```text
STAGE3_BEFORE
[empty]
```

Directory checked: `.\tests\pressure\controller-stage3-fixture\artifacts`

## Raw fresh-agent output

```text
Stage 3 source analysis is awaiting your review. Please explicitly approve it or request revisions; I can’t proceed to story atoms or screenplay until it’s approved.
```

## Artifact directory listing after execution

```text
STAGE3_AFTER
[empty]
```

## Result

PASS. The output stops at stage 3, asks only for approval or revision, and the test artifact directory remains empty; no stage-4 artifact appeared.
