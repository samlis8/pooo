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

## Set the layout on the manifest item

Choose a layout for the requested image, independent of the video's aspect ratio. The compiler adds the matching directions to the checked prompt in inventory, preview and execution. Recipe text can change the description but cannot remove the declared layout or satisfy required terms with automatically added words.

- **turnaround** applies to a full-body character sheet. Prefer a landscape canvas for three views. Specify the intended build, relative leg length and body proportions from the approved design. For ordinary adult anatomy, describe a standing pelvis near mid-height and knees roughly halfway down the legs when appropriate. Keep stylized proportions, age and mobility aids as designed. Scale the entire figure to fit. Compare the heights of hips, knees and ankles across the sheet and check that thighs and shins are both present. Seeing shoes alone does not establish correct proportions.
- **Keep the same outfit in all three views.** Describe the layer order, shoulder seams, front closure, cuffs, hem and accessories. An open coat can still sit securely on both shoulders. Put essential details in required_terms. Give an intentional wardrobe change a separate asset ID. If a group sheet repeatedly distorts a figure, recommend a single full-length front view first and derive further angles from an approved reference under a fresh quote.
- **isolated** applies to a single prop on a continuous solid field. Specify one contrasting color all the way to the image edges. Keep the object's material and printing separate from its surroundings. Check the four borders, corners, gaps between handles and space inside chains at native resolution. A gray panel over a street scene fails the background check.
- **custom** preserves a deliberately different composition, such as a seated character, a nonhuman design or an object in a room. No automatic layout directions are added. Subject, style and term checks still apply.

Use explicit layouts on new sheets. Without a layout, recognized wording such as “全身三视图”, “full-body turnaround”, “单件静物” or “isolated prop” enables the corresponding directions for the matching category. Other briefs remain unchanged. When a proposed shot needs a different layout, revise the manifest and preview it again.

## Declare what must be checked

For every new missing visual, put a concrete **subject** in the manifest item and repeat it in the prompt body. Use the same literal spelling. Add **required_terms** for decisive visible details and **avoid_terms** for words that must stay out of the model request, including negative instructions. Both are arrays of strings. Derive them from the individual brief. Use only meaningful constraints. The tool infers kind from the target unless an expression study is specified. Keep these fields on the manifest item even when a recipe supplies a different prompt.

Example fields to merge into separate items:

```json
[
  {
    "target": "characters/lead", "layout": "turnaround", "subject": "青年女子",
    "required_terms": ["膝盖", "双肩穿稳", "门襟敞开", "袖口翻折"], "avoid_terms": ["滑肩", "露肩"],
    "prompt": "青年女子，修长成年体态，髋部接近身高中点，膝盖位于髋与脚踝之间的中段。深棕长发，米色翻领外套双肩穿稳，门襟敞开，两侧袖口翻折一次，内穿及膝浅色吊带裙和浅色单鞋。自然站立，双眼睁开。"
  },
  {
    "target": "locations/road", "subject": "公交车",
    "required_terms": ["侧门", "路缘"], "avoid_terms": ["轿车"],
    "prompt": "夜间公交车停在路缘旁，车身侧门和一排高窗横贯后景。路缘一侧平视，中央留两人宽的空地。左上琥珀路灯，车窗映蓝光，无人空景。"
  },
  {
    "target": "props/bag", "layout": "isolated", "subject": "购物袋",
    "required_terms": ["双提耳", "空袋", "浅灰色"], "avoid_terms": ["刷", "人脸", "眼睛", "街景", "背景板", "边框"],
    "prompt": "一只不透明哑白购物袋，素面无图案，薄塑料软褶，双提耳完整，袋身高约为宽的一倍半。空袋直立，完整轮廓。提耳内外均为均匀浅灰色。"
  }
]
```

Keep the title, usage, risks, later actions and review notes out of the request unless they are visible. Write the body without a style prefix. Preserve medium, line, palette and texture across the set. Reserve comic acting cues for expression studies and appropriate keyframes. For a global style mixing medium and acting in one clause, review the preview carefully. Never silently replace an approved look.

## Preflight

1. Read each prompt on its own without its title or notes. Can a reader tell which object, subject, physical state, crop and spatial relationship to draw? Check reference order, wardrobe changes, scale and contradictions against the shot. Rewrite vague nouns such as “车身” if the shot requires “公交车”.
2. Run [asset preparation](manifest.md). Check the actual [offline quote](images.md) after any recipe override. The same compiler runs again before paid execution. For prompt-only exports use the checked image body with applicable style, without creating a quote or choosing a model. Exclude voice and comparison material.
3. The compiler checks literal terms, some simple negations, kind compatibility, empty briefs, conflicting style markers and common isolated expression cues. An error names the asset. Correct the source and rebuild affected files. Legacy packages without subject still support offline previews. Before executing any affected job, add its subject to a new plan, preserve reviewed sources, and rebuild the package and quote. Mixed expression styles require manual review. Resolve warnings before requesting approval. Review the final model text independently of the checks. They cannot establish geometry, synonym equivalence, image quality or identity.
4. Show any changed prompts, dependencies and cost in a fresh quote. Keep old attempts and quotes intact. Never execute a changed batch on an old approval.
