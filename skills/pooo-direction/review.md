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

Cover every used scene and shot. Give nonempty notes and [] for no blockers. Derive capture mechanically from camera_movement + " | " + a production note. No other verbatim repetition across fields is required. For blocks use the owner story, storyboard, assets, direction or generation. Document conflicting facts and one minimal correction. Keep adapter limits global.

## Editorial check

Read the locked actions and both frames before judging the draft. Review in playback order. Inspect the most demanding join, the fastest action and the longest hold. Report only findings.

- **State** — Check the previous exit, current start state, first picture and each subsequent move, including after an establishing pause. Sustained contact can change pressure without a new touch. Recontact needs a separation. A completed arrival cannot happen again without a reset.
- **Control** — For each changed item trace the exact instance from source to destination, actor and limb included. Before adding a transfer check whether another action can occur with the same grip. Require an available interval, free hand and motivation. Never manufacture time at a cut. If locked facts conflict, keep the last supported fact and make the proposed correction conditional. Check both sides of the cut, including the previous transition and next use.
- **Cues** — At voice onset, identify what is underway and which results already exist. A command can overlap response. A carried line sounds once. Keep the result visible through completion. Camera arrival need not mean action completion. Contrast the visible action with exact words, sound, focus, framing and post.
- **Decision** — Repair actual errors at their source and update dependent notes. Never impose the reviewer's phrasing or taste. Verify changed shots and adjacent cuts after the pass. If a blocked fact belongs upstream, do not change it or mark the plan ready.
