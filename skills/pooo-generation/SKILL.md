---
name: pooo-generation
description: Plan model-aware native audiovisual video jobs, synchronized dialogue and sound, reference assets, FLF and offline request previews from directed shots. Quote and run explicitly approved jobs, resume remote tasks, download clips and request retakes. 视频生成、试拍、恢复、重拍。
---

# Generation

Follow [the shared workflow](../workflow.md). Use the approved project, timed story, storyboard, direction, timeline and any handoff. Stop affected work on unresolved blocks. Keep confirmed edits and originals. Never submit or incur costs without authorization.

First [plan references and confirm the route](../pooo-assets/SKILL.md#plan-and-confirm), including for external inputs. Use the latest approved direction snapshot. Stop after exporting image prompts if that was the request.

## Select and segment

Read [model capabilities](../../tools/model_profiles.json) for the selected IDs. Require native synchronized audio. Never substitute later dubbing, a separate speech service or silent video. Explicitly incompatible targets are blocked. Unknown capability permits only a clearly labelled provisional offline preview. Do not add a silent workflow.

Intersect the selected capabilities with the approved production profile. Respect duration, ratio, modes, image roles, shot limits and supported protocol. Separate incompatible targets into their own draft directories. Only group consecutive shots under a confirmed or explicitly illustrative multi-shot profile. Prefer action, speaker and scene boundaries. Never cut a spoken line across independent jobs. Cover shots exactly once, in order, with exact sums. Never pad or round. If infeasible, name the boundary and owner and stop that path.

## Bind assets

Prefer [local PNG registration](../pooo-assets/manifest.md) for Seedance. Keep the registered digest IDs in the draft. Specify `--model replicate-seedance-2.0` for Replicate or `--model seedance` for Beijing Ark in delivery and quoting. For Replicate reference images use [Image1], [Image2] etc. in binding order. Inspect the provider preview for labels and quoted dialogue. The legacy no-flag preview covers MiniMax and Ark. A local reference is sent as Base64 only with approved video submission. Keep existing verified HTTPS links usable. If direct transfer is unavailable, follow [temporary hosting](execution.md#temporary-hosting) before switching. Never auto-upload or retry a video.

Map recurring cast, locations and props by ID. Keep identity, wardrobe, voice, hand, direction, framing and light stable. Distinguish required references, optional suggestions and assets actually bound. For text-to-video use empty reference_images and omit image_role. For image-to-video bind registered images as reference_image (1–9), first_frame (start), or first_last_frame (ordered outer endpoints), subject to tighter model limits. For seamless FLF reuse matching boundary images. For deliberate cuts match gesture and explain reframing. Split if an internal image must be bound. Missing mandatory material blocks the affected package. Identify the asset and moment and keep feasible draft work.

## Compile and deliver

1. Write generation.json with stable IDs, self-contained visual prompts and empty initial attempts. Use positive descriptions. Give each cut in job-relative seconds. Leave the spoken text to the compiler. Keep only final trimming, graphics and optional captions in editorial. Include ambience, synchronized effects and music decisions from direction in model generation.
2. Write [native-plan.json](native.md) in the draft. Read the script and timeline before mapping each speaker's visibility. If a required time, voice or position is unavailable, resolve it from approved evidence or identify the missing decision. Do not invent timecodes or words.
3. Run `python3 tools/deliver.py generation DRAFT NEW_DIR --locked INPUT_DIR --assets CHOICE --preview` once with applicable flags, repeating `--model ID` for selected models. Replace CHOICE with `existing`, `generated`, `mixed`, `text-only` or offline-only `preview`. Inspect asset-plan.json against the agreed inventory. Add `--flf` for required FLF. Check the ready receipt and every model warning. Use the compiled generation.json, output.json, native-track.json and preview.json. Preserve actual attempts and errors. Never rewrite a submitted job as a fresh one.
4. Review the **actual model text** against the edit, particularly speaker changes, offscreen bridges, sound and asset joins. Show the complete audiovisual prompts, provider settings, warnings and material gaps. An offline check cannot verify lip sync, vocal identity, timing or rendered media.

## Optional execution

Reuse a ready package with a matching confirmed asset plan. For legacy or preview-only packages, confirm the route and deliver to a new directory before any new submission. Resume already submitted jobs in place. For new video generation first follow [model selection and local key setup](../model-setup.md). For actual video, estimates, retries or interrupted tasks follow [execution and recovery](execution.md). Preserve the offline route for prompt-only work. Never treat a request preview or a key as spending approval.
