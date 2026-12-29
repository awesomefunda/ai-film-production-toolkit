# Manifest reference

A project manifest is UTF-8 JSON. Start with examples/generic/batch.json. No provider credentials, local user paths or external links are needed.

| Field | Meaning |
|---|---|
| title | Project display name; optional descriptive metadata |
| start_seconds | Timeline offset for a batch (default 0); does not add padding to a stitched file |
| take_seconds | Default shot length (default 8) |
| style | Project-wide aesthetic/reference direction |
| picture_rules | Optional project-wide override for picture prompt guidance |
| output | width, height (even pixels), fps (1–120). Default 1280x720 and 24 fps |
| generation | provider/model names, outputs (positive integer), optionally estimated_cost_per_output |
| budget | Optional unit, limit and estimated_cost_per_output. Example unit "credits" or "USD"; estimates only |
| speakers | Map of user-defined speaker IDs to performance/voice descriptions; empty for silent projects |
| takes | Ordered shot array, each with unique filename-safe id and a visual description |

Each take may specify scene, duration_seconds (0.1–600), reference, visual, sound, and generation overrides. All dialogue is an optional array of lines with speaker (must be declared in speakers), text, start and end (seconds relative to the start of that take), and optional delivery. Overlapping dialogue is permitted for multi-speaker scenes. The prompt separates production sound from post-production speech; audio is assembled independently.

## Selection map

A JSON object maps every shot ID to a positive integer (e.g. 2 selects T001_v02.mp4) or an exact basename (e.g. final_shot.mov). Use a basename only, without folder traversal, and provide the common source folder via --clips. All and only the manifest IDs must be included. Select versions deliberately.

## Credits

A separate JSON file contains width, height, fps and cards. Each card specifies title, optional lines array, optional clip basename, and duration_seconds (minimum 2). If there is no clip, the renderer uses a plain background. If the clip is shorter, the renderer slows it to fit the reading time; it does not generate new motion. Preview credit text for fit and readability.

## Budget

Each shot's estimated cost equals number of outputs times the quoted cost per output (shot override, then project generation override, then budget default). The local ledger records actual quoted attempt costs separately and reserves estimated first-pass cost for remaining shots. It cannot access a provider's live credit balance. Omitting budget allows cost tracking without a cap. Use one ledger per approved manifest.
