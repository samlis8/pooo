# Reference image production

## Plan offline

Start with [a review package](manifest.md). A text-only plan needs no --source. Give each missing image or boundary a stable ID, a target, usage, preserve/vary and a self-contained prompt. Reuse confirmed media. Keep separate IDs for variants and rejected attempts. If a hosted reference already exists, verify it with the user before proposing a replacement.

Design for the intended use. Make identity and wardrobe legible for a character, spatial relationships and light for a location, scale and working parts for a prop, and the exact pose, contact and screen direction at a cut for a keyframe. Distinguish source facts from proposed design choices. Do not invent a locked cut for a standalone brief.

Follow [shared model setup](../model-setup.md) before actual generation. Create a task-local recipe. Use the user’s compatible profile from [the catalog](../../tools/image_profiles.json) by reference count, aspect ratio, cost and requested look. Check current model schema and price before spending. Each entry represents a single-output, per-image contract. Other protocols or metering require a verified adapter. Never drop inputs to fit a profile.

In this example the user chose Qwen Image 3.0 Pro for the two standalone images and Seedream 4.5 for the arrival frame that combines both references.

```json
{
  "profile": "qwen-image-3-pro", "ratio": "16:9", "style": "雨夜写实电影，冷蓝雨幕，暖色灯光。",
  "images": [
    {"id":"guide","ratio":"3:4","prompt":"向导全身定妆，短发，深蓝雨衣，右手持黑伞，面向画右。"},
    {"id":"pier"},
    {"id":"arrival","profile":"seedream-4.5","refs":["guide","pier"],"prompt":"图1保留向导面容、雨衣和右手黑伞，图2保留木栈桥和灯柱位置。首帧向导左脚刚踏上栈桥，右脚仍在船上，面向画右。"}
  ]
}
```

For a linked production with a confirmed visual-style.json, always pass the full direction directory to prepare_assets.py. Omit recipe.style. Choose [applicable style phrases](prompts.md#write-the-complete-prompt) on the manifest item before preparing the package. Preview inherits the full style when no selection is supplied. Write overrides as complete bodies without a style header. Rebuild the package and quote after a style change. Review the actual look of existing candidates before reusing them.

An entry may override profile, ratio and prompt. Otherwise use the recipe defaults and the item's brief. Check the final text and any review warnings. Overrides must satisfy the original subject and term checks. The title and usage are never added automatically. List dependencies first and specify each numbered input's role. Existing candidates are skipped as outputs. A missing dependency blocks its consumer until a new review and quote.

```sh
python3 -B tools/asset_images.py preview PACKAGE NEW_QUOTE RECIPE.json
```

Present NEW_QUOTE/index.html and quote.json. Review the actual upload copies under inputs, especially fine details after compression. asset: IDs in the request preview represent ordered local files. Preview uses no token or network. Show the total and the immediately actionable subset. Stop here unless the user explicitly approves the specific purchases and transmission of the selected references.

## Produce and review

Record the approved quote digest from preview, selected jobs, spending ceiling in the quoted currency and exactly the input IDs authorized for this batch. For example, after approval of only the first image at the indicated price:

```json
{"quote_sha256":"<digest>","jobs":["guide"],"max_usd":"0.04","approved_refs":[]}
```

Use separate quotes for CNY and USD. For `qwen-image-2.1-turbo` and `qwen-image-2.1-pro` use `total_cny` and approve with `max_cny`. Replicate uses `total_usd` and `max_usd`. Its `qwen-image-3-pro`, `qwen-image-2` and `qwen-image-2-pro` accept at most one reference. Keep the chosen provider and model version explicit when comparing quotes.

Read DASHSCOPE_API_KEY (Beijing) or REPLICATE_API_TOKEN through shared setup from the process environment or private user file. Never put it in project files, output or prompts. The budget check covers the local estimate. Provider charges may vary. A changed quote requires fresh consent.

```sh
python3 -B tools/asset_images.py execute PACKAGE NEW_QUOTE APPROVAL.json
```

Each quote directory allows one batch. On interruption inspect run/*.attempt.json and provider history before any further purchase. Never retry automatically. Review run/review/index.html for identity, composition, physical state and prompt fidelity. Present failures and preserve successful candidates. For the next batch use run/review as PACKAGE, quote again in a fresh directory and obtain approval including the chosen references. Discarded variants must not become inputs. For final handoff use the separate [registration](manifest.md) with the reviewed package hash and local PNG selections for Seedance or verified HTTPS URLs. A temporary prediction URL is not a durable handoff.
