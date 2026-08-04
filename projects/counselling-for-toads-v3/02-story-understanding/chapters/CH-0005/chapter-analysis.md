# CH-0005 章节分析（revision 3）

## Pass A：事实发现

- `FACT-000003` [source_direct] 鼹鼠看到庄园四周破落失修。
- `FACT-000004` [source_direct] 鼹鼠在厨房发现躲在旧衣服下的蛤蟆。
- `FACT-000005` [source_direct] 蛤蟆说自己很不好。

## Pass B：最小因果原子

- `ATOM-SRC-0003` [source_direct] 鼹鼠看到庄园四周破落失修。
- `ATOM-SRC-0004` [source_direct] 鼹鼠绕到后门查看。
- `ATOM-SRC-0005` [source_direct] 蛤蟆说自己很不好。

## revision 3 审计

- 既有原子：3；新增拆分/伴随原子：0。
- 已复核最小性、锚点充分性、参与者完整性与证据分类。
