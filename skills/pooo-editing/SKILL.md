---
name: pooo-editing
description: Assemble selected native audiovisual clips into an MP4 with optional subtitle track, inspect quality and revise a cut. 用于短剧剪辑、字幕、成片质检、重拍选片与导出。
---

# Edit a short drama

Follow [local output rules](../output.md). Work from the project root with FFmpeg and FFprobe. Keep original audio, source files and previous versions. No network calls or paid generation from this Skill.

1. For a ready generation directory use `python3 tools/video_edit.py --generation GEN NEW_CUT`. Order comes from generation.jobs. If there is only one take it is selected for a review cut. After a retake choose the take explicitly. edit-check.json records every selected path and hash, and marks editorial review pending. For a different approved take or external replacement, add `--selection selection.json`, e.g. `{"J02":2,"J04":"/absolute/path/clip.mp4"}`. Review choices before export. Never silently substitute another take. A job spanning shots stays together.
2. For standalone local footage use `python3 tools/video_edit.py --plan edit-plan.json NEW_CUT`. Inspect each clip with FFprobe. Build an ordered plan like `{"aspect_ratio":"9:16","clips":[{"id":"one","path":"/absolute/path/a.mp4","seconds":5,"dialogue":[{"start":1,"end":2,"text":"回家。"}]}]}`. Cue times are local to the selected segment in seconds. Use the supplied transcript or verified spoken words. Omit dialogue if unavailable and disclose that captions are missing.
3. Read edit-check.json, verify selected sources and durations, and open final.mp4. A nonempty script produces captions.srt and selectable MP4 subtitles. Subtitle times are planned, not measured speech. Review exact words, timing, identity, lip sync, visual continuity, intentional black or silence and every transition before calling a cut final. If direct playback is unavailable report that limit.

## Review and revise

Read quality.json for source and final time ranges in absolute seconds. Black intervals of at least 0.25 s and near-silence of at least 0.75 s are candidates for review. Silence detected for at least 0.3 s covering at least 60% of a planned line is flagged separately. Mechanical checks cannot confirm the words. Pair the findings with edit-check.json and inspect the actual media. Resolve relevant findings before presenting a release cut.

Use a new output directory for every revision. A standalone clip may include trim_start in seconds when the source contains that much extra head material. The planned seconds and cues refer to the retained portion. Use --normalize for requested whole-program loudness adjustment (target −16 LUFS, true peak −1.5 dB). Compare by ear. Do not dub, speed up or pad a missing line. For a retake return only the affected job IDs to [video execution](../pooo-generation/execution.md), then explicitly select the new take. Retain the old cut.
