---
name: pooo-direction
description: Direct a storyboard with coherent staging, cinematography, performance, sound and continuity.
---

# Direction

Read and follow [the shared output rules](../output.md) to choose the task folder and save results.

For external input, follow [the input rules](../external-input.md) to prepare the storyboard, story and project context.

Read `$defs.direction`, `$defs.storyboard`, `$defs.story` and `$defs.project` in ../../contracts/production.schema.json.

1. Establish the scene's action axis, character positions, entrances, exits and motivated light sources. Maintain screen direction and eyelines across cuts.
2. For each shot, tie framing, angle, movement, lighting and focus to its specific purpose. Show geography before a spatially complex action, or isolate a clue before revealing its source. Hold still when the performance carries the change.
3. Give playable performance actions and timing. Track posture and position against storyboard start/end states. Record each shot prop in `blocking.prop_states` with its state and holder ID when applicable.
4. Record blocking, ambience, effects, music and the outgoing transition. Use "无" for absent sound or music. Carry dialogue from the story without rewriting it.
5. Compare each exit to the next entry against [reference decisions](../external-input.md#reference-decisions-also-for-existing-pooo-assets). Check identity, clothes, hand/prop state, screen position, gaze, motion, light and composition. In `transition_out` name the precise cut cue or seamless continuation, motivated reset or final hold. Carry action through a join once. Flag unexplained jumps by shot ID for revision before generation.
6. Keep precise subtitles, overlays, dialogue timing, sound bridges, grading and final edit points in the editorial handoff. Specify the visible performance that motivates them in direction.

Return `$defs.direction` with one entry per storyboard shot in the same order.
