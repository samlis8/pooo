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

Honor user requirements, supplied project settings and source fidelity first. For an unspecified new AI short drama, assume a mobile feed, provisional 9:16 and concise, character-led storytelling. State the assumption briefly. A large setting or ensemble alone does not change the default. Adjust for requested widescreen, meditative pacing, exposition or other delivery needs. Ask only for a missing decision that blocks useful work. For faithful extraction, observation and coverage take precedence over creative editing.

1. **Find the story.** Identify whose experience draws us in, who acts, what they want and what they risk. Follow the pressure or discovery through a choice and its consequences where supported. When focus changes, connect the characters through a shared need, relationship or action. Record supported changes in `character_arcs` without inventing motives for a static character.
2. **Choose the opening and ending together.** Compare plausible openings within the permitted order. Look for a distinctive action, image, contradiction or relationship that gives a new viewer a reason to stay before lengthy explanation. In a feed, make the premise legible quickly. A quiet drama can build anticipation through a small gesture. Pay off the opening or deliberately change its meaning. For a serial, let a specific unresolved consequence invite the next episode. Avoid arbitrary cliffhangers.
3. **Set scope before timing.** For an unspecified short drama, default to a concise, self-contained dramatic movement through the supplied ending. Keep the cause, emotional bond, obstacle, decision and consequence wherever present. Test each optional detail by removal. Keep it if losing it changes comprehension, character, atmosphere or payoff. Let a single telling action carry repeated examples. Use a separate beat for a change in understanding, intention or feeling, never just to illustrate a paragraph. Group scenes by place, time and purpose.
4. **Write for performance.** Give each beat an observable change. Let speakers pursue something in their own voices. Cut lines that explain visible action or restate another speaker. Use narration only for essential information the action cannot carry. For difficult crowds, transformations or simultaneous interactions, isolate the decisive action and readable reaction while preserving scale and outcome. Register recurring characters, locations and props.
5. **Make the opening playable.** Start with the earliest distinctive behavior or question that works in the permitted order. Let setting, routine and world detail accompany it. For the mobile default, play the opening exchange or distinctive gesture during the establishing action. Avoid a separate introduction unless it creates necessary anticipation. Preserve room for the first reaction and the ending.
6. **Map places before grouping.** List the physical playing location of each action from the source before assigning scenes. Register distinct spaces, including nearby interiors, exteriors and arrival points. Split on the first action staged at a different place, even mid-conversation or within a paragraph. A return to an earlier place starts a new scene with the same location ID. A place merely discussed or visible in the distance needs no scene. Keep each beat inside one location. Recheck prose against this map; never relabel moved actions to make validation pass.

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

