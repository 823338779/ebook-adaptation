# 视频任务包契约

## 规范产物

```text
06-video-task-package/
├── video-package-review.md
├── data/
│   ├── shot-index.jsonl
│   ├── node-index.jsonl
│   ├── continuity.jsonl
│   └── video-package-review.json
├── arcs/ARC-*/storyboard.md
└── nodes/NODE-*/
    ├── compiled-task.json
    ├── video-node-task.md
    └── manifest.json
```

## shot 契约

每个 `SHOT-*` 引用一个剧本 claim、scene、来源原子和稳定实体，并复述其 action predicate、对白块、首尾状态。`action_count` 必须为整数 1。

shot 顺序与 screenplay claim 顺序一致。不能出现 `PROV-*`、未知实体、额外 claim、动作改写或遗漏。

## node 契约

把所有 node 的 `shot_ids` 按 node 顺序拼接，必须精确得到 shot index；同一 shot 不得重复。多镜节点只能包含全局相邻镜头并使用分段 compiler payload，默认一镜一节点。

`duration_policy` 固定为 `soft_preference`。时长只影响分组；shot 的 action predicate、对白、实体和状态不受影响。

`risk_level` 为 medium/high 时，fallback 至少声明保留 `action_predicate`、`entity_ids`、`start_state` 与 `end_state`。

## 编译器输出

单镜节点的 `compiled-task.json` 顶层固定为：

- `node_id`；
- `static_first_frame`；
- `dynamic_motion`；
- `camera`；
- `audio`；
- `negative_prompt`；
- `continuity`；
- `platform`；
- `fallback`。

校验器从 shot、scene、获批实体卡和项目配置重跑编译器，要求对象完全相等。人工 `video-node-task.md` 再按固定顺序展示同一内容；两者哈希写入节点 manifest。

## 覆盖与连续性

shot 精确覆盖 screenplay claims；node 精确覆盖 shots；storyboard 精确覆盖对应弧的 shots/nodes。相邻 node 的前一 `end_state` 必须等于后一 `start_state`，continuity sidecar 与 node index 完全相同。

## 审核证据

`video-package-review.json` 绑定：

- screenplay 与 entity_bible 批准证据；
- semantic claims、stable registry、批准 cards 与 backfill 哈希；
- shot/node index 哈希；
- 每个 node manifest 与每弧 storyboard 哈希；
- `video-package-review.md` 路径与哈希。

状态停在 `needs_review`，只有一个 pending `video_task_package` 决策。批准后任一 node Markdown、compiler output、manifest、storyboard 或索引发生变化，都视为 stale approval。

任务包只描述生成任务，不调用模型、不下载结果、不写媒体文件。
