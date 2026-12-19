---
name: pooo-storyboard
description: Break a structured video story into ordered, timed shots for production.
---

# Storyboard

Read `$defs.storyboard`, `$defs.story` and `$defs.project` in ../../contracts/production.schema.json.

1. Split each scene into shots with one clear visual action per shot.
2. Assign stable shot IDs and reference the source scene ID.
3. Estimate positive durations using the requested total length when supplied. If the length cannot fit the action, explain the tradeoff.
4. Preserve story order and character and location continuity.

Return a JSON object matching `$defs.storyboard`. Leave camera and lighting decisions to the direction skill.
