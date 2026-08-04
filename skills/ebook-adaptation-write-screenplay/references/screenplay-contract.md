# layout v4 章节剧本契约

`04-screenplay/chapters/CH-*/chapter-screenplay.md` 必须包含：`适用底稿`、`进入状态`、`场景剧本`、`对白与来源`、`动作声明`、`离开状态`、`跨章交接`。

`SCENE-*` 块至少含目标、冲突、主动作、节拍、来源原子、开始状态和结束状态。全书场景 ID 唯一且有序，相邻状态精确一致；章节首尾匹配对应底稿。

`source_direct` 对白的 Markdown 文本必须等于内部原文锚点字符区间；旁白不能冒充直接对白。`approved_bridge` 对白引用已闭合桥接原子，不能新增事实、动机或关系。

`CLAIM-*` 块的动作数量固定为 1，主动作等于所属场景，beat/source atom 引用存在。内部索引不保存对白正文或动作谓词。

剧本中出现 camera、framing、lens、prompt、duration、aspect ratio、resolution、platform 或对应中文生产字段时拒绝。状态停在 `needs_review`，只允许一个 pending `screenplay` 决策。
