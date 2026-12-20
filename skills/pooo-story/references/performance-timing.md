# Performance timing for creative work

1. Write the actions and lines first. Omit unlocked line, beat and target durations from the working input. For dialogue use the [reading pass](#reading-pass) below.
2. Build a temporary `timeline.json` keyed by beat ID. Each value is an ordered list of phases. For each phase use the actual `location_id` of the staged action, zero-based `lines` indices in this beat, and `actions` mapping each subject + observable verb to estimated seconds. Cover every line exactly once, in order. Use empty arrays or objects for absent lines or movement. Example format only:

```json
{"b1":[
  {"location_id":"room","lines":[0,1],"actions":{"visitor approaches desk":2.4,"clerk looks up":0.7}},
  {"location_id":"room","lines":[],"actions":{"visitor waits for recognition":1.2}}
]}
```

3. One phase represents simultaneous performance. The tool takes the longer of sequential speech and the longest parallel action, then sums phases. Start a new phase only when an action must wait for a previous result. Estimate by physically playing each motion or counting necessary repetitions. Use one representative cycle for routine behavior. Put listener reactions, simultaneous group responses and visible setting under the main performance. Time an independent silent reaction as an action only when absent from the line budget. Never use a whole scene summary as an action or fill out a preselected total.
4. For each working version run `python3 tools/review_story.py PROJECT_JSON UNTIMED_JSON --timeline TIMELINE_JSON --readings READINGS_JSON --derive NEW_STORY_JSON` from the project root. Omit --readings for silent stories. Use fresh temporary paths. This writes a timed copy only after validation. If a location conflicts, split its events and rebuild the plan. If a locked duration cannot fit, revise scope within permission or explain the tradeoff. Keep timelines out of production JSON. If tools or writes are prohibited or unavailable, do equivalent checks in memory.

## Reading pass

- Pick a representative utterance per recurring voice. Infer delivery from the language, physical effort, relationship and immediate intention. Prefer supplied performance evidence. Otherwise mentally play the words in context, including how numbers and names sound. Calibrate similar lines against that utterance. Change pace for a dramatic reason. Never set a global reading rate or assign a fixed penalty by age, punctuation or emotion.
- In temporary `readings.json`, key only speaking beats by ID. List lines in order, each as breath groups of `[verbatim phrase, voiced seconds, pause after in seconds]`. Preserve spaces and punctuation exactly. Separate changes of thought, stress and real breaths. A short interjection can be one group. Use zero for no pause. Count silence once, keeping independent reactions on the action timeline. Example of structure only:

```json
{"b1":[[["Wait… ",0.5,0.3],["who called?",0.8,0]],[["Me.",0.4,0]]]}
```

- Read each exchange as a conversation. In the report's `voices`, compare each speaker's fastest, longest and most emotionally constrained deliveries with their other lines. Check for stacked clauses, hard-to-say sounds, breaths interrupting meaning, unclear replies and pauses hiding rushed phrases. Written character counts are clues only. If strained, remove redundant explanation, choose spoken syntax or split at a real turn, then replay and retime. Preserve locked words and allow room to deliver them. These are estimates unless actually recorded.

Inspect any dense multi-clause speech entered as a single group. If it changes thought or needs a breath, budget the parts separately or simplify the wording. Check adjacent replies after cuts. A group boundary alone does not require a pause. For silent work omit --readings everywhere.
