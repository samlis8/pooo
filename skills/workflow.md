# Shared production workflow

Use [external inputs and reference locks](external-input.md), [files and editorial delivery](output.md) and the relevant definitions in [the contract](../contracts/production.schema.json). Use [the suite root for tools and the user workspace for outputs](output.md#locate-tools-and-the-workspace). Work only within requested stages. Pause at user gates. For chat-only or restricted formats honor the presentation request.

## Facts once

1. Bind the user's selected versions. Keep originals. Preserve project IDs, reference locks and explicit constraints. Story owns events, speakers, words and source evidence. Board owns edit order, endpoints and the matching timed story and timeline. Direction owns staging and post decisions. Generation owns job grouping and model bindings. Treat estimates and proposed corrections as proposals. Never silently change an approved fact.
2. Join by ID. Compute intervals from the selected files, using [in, out) throughout. Read successive shots together. Keep separate copies of a prop distinct. If sources disagree, identify the exact conflict, affected IDs and smallest correction at its owning stage. Continue unaffected work. Never make a blocked sequence look ready. Ask only for indispensable decisions or evidence.

## Visual continuity

Use the selected story directory intact. For new productions follow [story style confirmation](pooo-story/SKILL.md#confirm-the-visual-style). A pending_style receipt ends the run before boarding, even on exit 0. The gate carries visual-style.json beside production files. Keep the confirmed project.visual_style through framing, direction, asset preparation and generation. Write scene details without a second global treatment. Review free text and references for conflicting aesthetics. Resolve a style change at story in a new version. Before [creative storyboarding](pooo-storyboard/SKILL.md#creative), require a confirmed visual-style.json even for older stories, video extractions and external scripts. Faithful source-shot reconstruction preserves the original look without a new choice. Standalone downstream work on existing boards keeps its original interface and locks.

## Reference planning

Between direction and generation, including external directed inputs, [review the asset inventory and confirm the route](pooo-assets/SKILL.md#plan-and-confirm). Image production is optional. Do not require this step for earlier standalone stages, editing existing footage or recovering submitted tasks. Carry the selected strategy to generation with `--assets`. The gate derives asset-plan.json and checks it against the actual jobs.

## Create → check → stop

- **Creator** — Deliver one playable draft. Choose rhythm, emphasis and camera within the selected look. No quotas, compulsory alternatives or forced revisions.
- **Mechanical checks (P0)** — Validate shape, references, times, coverage and applicable adapter limits with the stage tools. User locks, source fidelity and physical possibility also matter and require human or model judgment. A successful command proves only its checks.
- **Editor (P1)** — Read the brief and primary material before the draft. Follow the published scene in order, including cuts and offscreen action. Report only concrete failures of comprehension, playability or execution. Use fresh context where available and authorized, otherwise label self-review. Give the creator location, evidence, impact and owner, never a prescribed replacement sentence. Style alternatives (P2) stay optional.
- **One repair at most per stage** — Keep a sound draft unchanged. For actual issues preserve the draft in scratch, correct affected content and its dependencies once, then revalidate. Mechanical serialization fixes may not change creative decisions. If still blocked, state what failed and stop the affected path. Do not loop. Keep a short review note in scratch with review type, actual issues, disposition and remaining risk. No additional mandatory forms. Keep diagnostics outside production JSON. Report unavailable checks honestly.

## File delivery

Use [deliver.py](../tools/deliver.py) from the project root for each requested file stage. Stage the selected versions under canonical names in a fresh draft directory. After story, always use `--locked INPUT_DIR` pointing to the previous ready directory or all approved external upstream sections (including applicable sidecars). Never include superseded files. For a new creative board provide scratch/plan.json. The gate derives and verifies both timing files, the complete generation bundle and requested previews. Do not hand-copy these projections.

Pass applicable locks and evidence: `--keep-total`, repeated `--lock-beat ID`, `--source EXCERPT` for a single novel excerpt, `--extract-duration SECONDS` only for a verified full unretimed extraction. For generation use `--flf` when FLF is required and `--preview` for both adapters or repeated `--model NAME` for selected ones. Supply a locked profile.json when provided.

Run once. Read exit status and NEW_DIR/delivery-check.json. Exit 0 and ready after disk readback authorize only the checked files. This gate performs its own single mechanical repair pass, separate from editorial review. On nonzero, missing receipt or unavailable tool, mark blocked, retain the draft, give the specific causes and stop dependent stages. Do not retry, hand-patch, or publish partial work as ready. Explain any changes and link the actual output directory. A blocked upstream must not be reused as input.
