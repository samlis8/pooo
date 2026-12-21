# Timing, possession and completed results

Use for creative work. Keep the production JSON unchanged.

## Creator and editor

- Rehearse both a continuous and a tighter version of the difficult passage. Budget concurrent speech and business once. Let a reaction play under a continuing line when the viewer can still read both. Preserve a hold for dread, comprehension, humor or a choice when cutting it actually costs something. Avoid treating each clause as a cut, each verb as a pause or each speech budget as a separate visual duration.
- Describe what has changed by the end of each move. Separate reaching, contact and the resulting condition whenever another decision depends on that distinction. If a line requires a result, end the move at the first instant that result is readable. Use a separate action fragment for holding, responding or recovery after it and set sync to after the completed move. A line triggered by the first sign of a change may start during it. A warning that can cause the change may lead it. Do not use during to mean “already complete”. Keep quotes for decisive results intact when revising.
- In plan.json add top-level custody, a list in action order. Use [] when nothing changes hands or support. Each step is [instance, shot ID, zero-based move index, operation, from, to, exact quote from this move]. Example:

```json
{"custody":[
  ["letter","x",0,"release","@clerk","#counter","sets down the letter"],
  ["letter","y",1,"take","#counter","@visitor","lifts the letter"]
]}
```

- Use @ for the controlling person, hand, joint grip or worn attachment and # for the supporting place. Use take (# to @), release (@ to #), pass (@ to @) or shift (# to #). A changed grip, an item worn then untied, or a new shared hold may need distinct endpoints. Use stable names including side when relevant. Record each change in a separate timed move for that instance. Skip mere contact without control. Across cuts, even after damage, use the same instance for the surviving part that will be used next. Track copies separately. Trace a newly separated part from its actual support. Damage, ownership and physical support are different. A held object cannot be picked up again without a release, even if its condition is unchanged. Make the missing transfer visible or clearly motivate the omission in the action and boundaries. Never fabricate an extra transfer solely to satisfy the tool. Reconcile with states, audit and both keyframes. For visible possessions without changes, verify the holder in the ordinary state audit.

## Independent editor only

Before revealing plans, save first.md and reading.json. Run `python3 tools/check_reading.py WORKING_STORY_JSON DRAFT_BOARD_JSON READING_JSON`. Independently scan action and both keyframes for missed changes of support. Follow the reused remnant under the original instance ID. Ensure inferred actions are written as clean filmable fragments without notes or prefixes. Fix malformed or incomplete first readings only while still blind, preserve earlier evidence, then freeze both files. Never consult the plan during this step. Example:

```json
{"ends":{"request":["sets down the letter",null]},
 "transfers":[["letter","release","@clerk","#counter","sets down the letter"],["letter","take","#counter","@visitor","lifts the letter"]],
 "trim":{"lobby":["x",2.1,"test overlapping the glance with the question"]}}
```

- ends has one entry per spoken line in beat order, keyed like lines. For a completed prerequisite, write a short, specific, contiguous quote of the decisive result from the action, or the precise missing action to restore. Use null only when no completed visual is necessary. For cues that authorize another person to act, test whether acting immediately on the first syllable would fail. If so, require completion of the last enabling condition. Document the distinction in first.md. The final sync must be after the move containing that evidence. Anchor to the result itself, never an earlier approach or a later explanation.
- transfers lists [instance, operation, from, to, exact quote] for every physical transfer you independently infer, including missing causes. Before seeing the plan, establish the first source of each instance from the project, story or opening image. Cite that evidence in first.md. If implicit, specify the needed establishing fact for the repaired frame. Use one stable ID for the same surviving object through changes of condition. After reveal, map the final custody labels to this independent vocabulary and reconcile the actual frames and states. All steps must match in order per instance, including the first source. Use wording that can fit in a single move. Include each quote in its final custody evidence. For a proposed action missing from the draft, an existing annotation marker (`补充:`, `需补:` or `Add action:`, also with a full-width colon) may stay in the reading only. The entire action following it must be cited verbatim. Never copy editorial notes into the shot. If a transfer is missing, keep its proposed wording short and show it in the repaired action. Verify the same instance through later reuse, the actual recipient, the support and the project facts on each side of the cut.
- trim maps every scene to [draft shot ID, shorter trial seconds, what to remove or overlap]. Pick the least productive stretch, regardless of length. These are counterfactual tests, never quotas. If nothing is disposable, test which constraint would break. Never alter a locked duration to adopt a test.
- After revealing the plan, try the tighter allocation against dialogue end times, visual dependencies and attention changes. Inventory repeated setup, dead time and invisible reactions. Use spare time first for any overloaded neighbor, then add only the unmet deficit. Adopt a shorter cut when it loses no information, intent or breathing room. A necessary extension elsewhere is no reason to keep avoidable padding. In review.md give draft, trial and actual seconds, a concrete conflict or saved interval per scene, and the binding constraint for each extension. Check the result at full story pace, including the distance from a cue to its payoff.
- Keep first.md and reading.json unchanged. If a requirement is infeasible or would change the approved story, report that exact conflict instead of rewriting the blind evidence. Check the final CLI with --reading READING_JSON. The tool tests declared locations, transfer order per instance, exact move evidence, completion relations and trial bounds. The editor judges interpretation, timing feasibility and whether the alternative improves the scene.
