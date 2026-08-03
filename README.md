# Ebook Adaptation Skill Suite

一套面向 Codex 的电子书影视化改编 Skill：以电子书为输入，在严格保留原著事实、人物关系和情绪逻辑的前提下，逐阶段产出连续剧本、精简实体资产、逐镜头分镜提示词与自然发布切片。

核心结构是 **1 个总控 Skill + 10 个可独立调用的阶段 Skill**。总控根据 `workflow-state.json` 路由任务；每个关键创作阶段都设置人工审批门，不能通过“全部自动完成”绕过。

## 工作流

| 阶段 | Skill | 主要产出 |
| --- | --- | --- |
| 总控 | `$ebook-adaptation` | 初始化、恢复、路由、审批与失效传播 |
| 1 | `$ebook-adaptation-initialize` | 项目边界、来源范围、工作流状态 |
| 2 | `$ebook-adaptation-ingest-source` | 可逆提取、长文本分片、来源索引 |
| 3 | `$ebook-adaptation-analyze-story` | 带原文锚点的剧情分析 |
| 4 | `$ebook-adaptation-atomize-story` | 剧情原子节点与来源覆盖 |
| 5 | `$ebook-adaptation-build-story-graph` | 因果关系图与自然故事弧 |
| 6 | `$ebook-adaptation-draft-story-foundation` | 连续短剧内容底稿 |
| 7 | `$ebook-adaptation-write-screenplay` | 忠于原著的连续场景剧本 |
| 8 | `$ebook-adaptation-build-entity-assets` | 两次人工审批的精简实体资产 |
| 9 | `$ebook-adaptation-expand-storyboard` | 每弧审批、每镜头八字段的分镜与提示词 |
| 10 | `$ebook-adaptation-package-release` | 不改写母版的自然发布切片 |

关键规则：

- 长电子书按来源结构分片，可输出多个文档，并保留稳定清单与锚点。
- 扩写必须服从原著；没有依据的内容不得伪装成原著事实。
- 完整剧本批准后才盘点实体。
- 实体阶段先审批候选表，再审批七字段精简卡，之后才锁定 ID 并回填。
- 分镜按故事弧逐批审批；创作行固定为八个核心字段，其他信息由系统派生。
- 发布切片只改变发布边界，不复制、遗漏、重排或改写镜头。
- 上游修订会把所有下游阶段标记为 stale，必须重新验证。

## 安装

将 `skills/` 下的 11 个目录复制到 Codex Skill 目录：

```powershell
git clone https://github.com/823338779/ebook-adaptation.git
Set-Location ebook-adaptation
Get-ChildItem .\skills -Directory | ForEach-Object {
  Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $env:USERPROFILE '.codex\skills') -Recurse
}
```

重新打开 Codex 任务后，从总控开始：

```text
使用 $ebook-adaptation，把当前电子书项目初始化为分阶段改编工作流。
```

也可以在前置条件满足时直接调用某个阶段 Skill；总控和阶段 Skill 都会检查审批状态与依赖。

## 仓库结构

```text
skills/                       # 总控与 10 个阶段 Skill
tests/unit/                   # 确定性单元测试
tests/pressure/               # 各阶段绿包、负例与压力验证器
tests/integration/            # 1–10 阶段端到端验证
```

## 验证

要求 Python 3.11+，测试不依赖第三方 Python 包。

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'

python -B .\tests\integration\validate_full_pipeline.py
python -B -m unittest discover -s .\tests\unit -p 'test_*.py'

Get-ChildItem .\tests\pressure\validate_stage_*.py | Sort-Object Name | ForEach-Object {
  python -B $_.FullName
}
```

如本机已安装 Codex 的 `skill-creator` 系统 Skill，还可以逐目录运行 `quick_validate.py`。

## 范围

本仓库负责电子书到前期制作包的规划与验证，不直接调用 LibTV，也不直接执行图片、视频或音频生成。
