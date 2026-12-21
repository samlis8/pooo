---
name: pooo-storyboard
description: Plan creative storyboards or reconstruct source-video cuts with frame-based timing and beat coverage.
---

# Storyboard

Follow [the common workflow](../workflow.md) for project, story and storyboard. Keep shot and beat IDs linked in order. Give each shot a purpose, action, start/end states and start/end keyframes. Use actual supplied image URIs only. Keep essential props registered in project, beat and shot. A beat can span shots. A shot need not equal a generation job.

## Choose a mode

- Default to `creative`, including when the story was extracted from a video. Use `extract` only when the user explicitly specifies `extract` mode.
- If extraction is requested without access to the video, request the file. Do not invent cut times. If only a transcript is available, explain that precise cuts cannot be recovered.

## Extract

1. Inspect the source video. From the project root, run `python3 tools/inspect_video.py VIDEO` when FFmpeg and FFprobe are available. This provides frame-rate metadata and candidate cuts for constant-frame-rate video. It can miss cuts or flag camera motion. Variable-frame-rate input is rejected by this helper.
2. Review frames on both sides of each candidate and inspect intervals for missed cuts. Check dissolves and other transitions separately. Mark each boundary `confirmed` only after checking the source frames. Use `candidate` or `uncertain` for unverified boundaries and `unknown` for an unknown transition.
3. Set `mode` to `extract` and copy the verified source metadata into `source_video`. Use zero-based `source_range.start_frame` and exclusive `end_frame` on each shot. Cover the source from frame 0 to `total_frames` without gaps or overlaps. For a dissolve, document the chosen boundary and keep it unconfirmed if ambiguous. The first `transition_in` is `start`; later values are `cut`, `dissolve`, `other` or `unknown`.
4. Set each duration to `(end_frame - start_frame) * fps_den / fps_num`. Preserve observed actions and order. Align story beat budgets to these durations if the earlier extraction was approximate. Do not impose a preferred shot length.
5. For a complete bundle run `python3 tools/validate.py output.json --require-confirmed`. This checks timing and confirmation flags. It cannot verify visual judgments.

## Creative

Before reading an existing story's nonbinding estimates or previous boards, run `python3 tools/prepare_storyboard.py STORY_JSON > working-story.json`. Add --keep-total or repeated --lock-beat ID only for explicit locks. For external text ignore nonbinding estimates. Keeping the plot does not lock seconds. Preserve plot, sequence, speakers and exact words.

Design from shifts of attention. Follow a gesture while legible, cut for competing evidence or a meaningful reaction. Protect both tight chains and purposeful stillness. For a requested model handoff consider [job constraints](../pooo-generation/SKILL.md#plan-jobs) at readable milestones. Never split a locked edit for an adapter.

Use [the timing plan](review.md) to derive editorial-timeline.json and story-timed.json. Apply [the edit check](edit.md) once. Deliver storyboard.json with its paired timing proposal. Keep the original for comparison. Use that timed story downstream only within scope.

Finish file delivery through [the offline gate](../workflow.md#file-delivery) with `python3 tools/deliver.py storyboard DRAFT NEW_DIR` and applicable flags. Only a ready receipt permits handoff.
