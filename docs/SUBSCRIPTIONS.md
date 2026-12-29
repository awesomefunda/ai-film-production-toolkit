# Prerequisites, subscriptions and production budgets

## What is actually required?

The local toolkit is free to run under its MIT license. Install Python 3.11+ and
FFmpeg/ffprobe with libx264 and AAC encoders. Optional title/credits rendering
requires Pillow and a font you are allowed to use. No provider account, API key,
GPU, credit card, or premium plan is needed for `film.py` or `demo.py`.
You will need actual source media for a creative production; the demo generates
test patterns and a calibration tone purely for validation.

## Example AI-assisted film workflow

1. **Planning and references.** Write scripts and shot descriptions yourself or
   use an assistant such as ChatGPT. A free account can be sufficient for smaller
   tasks; Plus or Pro offers additional capacity and tools for sustained work,
   subject to plan availability and quotas. See [ChatGPT plans](https://chatgpt.com/pricing/).
   Not every plan/account has every generation tool.
2. **Video generation.** Google Flow is one possible provider. Use an eligible
   account, supported region, and compatible browser; manually submit the
   prompts and save each generated clip. Google describes limited daily credits
   for eligible non-subscribers and additional credit allowances/access with
   Google AI Plus, Pro and Ultra. Non-subscriber access can be restricted.
   Check [Flow access and requirements](https://support.google.com/flow/answer/16353333)
   and [Flow credits and plan options](https://support.google.com/flow/answer/16526234)
   before choosing a plan. Consult the actual model picker for current cost and
   the account's remaining credits. The toolkit does not log into Flow, buy
   credits or upload files to it.
3. **Voice, music and sound.** Record your own narration and sound, import
   authorized stems, or use a separate TTS/sound generation provider. Free and
   paid options differ in available voices, quotas and usage rights. Choose a
   provider with approval for your intended distribution. No specific voice or
   music subscription is required by the toolkit.
4. **Local editing.** Python and FFmpeg handle picture assembly, audio mixing,
   review exports and audits. Pillow enables title/credits cards. A paid video
   editor is optional, not necessary for this workflow.
5. **Publishing.** A YouTube channel and normal Studio access suffice for a
   standard video upload, with account and eligibility requirements. See the
   [YouTube upload guide](https://support.google.com/youtube/answer/57407).
   YouTube Premium is not needed for ordinary uploads or releases. Upload a
   private review, resolve checks and set the correct audience/disclosures, then
   publish only when ready.

These are optional user-facing services, not API dependencies. Access to a web
subscription should not be assumed to include programmatic usage. Any future
API adapter would have its own authentication, quotas, terms and billing.

## Estimate generation budget before spending

For a project, define duration, shot lengths, number of outputs per request,
current per-output credit cost and expected retakes. For example, a ten-minute
film planned in eight-second takes needs at least 75 takes before retakes.

| Illustrative input | Example |
|---|---:|
| Planned shots | 75 |
| Initial outputs per shot | 1 |
| Quoted hypothetical cost per output | 10 credits |
| Baseline credits | 750 |
| Additional retakes (15 outputs) | 150 |
| Illustrative total | 900 |

These are example numbers, **not** a provider price quote. Different models,
resolutions, output counts and durations can have different cost. A longer
short film may need multiple batches or monthly credit cycles. Do not translate
credits to money without checking the plan's current regional terms.

Configure `budget.unit`, `budget.limit`, and
`budget.estimated_cost_per_output` in each project manifest. Update per-shot
overrides with the selected model's actual costs. Use the local approval and
reservation ledger before each attempt. Record rejected generations as spent
until you confirm refunds independently; the ledger is not a billing API.

Plan adequate disk space for downloaded clips, retakes, temporary workprints,
full-resolution masters, audio stems and backups. For a slow computer, choose
lower resolution and smaller batches; use lightweight review exports rather
than paying to regenerate the same clip at a different resolution.

Provider details and plans are subject to change; the official pages linked
above were checked on December 29, 2026. Review your own account before buying
a subscription or beginning a paid generation.
