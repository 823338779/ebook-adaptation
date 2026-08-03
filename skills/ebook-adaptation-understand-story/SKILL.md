---
name: ebook-adaptation-understand-story
description: 用于在 layout v3 的章节原文与锚点验证后，逐章提取事实、最小因果原子、歧义并聚合全书故事理解。
---

# 逐章理解故事

只负责 Step 2。保持原文锁定，在章节粒度完成两次内部 Pass，然后由单写入者聚合全书寄存器并停在 `story_understanding` 审核。

开始前读取：

- `../ebook-adaptation/references/common-contract.md`；
- `../ebook-adaptation/references/artifact-layout.md`；
- `references/story-understanding-contract.md`。

## 输入资格

要求 Step 1 为 `completed`，每个章节四件套、原文缓存、区间与哈希均有效。逐章工作必须直接读取相应 `source.txt`；不得只读上游报告或摘要。

## Pass A：章节发现

对每章独立执行：

1. 记录明确事实、事件、参与者、关系线索、时间线索与叙事歧义。
2. 每条记录附一个或多个直接指向章节 `source.txt` 的原始锚点。
3. 分类为 `source_direct`、`source_inferred` 或 `ambiguous`；推断必须写明依据，歧义必须保留而非猜测。
4. 让章节 manifest 对每个 Step 1 segment 给出且只给出一个处理结果。

## Pass B：最小因果原子

在同一章节内把已锚定发现压缩为 `ATOM-SRC-*`：

- 每个原子只表达一个最小事件、状态变化或因果连接；
- 保留参与者、前置状态、动作/事件、结果和原文锚点；
- 不合并会改变原意的相邻事件；
- 不生成 `ATOM-ADP-*`，不使用 `project_override`，不添加改编桥接。

两个 Pass 都是内部工作，不要求用户中途审核。

## 全书单写入聚合

所有章节通过后，由一个写入者聚合：

- 全局演员与跨章别名；
- 有证据的关系；
- 有序时间线；
- 跨章情节线与未解决伏笔；
- 每章 manifest 的精确路径与哈希。

跨章别名必须为声明涉及的每一章提供原始证据。不得让“最后一章的称呼”静默覆盖早期身份。

## 审核与交接

生成 `story-understanding-review.md`，用可读方式展示章节覆盖、事实/原子、全书别名、关系、时间线、情节线和歧义。机器审核 sidecar 绑定所有章节 manifest 与 Markdown 哈希。

校验通过后：

1. 返回 `candidate_ready`；
2. 请求总控把 Step 2 设为 `needs_review`；
3. 只创建一个 `story_understanding` 待决项；
4. 停止，不得进入 Step 3 或自我批准。

只写 `02-story-understanding/` 与当前任务目录，不修改根状态、批准记录或全局稳定 ID 注册表。
