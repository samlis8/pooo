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
    "capture":"<verbatim camera_movement> | performance to capture and technical risks",
    "post":"editorial sound bridge, captions, layers, grade or effects",
    "refs":"needed identity, layout or endpoints and what is actually supplied",
    "blocks":[["storyboard","specific unresolved evidence and requested upstream correction"]]
  }}
}
```

- Cover every used scene and shot, including silent work. Use nonempty strings and [] for no blockers. Put unresolved conflicts at the affected shot. Allowed owners are story, storyboard, assets, direction and generation. Explain the evidence, consequence and smallest remedy. Separate hard conflicts from optional refinements. A suggestion to omit an impossible transition does not clear it.
- Compare direct capture, controlled endpoints and separate layers where relevant. Identify the subject and camera path that must remain coherent, what must be added in post and which actual references are missing. Treat endpoint descriptions as text. State whether each join cuts or needs continuous motion, and which pose, placement and light must match. Keep exact text, dialogue and sound on the editorial track. Avoid promising any model feature.
- Build capture by concatenating the **full exact** camera_movement string, the literal separator ` | ` and a production-only note about subject, layers, assets or risks. Generate this from the actual direction field, including after repairs. Keep camera instructions out of the suffix. Check visible and join for compatible framing, scale, focus and camera path. Compare each post note and sound instruction to the actual playback, including silence. Repeated line references with the same beat/index and interval across a cut are one sound, never a reason alone to request revision.
- Separate three outcomes. A director-owned discrepancy must be fixed in the offending field. Supported edit choices belong in join or post with their evidence, not blocks. Only report a hard upstream block when the locked material makes the staging infeasible or internally inconsistent. Cite the two incompatible facts and the smallest request. Check every visible or reused object against shot registration as well as control, even at frame edges. Differentiate dressings or effects from tracked props. Put global profile and adapter limits in the check report only, not against a convenient shot.
- Check [the generation contract](../pooo-generation/SKILL.md) without creating jobs or requests. Separate cut duration from job duration. Compare documented constraints only. Assess the whole timeline as well as individual shots. Report global limits once. Do not force an edit to fit an adapter or assume grouping, retiming, padding, trimming or intermediate frame binding is available. Unknown model suitability stays unverified. The creator stops after the frozen pair.

## Independent editor

Run the three SKILL.md reconciliation checks independently. During blind reading, quote the first frame in reading or the test and compare it to the first **state change**, skipping any opening hold. Name the state already achieved and what remains possible. For props, compare the previous exit, stated entry, pictured entry and exit separately, including unlisted but visible props. Identify the actual interval and free hand for any proposed transfer. If the only solution changes a locked claim, freeze storyboard as an owner. State why any apparent repetition is a continuation, reset or conflict.

For timed moves, also freeze windows.json **before seeing the draft**, one object per shot:

```json
{"x":{"entry":[1,"before","hand above the lever"],"move":"press the lever","control":[["key","left","left","right",2]],"results":[2]}}
```

- entry = [zero-based move index, before/continue/reset/conflict, complete literal first-frame description]. Copy the full selected move action into move. Before freezing, compare both complete sentences side by side, including their last clauses. Say what changes from the photograph to the named move result in reading. A time jump before the first image cannot explain a second arrival after it. If only a hold is possible but the timed verb demands a new arrival, mark conflict. Use continue for an established state or a hold.
- control = one row per continuing or transferred physical item requiring tracking, including items missing from registration. For each custody item use its exact ID and the first source and last destination labels, preserving them across intervening shots. Include every previously tracked item listed again in prop_ids and every item taken into personal control in the immediately preceding shot, even if offscreen or unregistered. Include all custody events. If the timeline lacks custody metadata for a transfer, use [move index, exact move action excerpt] as proof. For a jump followed by a transfer use ["jump", transfer proof]. [item, previous exit, entry, exit, proof]. Use consistent short labels for hands or surfaces. Use null for unknown previous possession. Proof is "same" for unchanged control, "jump" for an evidenced break (justify in reading), "conflict" for incompatible claims, or a zero-based move index for the last transfer inside this shot. For multiple transfers also trace every intermediate step in reading. Never use the next move to explain a different entry. For conflicts record the last defensible control and detail the disputed states in reading. Both conflict types require storyboard ownership.
- results = indices of decisive moves whose completed result is to be shown, especially the last physical change before a hold or cut. Exclude established states and deliberate withholding with explanation in reading. Use [] if none. For shots without timed moves use null instead of the whole object. Without timed moves do these checks in prose and never invent precise times.

At diagnosis compare these frozen choices to performance, blocking, camera_movement, focus, transition_out and handoff. For every result require its **absolute move end** (number followed by 秒 or s) in camera_movement as the point through which to cover the action, including static shots. Describe the approach separately. An early visible milestone within a composite move is allowed with evidence, but keep coverage through the declared end. Replace any conflicting timing in all affected fields. Check for unearned holds and departures even when the correct number occurs elsewhere. Recheck on the final pair. Include --windows windows.json at blind, diagnosis and final checks for new timed reviews. Legacy invocations remain supported.

### Continuity decisions

Before freezing any owner, try a continuous performance without release or reset. An ongoing cry, grip, touch or exertion can intensify from the first image. Only require a new onset if a specific change of state is indispensable. Do not block a continuation for repetition. A different conflict on the same shot still counts.

For timed reviews freeze continuity.json alongside windows.json before seeing the draft. Cover every shot, using null where windows is null. Each value is [test outcome, physical explanation, decisions keyed by disputed item]. Example:

```json
{"x":["sustain","The grip tightens without opening the fingers.",
      {"key":["keep","Pending approval, Lee keeps the key in the left hand","Correct the conflicting exit description and register the key.",["key in the right hand"]]}]}
