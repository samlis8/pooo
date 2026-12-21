---
name: pooo-story
description: Create an original short drama from a brief, adapt a novel, extract or rework video events, or revise an existing story (原创短剧、小说改编、视频剧情提取、剧情改写). Deliver project context and filmable story beats.
---

# Story

Follow [the common workflow](../workflow.md) for project and story. Preserve IDs on revision. Honor prose-only and JSON-only requests.

## Route by intent, then by evidence

Read only the applicable references below. A source can be a record to preserve, material to adapt or just inspiration. Apply explicit locks before defaults. Ask only when a missing decision blocks useful work. Keep routing and diagnostics internal.

| User intent | Work to do |
|---|---|
| Invent from an idea, including a style or theme reference | [Original creation](references/original-creation.md), then the creative pass. Inspect supplied references for locked features. |
| Turn a novel into drama | [Novel adaptation](references/novel-adaptation.md), then the creative pass within its fidelity limits. |
| Extract a video or describe what occurred | [Video evidence](references/video-extraction.md), then preservation checks only. |
| Shorten, rewrite or recreate the story of a video | [Video evidence](references/video-extraction.md) first, then the creative pass on a separate copy. |
| Organize an existing script or preserve a source verbatim | Preserve supplied events, lines and timing. Use the relevant evidence rules. Only rewrite when requested. |

For mixed sources separate locked evidence from inspiration. Preserve unaffected beats. Split actual changes of playing location, reuse IDs on return and distinguish a mentioned place from an arrival. Track what each person knows. Do not invent motives or arcs in an extraction.

## Deliver

For invention and authorized rewrites use [creative review](references/editorial-review.md). Preserve-only tasks use evidence checks and supplied times, without creative defaults. Validate the selected pair with `python3 tools/review_story.py PROJECT_JSON STORY_JSON` and applicable source or timing flags. Save project.json and story.json. When format permits, explain timing, omissions and uncertainties.

Finish file delivery through [the offline gate](../workflow.md#file-delivery) with `python3 tools/deliver.py story DRAFT NEW_DIR` and applicable flags. Only a ready receipt permits handoff.
