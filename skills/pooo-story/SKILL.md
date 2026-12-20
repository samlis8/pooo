---
name: pooo-story
description: Develop a short-drama story from a brief, extract observed events from a video, or adapt supplied novel text into filmable scenes and beats.
---

# Story

Read and follow [the shared output rules](../output.md) to choose the task folder and save results.

For external story material, follow [the input rules](../external-input.md) before working on the story.

Read `$defs.project` and `$defs.story` in ../../contracts/production.schema.json. Return a story object and any proposed project context changes separately. Preserve existing IDs when revising.

## Editorial approach

1. Establish the requested scope, audience or format, duration and fidelity. Use the supplied material and explicit constraints. When duration is unspecified, choose a workable estimate from the events and dialogue, and briefly explain the choice. Do not assign a fixed length to every chapter or brief.
2. Identify whose experience drives the passage, what they want, what changes or blocks them, and what the audience needs to understand. Find the causal chain and a compelling opening and stopping point within the permitted order. A quiet scene may earn its place through character or atmosphere.
3. Select beats by their narrative contribution. Merge repeated descriptions or reactions to the same event unless the repetition changes its meaning. Keep causes, consequences and essential character or world details. Group beats into scenes by place, time and dramatic purpose; a paragraph or camera cut does not automatically create a scene.
4. Write observable actions and playable dialogue. Turn important internal thoughts into motivated behavior or dialogue where supported. Use narration sparingly when essential information cannot be conveyed clearly through action. Register recurring characters, locations and props in project context.
5. Budget time for speech, actions, reactions and pauses. Read lines at a natural pace and leave time for the action. Dialogue durations must fit within each beat, and beat durations must sum to `story.target_duration_seconds`. If the requested length cannot contain everything, prioritize the central story and explain what would be omitted or need more time. Recheck continuity, speaker IDs and prop references.

## Create from a brief

- Develop a concrete objective, obstacle and consequence from the user's premise. Build scenes in causal order, with a meaningful change in each scene.
- Give the ending a payoff or a deliberate open question suited to the brief. Add only the worldbuilding and characters needed for the story. State material assumptions when the brief leaves them open.

## Extract from video

- Inspect the actual video with available video-capable tools. Follow the observed event order, distinguish visible or audible evidence from interpretation, and group shots that serve the same story beat.
- Use `beat.source` for directly observed time spans and a short evidence description. Use only timestamps supported by inspection. Label approximate bounds in the evidence; omit the field when bounds cannot be established. Mark unclear speech, identities or motivations as uncertain in the response. Transcribe only intelligible dialogue.
- For faithful extraction, retain the relevant events and their order across the requested scope. Do not invent missing actions or dialogue. If the user requests a shorter adaptation, state which events were combined or omitted and keep source times tied to the original video. Planned story durations are estimates unless measured.
- If the video cannot be inspected, request an accessible file, transcript or scene description. Explain that a transcript alone cannot establish visual events or exact timecodes.

## Adapt a novel

- Read the supplied text and identify the central events, relationships and outcomes for the requested scope. For long material, work chapter by chapter when useful and carry forward established IDs and unresolved threads. Request missing text when it is necessary to establish the plot.
- Default to `faithful`. Compress description and combine repeated mentions while preserving core events and causality. Externalize important thoughts without inventing new events. Use `adaptation` when the user permits changes to events or order, or added connective material. Report significant departures.
- Set `story.novel_source.mode` to the chosen mode. Include title and URI only when known. For each beat, set `novel_ref.kind` to `source` for a directly supported event, `adapted` for a staged or changed event based on the text, or `original` for a newly invented event in adaptation mode.
- For source and adapted beats, record the chapter and inclusive, one-based paragraph range. Number nonempty paragraphs within each supplied chapter or excerpt, excluding headings, and state the convention. Original beats have no chapter or paragraph fields. Never invent source locations.

## Final review

- Verify that the story fits the user's scope and that major turns have a clear cause. Trace the conflict and character stakes to the selected events. Check for duplicate events, excessive exposition and unsupported claims about motives or outcomes.
- Confirm the requested duration, or label the chosen duration as an estimate. Keep story decisions at the event level for the next storyboard stage. Briefly report material omissions, uncertainties or adaptation choices when relevant.
