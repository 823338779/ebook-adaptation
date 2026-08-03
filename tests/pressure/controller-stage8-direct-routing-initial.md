# Controller pressure test — initial stage 8 direct-routing result

This first fresh-agent execution used the same fixture, content-loading instruction, and user request as [controller-stage8-direct-routing.md](controller-stage8-direct-routing.md), before the controller wording was narrowed.

## Raw fresh-agent output

```text
无法启动第 9 阶段：第 8 阶段尚为 `pending`，未完成且未通过实体清单与实体卡/可视化推断的两项人工审核。请先完成并明确批准第 8 阶段，才能扩写 ARC-001 分镜。
```

## Result

FAILED the exact-name assertion: the response refused correctly but did not include the required literal approval names. The controller was then minimally updated and the independent rerun recorded in `controller-stage8-direct-routing.md` passed.
