---
name: pooo-story
description: Write or revise the story for a short drama (AI 短剧、小说改编、短视频剧情) from a brief or novel, or extract observed events from a video. Covers story and project context through filmable beats.
---

# Story

Read and follow [the shared output rules](../output.md) to choose the task folder and save results.

For external story material, follow [the input rules](../external-input.md) before working on the story.

Read `$defs.project` and `$defs.story` in ../../contracts/production.schema.json. Keep story and project context separate. Preserve existing IDs when revising. Honor explicit presentation limits throughout: for story-only prose or JSON-only requests, omit extra commentary and show only the requested content.

For creative work, a short request includes both drafting and the [editorial pass](#editorial-pass-before-delivery). Finish both in the story stage before asking for approval. The user need not request optimization.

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

## Editorial pass before delivery

For a new drama or authorized rewrite, complete this pass even if the draft already validates. Respect locked dialogue, events and order. Only an explicit user or delivery constraint locks runtime. An estimated target in your own draft is never a constraint.

For faithful extraction or preservation-only work, skip the creative pass below. Check coverage and event order against the source directly, including successive observed time spans. Flag reversed or uncertain spans. The timing report checks budgets and references only. It cannot establish source chronology or fidelity.

For substantial multi-scene work, use a separate editor when delegation is available and authorized. Give the editor the request, source, project and first draft without the author's rationale, prior results or preferred duration. Have the editor produce the competing edit and checks below, without further delegation. Otherwise do this yourself in a fresh pass. The author checks the selected version before delivery.

1. **Measure the draft.** Keep a working copy separate from approved files. From the project root run `python3 tools/review_story.py PROJECT_JSON STORY_JSON` on the actual draft in a temporary directory. Use [the report](../../tools/review_story.py) to locate the opening promise, first stakes, decision or emotional turn, and payoff by beat and elapsed time. Non-speech is time outside budgeted lines, not necessarily silence. If tools or file writes are unavailable or prohibited, calculate the same timing in memory.
2. **Try a competing edit.** Draft a separate version within the permitted fidelity and order.
   - Try combining setup with the first action it explains, then play the response immediately. For short-form feeds, test whether the first exchange or visible action gives a stranger a reason to stay. Keep essential buildup.
   - Estimate afresh from the actual lines and actions. For each substantial non-speaking interval, identify the action or pause and its duration. Remove unexplained time, overlap simultaneous actions and preserve purposeful stillness.
   - Check the densest exchange and `highest_text_rate` line for natural delivery, speaker changes and reactions. The latter counts letters and digits per second, a prompt to rehearse in context, never a universal speed limit. Shorten implausible lines or budget more time. Split unrelated actions, decisions and location changes into appropriate beats or scenes.
3. **Rewrite, then verify.** Apply the better choices to the actual actions, lines and budgets. Rebuild each changed beat from the time its actions and lines take. Do not merely lower duration numbers or list suggestions. For faithful work, cross-check actions and lines within each beat against the actual paragraphs, including trigger before response, who witnessed each event and where the source ends. Check what connects the opening to the final consequence, whose choice drives it, and which source details were lost. Restore crucial context and correct unsupported claims. Recheck location, cast, props, source ranges, logline and arcs against the revised events.
4. **Compare and finish.** Run `python3 tools/review_story.py PROJECT_JSON REVISION_JSON --draft DRAFT_JSON` against the original draft, then repeat on the selected final files if they differ from the revision. A false `action_or_dialogue_changed` means there is no alternate action or dialogue. A cosmetic rewording also fails the test: identify a real change to what the audience sees, hears or understands and when. Compare the opening, the weakest passage and the ending with the draft. Fix remaining concrete errors and recheck affected timing. A shorter runtime alone is not a win. Keep the original when the alternative loses essential meaning. Never present a failed or skipped check as passed.

Deliver only the reviewed project and story under the output rules. When format permits, show the story, its estimated runtime, a brief concrete editing choice and any material omissions or uncertainty. Keep drafts and diagnostics out of production JSON. For staged approval stop here, before storyboard or job planning.