1. Write the actions and lines first. Omit unlocked line, beat and target durations from the working input. For dialogue use the [reading pass](#reading-pass) below.
2. Build a temporary `timeline.json` keyed by beat ID. Each value is an ordered list of phases. For each phase use the actual `location_id` from the source map, zero-based `lines` indices in this beat, and `actions` mapping each subject + observable verb to estimated seconds. Cover every line exactly once, in order. Use empty arrays or objects for absent lines or movement. Example format only:

```json
{"b1":[
  {"location_id":"room","lines":[0,1],"actions":{"visitor approaches desk":2.4,"clerk looks up":0.7}},
  {"location_id":"room","lines":[],"actions":{"visitor waits for recognition":1.2}}
]}
```

3. One phase represents simultaneous performance. The tool takes the longer of sequential speech and the longest parallel action, then sums phases. Start a new phase only when an action must wait for a previous result. Estimate by physically playing each motion or counting necessary repetitions. Use one representative cycle for routine behavior. Put listener reactions, simultaneous group responses and visible setting under the main performance. Give an unavoidable pause its own named action. Never use a whole scene summary as an action or fill out a preselected total.
4. For each working version run `python3 tools/review_story.py PROJECT_JSON UNTIMED_JSON --timeline TIMELINE_JSON --readings READINGS_JSON --derive NEW_STORY_JSON` from the project root. Omit --readings for silent stories. Use fresh temporary paths. This writes a timed copy only after validation. If a location conflicts, split its events and rebuild the plan. If a locked duration cannot fit, revise scope within permission or explain the tradeoff. Keep timelines out of production JSON. If tools or writes are prohibited or unavailable, do equivalent checks in memory.

### Reading pass

- Pick a representative utterance per recurring voice. Infer delivery from the language, physical effort, relationship and immediate intention. Prefer supplied performance evidence. Otherwise mentally play the words in context, including how numbers and names sound. Calibrate similar lines against that utterance. Change pace for a dramatic reason. Never set a global reading rate or assign a fixed penalty by age, punctuation or emotion.
- In temporary `readings.json`, key only speaking beats by ID. List lines in order, each as breath groups of `[verbatim phrase, voiced seconds, pause after in seconds]`. Preserve spaces and punctuation exactly. Separate changes of thought, stress and real breaths. A short interjection can be one group. Use zero for no pause. Count silence once, keeping independent reactions on the action timeline. Example of structure only:

```json
{"b1":[[["Wait… ",0.5,0.3],["who called?",0.8,0]],[["Me.",0.4,0]]]}
```

- Read each exchange as a conversation. In the report's `voices`, compare each speaker's fastest, longest and most emotionally constrained deliveries with their other lines. Check for stacked clauses, hard-to-say sounds, breaths interrupting meaning, unclear replies and pauses hiding rushed phrases. Written character counts are clues only. If strained, remove redundant explanation, choose spoken syntax or split at a real turn, then replay and retime. Preserve locked words and allow room to deliver them. These are estimates unless actually recorded.

### Novel location review

Before drafting, keep a temporary source map of paragraph numbers, literal place cues, who acts where, and any inferred continuity. Distinguish a speaker from a person or place they describe, a threshold from either side, and a destination from an arrival. If ambiguous, preserve uncertainty or carry forward the last supported location without inventing movement.

For one chapter or excerpt add `--source FILE` (UTF-8, one nonempty paragraph per line, headings removed) to each review. For multiple chapters compare the corresponding numbered text per chapter directly. Read every `source_review` row against the independent map. Check the staged verb, actor, scene description and each concurrent action against the passage, including before and after a boundary. Check that the citation covers the actual event. Restore the supported place and split where necessary. Do not move an action to save a scene. Distinguish authorized changes explicitly. Record the cue or inference and verdict per beat in scratch. The tool verifies ranges and displays evidence. The editor judges meaning.

### Revise and select

- Try a competing edit under the same fidelity, scope and delivery constraints. For substantial work with authorized delegation, give a separate editor the request, source and project. Have them build their version **before** seeing draft timing or rationale, without further delegation. Otherwise rebuild the weakest passages yourself from untimed actions and lines. Do not ask the user to choose an internal draft.
- Find the first distinctive action, stakes, decisive turn and payoff on both timelines. Try removing the lead-in. Restore only context needed for clarity or anticipation. Inspect the longest scene for stacked exposition, repeated reactions or overlapping events counted twice. Protect meaningful stillness and time to absorb the ending.
- Run `python3 tools/review_story.py PROJECT_JSON REVISION_JSON --timeline REVISION_TIMELINE_JSON --readings REVISION_READINGS_JSON --draft DRAFT_JSON`. Explain any material change to yourself using `speech_delta` and `non_speech_delta`. Check `highest_text_rate` in context (letters and digits per second, no universal speed limit). Neither a shorter runtime nor `action_or_dialogue_changed` alone establishes improvement.
- Choose on fidelity, clarity, performance and emotional payoff. Apply real edits to actions and dialogue, not just time numbers. Check each scene's place, cast and props, who witnessed each event, source ranges, trigger and response order, and agreement between the ending, logline and arcs. Check for location changes inside every beat, including actions without dialogue. Run the final selected files with their own `--timeline`, applicable `--readings` and `--source` without `--derive` to detect stale timing. The tool checks declared locations and concurrency, not the meaning of the prose.

Deliver only the reviewed project and story under the output rules. When format permits, show the story, estimated runtime, one concrete editing choice and material omissions or uncertainty. Keep drafts and diagnostics separate. Stop before storyboarding when staged approval is requested.
