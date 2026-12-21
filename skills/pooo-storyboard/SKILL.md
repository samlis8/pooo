---
name: pooo-storyboard
description: Plan creative storyboards or reconstruct source-video cuts with frame-based timing and beat coverage.
---

# Storyboard

Read and follow [the shared output rules](../output.md) to choose the task folder and save results.

For external input, follow [the input rules](../external-input.md) to prepare the story and project context.

Read `$defs.storyboard`, `$defs.story` and `$defs.project` in ../../contracts/production.schema.json.

For creative work with Pooo JSON, prepare the reading copy below **before opening the original story or previous boards**. Do not infer a timing lock from "keep the story unchanged".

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

### Separate the inputs

The coordinator runs `python3 tools/prepare_storyboard.py STORY_JSON > working-story.json` in a fresh task folder before creation. Use `--keep-total` or repeated `--lock-beat ID` only for explicitly locked original values. Pass other user budgets explicitly. Give the creator only project.json, working-story.json, requested constraints, references, Skill, schema and tools. Keep the original, prior boards, reports and validation outputs out of the creative workspace. For pasted text remove nonbinding estimates before handoff. If already exposed, use a fresh context where available or disclose the exposure. Do not infer a lock from preserved plot.

Set mode to creative. Do not target a count, average length or timing difference. Keep story IDs, actions, order, speakers and words intact. Honor explicit budgets or report an infeasible constraint. Read [the rehearsal and review procedure](review.md) and [the editing checks](edit.md) for all creative work. A draft and an independent editorial pass have different roles. Where authorized and available, delegate the latter to a fresh context without the creator's conversation. Never claim independence for self-review.

- Design the edit **before** assigning beat IDs or seconds. In notes.md sketch what the viewer must see, then mark cuts by changes of attention. Compare two playable arrangements of the busiest passage, including actual proposed joins. Map the selected shots back to beats last. A beat boundary alone is never a reason to cut. If every beat became one shot, reassemble without the labels and justify each remaining join or revise.
- Keep a continuous gesture together while the same subject and result stay legible. When precision contact, a change of support, a transformation and another subject's reaction would compete, isolate their decisive images. Cut on the established result or match into the next movement. Split the shot when the next event needs a different point of attention that the current view cannot serve. Keep continuous staging only with a concrete readable path of attention. Merge redundant setup or reaction shots. Carry dialogue across cuts as useful. Never add a pause just because there is a cut.
- Rehearse commands and replies in both directions per edit.md. Budget speech and simultaneous action once. Rehearse a physically playable version at story pace before tightening. A cut changes attention, never the time a body or viewer needs.
- For a requested generation handoff, apply [job limits](../pooo-generation/SKILL.md#plan-jobs) here. Split long continuous action at a readable milestone (e.g. contact before release), giving each part a shot ID and the same beat ID where appropriate. Mark a seamless join in the states for direction. Rebalance around the milestone to avoid a short remainder. Keep the target and sync affected budgets. Never split verified source ranges to satisfy a model.

### Design and challenge the edit

- Follow what the viewer needs to notice. Distinguish anticipation, physical contact, visible result and the response that changes a decision. Hold or cut on the decisive change. A reaction can be silent, shared with a continuing line, or deliberately withheld. Identify visual callbacks that need matching positions. Avoid illustrating every clause.
- Preserve causal evidence and the consequence. Make omitted steps clear at the join. A shot need not equal a generation job.
- Check each exit against the next entry, including returns after intervening shots. Track posture, movement, holder, count, distinct copies, damage, and real vs represented subjects where relevant. Make the first frame show what already holds, the action describe what changes during the interval and the last frame show the result. Do not replay a completed action. Reconcile essential props with project and beat IDs. Report missing registrations by shot with a proposed upstream change. Keep necessary visible details in prose without inventing production IDs.
- For the fastest chain, sketch a beat-by-beat physical rehearsal in notes.md, with separate move times for successive contacts, changes and readable outcomes. Re-time after splitting. Show how an actor responds to the meaningful part of a cue and what motivates any added prop handling. Apply the performance checks in edit.md before freezing.
- Freeze one playable draft. Withhold the timing plan until the editor has frozen first.md and reading.json. Test shorter edits as well as extensions. Verify who physically controls each item and which results must be complete before speech. After editorial decisions are frozen, the coordinator alone repeats validation using the original without `--working`, comparing the timed copy with the original except for proposed seconds. Report differences and point to the paired timing proposal. Do not rewrite approved inputs. Leave extract timing untouched.

## Both modes

1. Work scene by scene. Assign stable shot IDs and reference covered beat IDs in order. A beat may span consecutive shots.
2. Specify visible action, purpose, start/end state and start/end keyframe descriptions. Reference visible props from the covered beats. Add `image_uri` only for an actual supplied image.
3. Apply [reference decisions](../external-input.md#reference-decisions-also-for-existing-pooo-assets) when assets exist. Leave camera and lighting decisions to direction. Keep editorial shots independent of generation jobs.

Return a JSON object matching `$defs.storyboard`.
