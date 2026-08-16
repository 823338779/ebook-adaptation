# layout v4 分片独立审计契约

本契约把 SubAgent 复核变成 Step 1–6 的机器硬门禁。审计不代替四道用户审核，也不赋予 SubAgent 发布或批准权限。

## 1. 审计顺序与角色隔离

每个创作或提取 shard 先完成候选产物和作者自检，再由未参与该 shard 的独立 SubAgent 审计。没有 SubAgent 能力时，使用新的隔离上下文冷启动；作者与审计者的 `agent_id`、`run_id` 必须分别不同。审计者只读取 assignment 中登记的原文证据、正式紧邻上游和候选产物，不读取作者的思考摘要或聊天转述。

所有 shard 审计通过后，再由另一个独立执行上下文完成 `AGGREGATE` 审计，核对所有预期 scope 均已收齐、顺序与交接一致、包清单没有漏收或多收。聚合记录的作者和审计者不得复用任何 shard 作者或审计者的 `agent_id`/`run_id`。作者自检不能代替 shard 审计，多个 shard 审计也不能代替聚合审计。

## 2. 固定范围

- Step 1：每个 `CH-*` 原文提取结果；
- Step 2：每个 `CH-*` 章节故事；
- Step 3：每个 `CH-*` 章节底稿；
- Step 4：每个 `CH-*` 章节剧本；
- Step 5：每个候选或稳定 `entity_ref` 的最小视觉卡及参考图；
- Step 6：每个 `CH-*` 章节分镜及其全部 `SHOT-*` 镜头；
- 每个 Step 另有且仅有一个 `AGGREGATE` 审计。

预期 scope 必须从当前 Step 权威索引推导，不得由作者或审计文件自行声明。迁移生成的 `*-MIG-v1` 历史包可在未修订时保留兼容豁免；一旦修订任一受影响 Step，必须补齐该 Step 及全部失效下游的独立审计。

## 3. 磁盘格式

每个审计保存在 `00-control/internal/integrity-audits/STEP-<NN>/<scope_id>/audit.json`，每个 Step 的注册表保存在同目录的 `index.json`。

`audit.json` 固定包含：

```json
{
  "schema_version": 1,
  "step": 2,
  "scope_id": "CH-0001",
  "author": {"agent_id": "author-agent", "run_id": "RUN-AUTHOR"},
  "auditor": {"agent_id": "audit-agent", "run_id": "RUN-AUDIT"},
  "inputs": [{"path": "...", "sha256": "..."}],
  "candidate_outputs": [{"path": "...", "sha256": "..."}],
  "checks": {
    "reverse_trace": "passed",
    "omission_audit": "passed",
    "source_question_regression": "passed",
    "state_matrix": "passed",
    "scope_coverage": "passed"
  },
  "findings": [],
  "verdict": "passed"
}
```

发现项只允许 `missing`、`weakened`、`distorted`、`safely_omitted`；状态只允许 `open`、`resolved`、`accepted`。前三类必须为 `resolved`，安全省略必须为 `accepted` 或 `resolved`。每项同时记录非空证据和非空处理结论。

`index.json` 固定登记 Step 索引的路径/哈希、全部 scope 审计的路径/哈希和唯一 `AGGREGATE` 审计。每个 shard 的 `inputs` 必须绑定如下输入：

- Step 1：权威 Step 1 索引、选定原始文件、UTF-8 缓存和设置投影；
- Step 2：UTF-8 缓存及本章 `chapter-source.md`；
- Step 3：UTF-8 缓存、本章 `chapter-source.md`、按权威章节顺序实际存在的 previous/current/next `chapter-story.md`、唯一 `global-story-canon.md` 与 story freeze；
- Step 4：UTF-8 缓存、本章 `chapter-source.md`、实际存在的 previous/current/next `chapter-foundation.md` 和设置投影；
- Step 5：UTF-8 缓存、全部章节 `chapter-source.md`、全部适用章节剧本和设置投影；
- Step 6：UTF-8 缓存、本章 `chapter-source.md`、实际存在的 previous/current/next `chapter-screenplay.md`、获批实体圣经、最小实体注册表、候选参考图和设置投影。

相邻章节文件只用于核对进入/离开状态、伏笔、持有物、人物知识等连续性，不赋予当前 shard 改写邻章、补写未来事实或扩大候选输出范围的权限。首章和末章只绑定实际存在的相邻项，不构造虚拟章节。聚合审计绑定当前 Step 索引与全部 shard 审计文件，并以包清单当前 Step 输出作为候选全集。任何必需输入、候选、Step 索引或审计正文改变，旧审计立即失效。

Step 1、4、5、6 还必须在本 Step 审计目录写 `settings-input.json`。它是从 `project-config.json` 确定性编译的最小设置投影：Step 1 仅含原文选择/范围/模式，Step 4 仅含语言/旁白/对白策略，Step 5 同时含语言/旁白/对白策略和视觉媒介/画风/写实程度/全局视觉风格，Step 6 仅含平台/画幅/分辨率/视觉风格/生成方式/镜头时长偏好。validator 重新编译并精确比较投影；相关字段变化使旧审计失效，无关配置字段不得使审计失效。每个对应 shard 必须把该投影的路径和哈希登记为输入。

## 4. 五项必审内容

1. `reverse_trace`：候选中的事实、原子、节拍、场景、对白、动作、实体和镜头逐项反查到正式上游或原文。Step 1 必须以权威 `step-01.json` 的 `start_ordinal:end_ordinal` 直接切片，并验证 `parse_sections(chapter-source.md)["完整章节文本"] == source-cache[start:end]`；禁止用 `cache.find(chapter_text)`、全文搜索或第一次匹配位置推断实际区间，因为重复文本可能命中其他章节；
2. `omission_audit`：从原文与正式上游正向扫描遗漏、弱化、歪曲和安全省略；
3. `source_question_regression`：验证适用于当前 Step 的原文问题仍可从候选中回答；Step 1 没有上游问题集时核对可逆提取，Step 5 核对实体来源与出现关系；
4. `state_matrix`：核对进入/离开状态、人物知识、关系、情绪、位置、道具、服装、身体状态、承诺与伏笔；无适用状态时明确核对为空，不得跳过；
5. `scope_coverage`：核对本 scope 的全部预期产物、ID、原文范围和相邻交接均已覆盖。

## 5. 发布阻断

以下任一情况必须保持 `revision_required`，不得发布、聚合、提交用户审核或沿用旧批准：缺少 shard/聚合审计；作者与审计者身份或运行相同；输入/输出/索引/审计哈希失配；预期 scope 缺失或重复；候选产物漏绑、多绑；任一检查不是 `passed`；存在未解决发现；`verdict` 不是 `passed`。

运行 `python scripts/validate_step.py <package-root> <step>` 时，layout v4 验证器必须同时复验 Step 1 至当前 Step 的全部审计，使上游审计在修改或批准后失效时仍能阻断下游。不要用人工口头确认、覆盖清单或普通 QC 字段代替机器审计记录。
