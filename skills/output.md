# Output files

Read this when a Pooo Skill produces results. Apply the user's explicit output location and format first. If the user asks for chat only, return the result in the conversation without writing files.

## Locate tools and the workspace

The Pooo root is the folder containing this file's parent `skills/` alongside `tools/`, `contracts/` and `examples/`. For an installed Skill, go up from `skills/pooo-*/SKILL.md` to that root. Use it for bundled examples and tool commands, regardless of the agent’s working directory. Keep the user's original working directory as the creative workspace. Resolve inputs and output paths there before running tools with absolute paths. Never store work, drafts or credentials in the installed suite.

## Choose the task folder

1. Use the directory the user specifies. Resolve relative paths from the creative workspace. An explicit filename without a directory can be placed in the task folder.
2. Otherwise, reuse the task folder when the user continues the same production and its location is known from the conversation or from supplied Pooo result files. A source video or novel's folder is not automatically the task folder.
3. For a new task, create a unique folder under `results/` in the creative workspace. Use a short name based on the story or brief, with a local timestamp to avoid collisions, for example `results/20261220-103000-stone-village/`. Add a suffix if it already exists. If the previous task is unclear, create a new folder and tell the user where it is.

## Save and reuse results

- Creating and delivering user work requires no Git repository or Git commands. Keep generated files local, including files in custom output folders. Never stage, commit or push them unless the user explicitly requests that operation for those files.
- Save each completed section as UTF-8 JSON in the task folder. Use `project.json`, `story.json`, `storyboard.json`, `direction.json` and `generation.json` for their respective sections. Save project context when it is created or changed. Leave unchanged files in place.
- Pass the same folder and the relevant completed files to the next Skill. Use the user's selected inputs and keep IDs consistent. When an upstream result changes, flag affected downstream files as needing review. Do not silently combine stale results.
- For file delivery use [the gate](workflow.md#file-delivery) with a new stage subfolder inside the task folder. It assembles output.json at generation and checks it before publication. Do not fill missing sections with invented data. If only some stages are complete, save those sections and report what remains.
- Avoid overwriting existing files unless the user requested an update or overwrite. If a filename is already in use, save under an unused suffix such as `story-2.json` and tell the user which file is current. Use the selected files when assembling the bundle.
- Report the actual folder and filenames. If file writing is unavailable or blocked, return the requested content in the conversation and explain that it was not saved. Optional readable drafts such as `plot.md` are saved when requested.

## Editorial handoff

For storyboard, direction or generation, include a compact timeline in the response alongside the unchanged JSON format unless JSON-only was requested. Join by shot ID. Show absolute [in, out) seconds from zero, subject/action and purpose, then available framing/movement, outgoing cut cue, post sound/text and job ID. Identify pending stages. Derive ranges cumulatively from durations (from frame boundaries in extract mode), rounding only for display. Verify the last out against the target and each job against its covered shots. Never add derived keys to the schema.