```

- Outcomes map to windows entry: sustain → continue, new → before, replay → reset, impossible → conflict. Explain the change that can play without a reset. For impossible name the indispensable discrete transition and why sustaining cannot convey it. Distinguish contact continuing under pressure from reaching a new destination.
- Any incompatible control facts, including conflicting frame vs state or unexplained inter-shot hand changes, require proof "conflict" in control and exactly one decision per disputed item. Decision = [mode, short conditional clause, single requested source correction, rejected literal phrases]. Use "keep" when the last confirmed control can persist, with prior (if known), entry and exit identical. Identify the holder, side and object clearly. Use "transfer" only with an actual locked custody move from entry to exit (same prior and entry), cite its interval and available destination in the explanation. Otherwise use "blocked" and specify the one missing operation and prerequisite before filming. Reject menus of alternatives. Never waive a physical transfer just because a block exists.
- For blocked only append a fifth element [shot ID, insertion index]. Specify exactly one proposed slot in the previous or current shot, before that zero-based move (move count means after the last move). Match it in the correction. This is a request to change the upstream plan, never permission to add time. First test whether another actor can work on an accessible part of the limb while the holder keeps the object. Explain concrete interference before rejecting that option. In control use the last confirmed label for disputed endpoints, describing rejected readings only in evidence.
- The clause is an executable condition or explicit stop, without rejected options. Copy it verbatim into blocking.positions and handoff.entry, join and exit. Put the exact correction in a storyboard block. Supply short unambiguous rejected phrases to scan in executable fields, excluding blocks. Avoid generic fragments that would match another item or actor. Do not repeat source contradictions in playable text. Check the previous exit and next entry under that same decision.
- Run with --continuity continuity.json at blind, diagnosis and final checks. For diagnosis first run the draft preview with --reading, --windows and --continuity together to list affected fields. For every discrepancy trace all dependent fields, including transitions and neighboring shots. Quote each stale instruction separately in findings. Use blocking.prop_states.0.state etc. for nested state strings. Keep valid unrelated wording. After repair, test the final pair again against the frozen decisions. No automatic validation can infer physical meaning from prose alone.

### Playback at cuts and spoken cues

For timed reviews also freeze playback.json before seeing the draft, with one object per shot (null for untimed shots). Use --playback playback.json with --continuity in every command. Example for incoming shots:

```json
{"x":{"cut":"","reject":[],"beats":[[0,"hold","4秒手指仍贴在按钮上","",["手指刚碰到按钮"]]]},
 "y":{"cut":"钥匙仍在左手，获准交接后再切。","reject":["直接切到右手持钥匙"],"beats":[[1,"change","7.2秒门还在打开","8秒门才全开",["7.2秒门已全开"]]]}}
