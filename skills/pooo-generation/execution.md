# Video execution and recovery

Use the generation directory with its original delivery-check.json, output.json and native-track.json. Never edit the bundle. Keep quotes, approval files, clips, remote IDs and signed references local to this production. Preview and quote are offline. Never use a user's private production as a test fixture in Git.

For new submissions check the approved asset-plan.json against the selected jobs. A legacy or preview-only package can still be inspected and estimated. Before shooting, [confirm the strategy](../pooo-assets/SKILL.md#plan-and-confirm), redeliver generation into a fresh directory and obtain a new quote and approval. Resume previously submitted jobs from their original directory without replanning.

## Direct transfer

For Seedance use the [reviewed local selection](../pooo-assets/manifest.md). Previews and quotes contain digest IDs, never inline bytes. Show the matching files in binding order. Keep `references/` beside the generation JSON. For [Replicate Seedance 2.0](https://replicate.com/bytedance/seedance-2.0), use 720p, 4–15 whole seconds, native audio and a prompt up to 4,000 characters. Use either 1–9 ordered reference images or a first frame with optional last frame. [Replicate recommends](https://replicate.com/docs/topics/predictions/input-files) data URIs for files under 1 MB. For large images discuss resizing or authorized HTTPS hosting. The [Ark API](https://console.volcengine.com/ark/region%3Acn-beijing/docs/create-video-generation-task-api) allows up to nine ordinary references, 300–6000 px per dimension, aspect ratio 0.4–2.5, under 30 MB per image and at most 64 MB per request. Fix invalid dimensions before proceeding. Reduce large images with fresh review or propose hosting if only the inline request is too large.

## Temporary hosting

For HTTPS-only models or when direct transfer is unavailable, offer verified user URLs or [PixelVault](https://pixelvault.dev/blog/prototype-first-choose-storage-later/). Anonymous hosting allows 5 MB per file and 20 uploads per IP per hour. Explain that anyone with the link can access the file for up to 30 days. Agree on cleanup after use. **Stop for separate public upload permission** covering the exact reviewed images. Never fall back automatically after a submission error. Reconcile any existing video task first.

Record consent in a separate file, e.g. `{"manifest_sha256":"…","images":["guide_rain"],"allow_public_pixelvault":true}`. Choose a fresh private directory outside the generation package.

```sh
python3 -B tools/pixelvault.py upload REVIEW_DIR UPLOAD_APPROVAL.json PRIVATE_DIR
python3 -B tools/prepare_assets.py PRIVATE_DIR/selection.json NEW_SNAPSHOT --direction ORIGINAL_DIR --register REVIEW_DIR
```

Use the original reviewed direction. Rebind the verified URLs, deliver a fresh generation directory, re-quote and ask for video approval. Check links before submission. Never publish private receipts or deletion tokens. On failure stop and inspect receipts before another upload. Once remote tasks no longer need the links, follow the agreed cleanup with `python3 -B tools/pixelvault.py cleanup PRIVATE_DIR`. A deleted or expired link needs new registration and approval.

## Quote before spending

1. Follow [shared model setup](../model-setup.md) to choose one provider with the user. For minimax-h3 use MINIMAX_API_KEY for api.minimax.io. For seedance use ARK_API_KEY for Beijing Ark. For replicate-seedance-2.0 use REPLICATE_API_TOKEN, shared with image models. Use environment variables or the private user file. Never put credentials in prompts, logs or production files. Disclose the prompts, reference IDs and transport. Seedance accepts local PNGs or verified HTTPS links. Other current adapters require HTTPS. The provider receives the selected images or their links. Never upload or host media implicitly.
2. Verify current account, region, resolution, audio, ratio, input type and billing terms. For Replicate check [the current rate](https://replicate.com/bytedance/seedance-2.0) in USD per output second for 720p without video input (`non_video_in`). A reference image is not video input. For other providers consult the [MiniMax API](https://platform.minimax.io/docs/api-reference/video-generation-v2-create.md) or [Ark guide](https://docs.volcengine.com/docs/ark/video-generation-tutorial?lang=zh). Use a current effective per-output-second estimate with a dated basis for this exact configuration. For token pricing derive it from the applicable usage estimate, rounding up, or use an estimate supplied by the user. Separate batches with different rates. If unavailable, keep the request preview and ask for the missing rate. Do not invent prices or promise a provider-side cap.
3. Offer one representative trial first. Select jobs by generation job ID, never assume one shot per job. This release blocks unverified multi-shot models. A first frame can determine the output ratio, so check it against the edit. Inspect all warnings, reference URLs, dialogue and asset continuity before proposing submission.

Run from the project root, replacing uppercase placeholders. Repeat --job to select jobs. Omitting it includes every job. Choose a new quote file outside GEN. Authorization is bound to the original GEN path for new submissions. Keep GEN and its video-runs directory together across sessions. After moving them only resume existing tasks.

```sh
python3 tools/video_execute.py quote GEN QUOTE.json --model replicate-seedance-2.0 --job J01 --currency USD --rate RATE --basis "SOURCE AND DATE"
```

Show model, job IDs, take, prompts, duration, resolution, warnings, references, unit rate, currency, estimate per job and total. The budget check applies to estimated costs for this batch only. Stop for explicit approval of these jobs, references and maximum estimated cost. If a hard billing ceiling is required, verify provider-side controls first. A key or previous approval grants no new spending authority.

Only after approval, write a new local approval file with the exact sha256 and references array from the quote plus the approved currency and ceiling as decimal strings. Keep it outside the generation directory.

```json
{"quote_sha256":"APPROVED_DIGEST","references":[],"currency":"USD","max_cost":"APPROVED_LIMIT"}
```

## Submit, recover and retake

```sh
python3 tools/video_execute.py execute GEN QUOTE.json APPROVAL.json
python3 tools/video_execute.py resume GEN QUOTE.json APPROVAL.json
```

- Execute handles jobs in editorial order. Every new submission gets an exclusive GEN/video-runs/JOB/take-N directory before POST. Check state.json for status and task_id, clip.mp4 for a downloaded candidate. Read every status. Exit 0 means all downloaded, 2 means incomplete, 1 means blocked. An exception can leave later jobs unstarted. Resume only queries existing tasks and downloads results. It never submits. For an approved but unstarted remainder, use the original execute command only after confirming which jobs are still authorized. After a trial, quote only the remaining IDs.
- Never erase or copy a production to bypass an existing claim. If submitting has no ID, reconcile against the provider console. Only with a verified matching remote ID use `resume GEN QUOTE.json APPROVAL.json --recover JOB_ID REMOTE_ID`. If uncertain stop and report. Do not resubmit after a timeout or download interruption. Resume restarts an interrupted file download from the beginning.
- For a rejected candidate, failed, cancelled, expired or invalid-media task, quote the specific --job with --take 2 (then 3, etc.) and obtain fresh approval. Retakes use the same creative package. If changing prompts or reference bindings, recompile into a new ready generation directory and keep both versions. Document which previous task it replaces. Use the selected replacement path in the edit.
- Review native audio and visible identity before approving a batch. If the user wants an assembled cut, pass the selected candidates to [pooo-editing](../pooo-editing/SKILL.md). Downloaded clips alone do not establish quality.
