# 《蛤蟆先生去看心理医生》故事理解审核（revision 3）

## 本次系统性修订

用户已驳回 revision 2。本候选保留 `ATOM-SRC-0001` 至 `ATOM-SRC-0053` 的稳定 ID，并对全部 53 个既有原子逐一复核最小性、锚点充分性、参与者完整性及 direct/inferred 分类。新增拆分与伴随声明仅使用 `ATOM-SRC-0054` 至 `ATOM-SRC-0061`。

- 既有原子：53（ID 全部保留）
- 新增原子：8
- 总原子：61
- 21/21 个 source 单元保持唯一 segment outcome

## 三项重点修复

- `ATOM-SRC-0047` 现在只记录“当前无自杀念头”；睡眠、食欲、精力、九分评分分别为 `ATOM-SRC-0054`—`0057`。
- `ATOM-SRC-0050` 的参与者完整列为蛤蟆、鼹鼠、河鼠、獾；三位朋友的具体计划分别为 `ATOM-SRC-0059`—`0061`，蛤蟆的工作计划仍为 `0051`。
- `ATOM-SRC-0052` 只记录出售庄园的直接事实；有限解释单列为 `source_inferred` 的 `ATOM-SRC-0058`，并附三步推理链。

## 高潮候选

- `climax_atom_id`: `ATOM-SRC-0044`
- 选择依据：蛤蟆首次把长期压抑的愤怒直接表达给苍鹭，同时保持自控、拒绝撤回立场；该行动使咨询关系从依赖转向独立，并在最终面谈中被明确回认作成长转折。

## 章节覆盖

| 章节 | outcome | 事实 | 原子 |
| --- | --- | ---: | ---: |
| CH-0001 | context_only | 0 | 0 |
| CH-0002 | atomized | 2 | 2 |
| CH-0003 | context_only | 0 | 0 |
| CH-0004 | context_only | 0 | 0 |
| CH-0005 | atomized | 3 | 3 |
| CH-0006 | atomized | 3 | 3 |
| CH-0007 | atomized | 3 | 3 |
| CH-0008 | atomized | 3 | 3 |
| CH-0009 | atomized | 3 | 3 |
| CH-0010 | atomized | 3 | 3 |
| CH-0011 | atomized | 3 | 3 |
| CH-0012 | atomized | 3 | 3 |
| CH-0013 | atomized | 3 | 3 |
| CH-0014 | atomized | 3 | 3 |
| CH-0015 | atomized | 3 | 3 |
| CH-0016 | atomized | 4 | 4 |
| CH-0017 | atomized | 3 | 3 |
| CH-0018 | atomized | 3 | 3 |
| CH-0019 | atomized | 8 | 8 |
| CH-0020 | atomized | 8 | 8 |
| CH-0021 | context_only | 0 | 0 |

## 分类边界

原子中的心理学内容只在原文明确由苍鹭讲解或叙述者说明时记为 `source_direct`，其含义是‘这段讲解/叙述确实发生’，并不把咨询观点提升成书外的普遍事实。`ATOM-SRC-0058` 是本候选唯一 `source_inferred` 原子，已与直接出售事实分开并保存推理链。

## 全书关系与时间线

- `REL-000001` 来访者与咨询师：ACTOR-0001, ACTOR-0002。
- `REL-000002` 朋友与援助网络：ACTOR-0001, ACTOR-0003, ACTOR-0004, ACTOR-0005。
- `REL-000003` 亲子与内化影响：ACTOR-0001, ACTOR-0006, ACTOR-0007。

### 时间线

1. 危机被发现：ATOM-SRC-0003, ATOM-SRC-0004, ATOM-SRC-0005, ATOM-SRC-0006, ATOM-SRC-0007, ATOM-SRC-0008
2. 建立自愿咨询：ATOM-SRC-0009, ATOM-SRC-0010, ATOM-SRC-0011
3. 识别抑郁与儿童状态：ATOM-SRC-0012, ATOM-SRC-0013, ATOM-SRC-0014, ATOM-SRC-0015, ATOM-SRC-0016, ATOM-SRC-0017
4. 追溯童年与防御：ATOM-SRC-0018, ATOM-SRC-0019, ATOM-SRC-0020, ATOM-SRC-0021, ATOM-SRC-0022, ATOM-SRC-0023
5. 现实冲突检验自主：ATOM-SRC-0024, ATOM-SRC-0025, ATOM-SRC-0026, ATOM-SRC-0027, ATOM-SRC-0028, ATOM-SRC-0029, ATOM-SRC-0030, ATOM-SRC-0031, ATOM-SRC-0032
6. 承担责任并整合人生：ATOM-SRC-0033, ATOM-SRC-0034, ATOM-SRC-0035, ATOM-SRC-0036, ATOM-SRC-0037, ATOM-SRC-0038, ATOM-SRC-0039, ATOM-SRC-0040, ATOM-SRC-0041, ATOM-SRC-0042
7. 情感对峙与独立：ATOM-SRC-0043, ATOM-SRC-0044, ATOM-SRC-0045
8. 康复确认与新生：ATOM-SRC-0046, ATOM-SRC-0047, ATOM-SRC-0048, ATOM-SRC-0049, ATOM-SRC-0054, ATOM-SRC-0055, ATOM-SRC-0056, ATOM-SRC-0057, ATOM-SRC-0050, ATOM-SRC-0051, ATOM-SRC-0052, ATOM-SRC-0053, ATOM-SRC-0058, ATOM-SRC-0059, ATOM-SRC-0060, ATOM-SRC-0061

### 跨章情节线

- `THREAD-001` 从抑郁危机到恢复（resolved）：ATOM-SRC-0005, ATOM-SRC-0013, ATOM-SRC-0047, ATOM-SRC-0054, ATOM-SRC-0055, ATOM-SRC-0056, ATOM-SRC-0057
- `THREAD-002` 从顺从依赖到自主负责（resolved）：ATOM-SRC-0010, ATOM-SRC-0026, ATOM-SRC-0034, ATOM-SRC-0044
- `THREAD-003` 家庭内化与自我审判（integrated_not_erased）：ATOM-SRC-0019, ATOM-SRC-0029, ATOM-SRC-0049
- `THREAD-004` 活力与表演欲的重新安置（resolved）：ATOM-SRC-0039, ATOM-SRC-0053, ATOM-SRC-0058

## 歧义与边界

- 结尾确认当下康复和未来计划，不推断永久治愈。
- 导读、目录与版权页不生成叙事事实。
- 本步骤未加入改编桥接、平台约束或额外诊断。
