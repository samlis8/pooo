# Creative timing and continuity

Use alongside the production storyboard, without adding fields to it. Keep the original project and story. Use [edit.md](edit.md) for the editorial check. Write `scratch/plan.json` for each selected creative board. Example of structure only:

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
- The creator runs `python3 tools/review_storyboard.py project.json working-story.json storyboard.json plan.json PREVIEW_DIR --working`. Use a fresh preview directory. Preserve board and plan together. The reading copy is for rehearsal only. --working treats every retained timing value as locked and derives missing ones from the shots.

Run the same command with the original story instead of working-story.json, a fresh output directory and no --working. Compare the resulting timed story against the original except for proposed durations. Preserve explicit locks. The preview HTML labels the absence of the legacy structured audit, not the outcome of editorial review. Do not claim an independent review from a preview.
