# Novel adaptation

- Read the supplied text and identify the central events, relationships and outcomes for the requested scope. For long material, work chapter by chapter when useful and carry forward established IDs and unresolved threads. Request missing text when it is necessary to establish the plot.
- Default to `faithful`. Preserve core events, order, causality and outcomes. Tighten dialogue, select details and externalize supported thoughts without adding events. Keep general lore distinct from an incident happening now, and speculation distinct from fact. If a stronger opening needs reordering or invention, offer it separately. Use `adaptation` when the user permits changes to events or order, or added connective material. Report significant departures.
- Set `story.novel_source.mode` to the chosen mode. Include title and URI only when known. For each beat, set `novel_ref.kind` to `source` for a directly supported event, `adapted` for a staged or changed event based on the text, or `original` for a newly invented event in adaptation mode.
- For source and adapted beats, record the chapter and inclusive, one-based paragraph range. Number nonempty paragraphs within each supplied chapter or excerpt, excluding headings, and state the convention. Original beats have no chapter or paragraph fields. Never invent source locations.

Before drafting, separate indispensable events, causal links and locked wording from optional phrasing. In faithful dramatization preserve the meaning and distinctive voice. Unless verbatim delivery is requested, compress repeated explanations and routine speeches to the part that changes a response. Keep a necessary setup even when it is quiet. After cutting a line, replay the next reply and check pronouns, contrasts and speaker knowledge. Do not let savings erase the reason for a later choice. For preservation only, keep the original wording.

## Evidence

Before adaptation check who acts where against the text, including doors and offscreen stories. For a single excerpt add `--source FILE` to review_story.py (UTF-8, one nonempty paragraph per line, headings removed). Check the displayed passages for meaning and location. For multiple chapters verify against each chapter. Report material uncertainties or authorized departures.
