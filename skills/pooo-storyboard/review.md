# Creative timing and continuity

Use alongside the production storyboard, without adding fields to it. Keep the original project and story. Follow [edit.md](edit.md) for custody, blind reading and the compression test. Write `scratch/plan.json` for each selected creative board. Example of structure only:

```json
{
  "shots": {
    "x": {"cut":"receipt touches counter","states":{"paper":["clerk","counter"]},
          "moves":[[1.2,"The clerk sets down the receipt."],[2.6,"The visitor asks the price."]]}
  },
  "lines": {"request":[1.3]},
  "sync": {"request":[["x",0,"after","The visitor sees the amount before questioning it."]]},
  "custody": [["receipt","x",0,"release","@clerk","#counter","sets down the receipt"]]
}
```

- Key shots by exact ID. Give each a visible outgoing cut cue or final hold. For multiple beats in one shot add `parts` with the positive seconds assigned to each beat in order, totaling the shot. A single beat uses the whole shot by default.
- `states` maps every listed prop ID to [entry, exit] using short **identical** labels for the same state. Carry the last known state across unseen intervals. Track other important subjects with stable working keys when needed. For multiple copies include each owner and count in the prop state. For an intentional discontinuity on entry add `"reset":{"paper":"time skip, returned offscreen"}` for the affected key only. Never use a reset to conceal unexplained movement. Include the cause in the shot prose too.
- `lines` maps each speaking beat ID to line start offsets **from the start of that beat**, in dialogue order. Use {} for silent work. Read the exchange, allow for breaths already budgeted, reactions and deliberate silence. Use the original spoken durations. Speech may continue across cuts inside the beat. Check a bridge by listening to the words implied on either side. Never speed up a line to fit.

## Rehearse and freeze one draft

- Each shot needs moves. Divide its action into successive visible intervals [local end seconds, exact action fragment], starting at zero. Concatenating the fragments including punctuation must reproduce action verbatim. End exactly on the cut. One interval can hold a static composition or truly parallel business. Separate successive prerequisites, contact, reveal and reaction when they take distinct attention. Name meaningful holds. No uniform timing rule. Rehearse the fastest chain at performance speed and the longest hold for new information or deliberate tension. Split, redistribute time or merge only where justified.
- sync uses the same beat keys and line order as lines. Use {} for silence. Each cue is [shot ID, zero-based move index, relation, reason]. Anchor to the actual visual dependency, including one in an earlier shot. "after" requires onset at or beyond its completion. "during" starts inside [start,end). "lead" starts before the referenced move, for a motivated advance such as sound arriving before a reveal. Describe why the character can speak then. A response requiring a completed result must use after. Avoid a catch-all interval that masks an early cue. Check speech tails against later mouth actions, cuts and the next reply.
- The creator runs `python3 tools/review_storyboard.py project.json working-story.json storyboard.json plan.json PREVIEW_DIR --working`. Fix drafting errors and freeze storyboard.json and plan.json together before independent review. No audit by the creator is needed. The reading copy is for rehearsal only. --working treats every retained timing value as locked and derives missing ones from the shots.

## Independent readback and repair

1. In a fresh context first read project, working story and the frozen storyboard only. Withhold the plan, cue reasons, estimates and previous reviews. If delegation is unavailable do the same in a separate pass and label it self-review. Save first.md and reading.json as specified in edit.md before opening the plan. From the project independently list identity and asset facts including owner, side, copies and permitted changes. Trace each through last use. Read each action verb backward to its physical prerequisite, then check the preceding result, entry, both keyframes and exit. Check continuity through intervening shots. Look for unexplained acquisition, teleportation, replay and confusions between representations and physical objects. Flag missing asset registrations by shot without inventing IDs.

   Independently predict what must be visible or heard before each line can start, what can play under it, and which operations compete for attention. Decide where time is tight or slack and why. Then reveal the plan and computed timeline. Check these predictions against actual seconds, including within each shot. Test the densest movement and slowest passage against a different cut or time allocation. When the timing is implausible, repair the performed action or timing, not just the justification. Record findings and dispositions in scratch/review.md, distinguishing editorial changes from annotation repairs. Preserve first-pass evidence.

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
python3 tools/review_storyboard.py PROJECT_JSON WORKING_STORY_JSON BOARD_JSON PLAN_JSON NEW_OUTPUT_DIR --working --audit AUDIT_JSON --before DRAFT_BOARD DRAFT_PLAN --reading READING_JSON
```

Without --audit this only computes a draft. Never promote draft outputs. Require review-status.json with status reading_checked (legacy readback_checked omits the new checks) for delivery when running locally. Use a fresh directory for successful outputs. Compare every line's actual [start,end) interval with the intended performance, including any cut where it starts or ends. Check explicit timing locks and final hold. Each intersecting shot references the full line. Count each (beat_id, line_index) once.

4. On a conflict, retain evidence of the failed check. Repair the smallest affected passage in the draft. Restore missing causes, split at visible results, redistribute unlocked seconds or align the performed cue and sound onset. Preserve story, wording, speaker, speech budgets and explicit locks. Synchronize keyframes, states, cuts and timing. Never hide a discrepancy by merely changing the audit, inventing a reset or deleting a story action. Correct annotation mistakes against actual evidence. Reread the changed material and its neighbors, regenerate affected audit entries and run the entire check again. Keep the same frozen baseline through retries. Changed entry or exit labels trigger a check on unchanged state and frame prose. Fix stale facts everywhere. Only if a field genuinely remains accurate, add an explanation under that shot in audit.json, e.g. `"retained":{"end_frame":"Only the listener is visible. The changed object stays offscreen."}`. Review new IDs, added or removed tracks and changes within identical labels yourself. Record before/after evidence, alternatives and remaining risks in review.md. If a conflict persists without progress or requires changing approved content, report the exact blocker and mark the board unresolved.

5. Deliver the checked version only. Require custody, reading (including responses, splits, minimums and motives), moves and sync for every new creative handoff even when the legacy CLI accepts an older plan. Confirm editorial-timeline.json contains performance, responses and draft beat seconds (older readings skip pace checks). Repeat the command with the original story and without --working only after freezing the edit. Keep story-timed.json as a separate matching timing proposal, editorial-timeline.json and storyboard.html as derived outputs. Report timing differences. If tools or writes are unavailable, do the readback in memory and disclose the missing checks. The tool checks quotations, declared prerequisites and line placement against the plan. You must judge whether those quotations really support the annotations. An internally consistent misreading can pass. No rendered speech or motion has been verified.
