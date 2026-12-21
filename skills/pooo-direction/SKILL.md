---
name: pooo-direction
description: Direct a storyboard with staging, camera, performance, sound, independent continuity review and a production feasibility handoff.
---

# Direction

Follow [output rules](../output.md) and [external inputs and references](../external-input.md). Read project, story, storyboard, direction and linked definitions in ../../contracts/production.schema.json. Work from the selected storyboard and its matching timed story. Read editorial-timeline.json when available. Keep source frames, action order, dialogue, timing, IDs and prop lists locked. For missing timing, distinguish inferred performance choices from observed or approved timings. Never silently substitute an earlier story budget.

## Stage and rehearse

1. Before choosing lenses, draw a verbal scene map. Establish the axis, camera side, screen positions, actor reach, entrances, exits, eyelines, support surfaces, reflective planes and motivated light. Record reference locks by asset ID and distinguish unseen details from reversible design choices. Re-establish on a motivated axis change or time jump.
2. Decide what must register first and what changes the viewer's understanding. Test the opening muted. Rehearse at playback speed in the requested aspect ratio. For each decisive action locate subject, contact and consequence in the frame. Check occlusion, scale, depth, focus travel, camera path and time to settle. If multiple planes compete, prioritize one and motivate the others with sound, silhouette or a held result. Do not hide necessary evidence. Try simpler staging before requesting a new cut. Test long holds for changing attention and short shots for recognition. No fixed shot count, lens or length.
3. Walk the action through each join, including offscreen possessions and returns. Track support, free hands, weight, facing, gaze, direction of force, wardrobe, light and the state of distinct copies. Check first and last frames against the action, not just the prose states. Do not replay an established result. Ask whether added handling makes sense for the actor's present goal. An unshown transfer needs evidence that it fits. Do not fix contradictory sources by asserting a new fact.
4. Give each shot a playable performance tied to actual moves, framing, angle, camera movement, light and focus. Name the precise outgoing cue, matched continuation, deliberate reset or final hold. Record blocking and each listed prop in blocking.prop_states. Use holder_id for an unambiguous holder at exit. Explain joint, changing or unheld states in prose. Do not fabricate IDs. Record ambience, effects and music ("无" when absent). Check lines spanning cuts once, audible cues against visible reactions and tails against the next scene. Preserve the exact words in the editorial handoff. Keep precise subtitles, compositing, mix, grade and final cut points out of generated imagery.

## Reconcile the takes

- For each shot rehearse in absolute edit time when a timeline is supplied. In performance anchor the decisive visible change to a real move onset. For each new spoken cue give its actual onset and what the audience sees at that instant. Describe carried speech once as continuing. Anchor a response to the appropriate word or movement. Do not make an entire operation a prerequisite just because it is in the same shot. Keep cut, move and voice times distinct.
- Use one camera decision. Settle lens position, path, focus and framing in direction first. Derive the capture instruction from it as specified in review.md. Recheck both files after any change. Never use a production note to silently replace the approved camera or performance.
- Test the last frame, the cut and the first frame together. A sound bridge, matched cut, motivated ellipsis, offscreen continuation or established reset is valid when the timeline and physical states support it. A deliberate cut need not look seamless. Keep an impossible hand change, absent contact, or unexplained position change visible as an upstream issue. If source claims conflict, give a conditional staging proposal in the affected direction field and its handoff. Do not assert both states or present the proposal as approved.

## Freeze and review

Use [review.md](review.md) for the handoff format, independent readback and local checks. The creator freezes draft/direction.json and draft/handoff.json. Where authorized use a fresh independent editor with the same input, no earlier directions or draft until the editor has recorded a blind reading. Otherwise label self-review. Freeze the editor’s diagnosis before repairing. Correct director-owned errors in the actual affected fields, keep unresolved upstream conflicts visible and deliver the reviewed files with limitations. Stop here unless generation is requested.

Return direction.json matching $defs.direction in exact shot order. Never put review fields in production JSON.
