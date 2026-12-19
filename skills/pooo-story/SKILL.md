---
name: pooo-story
description: Develop a structured short-drama story from a brief or extract observable story beats from a reference video.
---

# Story

Read `$defs.project` and `$defs.story` in ../../contracts/production.schema.json.

## Create

1. Establish the target duration, central conflict, character motivations, stakes and changes. Choose a clear opening, escalation and payoff or deliberate cliffhanger.
2. Divide the story into scenes with a dramatic objective. Assign stable IDs and use registered character and location IDs. Propose project assets separately when needed.
3. Write ordered, observable action beats and reference registered props with `prop_ids`. Put spoken lines in dialogue with speaker, tone and estimated delivery seconds. Budget pauses and actions as well as speech. Beat durations must sum to the target.
4. Keep each beat feasible to show. Revisit the story if the duration budget cannot fit the intended action.

## Extract

Inspect the supplied video with available video-capable tools. Record observable beats and dialogue, and attach each beat's source time span and evidence when directly observed. Separate interpretation from observation in the response. If inspection is unavailable, request a transcript or scene descriptions and do not invent timecodes.

Return a story object and any proposed project context changes separately. Preserve existing IDs when revising.
