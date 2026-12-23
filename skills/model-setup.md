# Shared image and video setup

Run from the Pooo project root. Keep this decision separate from visual style, spending approval and acceptance of generated media.

## Choose before generating

1. Skip setup for writing, asset inventory, user-supplied images, prompt-only work, offline previews and editing. For an estimate only, get the desired model but do not require a key or save a preference. Never create a user directory just to inspect it.
2. For generation, show the asset list or video jobs first. Run `python3 tools/pooo_config.py status` to see saved choices without creating files. Honor an explicit choice immediately. Otherwise identify the saved default and offer to change it. If no choice exists, **pause** for the user to select or accept a recommendation. Do not silently choose the first catalog entry.
   - Images use [image profiles](../tools/image_profiles.json). Offer Seedream 4.5, Nano Banana, Qwen Image 2 or 2 Pro via Replicate, Qwen-Image 2.1 Turbo or Pro via DashScope (Beijing), the user's own pictures, prompts only or skipping images. Allow different models for characters, props and scenes via per-image profile overrides.
   - Video uses [video profiles](../tools/model_profiles.json). Offer MiniMax H3 or Seedance, or request previews only. Keep image and video preferences independent.
   - For a custom model check that the installed catalog and adapter support the requested protocol, inputs, credential and pricing. If unsupported, explain the gap and offer exportable prompts. Never send an existing key to an arbitrary endpoint.
3. On first selection for generation or an explicit setup request, run `python3 tools/pooo_config.py select image MODEL` or `python3 tools/pooo_config.py select video MODEL`. Use the selected profile ID. Tell the user this is a reusable local preference. If a saved preference exists but its key file has been removed, use init to restore the blank template. For a one-off override use `init` if needed and set the explicit profile in the recipe or quote without changing the saved default. To prepare files without choosing a model use `python3 tools/pooo_config.py init`.

## Let the user enter credentials

- Initial setup creates missing files in the current user's home directory. It never prompts for a secret in chat. If the host restricts home-directory writes, request only the access needed to run the setup command. Never fall back to writing secrets inside the project.
- The returned `key_file` is an absolute path. If the selected credential is missing, **pause before execution**. Give a clickable local link to that file and the exact variable name. For example, “请在本地文件中填写 REPLICATE_API_TOKEN 等号右侧，保存后回复「已配置」。请不要把密钥发到聊天里。” Link to [Replicate tokens](https://replicate.com/account/api-tokens) when appropriate. Continue independent offline work.
- Use `REPLICATE_API_TOKEN` for Replicate, `DASHSCOPE_API_KEY` for [Alibaba Cloud Model Studio in Beijing](https://help.aliyun.com/zh/model-studio/get-api-key), `MINIMAX_API_KEY` for MiniMax and `ARK_API_KEY` for Seedance. A nonempty environment variable takes priority over the corresponding entry in `~/.pooo/.env`. Never read the file into chat, print the environment, request a screenshot, put a token on the command line or copy credentials into a quote.
- After the user saves, run `status` again. For one-off overrides check the corresponding variable in the returned credentials map. “Configured” means present only. If the user requests account verification, run `python3 tools/pooo_config.py verify image` or `verify video` for the selected saved model. This sends an authenticated GET to the provider's account, model-list or task-list endpoint. It does not submit media. A successful read does not prove model entitlement, credit, or successful generation. For a 401 check the reported source and ask the user to update that credential locally. Report other connection or permission errors separately.

## Return to the original workflow

When using saved preferences omit the top-level image recipe profile or video --model so the quote locks the saved choice. Explicit one-off choices go in the recipe or --model. Preserve each item's override. Changing a model for planned work requires a fresh estimate and fresh approval. The saved default cannot redirect an existing quote, alter a submitted task or authorize uploads. Resume existing tasks with their original provider. Follow [image approvals](pooo-assets/images.md) or [video approvals](pooo-generation/execution.md) before generating.
