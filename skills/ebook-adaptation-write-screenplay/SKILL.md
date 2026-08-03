---
name: ebook-adaptation-write-screenplay
description: 用于在 layout v3 的自然故事弧与连续底稿验证后，写成原文锁定的连续场景剧本并提交 screenplay 审核。
---

# 编写连续场景剧本

只负责 Step 4。把 Step 3 故事弧写成按弧拆分、场景连续的 Markdown 剧本；到 `screenplay` 审核处停止。

开始前读取：

- `../ebook-adaptation/references/common-contract.md`；
- `../ebook-adaptation/references/artifact-layout.md`；
- `references/screenplay-contract.md`。

## 输入资格

要求 Step 3 为 `completed`，所有弧 manifest、story foundation、beats、continuity、来源原子、桥接 claim 和哈希有效。剧本即时配置中的语言、旁白模式和对白策略必须已确认。

证据优先级固定为：原始章节 `source.txt` 与锚点 → 已批准 `ATOM-SRC-*` → 已验证故事弧/节拍 → 闭合且受限的 `ATOM-ADP-*`。不得只根据摘要写作。

## 场景设计边界

每个场景固定包含：

- 一个主要目标；
- 一个当前冲突；
- 一个可观察的主要动作；
- 零个或多个有来源的对白块；
- 可选旁白与声音；
- 结构化 `start_state` 和 `end_state`；
- 一个或多个已知 `BEAT-*` 与 `ATOM-SRC-*` 引用。

保持全局场景顺序。前一场景 `end_state` 必须等于下一场景 `start_state`；每个故事弧的首尾状态必须等于 Step 3 对应弧的连续性边界。

## 对白与旁白

`source_direct` 对白必须同时满足：文本与原文字符区间完全相同、说话者标签不与原文冲突、锚点路径/哈希/偏移可解析。相同文字若原文是叙述而非台词，也不能标成直接对白。

`approved_bridge` 对白必须引用现存、闭合且获准的桥接 claim。会新增事实、动机、经历、关系或事件的台词必须删除并登记证据缺口。

旁白单独标记为 narration，不能冒充 `source_direct` dialogue。

## 语义动作声明

为每个已批准关系生成一条 `CLAIM-*`：只含一个 `action_count: 1` 的主要动作，引用场景、节拍、来源原子和关系 ID。声明使用剧本层的演员/目标标签，不提前分配稳定实体 ID。

以下内容在本步全部禁止：实体 ID、景别、镜头、机位、镜头运动、取景、构图、剪辑、提示词、时长、画幅、分辨率和平台实现字段。

## 产物与审核

输出：

- 每弧 `screenplay.md` 与 manifest；
- 全局 scene index、dialogue provenance、scene continuity；
- `semantic-action-claims.jsonl`；
- `screenplay-review.md` 及绑定输入/输出哈希的机器 sidecar。

校验通过后返回 `candidate_ready`，请求总控把 Step 4 设为 `needs_review` 并创建唯一 `screenplay` 待决项，然后停止。不得自我批准或进入实体设计。

只写 `04-screenplay/` 与当前任务目录，不修改根控制文件、批准记录或全局注册表。
