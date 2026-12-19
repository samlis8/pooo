---
name: pooo-story
description: Develop a structured short-drama story from a brief, extract observable beats from a video, or adapt supplied novel chapters for filming.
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

## Novel adaptation

1. Read the supplied chapters or excerpts and establish the requested scope and duration. If no text is available, request it. Default to `faithful` when adapting a novel. Use `adaptation` when the user explicitly permits changes to events, order or dialogue.
2. Identify the main conflict, character relationships and motivations, key events and relevant subplots. Preserve their causal links. In faithful mode retain the core events and outcomes. Compress description and externalize thoughts as playable actions or dialogue without introducing new events.
3. In adaptation mode, changes and new connective events are allowed within the user's brief. Keep changes traceable and report significant departures from the source.
4. Set `story.novel_source.mode` to the chosen mode. Include the title and source URI only when known. For each beat set `novel_ref.kind` to `source` for a directly supported event, `adapted` for a staged or changed event based on the text, or `original` for a newly invented event in adaptation mode. For source and adapted beats, give the chapter and inclusive, one-based paragraph range. Number nonempty paragraphs within each supplied chapter or excerpt, excluding chapter headings, and state the numbering convention. Original beats have no chapter or paragraph fields.
5. Use the same project assets, scenes, beats, dialogue and duration budgets as for other stories. Preserve existing IDs when revising. Flag missing context or uncertain interpretations and never invent source locations.

Return a story object and any proposed project context changes separately. Preserve existing IDs when revising.
