# Creative timing and continuity

Use alongside the production storyboard, without adding fields to it. Keep the original project and story. Write `scratch/plan.json` for each selected creative board. Example of structure only:

```json
{
  "shots": {
    "x": {"cut":"receipt touches the counter","states":{"paper":["clerk","counter"]}},
    "y": {"cut":"hold on the empty counter","states":{"paper":["counter","visitor"]}}
  },
  "lines": {"request":[0.2, 2.6]}
}
```

- Key shots by exact ID. Give each a visible outgoing cut cue or final hold. For multiple beats in one shot add `parts` with the positive seconds assigned to each beat in order, totaling the shot. A single beat uses the whole shot by default.
- `states` maps every listed prop ID to [entry, exit] using short **identical** labels for the same state. Carry the last known state across unseen intervals. Track other important subjects with stable working keys when needed. For multiple copies include each owner and count in the prop state. For an intentional discontinuity on entry add `"reset":{"paper":"time skip, returned offscreen"}` for the affected key only. Never use a reset to conceal unexplained movement. Include the cause in the shot prose too.
- `lines` maps each speaking beat ID to line start offsets **from the start of that beat**, in dialogue order. Use {} for silent work. Read the exchange, allow for breaths already budgeted, reactions and deliberate silence. Use the original spoken durations. Speech may continue across cuts inside the beat. Check a bridge by listening to the words implied on either side. Never speed up a line to fit.

## Independent readback and repair

1. Save the draft. **Isolate the action text first**. Run the following locally, or read only the id and action fields. In scratch/review.md write a short reverse reading of each operation that changes position, possession, condition, knowledge or speech. Ask what must still be true just before the verb and what can no longer be true afterward. Include actions even if the plan declares no change or tracks nothing. Identify speech by meaning, including paraphrased requests and replies. A line need not be quoted verbatim in the action. Never duplicate dialogue just to satisfy the check.

```sh
python3 -c 'import json,sys; [print(s["id"],s["action"]) for s in json.load(open(sys.argv[1]))["shots"]]' BOARD_JSON
```

Now compare that reading with the story and shot boundaries, then the plan. Treat previous explanations as unverified. A matching pair of state labels cannot override the prerequisite of a verb. If an action applies to an item, cite the operation in the action itself, even when it returns to the initial state. A static frame alone is insufficient evidence for that operation. Every shot with tracked states requires at least one event citing the action itself. If tracked props are incidental, track the acting subject too. On failure, compare all action verbs with the entry before picking a quote. Check entry, first keyframe, action, last keyframe, exit and the next use, including after omissions. Check story order and identity, hands, position, direction, quantities, surviving parts and what changes off screen. Distinguish physical objects from representations. Identify any essential unregistered assets by shot in review.md without inventing production IDs.
2. Write scratch/audit.json keyed by every shot ID. Example for a single shot:

```json
{
  "x": {
    "events": {"paper": [["clerk", "places the receipt on the counter", "counter"]]},
    "voices": [["request", 0, "clerk", "start", "asks for a signature"]],
    "issues": []
  }
}
```

- For each tracked state list ordered [required before, exact contiguous quote, resulting state] steps. Quote the action, start/end state or keyframe. Use the smallest meaningful operation. Include intermediate changes even when initial and final states match. For each step with identical before and after, supply a fourth string explaining **why the action is possible with the result already true**. Test this in isolation. Recover the source, destination and controller implied by the verb before looking at the labels. Distinguish keeping a state from entering that state. If the action establishes a result, use a different prerequisite and restore any missing transition in the board. A return to the same state needs intermediate steps. Only a genuine hold may use e.g. ["pinned", "the note flutters", "pinned", "only the loose edge moves, the fastener stays engaged"]. For an intentional offscreen hold describe its continuity in the shot state. Track essential interactions even without registered IDs using working keys. Only after deriving the facts map equivalent wording to the plan's labels. If a prerequisite contradicts the entry, preserve that discrepancy for the check.
- Read speech cues from the performance first. Map each heard line in time order to [beat ID, zero-based line index, speaker ID, phase, exact quote]. Phase is start or carry (already sounding at the cut). Quote the associated performance in the shot. For offscreen speech, narration or sound bridges cite the concurrent visual and explain the sound placement in review.md. Infer unmarked placements from the timeline only if the action permits them. Check the reply follows the cue, the speaker and listener are distinct where required, and no line is enacted twice. Silence uses []. Every silent shot needs at least one tracked subject or visual focus in plan.states and audit.events, including static holds. On a speaking shot without tracked states use {} for events.
- List contradictions and unresolved ambiguities in issues as strings. Include conflicts between prose and frames even when labels agree. Rehearse competing actions in order against available time, allowing true simultaneity. Identify any missing cause, unreadable result or unsupported reset. Record nonblocking tradeoffs separately in review.md.

3. Run from the project root:

```sh
python3 tools/review_storyboard.py PROJECT_JSON STORY_JSON BOARD_JSON PLAN_JSON NEW_OUTPUT_DIR --audit AUDIT_JSON
```

Without --audit this only computes a draft. Never promote draft outputs. Require review-status.json with status readback_checked for delivery when running locally. Use a fresh directory for successful outputs. Compare every line's actual [start,end) interval with the intended performance, including any cut where it starts or ends. Check explicit timing locks and final hold. Each intersecting shot references the full line. Count each (beat_id, line_index) once.

4. On a conflict, retain evidence of the failed check. Repair the smallest affected passage in the draft. Restore missing causes, split at visible results, redistribute unlocked seconds or align the performed cue and sound onset. Preserve story, wording, speaker, speech budgets and explicit locks. Synchronize keyframes, states, cuts and timing. Never hide a discrepancy by merely changing the audit, inventing a reset or deleting a story action. Correct annotation mistakes against actual evidence. Reread the changed material and its neighbors, regenerate affected audit entries and run the entire check again. For repairs to a structurally valid draft append `--before ORIGINAL_BOARD_JSON ORIGINAL_PLAN_JSON` to the --audit command. Keep that same baseline through retries. Changed entry or exit labels trigger a check on unchanged state and frame prose. Fix stale facts everywhere. Only if a field genuinely remains accurate, add an explanation under that shot in audit.json, e.g. `"retained":{"end_frame":"Only the listener is visible. The changed object stays offscreen."}`. Review new IDs, added or removed tracks and changes within identical labels yourself. Record before/after evidence, alternatives and remaining risks in review.md. If a conflict persists without progress or requires changing approved content, report the exact blocker and mark the board unresolved.

5. Deliver the checked version only. Keep story-timed.json as a separate matching timing proposal, editorial-timeline.json and storyboard.html as derived outputs. Report timing differences. If tools or writes are unavailable, do the readback in memory and disclose the missing checks. The tool checks quotations, declared prerequisites and line placement against the plan. You must judge whether those quotations really support the annotations. An internally consistent misreading can pass. No rendered speech or motion has been verified.
