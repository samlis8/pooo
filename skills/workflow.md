# Shared production workflow

Use [external inputs and reference locks](external-input.md), [files and editorial delivery](output.md) and the relevant definitions in [the contract](../contracts/production.schema.json). Run tools from the project root. Work only within requested stages. Pause at user gates. For chat-only or restricted formats honor the presentation request.

## Facts once

1. Bind the user's selected versions. Keep originals. Preserve project IDs, reference locks and explicit constraints. Story owns events, speakers, words and source evidence. Board owns edit order, endpoints and the matching timed story and timeline. Direction owns staging and post decisions. Generation owns job grouping and model bindings. Treat estimates and proposed corrections as proposals. Never silently change an approved fact.
2. Join by ID. Compute intervals from the selected files, using [in, out) throughout. Read successive shots together. Keep separate copies of a prop distinct. If sources disagree, identify the exact conflict, affected IDs and smallest correction at its owning stage. Continue unaffected work. Never make a blocked sequence look ready. Ask only for indispensable decisions or evidence.

## Create → check → stop

- **Creator** — Deliver one playable draft. Choose rhythm, emphasis, camera and style for this brief. No quotas, compulsory alternatives or forced revisions.
- **Mechanical checks (P0)** — Validate shape, references, times, coverage and applicable adapter limits with the stage tools. User locks, source fidelity and physical possibility also matter and require human or model judgment. A successful command proves only its checks.
- **Editor (P1)** — Read the brief and primary material before the draft. Follow the published scene in order, including cuts and offscreen action. Report only concrete failures of comprehension, playability or execution. Use fresh context where available and authorized, otherwise label self-review. Give the creator location, evidence, impact and owner, never a prescribed replacement sentence. Style alternatives (P2) stay optional.
- **One repair at most per stage** — Keep a sound draft unchanged. For actual issues preserve the draft in scratch, correct affected content and its dependencies once, then revalidate. Mechanical serialization fixes may not change creative decisions. If still blocked, state what failed and stop the affected path. Do not loop. Keep a short review note in scratch with review type, actual issues, disposition and remaining risk. No additional mandatory forms. Keep diagnostics outside production JSON. Report unavailable checks honestly.
