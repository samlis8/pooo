---
name: pooo-storyboard
description: Plan creative storyboards or reconstruct source-video cuts with frame-based timing and beat coverage.
---

# Storyboard

Follow [the common workflow](../workflow.md) for project, story and storyboard. Keep shot and beat IDs linked in order. Give each shot a purpose, action, start/end states and start/end keyframes. Use actual supplied image URIs only. Keep essential props registered in project, beat and shot. A beat can span shots. A shot need not equal a generation job.

## Choose a mode

- Default to `creative`, including “continue with storyboards” after a story extraction. Use `extract` for an explicit request to reconstruct the original video's shots and cuts (e.g. “按原片逐镜还原”). The user need not know the flag name. Never switch modes just to skip style confirmation.
- If extraction is requested without access to the video, request the file. Do not invent cut times. If only a transcript is available, explain that precise cuts cannot be recovered.

## Extract

Preserve the observed look. No new style choice is needed for source reconstruction. Use the original story input, not a pending creative proposal. Do not run creative preparation or mark the observed look as user-approved.

1. Inspect the source video. From the project root, run `python3 tools/inspect_video.py VIDEO` when FFmpeg and FFprobe are available. This provides frame-rate metadata and candidate cuts for constant-frame-rate video. It can miss cuts or flag camera motion. Variable-frame-rate input is rejected by this helper.
2. Review frames on both sides of each candidate and inspect intervals for missed cuts. Check dissolves and other transitions separately. Mark each boundary `confirmed` only after checking the source frames. Use `candidate` or `uncertain` for unverified boundaries and `unknown` for an unknown transition.
3. Set `mode` to `extract` and copy the verified source metadata into `source_video`. Use zero-based `source_range.start_frame` and exclusive `end_frame` on each shot. Cover the source from frame 0 to `total_frames` without gaps or overlaps. For a dissolve, document the chosen boundary and keep it unconfirmed if ambiguous. The first `transition_in` is `start`; later values are `cut`, `dissolve`, `other` or `unknown`.
4. Set each duration to `(end_frame - start_frame) * fps_den / fps_num`. Preserve observed actions and order. Align story beat budgets to these durations if the earlier extraction was approximate. Do not impose a preferred shot length.
5. For a complete bundle run `python3 tools/validate.py output.json --require-confirmed`. This checks timing and confirmation flags. It cannot verify visual judgments.

## Creative

Check the style **before planning any shots**, including chat-only work, external scripts and previously extracted stories.

1. Reuse a matching confirmed `visual-style.json` or the user's explicit choice for this production. A source description, a ready story, or permission to continue alone does not establish approval.
2. If undecided, recommend one concrete look grounded in the story. For video sources also offer to keep the original look. Ask the user to choose or specify another style and **stop before drafting**. Never pick on their behalf.
3. For file delivery follow [story style confirmation](../pooo-story/SKILL.md#confirm-the-visual-style). Keep the original extraction unchanged. Use a fresh story draft with the same story, IDs, source spans and dialogue. Change only `project.visual_style` if needed. Use `--style specified` for an explicit choice including “沿用原片画风”, or `--style recommend` and then `--style confirm` for an accepted recommendation. Use the new ready story for both preparation and delivery. If the original look is unknown, inspect the video or request the missing reference.

After confirmation run `python3 tools/prepare_storyboard.py READY_STORY/story.json > working-story.json` before reviewing nonbinding estimates or previous boards. Stop if preparation fails. Add --keep-total or repeated --lock-beat ID only for explicit locks. For external text ignore nonbinding estimates. Keeping the plot does not lock seconds. Preserve plot, sequence, speakers and exact words.

Design from shifts of attention. Follow a gesture while legible, cut for competing evidence or a meaningful reaction. Protect both tight chains and purposeful stillness. For a requested model handoff consider [job constraints](../pooo-generation/SKILL.md#plan-jobs) at readable milestones. Never split a locked edit for an adapter.

Use [the timing plan](review.md) to derive editorial-timeline.json and story-timed.json. Apply [the edit check](edit.md) once. Deliver storyboard.json with its paired timing proposal. Keep the original for comparison. Use that timed story downstream only within scope.

Finish file delivery through [the offline gate](../workflow.md#file-delivery) with `python3 tools/deliver.py storyboard DRAFT NEW_DIR` and applicable flags. Only a ready receipt permits handoff.
