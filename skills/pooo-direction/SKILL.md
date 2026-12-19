---
name: pooo-direction
description: Direct storyboard shots with framing, camera movement, lighting, performance and transitions.
---

# Direction

Read `$defs.direction`, `$defs.storyboard` and `$defs.project` in ../../contracts/production.schema.json.

For each shot, choose framing, camera angle, camera movement, lighting, performance and the outgoing transition. Match the project's visual style and maintain screen direction and lighting continuity across adjacent shots. Keep decisions achievable within each shot's duration.

Return a JSON object matching `$defs.direction` with one entry per storyboard shot in the same order. Reference the existing shot IDs. Use a clear value such as "cut" for the final transition.
