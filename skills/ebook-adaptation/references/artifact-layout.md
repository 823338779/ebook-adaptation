# layout v4 产物布局

公开目录默认只包含供用户阅读、审核或执行的 Markdown/TXT；唯一例外是 Step 5 的 720P PNG 候选实体参考图。每个章节主文档必须自包含该阶段全部局部语义。

```text
<adaptation-package>/
├── project-brief.md
├── reviews/
│   ├── story-understanding-review.md
│   ├── screenplay-review.md
│   ├── entity-bible-review.md
│   └── video-package-review.md
├── 01-source/chapters/CH-*/chapter-source.md
├── 02-story/
│   ├── global-story-canon.md
│   └── chapters/CH-*/chapter-story.md
├── 03-foundation/chapters/CH-*/chapter-foundation.md
├── 04-screenplay/chapters/CH-*/chapter-screenplay.md
├── 05-entity-bible/
│   ├── entity-bible.md
│   └── reference-images/<entity-ref>/*.png
└── 06-video-package/
    ├── chapters/CH-*/chapter-storyboard.md
    └── nodes/NODE-*/video-node-task.md
```

规范公开路径为：`01-source/chapters/CH-*/chapter-source.md`、`02-story/chapters/CH-*/chapter-story.md`、`03-foundation/chapters/CH-*/chapter-foundation.md`、`04-screenplay/chapters/CH-*/chapter-screenplay.md`、`05-entity-bible/entity-bible.md`、`05-entity-bible/reference-images/<entity-ref>/*.png`、`06-video-package/chapters/CH-*/chapter-storyboard.md` 和 `06-video-package/nodes/NODE-*/video-node-task.md`。

`chapter-foundation.md` 把本章故事弧位置、原文事实、故事原子、改编取舍、节拍、连续底稿、风险和前后交接写在一起。`video-node-task.md` 展开执行该节点所需的实体、风格、动作、对白、声音、首尾状态、相邻交接和降级方案。

全局故事规范与实体圣经分别是跨章故事连续性、角色/地点/道具/服装和画面风格的单一权威。章节与节点只展开自己使用的获批版本，不建立第二份可修改权威。

## 00-control/internal/

所有机器与临时产物集中在这里：

```text
00-control/internal/
├── project-config.json
├── workflow-state.json
├── package-manifest.json
├── active-run.json
├── indices/step-01.json ... step-06.json
├── freezes/story-understanding-freeze.json
├── entity-registry/entities.json
├── compiled-tasks/NODE-*.json
├── decisions/
├── approvals/
├── validations/
├── integrity-audits/STEP-*/
│   ├── index.json
│   ├── <scope_id>/audit.json
│   └── AGGREGATE/audit.json
└── workspace/RUN-*/STEP-*/
    ├── input-manifest.json
    ├── drafts/
    ├── intermediate/
    └── output-manifest.json
```

机器文件只保存控制状态、稳定 ID、路径、Markdown 锚点、原文偏移、顺序、哈希、最小注册信息和验证证据。不得把事实、原子、节拍、剧本、实体描述或完整节点提示词只写在内部文件中。

新建包固定 `layout_version: 4`。v2/v3 包对新控制器只读；迁移必须写到独立空目录。已批准公开文件变更后，旧批准立即失效。
