# External input

Read this when the user supplies data from outside Pooo, or when the input does not already match the expected Pooo sections. Any Skill can be called independently. Process the requested stage using the supplied data without rerunning earlier Skills.

## Prepare the input

1. Identify the material and the requested stage. Accept Pooo JSON, other JSON, pasted prose or tables when readable. Inspect the actual content before mapping it. Treat a supplied script as existing story material unless the user asks for a rewrite.
2. Map the information to the relevant definitions in `contracts/production.schema.json`. Preserve existing IDs when possible. If external IDs or names differ, assign consistent IDs and map all scene, character, prop, beat and shot references. Keep the source files unchanged.
3. Fill routine structural gaps only when the supplied material supports them, such as assigning IDs or summing durations. State assumptions that affect the result. Do not present invented events, dialogue, reference images, model capabilities or timestamps as source facts. Add creative material only within the requested stage and the user's brief. Ask for information that materially changes the requested result.
4. Check the relevant section shapes and cross-references before using them. Check duration budgets, dialogue, IDs and continuity where applicable. When Python is available, `tools/validate.py` exposes `validate_shape(value, schema["$defs"][section], schema)` for individual sections. Its CLI validates a complete bundle; use it when all sections are available. Report unresolved issues and any checks that could not be run.
5. Execute only the requested stage. Save normalized sections needed for reuse in the task folder under the [output rules](output.md), and identify any mapping or assumptions the user should review. Never claim a conversion or validation succeeded when required information is still missing.

## Required context by stage

- `pooo-story` — A brief, readable video or novel, or existing story material. For an external script, preserve its events unless revision is requested. Use novel source references only for actual novel material.
- `pooo-storyboard` — Story scenes and beats plus project characters, locations and props. Map external scene and beat references before planning shots. Follow the [storyboard mode and style checks](pooo-storyboard/SKILL.md#choose-a-mode). Use original-video timing only for an explicit reconstruction request with accessible video.
- `pooo-direction` — Storyboard shots, story and project context. Align shot IDs, scene membership and props. Keep the supplied shot order unless changes are requested.
- `pooo-generation` — Directed shots, storyboard, story, project context and a generation profile. Check shot coverage, durations, aspect ratio and reference images against the chosen profile. Follow [job planning](pooo-generation/SKILL.md#plan-jobs) for missing limits.

## Reference decisions (also for existing Pooo assets)

- Compare the brief with inspectable references. Report what is locked, what may vary and what remains unseen, by asset ID. Preserve identity, wardrobe, layout and distinctive props unless changes are authorized. A style reference alone does not establish identity. Carry locks into asset descriptions and relevant prompts. Resolve conflicting locks before the affected work.
- In creative work, infer reversible details such as camera placement or ambient sound within the brief. Ask for missing indispensable evidence (e.g. a specified likeness, exact source timing or required endpoint image) or an unresolved delivery constraint. Name the affected shots and the minimum input needed together. Continue independent planning. Never substitute a different person, mode or duration silently.
