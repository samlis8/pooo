---
name: pooo-direction
description: Direct a storyboard with staging, camera, performance, sound, independent continuity review and a production feasibility handoff.
---

# Direction

Follow [the shared workflow](../workflow.md). Use the selected project, matching timed story, storyboard and optional editorial-timeline.json. Preserve shot order, endpoints, action, dialogue, duration and asset IDs. For external boards distinguish estimates from observed timing.

## Stage the scene

Run `python3 tools/review_direction.py INPUT --facts` on the selected input directory. Read the computed boundaries, actions, control history and cues alongside the project, script and references. Without a timeline use the actual script and board, never infer an exact cue from missing data. Treat last recorded control as evidence, not proof of what is visible.

Map actor positions, working hands, axis, eyelines, screen direction and motivated light. Choose what must read first and what changes the meaning. Give each shot a playable performance, framing, lens position, movement, focus, lighting and exit. Keep gestures readable at the intended size. Use a hold or a reframing when it helps the viewer notice something. Preserve purposeful silence and sound bridges.

## Handoff

Return direction.json in schema order and [handoff.json](review.md). Use one prop state per listed ID, holder_id only for unambiguous exit control. Keep timing in the source timeline. Use natural instructions, including precise timing where useful. Let post handle exact edits, text, layers and mix. Do not create jobs at this stage.

Apply [the editorial check](review.md) once. Run `python3 tools/review_direction.py INPUT PAIR --facts` where PAIR contains both outputs. Inspect blocks even on exit zero. The tool checks structure and declared data. It cannot certify the meaning of a performance. Older audit flags are for replaying archived reviews only.

Finish file delivery through [the offline gate](../workflow.md#file-delivery) with `python3 tools/deliver.py direction DRAFT NEW_DIR` and applicable flags. Only a ready receipt permits handoff.

When continuing toward video, hand the ready directory to [asset planning](../pooo-assets/SKILL.md#plan-and-confirm) before generation. Stop at direction for direction-only requests.