```

- cut = short exact **incoming** cue or empty for an undisputed cut. Required after the opening shot for disputed control or impossible entry. Include the condition, never imply the correction already happened. Copy into previous transition_out and handoff.exit, current handoff.join and entry. For disputed control reuse the existing short decision clause so it appears once per field. Reject = precise stale fragments forbidden in the outgoing transition and incoming join, e.g. a direct bypass. Keep actual final pose and valid unrelated text. Earlier action may still describe the pre-cut state. Do not hide a bypass by appending the cue.
- beats = [zero-based move index, kind, timed cue phrase, result phrase, nonempty list of forbidden phrases] rows. Always include move 0 at shot start, even for silence or a static opening. Explicitly name any established or ambiguous physical contact there. Also cover every spoken onset within a move and other risky reveals. Use the exact onset for speech, otherwise the move start. Begin each cue with absolute seconds and 秒 or s. Include one row per distinct time per move. Do not duplicate a carried voice. Write concise playable phrases, not full lines or internal labels.
- hold means continued contact or an established state. Explicitly name the continuing action, with no new arrival and an empty result phrase. change means a new operation. Describe motion still underway at the cue. Begin its result phrase with the absolute move end and name the achieved state. For an evidenced earlier milestone split the description in prose and use the actual end state here. retouch is a change after separation. Append a sixth value [earlier move index in this shot, literal separation quote] or treat an already separated entry as a new approach. For an impossible entry, put one conditional proposal in the disputed move's onset cue. Include this timed cue verbatim in cut (except on the opening shot). Select either a pre-action frame and change, or an amended action and hold. Never mix these choices. Prefer hold without any block for a genuinely playable continuation. Never classify a separate item dispute as an impossible entry by itself. For a disputed onset, explicitly test surface contact versus a gap, independent of custody.
- Include cue and nonempty result verbatim in performance in chronological order, sharing identical result phrases once. Interleave the original dialogue. Mirror the first move's continuing contact in handoff.entry by repeating its hold cue when timed at shot start. Include unambiguous rejected phrases for holds and premature results. Scan both staging and handoff, without banning unrelated touches, verbatim dialogue or source evidence in blocks. Search beyond the flagged literals, including camera, focus, visibility, action before a line, and both sides of cuts. Recheck all dependent fields after edits. Do not use the presence of a number alone as evidence of agreement.

1. With only the inputs, write reading.json keyed by every shot ID. Each value is [short exact quote from the storyboard action, purpose, boundary or frame description, concrete staging or editorial test, list of mandatory unresolved owners]. Use a single quote string as the first element. Example: `{"x":["opens the box","Can the hand reach the lid while holding the bag?",[]]}`. Blindly trace the joins, positions, gaze, movement, light, hands, contact, foreground occlusion and dialogue against move times. Consider each scene's attention curve, effects and sound as a whole. Reserve mandatory owners for conflicts apparent from the locked inputs alone that direction cannot fix. Do not require an owner for every risk. Freeze the reading before seeing either draft file.
   For every join read the preceding exit, current start_state, BOTH frame descriptions and current prop_ids side by side. Trace which limb is available and where each continuing item actually is. Compare actions with voice onsets, not just shot boundaries. Check that a stated result already present at entry is not played twice. Before reserving a mandatory block, try the strongest lawful explanation: a time jump, a continuous action spanning the cut, an established offscreen space, or a single carried sound. Require evidence of time and physical possibility. A cut alone cannot move a prop between occupied hands. Freeze mandatory owners only for real source conflicts.

2. Reveal the draft pair and run the diagnosis preflight below. Independently watch the words against the timeline. Stop at each line start and name the exact action underway, then check what the performance text implies about before, during and after. For each cut distinguish a supported edit from a discontinuity. Compare the camera path, focus target, actor side, grip, visible result and sound across both files. Challenge the most crowded frame and longest hold. Identify contradictions even if the handoff itself correctly flags a risk. Never assume “kept” from the presence of the required keys.

   Before repairs freeze findings.json keyed by every shot ID. Each value is [playback test result, repairs, unresolved owner list]. Example:

```json
{"x":["Line starts as the latch turns. The cut carries the same utterance.",
      [["performance","after the door opens","the line begins before the door opens"],
       ["handoff.capture","pull back","conflicts with the locked camera"]],[]]}
