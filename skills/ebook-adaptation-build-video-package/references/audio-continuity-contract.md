# layout v4 声音连续性合同

声音流水线属于 Step 6 镜头设计，不生成音频文件。每个含旁白或对白的镜头必须同时提供 `voice_profiles` 与 `speech_cues`，并把同一信息完整展开到所属 `chapter-storyboard.md` 的 `SHOT-*` 块及章节级 `声音与对白`。

## 音色锁定

每位发声者（包括旁白）使用全项目唯一且稳定的 `speaker_id`。对应 profile 必须含：

- `profile_id`：全项目稳定 ID；
- `voice_source_id`：实际 TTS 音色、获授权声音参考或配音演员配置的稳定 ID；
- `timbre`：可执行的音色特征描述；
- `speed_ratio`：基准语速倍率，必须在 `0.85` 到 `1.10` 之间。

同一 `speaker_id` 跨章节、跨镜头必须逐字段复用同一 profile。情绪只写入 cue 的 `delivery`，不得临时更换 voice source、基准语速或音色身份。未锁定 profile 时不得提交镜头。

## 发声时序

每条 `speech_cue` 必须含 `cue_id`、`kind`、`speaker_id`、`voice_profile_id`、`start_seconds`、`end_seconds`、`text` 与 `delivery`。对白 cue 还必须含 `dialogue_block_id`；`kind` 只能为 `narration` 或 `dialogue`。

- 所有语音 cue 不得重叠；按开始时间排序。
- 旁白与人物对白相互切换时，前一条结束到后一条开始至少间隔 `0.40` 秒，默认目标为 `0.50` 秒；情绪转折可放宽到 `0.60–1.00` 秒。
- 普通人物对白之间应保留自然换气和接话空间，不以压缩空隙制造赶时间感。
- cue 必须落在镜头时长内。若中性、清楚的语速无法容纳文本，优先拆分台词、拆镜头或延长镜头；不得把 `speed_ratio` 调出硬边界。
- 旁白不得与对白叠加，也不得在对白尾音未结束时快速接入。音乐与环境音必须给人声让位，不能掩盖语义。

## 镜头声音对象

```json
{
  "voice_profiles": {
    "NARRATOR": {
      "profile_id": "VOICE-NARRATOR-01",
      "voice_source_id": "tts-or-reference-stable-id",
      "timbre": "温和、清晰、克制",
      "speed_ratio": 0.96
    }
  },
  "speech_cues": [
    {
      "cue_id": "CUE-0001",
      "kind": "narration",
      "speaker_id": "NARRATOR",
      "voice_profile_id": "VOICE-NARRATOR-01",
      "start_seconds": 0.5,
      "end_seconds": 3.2,
      "text": "……",
      "delivery": "平静陈述"
    }
  ]
}
```

对白 cue 增加 `dialogue_block_id`，并与镜头引用的对白块精确覆盖。旁白存在时至少有一条 narration cue；无任何旁白或对白的静默镜头可以使用空 profile 和空 cue。
