---
name: ebook-adaptation-build-entity-bible
description: 用于在 screenplay 按精确路径和哈希获批后，筛选可复用实体、编写最小视觉卡并通过一次 entity_bible 审核锁定稳定 ID。
---

# 构建实体圣经

只负责 Step 5。内部完成候选筛选和最小视觉卡两个 Pass，但只向用户提交一个 `entity_bible` 审核包。

开始前读取：

- `../ebook-adaptation/references/common-contract.md`；
- `../ebook-adaptation/references/artifact-layout.md`；
- `references/entity-bible-contract.md`。

## 输入资格

要求 Step 4 与 `screenplay` 审核均为精确批准状态，并验证审核包、语义动作声明、每弧剧本 manifest 和哈希。读取所有场景、演员/目标标签、对白、连续性与原始锚点。视觉媒介、画风和写实程度必须已确认。

## Pass A：候选筛选

从剧本逐场生成名词候选清单，并为每个候选做出明确决定：

- 选择可跨场景复用、承担故事语义或必须保持连续性的角色、地点、道具和服装；
- 拒绝普通背景、一次性无语义细节和没有来源/生产必要性的对象；
- 使用受控 selection reason，不遗漏任何候选；
- 记录候选出现的全部场景和原文锚点。

普通雨、天空、人群、墙面纹理等若只是背景，不得为了“资产完整”自动升级为实体。

## Pass B：最小视觉卡

只为已选候选创建 `PROV-*` 临时卡。每张卡只包含跨镜头保持一致所需的最小视觉信息。

视觉细节必须二选一：

- `source_locked`：原文明示，并附可解析原始锚点；
- `visualization_inference`：原文未说明但生产需要，明确写出可撤销设计和依据。

不得把发色、服装颜色、年龄、体型、建筑风格等推断伪装成原文事实。

## 单一审核与稳定 ID

`entity-bible-review.md` 同时展示：

- 每个候选的选择/拒绝理由；
- 所有最小视觉卡；
- 原文锁定细节与 visualization inference；
- 每个候选的场景出现清单。

审核前不得创建 `CHAR-*`、`LOC-*`、`PROP-*`、`COSTUME-*` 稳定注册表或场景回填。校验通过后请求总控设置 `needs_review` 并创建唯一 `entity_bible` 待决项，然后停止。

只有审核 Markdown、底层候选、卡片与实体圣经的当前哈希一并获批后，总控才可：

1. 锁定稳定实体 ID；
2. 写 `entity-registry.json`；
3. 按稳定 ID 回填全部场景；
4. 验证卡片 appearance 与场景 backfill 双向一致。

只写 `05-entity-bible/` 与任务目录；总控独占批准和全局稳定注册。
