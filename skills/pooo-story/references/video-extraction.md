# Video evidence and reuse

Inspect the actual video with available local or video-capable tools. If inaccessible, request an accessible copy or work from supplied transcripts/descriptions with their limits stated. Text alone cannot establish visual action, exact times or who is visible. Never fabricate evidence.

## Observe before writing

- Establish duration, orientation, time base and available audio/subtitle tracks. Review playback or samples across the scope. Revisit transitions, fleeting actions, reveal frames and the ending at finer resolution. Use presentation timestamps for variable frame rates. Candidate cuts and isolated stills do not establish continuity.
- Keep a scratch record of observed spans, actor, action, object state, place and evidence channel. Separate what is seen, heard, captioned and inferred. Follow presentation order, including flashbacks. Preserve meaningful pauses. Do not infer motive, ownership or relationships from appearance alone.
- Listen when possible. Check speaker changes, offscreen speech, narration and overlap separately from mouths and captions. Transcribe intelligible words. If relying on displayed dialogue alone identify it as such, never as verified audio. Do not turn unrelated signs or captions into dialogue. Mark uncertain attribution without inventing an identity. For simultaneous speech preserve overlap and words in evidence or a transcript alongside the story if sequential dialogue fields would double-count time. Disclose any loss.

## Faithful extraction

Keep observed framing ratio when supported by the contract. Use only supported `beat.source` spans in original seconds with concise evidence. Mark approximate bounds in evidence and omit unsupported spans. Distinguish observation from interpretation in summaries and arcs as well as actions. Group by meaningful event, splitting physical moves at location boundaries. No invented turning point, time compression, competing creative draft or re-estimated performance.

For a full continuous time-preserving extraction with reliable boundaries, cover from zero through the measured end, including relevant silence. Use consecutive half-open spans and their differences as beat durations. Run `python3 tools/review_story.py PROJECT_JSON STORY_JSON --extract-duration MEASURED_SECONDS`. This verifies declared coverage, not content. For selected excerpts, uncertain times or summaries use the normal review, check spans against the requested scope and disclose gaps, uncertainty and estimates. Do not imply frame-accurate cuts or select downstream storyboard mode.

## Authorized adaptation

Keep the observation record separate. Decide which visible setup, clue, reaction and result must survive. Record omissions, merges and authorized changes. Preserve original timestamps in `beat.source` for supported contiguous material. Split discontinuous evidence or list separate spans in scratch. Never assign original times to invented actions. Apply creative review and performance timing to the new presentation only, honoring locked timing. Do not use --extract-duration for the retimed story.
