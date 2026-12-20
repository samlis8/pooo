---
name: pooo-direction
description: Direct a storyboard with coherent staging, cinematography, performance, sound and continuity.
---

# Direction

Read and follow [the shared output rules](../output.md) to choose the task folder and save results.

For external input, follow [the input rules](../external-input.md) to prepare the storyboard, story and project context.

Read `$defs.direction`, `$defs.storyboard`, `$defs.story` and `$defs.project` in ../../contracts/production.schema.json.

1. Establish the scene's action axis, character positions, entrances, exits and motivated light sources. Maintain screen direction and eyelines across cuts.
2. For each shot, state its narrative intent, framing, camera angle and movement, lighting and focus. Use movement only when it serves the beat.
3. Give playable performance actions and timing. Track posture and position against storyboard start/end states. Record each shot prop in `blocking.prop_states` with its state and holder ID when applicable.
4. Record blocking, ambience, effects, music and the outgoing transition. Use "无" for absent sound or music. Carry dialogue from the story without rewriting it.
5. Check adjacent shots for mismatched positions, lighting and actions. Flag changes that require a storyboard revision.

Return `$defs.direction` with one entry per storyboard shot in the same order.
