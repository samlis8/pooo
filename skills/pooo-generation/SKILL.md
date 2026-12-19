---
name: pooo-generation
description: Convert directed shots into provider-neutral video generation jobs.
---

# Generation

Read `$defs.generation`, `$defs.direction`, `$defs.storyboard` and `$defs.project` in ../../contracts/production.schema.json.

Produce one job per shot, in order. Combine the shot action, direction, character and location descriptions, and visual style into a self-contained prompt. Use the shot duration and project aspect ratio. For image-to-video, include the supplied reference image location and set `mode` to `image_to_video`. Otherwise use `text_to_video` and omit `reference_image`.

Return JSON matching `$defs.generation`. This skill prepares jobs. Execute them only if an appropriate provider tool is available and the user has authorized generation costs. Check provider limits before submission and report actual results separately.