```

   Each repair is [field path, exact offending draft substring, defect]. Use direction string fields such as performance, blocking.positions or sound.music, or handoff.entry, handoff.join, handoff.capture etc. For an omission quote the incomplete clause to replace. Include each affected field separately. Do not cite an entire quote that should remain unchanged. Reserve the owner list for genuine unresolved blocks, including blind requirements. Give [] for none. Do not use a block to excuse a fixable direction error. Record false alarms in the test result and remove their blocks. Freeze this diagnosis before writing a final pair.

3. Repair the actual offending fields. Replace defective wording rather than appending a disclaimer. Reconcile dependent fields, neighboring shots, prop states, camera and sound. For a source conflict preserve the input, give an explicitly conditional playable proposal in the relevant director field AND the handoff, and retain the upstream block. Do not silently choose one incompatible source fact. Correct an isolated handoff error there without rewriting a sound director decision. Keep global adapter limitations in the report. Do not manufacture changes. On a final pass verify that the repair plays at the original speed. Recheck any shot whose adjacent boundary changed.

   Write audit.json keyed by shot ID. Each value is [verdict, evidence and disposition], e.g. `{"x":["revised","The latch turns under the line now, and the camera holds through the cut."]}`. Use revised for any change to direction or handoff, kept otherwise. Cite what was verified on kept shots. Update the affected shots for any scene map change. Keep the draft, reading and diagnosis unchanged, including through retries.

4. Use the input directory with project.json, matching story.json, storyboard.json and optional editorial-timeline.json. Run from the project root. Without timed moves omit --windows, --continuity and --playback with their paths and use input draft alone for preview:

```sh
python3 tools/review_direction.py input --blind --reading reading.json --windows windows.json --continuity continuity.json --playback playback.json
python3 tools/review_direction.py input draft --reading reading.json --windows windows.json --continuity continuity.json --playback playback.json
python3 tools/review_direction.py input draft --diagnose --reading reading.json --findings findings.json --windows windows.json --continuity continuity.json --playback playback.json
python3 tools/review_direction.py input final --before draft --reading reading.json --findings findings.json --windows windows.json --continuity continuity.json --playback playback.json --audit final/audit.json
```

   The draft report lists missing anchors and computed sound bridges. When timing is available, give each spoken onset in absolute numeric seconds in performance. Never repeat a carried line as a new onset. The diagnosis check requires known mechanical mismatches to be targeted. Final checks require the exact camera prefix, onset anchors, removal of cited bad clauses, audited changes and the declared block owners. Use --findings for every new review. Older reviews without it retain legacy validation only. Preserve failed check evidence and correct the underlying issue. Report actual direction repairs, handoff-only changes, unchanged shots and unresolved issues separately. Without tool access do this manually and disclose the gap. No script proves meaning, independent authorship, camera feasibility or finished media.
