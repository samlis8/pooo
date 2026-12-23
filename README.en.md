# Pooo

[简体中文](README.md) | **English**

**Turn a novel, script, or a rough idea into a short drama with an AI assistant.** You can stop with a storyboard and prompts, make one trial clip before the remaining footage, then edit the result into an MP4. Timed dialogue can also produce selectable captions.

[Quick start](#quick-start) · [Production flow](#production-flow) · [Choose a Skill](#choose-a-skill) · [Asset planning](#asset-planning) · [First-time model setup](#first-time-model-setup) · [From trial to final cut](#from-trial-to-final-cut) · [Find your work](#find-your-work) · [Example](#example) · [FAQ](#faq) · [Developer guide](#developer-guide)

## Quick start

### Install with one prompt

Send the following prompt to any AI agent with internet access and local command execution capabilities to install the complete Pooo Skill suite.

```text
Install all six Pooo Skills from https://github.com/samlis8/pooo using install.py as described in the README, then check the installation.
```

The assistant gets the full suite from the GitHub `main` branch. You need Python 3.9 or later. The installer checks for FFmpeg and FFprobe. You can still write scripts, storyboard and preview prompts without them. Installation needs no API key and makes no generation requests.

After installation, open a new chat in your creative workspace. Your work goes into `results/` there by default. If your agent does not discover Pooo automatically, give it this instruction before your first request.

```text
Read ~/.agents/skills/pooo/skills/pooo-story/SKILL.md and follow its instructions for my next request.
```

### Updates and manual installation

```text
Update all Pooo Skills from the main branch of https://github.com/samlis8/pooo using install.py and keep my work and model settings.
```

<details>
<summary><strong>Instructions for assistants, manual installation and updates</strong></summary>

[Download the main branch ZIP](https://github.com/samlis8/pooo/archive/refs/heads/main.zip), extract it and run `python3 install.py` in the directory containing the script. To update, repeat with a fresh ZIP. On Windows you can use `py -3 install.py`.

With Git, clone into a free location. An assistant can use a temporary directory. Copying only the six Skill folders leaves out shared dependencies.

```bash
git clone --depth 1 --branch main https://github.com/samlis8/pooo.git
cd pooo
python3 install.py
```

If you kept the clone, update from that directory.

```bash
git pull --ff-only
python3 install.py
```

The script copies all six Skills, tools, contracts and examples into `~/.agents/skills/pooo/`. Check the exit status, six Skill names and media tool report. The same version reports `unchanged`. If a standalone Skill conflicts, the target is unmanaged or installed files have local edits, report the conflict and preserve the files. You can discard the downloaded source after installation. Personal settings stay in `~/.pooo/`.

For a fixed version, download `pooo.zip` from [Releases](https://github.com/samlis8/pooo/releases). For older packages without the installer, open the extracted folder in your assistant and follow the bundled README.

</details>

### Try your first short drama

Send this to your assistant. You can replace the bundled example with your own novel.

```text
Use Pooo to turn examples/threshing-novel.txt into a 30-second vertical short drama. Preserve the original ending.
Show me the story and a recommended visual style first. After I confirm, continue with storyboards, direction, asset planning, and video prompts. Do not generate images or video yet.
```

Confirm the visual style before storyboarding. This exercise produces a production package and prompts without an image or video API key.

## Production flow

![Pooo's six-Skill production flow](skills/workflow.en.svg)

For **video prompts only**, stop after the Step 5 request preview. **Existing clips with audio** can go directly to Step 6. Every Skill can also be used alone. Existing material can be [normalized into the required input](skills/external-input.md).

| What you want to do | What you need | Will it call a paid media API? |
| --- | --- | --- |
| Write a script, storyboard, export prompts, or preview requests | Project files and Python | No |
| Extract video assets or organize local reference images | FFmpeg and FFprobe | No |
| Generate reference-image candidates | Image-service API key and FFmpeg | Only after approving this batch, its inputs, and budget |
| Generate video clips | Video-service API key and FFprobe | Only after separately approving this batch, its inputs, and budget |
| Edit existing videos, export captions, and run QC | Local videos with audio, FFmpeg, and FFprobe | No |

> **Approving a visual style never authorizes spending.** Image and video work are quoted separately. This table covers media-generation charges only. Your AI assistant may have its own service charges.

## Choose a Skill

| You have | Use | You receive |
| --- | --- | --- |
| An idea, novel, video, or finished script | [pooo-story](skills/pooo-story/SKILL.md) | Story, dialogue, character and setting definitions, visual-style proposal |
| A story and character definitions | [pooo-storyboard](skills/pooo-storyboard/SKILL.md) | Shot timing, purpose, endpoint actions, and dialogue positions |
| A confirmed storyboard | [pooo-direction](skills/pooo-direction/SKILL.md) | Camera, acting, light, movement, sound, and edit handoff |
| Text descriptions, images, or footage | [pooo-assets](skills/pooo-assets/SKILL.md) | Asset plan, reusable material, image prompts, and quotes for approved candidate images |
| A direction package with storyboard and definitions | [pooo-generation](skills/pooo-generation/SKILL.md) | Audio-visual prompts, request preview, estimate, approved trial or batch generation, downloads, and retakes |
| Generated clips or your own videos with audio | [pooo-editing](skills/pooo-editing/SKILL.md) | MP4, take-selection record, QC report, and captions when timed dialogue is available |

### Start from a different point

**Create from one sentence**

```text
Use pooo-story to write a suspense short drama. On the last bus, a girl sees tomorrow's self in the window. Use a hand-painted watercolor look.
```

**Extract a story from video**

```text
Use pooo-story to extract the story from the attached video in its original order. Mark any dialogue that is unclear.
```

Story extraction records the original look without asking you to choose a style. Saying “continue with storyboards” starts a new shot design. If the style is undecided, the assistant recommends one and waits for your choice. You can say “keep the original look” or specify a new style. A confirmed choice carries forward.

To keep the original shots and cuts, ask the assistant to “reconstruct the storyboard shot by shot from the original video.” It uses the source footage and preserves its look.

**Storyboard an existing script**

```text
Use pooo-storyboard to turn the attached script into a 30-second vertical storyboard in a lightly colored Chinese ink-animation style. Mark the start and end actions of every shot and dialogue timing. Check that each line fits.
```

**Add direction to a locked storyboard**

```text
Use pooo-direction. Keep the attached storyboard's order and duration. Add camera, movement, and acting instructions, and check that adjacent shots can join.
```

**Plan visual assets**

```text
Use pooo-assets to make an asset plan from the confirmed direction. Identify character, location, prop, and keyframe references needed for continuity. Show the choices, but do not upload or generate images yet.
```

**Continue to video prompts**

```text
Use pooo-generation with the confirmed direction and asset plan. Put dialogue and sound into every prompt and preview request parameters for two models.
```

## Asset planning

Before moving from direction to video generation, the assistant checks continuity across shots. **The plan is required. Creating new images is optional.** The assistant lists affected shots, available sources, and gaps. If you already chose a route, the assistant uses it.

![Choosing between existing images, AI images, a mix of both, text-only video, and exporting image prompts](skills/asset-flow.en.svg)

Plan references for recurring leads, costume changes, repeated locations, and important props. A simple establishing shot may work from text alone. First-frame and first/last-frame jobs require images for the exact endpoints.

```text
Use pooo-assets to list required and recommended references by shot. Reuse my images and fill gaps with AI.
Show me the list and estimate before uploading or generating anything.
```

Ask for image prompts alone to end here. You can also request video prompts or an estimate without setting up credentials. Review the asset list first, then confirm your reference strategy and budget when you decide to shoot.

## First-time model setup

No key is needed for previews or estimates. Tell the assistant your preferred models when you are ready to generate.

> **Version note**  If the extracted package does not contain `tools/pooo_config.py`, such as v0.1.0, set the [environment variables](#models-and-keys) where the assistant can read them. The automatic local-config steps below apply to packages that include that tool.

```text
For this project, use Replicate for both Qwen Image 3.0 Pro images and Seedance 2.0 video.
Check the setup without saving model preferences, uploading files or generating media.
```

1. **Choose models.** If you haven’t specified or saved an image model, Pooo recommends [Qwen Image 3.0 Pro on Replicate](https://replicate.com/alibaba/qwen-image-3-pro) first for text-only prompts or a single input image. You can choose another model or override it for one image. For multiple inputs, Pooo asks you to choose a compatible model such as Seedream 4.5. For video, choose [Seedance 2.0 on Replicate](https://replicate.com/bytedance/seedance-2.0), Seedance 2.0 on Beijing Ark or MiniMax H3. Include the provider when choosing Seedance.
2. **Enter keys.** First-time configuration creates `~/.pooo/` in your home directory. You do not create it yourself. The assistant gives you a local `.env` file link. Put the API key after the relevant equals sign and leave other lines blank. In this example, enter `REPLICATE_API_TOKEN` once for both images and video. Never send keys in chat.
3. **Reply “configured.”** The assistant checks that a key is present. To ask for provider authentication only, say “verify the image-service credential only, do not generate.” Verification reads an account, model-list or task-list endpoint and creates no media task.
4. **Review the quote.** Choosing a model or entering a key never starts billing. Submission follows approval of that batch's assets, jobs, and budget. Select satisfactory images and clips only after results arrive.

Choices apply to the current task by default. Pooo saves model preferences in `config.json` only on request. Keys live in the plain-text local `.env` beside it. Keep both private. You can keep them when updating or re-downloading Pooo. A temporary model override requires a fresh estimate and authorization. Submitted jobs continue to query their original provider.

### Using reference images in video

1. Reuse suitable images. For any gaps, review prompts and costs before approving image generation.
2. Inspect candidates for identity, wardrobe, light and action. Selecting a local file does not upload it.
3. [Register the selected images](skills/pooo-assets/manifest.md). Seedance prefers local PNGs sent as Base64 with the video request after you approve the images and cost. For HTTPS-only models, provide existing links or separately approve temporary PixelVault hosting. Anyone with a link can see the image for up to 30 days.

## From trial to final cut

When you have a Pooo production package, give the entire generation directory to the assistant. Legacy and preview-only packages support estimates. Before new shoots, confirm the asset strategy, deliver a fresh package, and approve a new quote. Copy any request below independently. Replace IDs with yours.

### 1. Estimate one scene first

```text
Use pooo-generation to select one dialogue scene from my latest production package and estimate it with MiniMax H3. List the job ID, duration, prompt, reference images sent to the provider, unit-price basis, and total. Wait for my approval before a trial.
```

The estimate uses the chosen per-second rate and clip duration. Without a reliable rate, Pooo preserves a request preview. **A budget maximum limits only this local estimate. Provider charges prevail.** Verify account-level controls when a hard limit is required.

### 2. Review the trial, then decide what to make

Listen for missing dialogue and check lip sync, character identity, and visual style. If it is satisfactory:

```text
Keep the approved trial. Quote only the jobs that have not been made. Show the added cost, wait for approval, then generate and download the batch.
```

For an interrupted **video** task, keep the directory, quote, and approval record. Query the original task first. Status checks and downloads can resume. If submission status is unclear, check the provider task ID before any new request.

```text
Use pooo-generation to resume my previously submitted tasks, check status, and download completed clips. Do not submit any new job.
```

For interrupted **image** work, check local submission records and provider history first. Each image quote supports one batch. Keep successful candidates, identify what is still missing, and quote a new batch only for those items.

To retake one video job, name the job ID. A retake preserves the original clip and needs its own quote and approval. A multi-shot job is regenerated as one complete job.

```text
The acting in J02 is weak. Keep the original prompt and quote a second take of J02 only. Leave every other clip unchanged.
```

### 3. Select, edit, and review

```text
Use pooo-editing to assemble a vertical MP4 in production order. Use J02 take two and the first take for the other jobs. Preserve original audio, add selectable captions, and list the timestamps I must review.
```

One available take is selected automatically. After retakes, explicitly choose the take. Every edit is written to a new directory and preserves earlier cuts.

Self-provided clips need audio, the intended output aspect ratio, and enough duration. Reframe horizontal footage before editing a vertical cut. The editor does not crop automatically.

```text
Use pooo-editing to assemble my three clips with audio in filename order. Check aspect ratio and duration, make captions from the attached timed dialogue, normalize loudness, and export an MP4 and QC report.
```

## Find your work

Each project is stored in an independent folder under `results/`. Ask the assistant to “open this project's output folder.” Creative outputs stay local and are not committed to Git by default.

| You want to find | Where |
| --- | --- |
| Asset inventory, chosen route and bindings | `asset-plan.json` in the generation directory |
| Image candidates | Open `index.html` in the asset directory. After generation, open `run/review/index.html` in the image-quote directory |
| Production package and request preview | `output.json` and `preview.json` in the generation directory. No video exists at this point. |
| Downloaded videos and status | `video-runs/JOB_ID/take-N/`, containing `clip.mp4` and `state.json` |
| Edited video | `final.mp4` in the edit directory |
| Captions | Selectable MP4 subtitles and `captions.srt` when timed dialogue exists |
| Take selections and quality results | `edit-check.json` and `quality.json` in the edit directory |

QC flags possible black frames, long silence, and missing sound during dialogue. Captions use script timings. Before publishing, review words, caption timing, lip sync, character consistency, and every cut. Distinguish intentional silence or black from an accidental failure.

## Example

In [Waiting at the Threshing Ground](examples/threshing-novel.txt), a girl receives a letter, looks down, then looks up in surprise. The original text never reveals the letter's content. How can the reveal remain until the end?

The [example production package](examples/threshing-novel.json) is **16:9 landscape**. It divides 30 seconds into eight editorial shots and then three generation jobs. The Quick Start uses the same source for a vertical exercise, so its composition and storyboard may differ.

| Final time | Shots | What the audience sees | Generation job |
| --- | --- | --- | --- |
| 0–11 s | 01–03 | An empty threshing ground. The girl arrives, stops, and looks around. | Segment 1 · 11 s |
| 11–22 s | 04–06 | Following her gaze, the man appears beneath the woodpile. He stands and she walks to him. | Segment 2 · 11 s |
| 22–30 s | 07–08 | A hand offers the letter, then her reaction. The letter stays off screen. | Segment 3 · 8 s |

The final segment starts at final-program second 22 but its model prompt begins at segment second 0. The first four seconds show the handoff and the last four show the reaction. The editor can align the full cut while the model receives the correct local action order.

This example explains multi-shot segmentation offline. Current H3 and Seedance profiles do not verify multi-shot submission, so these three example jobs cannot be submitted directly. Before a trial, replan them as single-shot jobs and check dialogue. For an action that bridges jobs, see the [Last Bus Lantern first/last-frame example](examples/lantern-flf.json).

## FAQ

### How do I continue in a new conversation?

Each task defaults to its own directory under `results/`. Give the assistant the last confirmed stage directory and say “continue from this version with storyboards.” Preserve the whole directory for style, timeline, and approval records. See [output rules](skills/output.md).

### How can images and video share a visual style?

Video keeps the confirmed style. The agent uses [five image brief types](skills/pooo-assets/prompts.md) to select relevant style cues, plan composition and write complete prompts. The tools check style markers, subjects and required or excluded terms. The quote shows the actual prompts for review. Reference assets can additionally constrain faces, clothes, and layout. Review candidates before reuse. When style changes, review old images again. See [image production and approval](skills/pooo-assets/images.md).

### Is dialogue sent to the video model?

Yes. Speaker, exact words, voice, timing, ambience, and effects are sent with visual content to models that support synchronized native audio. The current workflow does not add post-production dubbing. Check lip sync, voice, and performance in actual output. See [native audio-visual guidance](skills/pooo-generation/native.md).

### Models and keys

Configure only services you intend to use. Replicate images and video share one API token. A nonempty environment variable with the same name takes precedence over the local file.

| Service | Environment variable | Use |
| --- | --- | --- |
| MiniMax International | `MINIMAX_API_KEY` | MiniMax H3 video |
| Volcano Ark, Beijing | `ARK_API_KEY` | Seedance video |
| [Replicate](https://replicate.com/account/api-tokens) | `REPLICATE_API_TOKEN` | Qwen Image 3.0 Pro, Seedream 4.5, Nano Banana, Qwen Image 2 / 2 Pro reference images and Seedance 2.0 video |
| [Alibaba Cloud Model Studio, Beijing](https://help.aliyun.com/zh/model-studio/get-api-key) | `DASHSCOPE_API_KEY` | Qwen-Image 2.1 Turbo / Pro |

The available list depends on installed adapters. A custom provider needs an implemented and verified adapter. If a suitable model is unavailable, export prompts and generate elsewhere.

### Why can I preview but not start a trial?

Actual generation requires a delivery-checked package, native audio-visual plan, and a rate basis for the chosen model. Review the images and transfer method before submission. Switching to public hosting requires separate upload consent and a new quote. Prompts or example JSON alone need a complete package first. See [video execution and recovery](skills/pooo-generation/execution.md) and [image production and approval](skills/pooo-assets/images.md).

## Developer guide

The project root below is the Pooo directory containing `tools/`. Use a full source checkout for tests. The installed suite and compact release archive exclude `tests/`.

Editing needs FFmpeg support for `libx264`, `aac`, and `mov_text`. QC uses `blackdetect` and `silencedetect`. Optional loudness adjustment uses `loudnorm`. FFmpeg and FFprobe are also needed to inspect cuts and extract media.

[Production-package schema](contracts/production.schema.json) · [Stage delivery rules](skills/workflow.md) · [Fixed tests and acceptance criteria](https://github.com/samlis8/pooo/blob/main/tests/acceptance/README.md)

<details>
<summary><strong>Manage personal model configuration manually</strong></summary>

Run from project root. These commands stay offline. `status` shows preferences, paths, and credential sources. `init` fills in missing templates. The last command previews an example offline. To save a default explicitly, run `python3 tools/pooo_config.py select video replicate-seedance-2.0` separately.

```bash
python3 tools/pooo_config.py status
python3 tools/pooo_config.py init
python3 tools/adapters.py examples/lantern-flf.json --model replicate-seedance-2.0 --job job_01
```

Images can also use `seedream-4.5`, `nano-banana`, `qwen-image-2`, `qwen-image-2-pro`, `qwen-image-2.1-turbo` or `qwen-image-2.1-pro`. Approve separate quotes for Alibaba Cloud in CNY and Replicate in USD. Video supports `replicate-seedance-2.0` (Replicate, USD), `seedance` (Beijing Ark) and `minimax-h3` (MiniMax). `python3 tools/pooo_config.py init` creates an empty template. macOS and Linux use permissions 0700 for the directory and 0600 for the file. Windows uses `.pooo` in the current user's home directory.

Without preferences, use `python3 tools/pooo_config.py verify video --model replicate-seedance-2.0` to verify the Replicate account online. With saved preferences, run `python3 tools/pooo_config.py verify image` or `python3 tools/pooo_config.py verify video`. A successful authenticated read means that read-only endpoint is reachable. It does not prove model access, credit, or generation quality. See [model selection and key setup](skills/model-setup.md).

</details>

<details>
<summary><strong>Validate examples, preview requests, and run tests locally</strong></summary>

Run from project root. The first two commands work in the compact package. Tests require source code. None submits a generation request.

```bash
python3 tools/validate.py examples/threshing-novel.json
python3 tools/adapters.py examples/threshing-novel.json --job segment_01
python3 -m unittest discover -s tests
```

Append `--model replicate-seedance-2.0` for Replicate. Omitting this flag still previews MiniMax H3 and Beijing Ark. Example first/last-frame image URLs are placeholders. Use the stage-delivery command below for real work.

</details>

<details>
<summary><strong>Stage delivery, asset planning, and style confirmation</strong></summary>

Replace draft directories with real paths and use a fresh output directory each time. A draft contains only additions for its stage. Creative storyboard drafts also need `scratch/plan.json`.

```bash
# A recommended style stops for confirmation
python3 tools/deliver.py story draft-story pending --style recommend

# Continue after confirming the original proposal
python3 tools/deliver.py story pending ready-story --style confirm

python3 tools/deliver.py storyboard draft-board ready-board --locked ready-story
python3 tools/deliver.py direction draft-direction ready-direction --locked ready-board
python3 tools/asset_plan.py ready-direction
python3 tools/deliver.py generation draft-generation ready-generation --locked ready-direction --assets preview --preview
```

With an explicit user style, use `--style specified` on the story command. Creative storyboards require a confirmed `visual-style.json` matching the project. For an extraction or external script without a confirmed style, preserve the original and use the story commands above to save a confirmed copy.

`asset_plan.py` stays offline and plans continuity assets. These commands require a version containing `tools/asset_plan.py`. Verify scene-level cast against actual appearances.

Use `--assets preview` for offline previews and estimates only. For shooting, use a fresh output directory and replace the value of `--assets` with the confirmed strategy of `existing`, `generated`, `mixed` or `text-only`. The separate `--preview` flag requests adapter previews. A prompt-only asset plan can end before generation.

Read `delivery-check.json` after every stage. Only `ready` can be handed off. A `pending_style` receipt needs style confirmation and `blocked` needs the listed check repaired. Registered reference images update the directed copy before generation.

The final `output.json` contains project, story, storyboard, direction, and generation jobs. The asset plan is stored separately in `asset-plan.json`. Requests are in `preview.json` and native timings in `native-track.json`.

</details>

<details>
<summary><strong>Estimate, resume, select, and export video</strong></summary>

Run these templates from project root. Replace the generation directory, IDs, rate, and output path. Estimates use the current account configuration's per-second price. Currency is `CNY` or `USD`. Repeat `--job` to select more jobs, or omit it for all jobs.

```bash
python3 tools/video_execute.py quote GEN quote.json --model minimax-h3 --job J01 --currency CNY --rate RATE --basis "BASIS"
```

After reading [execution and authorization guidance](skills/pooo-generation/execution.md) and receiving explicit authorization, create `approval.json`. The paid submission command is `python3 tools/video_execute.py execute GEN quote.json approval.json`.

```bash
python3 tools/video_execute.py resume GEN quote.json approval.json
python3 tools/video_edit.py --generation GEN --selection selection.json NEW_CUT
```

`{"J02":2}` chooses J02's second take. Omit `--selection` when no retake or external replacement exists. For your own footage use `--plan`. See [editing guidance](skills/pooo-editing/SKILL.md).

</details>
