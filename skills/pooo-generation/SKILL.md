---
name: pooo-generation
description: Prepare model-constrained video generation jobs, reference inputs and retry records from directed shots.
---

# Generation

Read and follow [the shared output rules](../output.md) to choose the task folder and save results.

For external input, follow [the input rules](../external-input.md) to prepare the directed shots and related context.

Read `$defs.generation`, `$defs.direction`, `$defs.storyboard`, `$defs.story` and `$defs.project` in ../../contracts/production.schema.json.

1. Establish a generation profile with supported modes, aspect ratios, maximum segment duration and single-shot or multi-shot capability. Use documented model limits when known; label an assumed profile as illustrative.
2. Plan jobs in editorial order. A single-shot profile permits one shot per job. A multi-shot profile may group consecutive shots within the limit. If a shot exceeds the limit, return to storyboard for a split.
3. Build self-contained prompts from action, scene, character and prop descriptions, direction, continuity and keyframes. For multi-shot jobs include ordered actions and cut times. Keep editing and sound instructions available for post-production.
4. Use image-to-video only with supplied reference image locations. Use reference images registered in project assets or keyframes. For image-to-video, set `image_role` to `first_frame`, `first_last_frame`, or `reference_image` according to the intended use. Do not invent asset paths. For text-to-video, leave reference images empty.
5. Assign stable job IDs. Initially set attempts to an empty array. Record actual failures with a numbered failed attempt and error; record success with an output URI. Retry the affected job with the next attempt number and revised prompt or references as needed. A success must be the last attempt.

Return `$defs.generation`. Use `tools/adapters.py` to preview official MiniMax H3 and Seedance request parameters. Replan unsupported durations before submitting. This skill prepares and records jobs. Provider submission, polling, media inspection and editing require external tools and authorization for generation costs. Do not report unexecuted jobs as generated videos.
