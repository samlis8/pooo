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
3. **Set scope before timing.** For an unspecified short drama, default to a concise, self-contained dramatic movement through the supplied ending. Keep the cause, emotional bond, obstacle, decision and consequence wherever present. Test each optional detail by removal. Keep it if losing it changes comprehension, character, atmosphere or payoff. Let a single telling action carry repeated examples. Use a separate beat for a change in understanding, intention or feeling, never just to illustrate a paragraph. Group scenes by place, time and purpose.
4. **Write for performance.** Give each beat an observable change. Let speakers pursue something in their own voices. Cut lines that explain visible action or restate another speaker. Use narration only for essential information the action cannot carry. For difficult crowds, transformations or simultaneous interactions, isolate the decisive action and readable reaction while preserving scale and outcome. Register recurring characters, locations and props.
5. **Make the opening playable.** Start with the earliest distinctive behavior or question that works in the permitted order. Let setting, routine and world detail accompany it. If the whole opening beat can run under the next beat's lines, combine them. Preserve buildup that creates anticipation. Change scenes when the physical location changes.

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

For faithful video extraction or preservation-only work, skip creative changes. Verify source coverage, evidence and order directly. Timing checks cannot establish fidelity.

For creative work or authorized rewrites, preserve locked events, lines and order. Only explicit user or delivery constraints lock runtime. Never choose a round runtime first, inherit a draft estimate as a target, or set quotas for beats, opening seconds or dialogue share.

### Build both versions from performance

1. Draft a lean sequence of actions and actual lines **before** assigning durations. A viewer must be able to see or hear each essential fact. Preserve the choices and reactions that explain the ending, even when compressing.
2. Estimate line delivery consistently for the language, speaker and tone. Allow for changes of speaker and pauses once. Rehearse the longest and fastest lines against the other lines. Shorten crowded wording before accelerating speech.
3. In a temporary `actions.json`, map every beat ID to named consecutive intervals **outside** dialogue. Use `{}` for fully overlapping action. For a silent beat include its whole performance. Each interval needs a concrete start and finish or a motivated hold. Simultaneous events take the longest concurrent time. Background, continuous movement under speech, camera cuts and already budgeted pauses add no extra time. For example, if someone walks while speaking and stops to listen afterward, only the listening pause adds time.
4. Derive each beat's seconds by adding speech and those intervals, then sum beats for the story target. Keep the working plan out of production JSON. If a fixed target cannot fit the performance, revise scope within permission or explain the tradeoff.
5. From the project root run `python3 tools/review_story.py PROJECT_JSON STORY_JSON --actions ACTIONS_JSON` on the temporary draft. Use [the report](../../tools/review_story.py) to check scene budgets, the longest non-speaking intervals and the densest exchange. If tools or temporary writes are unavailable, do equivalent arithmetic in memory.

### Revise and select

- Try a competing edit under the same fidelity, scope and delivery constraints. For substantial work with authorized delegation, give a separate editor the request, source and project. Have them build their version **before** seeing draft timing or rationale, without further delegation. Otherwise rebuild the weakest passages yourself from untimed actions and lines. Do not ask the user to choose an internal draft.
- Find the first distinctive action, stakes, decisive turn and payoff on both timelines. Try removing the lead-in. Restore only context needed for clarity or anticipation. Inspect the longest scene for stacked exposition, repeated reactions or overlapping events counted twice. Protect meaningful stillness and time to absorb the ending.
- Run `python3 tools/review_story.py PROJECT_JSON REVISION_JSON --actions REVISION_ACTIONS_JSON --draft DRAFT_JSON`. Explain any material change to yourself using `speech_delta` and `non_speech_delta`. Check `highest_text_rate` in context (letters and digits per second, no universal speed limit). Neither a shorter runtime nor `action_or_dialogue_changed` alone establishes improvement.
- Choose on fidelity, clarity, performance and emotional payoff. Apply real edits to actions and dialogue, not just time numbers. Check each scene's place, cast and props, who witnessed each event, source ranges, trigger and response order, and agreement between the ending, logline and arcs. Verify the final selected files against their own action plan again after changes.

Deliver only the reviewed project and story under the output rules. When format permits, show the story, estimated runtime, one concrete editing choice and material omissions or uncertainty. Keep drafts and diagnostics separate. Stop before storyboarding when staged approval is requested.
