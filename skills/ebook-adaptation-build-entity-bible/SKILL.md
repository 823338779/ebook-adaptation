---
name: ebook-adaptation-build-entity-bible
description: 用于在 layout v4 剧本获批后建立唯一全局、自包含 Markdown 实体圣经，并在一次审核后锁定最小注册表。
---

# Step 5：构建全局实体圣经

先读取公共契约、产物布局、自包含 Markdown 合同，以及 [实体圣经契约](references/entity-bible-contract.md)。

## 磁盘输入

要求 `screenplay` 按精确路径/哈希获批。从磁盘读取全部 `chapter-screenplay.md`、创作设置和视觉设置，逐场筛选角色、地点、道具与连续性关键服装。

## 产出

生成唯一 `entity-bible.md` 自包含 Markdown，把全局画面风格、候选取舍、角色、地点、道具、服装、原文锁定细节、可视化推断、场景出现和连续性规则写在一起。

审核前只使用 `PROV-*` 候选，不分配稳定实体 ID。用户在唯一 `entity_bible` 审核中同时审阅候选决定、最小视觉卡、推断依据和出现关系。

批准后，实体描述仍以 Markdown 为唯一权威；内部注册表只允许保存稳定 ID、kind、Markdown 路径/锚点、获批哈希和 scene IDs。不得保存名称、描述、视觉提示或隐藏语义。注册表 appearance 与 Markdown/剧本场景双向一致。

Worker 只写内部运行草稿。Step 5 validator 通过后发布实体圣经和审核 Markdown并停止；总控记录批准后才锁定 `CHAR-*`、`LOC-*`、`PROP-*`、`COSTUME-*`。
