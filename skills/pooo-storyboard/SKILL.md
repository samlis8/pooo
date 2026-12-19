---
name: pooo-storyboard
description: Plan timed visual shots, keyframes and beat coverage from a structured short-drama story.
---

# Storyboard

Read `$defs.storyboard`, `$defs.story` and `$defs.project` in ../../contracts/production.schema.json.

1. Work scene by scene. Decide what the audience should learn or feel in each shot and assign a stable shot ID.
2. Reference the covered beat IDs in order. Cover every beat; a beat may span consecutive shots. Keep shots within one scene.
3. Specify the visible action, purpose, start and end state, and start/end keyframe descriptions. Reference visible props with `prop_ids` from the covered beats. Keep character positions and action handoffs consistent with the scene. Add `image_uri` to a keyframe only when an actual image location is supplied.
4. Budget shot durations to match each scene's beat budget. Split complicated actions when needed and preserve meaningful pauses.
5. Leave camera and lighting decisions to direction. Keep editorial shots independent of generation jobs; generation can group shots when a model supports it.

Return a JSON object matching `$defs.storyboard`.
