# Dreamina prompt-corpus handoff requirements

- This repository prepares approved layout v4 `SHOT-*` prompts and reference-role maps for external submission to Dreamina AI; the ebook-adaptation Skill workflow must not generate videos.
- Do not log in to Dreamina, invoke `dreamina`, submit or query generation tasks, download results, or write generated video/audio media from any ebook-adaptation Step.
- Every Step 6 shot must include explicit Dreamina reference-asset responsibilities, a mode suggestion, continuity type, predecessor basis, submission-ready natural-language prompt, next-shot handoff anchor, and completed/reserved beat exclusions.
- Same-scene successor prompts must inherit the predecessor's end state, screen direction, prop state, open motion, camera phase, lighting phase, and sound phase. Before external submission, replace planned continuity with the accepted predecessor clip or final frame's observed state.
- Scene boundaries must use a motivated editorial cut and canonical references; never promise seamless continuity across an unobserved or cross-scene boundary.
- Treat the approved project ratio, resolution, model, duration, and audio settings as handoff targets only. Tell the external executor to verify them with `dreamina <subcommand> -h` before generation.
- Never inherit LibTV-specific `480p` assumptions. Preserve the user-approved production target in the handoff package.
