---
name: ebook-adaptation-design-story
description: 用于在 story_understanding 按精确路径和哈希获批后，建立有证据的关系图、自然故事弧和连续改编底稿。
---

# 设计故事弧与连续底稿

只负责 Step 3。内部完成两次 Pass，不新增用户审核；验证通过后自动 `completed`。

开始前读取：

- `../ebook-adaptation/references/common-contract.md`；
- `../ebook-adaptation/references/artifact-layout.md`；
- `references/adaptation-design-contract.md`。

## 输入资格

要求 Step 2 为 `approved`，并验证 `story_understanding` 决策、审核 Markdown、章节 manifests 和哈希完全一致。读取所有 `ATOM-SRC-*`、全局别名、关系、时间线、情节线与歧义。

## Pass A：关系图与自然故事弧

1. 只从已批准原子建立 `causes`、`enables`、`motivates`、`precedes`、`setup_for` 和 `payoff_of` 关系。
2. 拒绝因果环；伏笔和回收必须成对、互相指向。
3. 按自然情节边界组织 `ARC-*`，允许故事弧跨越相邻章节。
4. 保持来源原子顺序和高潮身份；不得按平台时长平均切弧或移动高潮。
5. 每个来源原子只属于一个故事弧，不得重复或遗漏。

## Pass B：连续改编底稿

为每个来源原子记录唯一 disposition：`retained`、`omitted` 或 `deferred`，并使用且只使用以下 operation：

- `direct`：直接保留；
- `compress`：压缩表达但不改语义；
- `merge`：合并相邻、相容表达；
- `reorder`：只有证据证明不改变因果和高潮时重排；
- `externalize`：把已存在的内在状态转成可见/可听表达；
- `omit`：有依据地省略；
- `defer`：推迟到已声明的后续位置。

每个 `BEAT-*` 与来源原子建立双向映射。omitted/deferred 原子进入遗漏登记表。

## 有限桥接

`ATOM-ADP-*` 只允许：隐含移动、时间流逝、内在状态外化和连续性连接。每条必须列出已批准基础原子、用途和偏离风险，不能改变人物目标、认知、关系、事件结果或新增故事事实。所有桥接原子必须被某个节拍引用，形成闭合 claim ledger。

## 产物与交接

输出总览、关系图、原子 disposition、来源到节拍映射、遗漏登记、桥接 claim，以及按故事弧拆分的 `story-foundation.md`、节拍、连续性状态和 manifest。

相邻故事弧的前弧 `end_state` 必须精确等于后弧 `start_state`。验证通过后返回 `candidate_ready`，请求总控把 Step 3 设为 `completed`，不得创建审核决策或直接进入 Step 4。

只写 `03-adaptation-design/` 和当前任务目录，不修改根控制文件与批准证据。
