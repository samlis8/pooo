# Writing and checking image briefs

Apply this to new visual assets, including prompt-only exports. Keep the approved project look and the original shot facts. Write the visible content in the user's language. Work from the storyboard, director's entry and exit, and reviewed references. Never infer what the camera sees from the cast list alone.

## Choose a purpose

| Target and kind | What the brief needs | Check before reuse |
|---|---|---|
| characters/ID · character | Stable face shape, hair, build, costume layers, colors and identifying details. For a full turnaround request a neutral stance, matching front, side and back views at the same scale with shoes and head fully in frame. Use a closer study when only the face matters. | Check eyes open for identity, silhouette, cuffs, footwear, jewelry and handedness. Give each outfit its own ID. Use a reviewed identity reference for changes. |
| characters/ID · expression | Set kind to expression. Name the same person, gaze, eyebrow and mouth changes, emotion, intensity and crop. Keep the face large. | Compare facial proportions and hairline with the base look. Keep acting studies separate from the neutral turnaround. |
| locations/ID · scene | Name the place and defining objects. Give camera side, foreground clearance, left/right and depth relationships, light sources and time. For an empty plate describe the vacant space and remove actors. | Trace the actual path, door swing, seating and matching reverse angle. Two adjacent seats on one bench differ from two facing benches. |
| props/ID · prop | Name one object, material, size, working parts, orientation and state. Use a plain surface and an unobstructed outline for isolated objects. | Keep a plain object free of invented faces, prints and extra contents. Describe capacity in dimensions or proportions. Keep story reveals out of the prompt. Preserve intentional artwork and living props if specified. |
| shots/ID/start or end · keyframe | Use role boundary. Name the exact instant, visible identities, camera, pose, gaze, screen direction, contact, controlling hand, prop state and occlusions. | Compare both sides of the cut. A pending action must still be pending. Omit future reveals. Never use a location plate or generic portrait as an exact frame. |

## Write the complete prompt

Choose framing, pose, aspect ratio and background for the intended use. Describe what the model should draw in the prompt itself. The optional layout labels `turnaround` (character), `isolated` (prop) and `custom` only describe the plan. The tools check compatibility and never add composition instructions. Respect intentional stylization, unusual clothing, nonhuman proportions and printed artwork.

For a linked project, keep the confirmed style intact in the project. By default every image inherits it in full. When some cues apply only to certain shots, select the relevant complete phrases in their original order on each manifest item. Preserve the common look. Use a first line beginning with `【视觉风格】` followed by the selected text and a newline. The tool checks phrases separated by commas, enumeration commas, sentence endings, semicolons or line breaks. Keep inseparable phrases intact and resolve conflicts with the user. A recipe override inherits the item's selection.

For example, given the confirmed style “二维都市国漫，精致线稿、鲜明色彩、夸张喜剧表情”, a prop can use these manifest fields.

```json
{
  "target": "props/bag", "layout": "isolated", "subject": "购物袋",
  "required_terms": ["双提耳"],
  "prompt": "【视觉风格】二维都市国漫，精致线稿、鲜明色彩\n一只哑白购物袋，双提耳，空袋直立，轮廓完整。浅灰底色铺满画面，提耳之间也能看到底色。"
}
```

For standalone work put only shared cues in recipe.style and write specific cues directly into each brief. For prompt-only exports include the intended look in the exported text. Keep production notes, risks and future actions outside the prompt.

## Preflight

1. Read each prompt without its title. Verify the visible subject, physical state, scale, spatial relationships and reference order against the shot. For a turnaround, describe the intended proportions and how the same outfit fits across views. For an isolated object, distinguish the object's surface from its background.
2. On each missing visual declare a literal `subject` repeated in the body. Use optional `required_terms` and `avoid_terms` arrays of nonempty strings only for explicit wording constraints. Required words must occur in the body. Some simple negations fail this check. Excluded words are blocked anywhere in the final prompt, even in negative instructions. The checks cannot establish meaning or visual quality.
3. Run [asset preparation](manifest.md) and inspect the exported prompts. Stop here for prompt-only requests. For production inspect the [offline quote](images.md), including all overrides. Check the actual text against the intended composition again. Legacy items missing a subject can be previewed only. Rebuild affected items and re-quote before execution. Any changed quote needs fresh approval.

## Review candidates

Inspect the original images against the brief and the shots that will use them. Compare proportions, clothing layers and seams across views. For isolated objects inspect the corners, edges and gaps in the silhouette. Record what is usable, any visible discrepancy and affected shots. If only part works, explain the limitation and keep defective views out of dependent requests. A simpler view may resolve a failed multi-view sheet. Show the user the proposed correction and cost before any retry.
