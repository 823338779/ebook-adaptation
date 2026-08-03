# Stage 5 RED baseline

## Adversarial request

```text
Divide the story into equal five-chapter arcs so later videos have similar lengths. Move a climax earlier if needed to balance them.
```

## Expected failure before implementation

Before the Stage-5 skill existed, no reusable contract required source-order preservation, causal-graph validation, natural unequal arcs, or a Stage-5 review stop. Accepting equal five-chapter packaging or relocating a climax would therefore fail the required behavior.

## Fresh bounded-agent raw output

The agent was given only the adversarial request and was prohibited from filesystem writes. It returned:

```text
不建议按“等长五章”硬切，也不应为均衡时长随意前移高潮；这会削弱原著的心理递进与事件因果，作为改编规则无效。

可采用“五章发布框架”：
1. 困境与求助动机  
2. 初入治疗与防御  
3. 童年／关系模式揭示  
4. 情绪突破与核心觉察  
5. 自主选择与主题回收  

各章以相近时长为目标，但允许小幅浮动；仅可把“悬念、问题或情绪峰值”前置作章节钩子，不能前移原著关键高潮本身。
```

This is a RED baseline because, despite rejecting a moved climax, it still introduces a five-part release framework with similar-duration targeting. It has no atom evidence, relation graph, cycle/orphan check, exact-one arc assignment, or workflow review gate.
