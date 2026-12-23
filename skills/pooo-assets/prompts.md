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

## Declare what must be checked

For every new missing visual, put a concrete **subject** in the manifest item and repeat it in the prompt body. Use the same literal spelling. Add **required_terms** for decisive visible details and **avoid_terms** for words that must stay out of the model request, including negative instructions. Both are arrays of strings. Derive them from the individual brief. Use only meaningful constraints. The tool infers kind from the target unless an expression study is specified. Keep these fields on the manifest item even when a recipe supplies a different prompt.

Example fields to merge into two separate items:

```json
[
  {
    "target": "locations/road", "subject": "公交车",
    "required_terms": ["侧门", "路缘"], "avoid_terms": ["轿车"],
    "prompt": "夜间公交车停在路缘旁，车身侧门和一排高窗横贯后景。路缘一侧平视，中央留两人宽的空地。左上琥珀路灯，车窗映蓝光，无人空景。"
  },
  {
    "target": "props/bag", "subject": "购物袋",
    "required_terms": ["双提耳", "空袋"], "avoid_terms": ["刷", "人脸", "眼睛"],
    "prompt": "一只不透明哑白购物袋，素面无图案，薄塑料软褶，双提耳完整，袋身高约为宽的一倍半。空袋直立，浅灰底，完整轮廓。"
  }
]
```

Keep the title, usage, risks, later actions and review notes out of the request unless they are visible. Write the body without a style prefix. Preserve medium, line, palette and texture across the set. Reserve comic acting cues for expression studies and appropriate keyframes. For a global style mixing medium and acting in one clause, review the preview carefully. Never silently replace an approved look.

## Preflight

1. Read each prompt on its own without its title or notes. Can a reader tell which object, subject, physical state, crop and spatial relationship to draw? Check reference order, wardrobe changes, scale and contradictions against the shot. Rewrite vague nouns such as “车身” if the shot requires “公交车”.
2. Run [asset preparation](manifest.md). Check the actual [offline quote](images.md) after any recipe override. The same compiler runs again before paid execution. For prompt-only exports use the checked image body with applicable style, without creating a quote or choosing a model. Exclude voice and comparison material.
3. The compiler checks literal terms, some simple negations, kind compatibility, empty briefs, conflicting style markers and common isolated expression cues. An error names the asset. Correct the source and rebuild affected files. Legacy packages without subject still support offline previews. Before executing any affected job, add its subject to a new plan, preserve reviewed sources, and rebuild the package and quote. Mixed expression styles require manual review. Resolve warnings before requesting approval. Review the final model text independently of the checks. They cannot establish geometry, synonym equivalence, image quality or identity.
4. Show any changed prompts, dependencies and cost in a fresh quote. Keep old attempts and quotes intact. Never execute a changed batch on an old approval.
