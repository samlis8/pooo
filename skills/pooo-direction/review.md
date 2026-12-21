# Director handoff and review

## Creator and editor

Use a separate handoff.json next to each direction.json. Example shape for one scene and one shot:

```json
{
  "scenes":{"room":"positions, distances, camera side, practical light and asset locks"},
  "shots":{"x":{
    "entry":"pose, hands, screen placement and relevant offscreen facts",
    "exit":"resulting pose, hands, placement and light",
    "join":"incoming cue or opening, what connects or resets and why",
    "visible":"what reads where and when, and any competing attention",
    "capture":"simplest visible performance to capture and technical risks",
    "post":"editorial sound bridge, captions, layers, grade or effects",
    "refs":"needed identity, layout or endpoints and what is actually supplied",
    "blocks":[["storyboard","specific unresolved evidence and requested upstream correction"]]
  }}
}
```

- Cover every used scene and shot, including silent work. Use nonempty strings and [] for no blockers. Put unresolved conflicts at the affected shot. Allowed owners are story, storyboard, assets, direction and generation. Explain the evidence, consequence and smallest remedy. Separate hard conflicts from optional refinements. A suggestion to omit an impossible transition does not clear it.
- Compare direct capture, controlled endpoints and separate layers where relevant. Identify the subject and camera path that must remain coherent, what must be added in post and which actual references are missing. Treat endpoint descriptions as text. State whether each join cuts or needs continuous motion, and which pose, placement and light must match. Keep exact text, dialogue and sound on the editorial track. Avoid promising any model feature.
- Check [the generation contract](../pooo-generation/SKILL.md) without creating jobs or requests. Separate cut duration from job duration. Compare documented constraints only. Assess the whole timeline as well as individual shots. Report global limits once. Do not force an edit to fit an adapter or assume grouping, retiming, padding, trimming or intermediate frame binding is available. Unknown model suitability stays unverified. The creator stops after the frozen pair.

## Independent editor

1. With only the inputs, write reading.json keyed by every shot ID. Each value is [short exact quote from the storyboard action, purpose, boundary or frame description, concrete staging or editorial test, list of mandatory unresolved owners]. Use a single quote string as the first element. Example: `{"x":["opens the box","Can the hand reach the lid while holding the bag?",[]]}`. Blindly trace the joins, positions, gaze, movement, light, hands, contact, foreground occlusion and dialogue against move times. Consider each scene's attention curve, effects and sound as a whole. Reserve mandatory owners for conflicts apparent from the locked inputs alone that direction cannot fix. Do not require an owner for every risk. Freeze the reading before seeing either draft file.
2. Now reveal the draft pair. Follow the camera at playback speed, compare actual keyframes with the brief and the independent tests, and verify visible cause before effect. Cross-check every incoming join against the preceding exit even when text differs. Look for impossible simultaneous framing, repeated action, inconsistent hand use, offscreen teleports, misdirected eyelines, stale props, competing audio and timings that conflict with the editorial track. Check production advice against the references and local constraints.
3. Repair problems within scope in a new final pair. Update dependent shots, sound, handoff and blocks. Never edit the input or blind reading, invent missing assets or change timing. Escalate contradictions to their owner with shot IDs. For each change verify the new version and both neighbors again. Preserve the original pair. Do not manufacture changes. Write audit.json keyed by shot ID. Each value is [verdict, evidence and disposition], for example `{"x":["revised","The previous close view hid the latch. The wider view keeps both hands in frame."]}`. Use revised for **any** change to that shot's direction or handoff, kept otherwise. If changing a scene map, update an affected shot's staging and audit. For kept shots cite concrete reasons. For revised shots identify the actual defect and fix. Blocks may coexist with either verdict.
4. Run the local check below. Retain failure evidence, fix the underlying mismatch, then recheck. Keep the reviewed cut separate from provider readiness. Deliver the exact timeline, dialogue and editorial handoff by shot, show actual changes and disclose outstanding risks. Never treat a pass as proof of semantic judgment, independence or generated motion.

```sh
python3 tools/review_direction.py input final --before draft --reading reading.json --audit final/audit.json
```

The input folder contains project.json, story.json (the matching timed copy), storyboard.json and optionally editorial-timeline.json. Without the three review switches the command checks only a draft pair. Use --blind with --reading and only the input directory for preflight. Save the JSON report separately. Without tool access perform the checks manually and disclose the gap.
