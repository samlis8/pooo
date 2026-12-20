---
name: pooo-story
description: Write or revise the story for a short drama (AI 短剧、小说改编、短视频剧情) from a brief or novel, or extract observed events from a video. Covers story and project context through filmable beats.
---

# Story

Read and follow [the shared output rules](../output.md) to choose the task folder and save results.

For external story material, follow [the input rules](../external-input.md) before working on the story.

Read `$defs.project` and `$defs.story` in ../../contracts/production.schema.json. Keep story and project context separate. Preserve existing IDs when revising. Honor explicit presentation limits throughout: for story-only prose or JSON-only requests, omit extra commentary and show only the requested content.

## Editorial approach

Establish scope and fidelity using the relevant mode below. Respect the intended audience, platform, aspect ratio, runtime and episode boundaries. If unspecified, state a provisional viewing format and why it suits the material. Ask only for a missing decision that blocks useful work. For faithful extraction, observation and coverage take precedence over creative editing.

1. **Find the story.** Identify whose experience draws us in, who acts, what they want and what they risk. Follow the pressure or discovery through a choice and its consequences where supported. When focus changes, connect the characters through a shared need, relationship or action. Record supported changes in `character_arcs` without inventing motives for a static character.
2. **Choose the opening and ending together.** Compare plausible openings within the permitted order. Look for a distinctive action, image, contradiction or relationship that gives a new viewer a reason to stay before lengthy explanation. In a feed, make the premise legible quickly. A quiet drama can build anticipation through a small gesture. Pay off the opening or deliberately change its meaning. For a serial, let a specific unresolved consequence invite the next episode. Avoid arbitrary cliffhangers.
3. **Select before timing.** Weigh source details for causal, visual and emotional value. Keep distinctive world details that make the stakes visible. Group scenes by place, time and purpose. At each turn, ask what the viewer now understands, feels or expects. Merge repeated information and compress detours that interrupt an urgent question. Protect pauses that let a reveal or reaction land.
4. **Write for performance.** Give each beat an observable change. Let speakers pursue something in their own voices. Cut lines that explain visible action or restate another speaker. Use narration only for essential information the action cannot carry. For difficult crowds, transformations or simultaneous interactions, isolate the decisive action and readable reaction while preserving scale and outcome. Register recurring characters, locations and props.
5. **Build the timeline from actions.** Separate turns that need their own reaction or decision. Start a new scene when the action moves to a different location. For each beat, estimate natural delivery with speaker changes, then add only actions and pauses that cannot overlap it. Account for silent time with a specific performance, discovery or emotional purpose. Shorten crowded exchanges before accelerating delivery. Sum the beats for runtime unless the user fixed it. If it cannot fit, explain the necessary omission or time tradeoff. Never impose a universal hook deadline, dialogue ratio, beat count or episode length.

## Create from a brief

- Develop the premise into a causal sequence. Add only the worldbuilding and characters needed for this story. State material assumptions when the brief leaves them open.

## Extract from video

- Inspect the actual video with available video-capable tools. Follow the observed event order, distinguish visible or audible evidence from interpretation, and group shots that serve the same story beat.
- Use `beat.source` for directly observed time spans and a short evidence description. Use only timestamps supported by inspection. Label approximate bounds in the evidence; omit the field when bounds cannot be established. Mark unclear speech, identities or motivations as uncertain in the response. Transcribe only intelligible dialogue.
- For faithful extraction, retain the relevant events and their order across the requested scope. Do not invent missing actions or dialogue. If the user requests a shorter adaptation, state which events were combined or omitted and keep source times tied to the original video. Planned story durations are estimates unless measured.
- If the video cannot be inspected, request an accessible file, transcript or scene description. Explain that a transcript alone cannot establish visual events or exact timecodes.

## Adapt a novel

- Read the supplied text and identify the central events, relationships and outcomes for the requested scope. For long material, work chapter by chapter when useful and carry forward established IDs and unresolved threads. Request missing text when it is necessary to establish the plot.
- Default to `faithful`. Preserve core events, order, causality and outcomes. Tighten dialogue, select details and externalize supported thoughts without adding events. Keep general lore distinct from an incident happening now, and speculation distinct from fact. If a stronger opening needs reordering or invention, offer it separately. Use `adaptation` when the user permits changes to events or order, or added connective material. Report significant departures.
- Set `story.novel_source.mode` to the chosen mode. Include title and URI only when known. For each beat, set `novel_ref.kind` to `source` for a directly supported event, `adapted` for a staged or changed event based on the text, or `original` for a newly invented event in adaptation mode.
- For source and adapted beats, record the chapter and inclusive, one-based paragraph range. Number nonempty paragraphs within each supplied chapter or excerpt, excluding headings, and state the convention. Original beats have no chapter or paragraph fields. Never invent source locations.

## Final review

- Before saving a creative draft, total each scene's elapsed and spoken time and locate the first distinctive moment, first sign of stakes and decisive turn. Try removing the setup before the first distinctive moment. Restore only context needed to understand it or build anticipation. In the scene with the most unspoken time, name what fills it and trim any excess. In the densest exchange, allow the reaction to play. Recalculate after edits.
- Check that each scene's actions fit its registered location, characters and props. Ensure the ending, logline and arcs agree on what happened and what is still unknown.
- Check speaker, asset and source references, dialogue fit per beat and the sum against `story.target_duration_seconds`. Show the story for review. When the format permits, briefly justify the estimated runtime or confirm the requested one and flag material omissions and uncertainties outside the JSON. When approval is staged, stop here before storyboard or job planning.
