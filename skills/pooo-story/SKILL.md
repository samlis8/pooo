---
name: pooo-story
description: Create an original short drama from a brief, adapt a novel, extract or rework video events, or revise an existing story (原创短剧、小说改编、视频剧情提取、剧情改写). Deliver project context and filmable story beats.
---

# Story

Read and follow [the shared output rules](../output.md) to choose the task folder and save results.

For external story material, follow [the input rules](../external-input.md) before working on the story.

Read `$defs.project` and `$defs.story` in ../../contracts/production.schema.json. Keep story and project context separate. Preserve existing IDs when revising. Honor explicit presentation limits throughout: for story-only prose or JSON-only requests, omit extra commentary and show only the requested content.

## Route by intent, then by evidence

Read only the applicable references below. A source can be a record to preserve, material to adapt or just inspiration. Apply explicit locks before defaults. Ask only when a missing decision blocks useful work. Keep routing and diagnostics internal.

| User intent | Work to do |
|---|---|
| Invent from an idea, including a style or theme reference | [Original creation](references/original-creation.md), then the creative pass. Inspect supplied references for locked features. |
| Turn a novel into drama | [Novel adaptation](references/novel-adaptation.md), then the creative pass within its fidelity limits. |
| Extract a video or describe what occurred | [Video evidence](references/video-extraction.md), then preservation checks only. |
| Shorten, rewrite or recreate the story of a video | [Video evidence](references/video-extraction.md) first, then the creative pass on a separate copy. |
| Organize an existing script or preserve a source verbatim | Preserve supplied events, lines and timing. Use the relevant evidence rules. Only rewrite when requested. |

For mixed sources assign each a role. An inspiration-only reference does not make invented events source facts. For revision keep existing IDs, confirmed content and unaffected beats. Treat user-provided constraints on format, pace, duration, dialogue and ending as binding. Do not import novel citations into other routes or apply a commercial hook, vertical default, speech estimates or competing rewrite to faithful video extraction.

## Shared handoff

- Track actor, action, physical place, objects, and what each participant can know. Split on actual changes of playing location, reuse IDs on return. A mentioned place alone is not a move. Record supported character changes without inventing an arc. Preserve uncertainty, especially when cause or identity is unclear.
- For creation and authorized rewrites, complete [editorial review](references/editorial-review.md) and [performance timing](references/performance-timing.md), including for a short prompt. For preservation verify evidence, omissions, sequence and source timing directly. Use supplied timings where available. Label any unavoidable estimates.
- Validate the selected pair with `python3 tools/review_story.py PROJECT_JSON STORY_JSON` from the project root plus applicable route flags. If tools or writes are unavailable perform feasible checks in memory and disclose limitations. Keep working records out of production JSON. Never claim checks you could not run.
- Deliver the reviewed project and story under the output rules. When format permits, include story, timing basis, one relevant editorial choice or observation, omissions and uncertainty. Respect prose-only and JSON-only requests. Stop before storyboarding for staged approval.
