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
- From the project root run `python3 tools/review_storyboard.py PROJECT_JSON STORY_JSON BOARD_JSON PLAN_JSON NEW_OUTPUT_DIR`. Use a fresh directory such as `scratch/checked`. Fix causes of errors before delivery. The tool also renders storyboard.html from the same data. Review the computed `editorial-timeline.json` against any explicit locks. Each intersecting shot references the same full line interval. Count each (beat_id, line_index) once. Verify the final hold and any risky transitions manually. The tool checks declared states and budgets, not what a model will render.
- `story-timed.json` is a separate timing proposal with only beat and total seconds synchronized. Report any difference and name this matching copy for later bundle validation. Do not silently overwrite approved upstream files. If the tools or writes are unavailable, perform feasible checks in memory and disclose limitations.
