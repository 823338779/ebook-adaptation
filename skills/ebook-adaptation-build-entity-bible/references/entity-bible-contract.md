# layout v4 全局实体圣经契约

`05-entity-bible/entity-bible.md` 必须包含：`全局画面风格`、`候选与取舍`、`角色`、`地点`、`道具`、`服装`、`来源与推断`、`场景出现`、`连续性规则`。

每个实体块写名称、类型、最小稳定描述和全部出现场景。原文明示细节标为 source locked 并保留锚点；生产必需但原文未说明的细节标为 visualization inference 并写可撤销依据，不能伪装为事实。

普通背景、一次性无语义细节不自动升级为实体。审核前禁止稳定 ID 与注册表。审核批准后，注册表每项只能含 `entity_id`、`kind`、`markdown_path`、`markdown_anchor`、`approved_sha256`、`scene_ids`。

注册表 ID 集合、Markdown 稳定实体块和审核决定必须一致。每个 scene appearance 在注册表和 Markdown 中同真同假。一个项目在本步只有一个 `entity_bible` 决策。
