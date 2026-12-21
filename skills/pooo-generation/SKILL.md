---
name: pooo-generation
description: Plan video generation jobs, first/last frame (FLF) inputs, prompts and offline request previews from directed shots. Record actual attempts when supplied.
---

# Generation

Follow [the shared workflow](../workflow.md). Use the selected project, story, storyboard, direction and profile. Read the matching timeline and handoff when present. Check prerequisites before planning. With unresolved upstream blocks, return affected IDs and provisional work only. Do not overwrite confirmed cuts, invent endpoints or submit requests. Standalone inputs may lack Pooo sidecars.

## Plan jobs

1. Check the chosen profile and documented mode, ratio, shot capability and duration limits. For local previews [adapters.py](../../tools/adapters.py) additionally requires integer **job** durations of 4–15 seconds and HTTP(S) image URLs. Apply the tighter limits. Preview support does not establish provider capabilities. Label any assumed profile `illustrative`. Request missing limits for a provider-ready plan.
2. Cover each shot once in order. A single-shot job covers one shot. Only a confirmed or explicitly illustrative multi-shot profile may group consecutive shots. Sum their durations. If infeasible, identify the failed boundary and request a specific upstream change. Only revise when explicitly authorized. Never round jobs, repeat IDs, pad the edit or change locked cuts. See [creative splitting](../pooo-storyboard/SKILL.md#creative).

## Bind inputs

- Text-to-video uses empty `reference_images` and no `image_role`. For image-to-video use registered images with explicit role: `reference_image` (1–9), `first_frame` (one start), or `first_last_frame` (FLF, ordered first shot start and last shot end). Bind supplied endpoints to the matching keyframe `image_uri` by moment.
- For seamless FLF joins reuse the outgoing image as the next start. Check pose, direction, framing and light against direction. For deliberate cuts match action and explain any reframing. An internal cut has no separate image slot in an FLF pair. Split if intermediate images must be bound.
- If a required endpoint is missing or its role cannot be determined from the brief, identify the job, moment and needed asset or clarification. Keep the timed plan and draft prompts, withhold the incomplete generation section and bundle. Descriptions cannot replace images.

## Deliver

1. Write each prompt as a self-contained visible progression from start through action to end. Repeat relevant identity, wardrobe, props, scene, light and camera anchors. Use positive constraints (e.g. “固定机位，画面仅有梅”). Neither adapter emits a negative prompt field. For grouped shots specify job-relative cut times. Leave exact edits, graphics and mixing to the editorial handoff.
2. Return `$defs.generation` with stable IDs and empty initial `attempts`. Record actual failures with sequential numbers and errors, revise only affected jobs for retry, and end with the actual output URI on success.
3. Check the job sequence against the edit, including continuity at joins, endpoint roles, coverage, total seconds and post-only instructions. For complete bundles run `python3 tools/validate.py PATH/TO/output.json --require-image-roles` and, for requested previews, `python3 tools/adapters.py PATH/TO/output.json` (optionally `--model minimax-h3` or `--model seedance`). Check exit status, errors, warnings and coverage for every requested job/model. Report partial failures. Provider submission, polling, media inspection and editing are separate. Obtain authorization before incurring costs. Never report previews as generated media.

Finish file delivery through [the offline gate](../workflow.md#file-delivery) with `python3 tools/deliver.py generation DRAFT NEW_DIR` and applicable flags. Only a ready receipt permits handoff.
