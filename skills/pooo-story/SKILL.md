---
name: pooo-story
description: Create a structured video story from a natural-language brief, or extract one from an available reference video.
---

# Story

Read the project context and the story definition in ../../contracts/production.schema.json.

## Create

Turn the user's brief into a title, logline and ordered scenes. Assign stable scene IDs. Use the project's character and location IDs. If the brief requires new entities, propose their descriptions in the project context and keep references consistent.

## Extract

Inspect the provided video using available video-capable tools. Describe observable events in order. Mark uncertain interpretations in the response outside the story artifact. If the video cannot be inspected, explain the limitation and request a transcript or scene descriptions. Do not invent observations.

## Output

Return a JSON object matching `$defs.story` and any proposed project context changes separately. Preserve existing IDs when revising a scene. Ask for missing information only when it materially changes the story.
