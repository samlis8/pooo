# Native audiovisual input

The assistant prepares this sidecar. Keep generation job prompts visual only. The gate adds the native audio section before building the five-section bundle and requests. Never copy the script into the visual text. Keep the exact role IDs. Example for one sentence heard before the speaker appears:

```json
{
  "language": "普通话",
  "voices": {"guide": {"name": "向导", "timbre": "青年女声，清亮偏低，咬字利落"}},
  "cast": {"crossing": ["guide", "guest"]},
  "visibility": {"bank": ["off"], "boat": ["on"]},
  "required_images": {}
}
```

- Use one stable voice description per speaking character across jobs. Names and timbre are performance choices; preserve user locks. Language follows the original performance. Keep emotion and words in story.
- Cast maps each job to its visible character IDs. Include non-speaking people. Visibility maps each shot containing speech to one on/off entry per timeline dialogue_ref, in the same order, including carries. Use on when the speaker is visibly speaking, off for an offscreen voice. A listener never mouths another role's line. Do not treat written messages as spoken without upstream authorization.
- Set required_images to a map from job IDs to mandatory registered URIs when needed. Actual bindings remain in the job. For external sources supply the approved editorial timeline with the other locked files. Obtain missing speech timing upstream.
- The compiler uses (beat ID, line index) to join carries. It copies tone and exact words once, transforms absolute intervals into job-local intervals and records all visible and offscreen portions. Inspect native-track.json for asset IDs, available and bound references, entry/exit, language and voice decisions. Unbound text-only assets are continuity risks, never proof of consistency.
- For new native projects include the plan even in an ambient-only passage. A passage without speech still uses the director's sound. Older dialogue-free examples remain readable. Unknown model capabilities never constitute approval to submit.
