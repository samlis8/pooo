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

First read the project and the output of `python3 tools/prepare_storyboard.py STORY_JSON` (or a provided working-story.json). Use `--keep-total` only for an explicitly locked original total, `--lock-beat ID` for each explicitly locked beat. Honor other user-specified budgets separately. The reading copy strips estimates, preserves speech and is never a production input. For pasted text set aside nonbinding estimates in the same way. Use the original story for validation after editing.

Set `mode` to `creative`. Plan shot lengths, cuts and total runtime around narrative rhythm. By default, let the total emerge from the redesigned shots. A source video's runtime and the story's existing estimated budget are references, not fixed limits.

If the user explicitly requests a total duration or a range, honor it. If the user explicitly asks to preserve the source runtime, use that budget. Explain a material tradeoff if the requested duration cannot fit the story.

When runtime changes, report the new total and propose updated beat durations and `story.target_duration_seconds`. When maintaining a complete bundle, update those budgets alongside the storyboard so scene and total durations agree. Preserve beat IDs and story content. Do not claim source-frame accuracy.

- Describe what the opening lets the viewer notice or anticipate. Choose cuts where attention, knowledge or emotion changes. A reveal may hold on a reaction, a demonstration may cut on each visible result. Merge shots that add nothing. Budget speech and pauses before testing the total.
- For a requested generation handoff, apply [job limits](../pooo-generation/SKILL.md#plan-jobs) here. Split long continuous action at a readable milestone (e.g. contact before release), giving each part a shot ID and the same beat ID where appropriate. Mark a seamless join in the states for direction. Rebalance around the milestone to avoid a short remainder. Keep the target and sync affected budgets. Never split verified source ranges to satisfy a model.

### Design and challenge the edit

- Separate locks on story content, spoken words, total duration, individual beats and source timing. Preserving plot does not lock an estimated runtime. Keep the source untouched. Read actions and line budgets first, estimate shots independently, then compare with the original. Do not aim for a preset count, mean length or percentage change. Keep an existing duration if the performance fits.
- Follow what the viewer needs to notice. Distinguish anticipation, physical contact, visible result and the response that changes a decision. Hold or cut on the decisive change. A reaction can be silent, shared with a continuing line, or deliberately withheld. Identify visual callbacks that need matching positions. Avoid illustrating every clause.
- Rehearse dependencies in order. Time simultaneous behavior once. When independent subjects, precision contact, transformation or interacting layers compete for attention, compare a continuous take with a split at a visible result or a motivated omission. Preserve causal evidence and the consequence. Make omitted steps clear at the join. A shot need not equal a generation job.
- Check each exit against the next entry, including returns after intervening shots. Track posture, movement, holder, count, distinct copies, damage, and real vs represented subjects where relevant. Make the first frame show what already holds, the action describe what changes during the interval and the last frame show the result. Do not replay a completed action. Reconcile essential props with project and beat IDs. Report missing registrations by shot with a proposed upstream change. Keep necessary visible details in prose without inventing production IDs.
- Before assigning seconds, list the visible discoveries, contacts and changes of control for the hardest passage in scratch/review.md. Mark the cut or deliberate hold for each. If attention must move between different subjects or planes to see successive results, separate those results unless their relation stays readable together. Never assume a beat is one shot. Time each visible operation, parallel speech and reaction before totaling. For transfers or destruction follow the exact object or surviving part through its next use. List essential unregistered items with shot IDs or explicitly record none found.
- Before delivering any creative board, run the [independent readback and repair loop](review.md). Read the draft as an editor without trusting the plan or earlier self-review. Check every shot and line, repair conflicts yourself within the approved story, then recheck the entire edit. A timing-only pass is a draft. Keep the audit outside production JSON. Do not retime extract mode.

## Both modes

1. Work scene by scene. Assign stable shot IDs and reference covered beat IDs in order. A beat may span consecutive shots.
2. Specify visible action, purpose, start/end state and start/end keyframe descriptions. Reference visible props from the covered beats. Add `image_uri` only for an actual supplied image.
3. Apply [reference decisions](../external-input.md#reference-decisions-also-for-existing-pooo-assets) when assets exist. Leave camera and lighting decisions to direction. Keep editorial shots independent of generation jobs.

Return a JSON object matching `$defs.storyboard`.
