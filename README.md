# AI Film Production Toolkit

A **general-purpose, provider-neutral toolkit** for planning, producing, reviewing, and mastering AI-generated or conventionally filmed videos. Use it for short films, animation, educational videos, documentaries, marketing clips, vertical shorts, or episodic storytelling.

Turn a screenplay into versioned shots, manage a generation budget, lock picture independently from audio, generate credits, and export a technically checked master. The toolkit runs locally and does not need an account or API key of its own.

> The toolkit orchestrates local production and post-production. It does not generate footage, synthesize voices or music, automatically upload videos, call cloud APIs, or spend money. Use the video, speech, music and publishing services of your choice; import their outputs.

**No subscription, API key, cloud account, or GPU is required to run the toolkit itself.** A paid video-generation subscription may be useful for a larger AI-assisted production, depending on the provider and length.

## Prerequisites

| Requirement | Purpose | Required? |
|---|---|---|
| Python 3.11 or newer | CLI, planning, review ledger, unit tests | Yes |
| FFmpeg and ffprobe on PATH | Frame normalization, stitching, rendering, audio mixing and auditing; build must include libx264 and AAC | Yes for media commands |
| Git | Version control; GitHub account only if you want to host the code | Optional |
| Pillow 10+ and a local TrueType/OpenType font | Rendering title and credits cards | Optional |
| Video sources | Own footage, authorized assets or output from your preferred video generator | Required for picture rendering |
| Audio sources | Full-length aligned voice/dialogue and/or music/ambience stems; original or appropriately authorized | Required for audio mixing |
| Video playback application | Human review of motion, narration, sync and continuity | Recommended |

Official installers: [Python](https://www.python.org/downloads/), [FFmpeg](https://ffmpeg.org/download.html), [Git](https://git-scm.com/downloads). For Windows, ensure both `ffmpeg.exe` and `ffprobe.exe` are on your PATH.

Install Python and FFmpeg via the official distribution or a trusted package manager. Windows, macOS and Linux are supported by the core CLI; this version has been tested locally on Windows with Python 3.14 and FFmpeg 8.0.1. CI is configured for Python 3.11 on Linux. No GPU is required for the planning and FFmpeg tools; rendering performance depends on your machine and chosen resolution. A separate AI video provider may require an account, subscription, credits, and/or a GPU. For source separation or local voice generation, install and configure your own compatible tools separately.

Plan adequate disk space for raw clips, versioned renders, intermediate media, stems and final exports. A several-minute 720p project may need multiple gigabytes depending on bitrate and retakes. The toolkit intentionally keeps binary assets out of Git.

### Accounts and subscriptions

| Workflow component | Free/local option | Optional paid service |
|---|---|---|
| Script, shots, storyboard and reference planning | Write the manifest yourself; any editor | ChatGPT Plus/Pro or another assistant for larger creative projects |
| Video footage | Own camera footage, authorized clips, or a supported local generator | Google Flow with an eligible Google AI plan and credits, or another video generation provider |
| Narration/dialogue | Your own recordings, or authorized local TTS | A speech service with suitable voices and terms |
| Music, ambience and effects | Original recordings or appropriately licensed assets | A sound/music provider with suitable output rights |
| Editing and encoding | Python, FFmpeg and optional Pillow; no subscription | Professional NLE/editor only if desired |
| Publishing | YouTube channel, GitHub account where needed | No premium subscription is needed for ordinary uploads |

For a production similar to Mango Island, use an AI assistant for planning/reference development, Google Flow for manual video generation, separate voice and sound sources, and this local toolkit for assembly and QC. **Neither ChatGPT nor Flow is a hard dependency.** AI credits, regional availability, and generation limits change; verify in the actual account before spending. See [subscriptions, planning and cost estimation](docs/SUBSCRIPTIONS.md) for official links, example budget math and provider-independent alternatives.

### Setup

Clone or extract the repository, then from its root:

~~~bash
git clone https://github.com/awesomefunda/ai-film-production-toolkit.git
cd ai-film-production-toolkit
~~~

~~~bash
python -m venv .venv
~~~

Activate the environment:

- Windows PowerShell: `.\.venv\Scripts\Activate.ps1`
- macOS/Linux: `source .venv/bin/activate`

~~~bash
# Optional: only needed for rendering title and credits cards
python -m pip install -r requirements-optional.txt

# Check installed tools and run tests
python film.py doctor
python -m unittest discover -s tests -v
python film.py plan examples/generic/batch.json
python film.py prompt examples/generic/batch.json T001
~~~

### Run a no-subscription demo

~~~bash
python demo.py
~~~

This creates a new folder at `outputs/smoke-demo/`, generates two short technical test-pattern clips plus a calibration tone locally, then stitches, mixes, exports and audits them. It calls no remote providers. Use a different `--directory` for each rerun.

### Start your own reusable project

~~~bash
python film.py init projects/my-short-film --title "My Short Film"
python film.py plan projects/my-short-film/batch.json
python film.py prompt projects/my-short-film/batch.json T001
~~~

The project receives isolated manifest, selection and credits files plus local input/output folders. Replace the sample shots, style, dialogue, output format, provider, budget and credits with your own. To produce a vertical video, change output width and height to appropriate even values (e.g. 720 x 1280) and use the same aspect ratio for credits. Use one project directory per film/episode. For larger films, plan in manageable batches and assemble the batch workprints with another manifest.

## Architecture and workflow

~~~text
Story / brief / style / cast
       |
       v
Shot manifest --> plan & prompt --> manual video generation or source footage
       |                               |
       +--> approval & cost ledger     v
                              versioned takes / review
                                       |
                                       v
                               selected picture lock
                                       |
                     dry dialogue + score + ambience
                                       |
                                       v
                           audio master + title/credits
                                       |
                                       v
                          review export + technical audit
                                       |
                                       v
                           manual private upload / release
~~~

| Stage | Function |
|---|---|
| Plan | Specify your project style, cast, take timings, resolution, FPS, generation provider and optional budget. |
| Generate | Copy the prompts into the provider of your choice (or shoot/import footage). Save each version locally. |
| Review | Inspect actual playback, reference consistency, details, and sound. Record retakes and costs. |
| Picture lock | Stitch selected clips, normalizing dimensions/FPS while preserving source files. |
| Post-production | Record or obtain separate dialogue, music, and effects; align and mix independently of picture. |
| Credits | Generate configurable text cards with moving clip backgrounds or solid backgrounds. |
| Master/QA | Mix audio, create lightweight previews, measure levels, and manually check final playback before release. |

## Quick tutorial (generic example)

The example **The Lantern** uses two different speakers and shots of 6 and 8 seconds. It does not require any Mango Island assets or provider-specific account. Start by copying the example JSON files into your own project directory and updating them.

### 1. Plan and generate

~~~bash
python film.py plan examples/generic/batch.json
python film.py prompt examples/generic/batch.json T001
~~~

See [manifest reference](docs/MANIFEST.md) for all supported fields. You can choose different providers/models per shot, variable durations, multiple speakers, custom output dimensions including vertical video, and optional credit or currency budgets.

### 2. Track generation costs (optional)

Use a separate ledger per manifest. Reserve the actual quoted total cost for the attempt (all outputs) before submitting it to a provider. Count even rejected or unresolved reservations and keep enough budget for outstanding first passes.

~~~bash
python film.py ledger examples/generic/batch.json --ledger media/source/ledger.json approve
python film.py ledger examples/generic/batch.json --ledger media/source/ledger.json reserve T001 --cost 10
python film.py ledger examples/generic/batch.json --ledger media/source/ledger.json review T001_v01 --status accepted --file media/source/takes/T001_v01.mp4 --notes "Reviewed motion and continuity."
python film.py ledger examples/generic/batch.json --ledger media/source/ledger.json status
~~~

The ledger is local, conservative and single-writer. It does not verify charges with the provider, or automatically approve footage. Use `provisional` for a selection pending complete review and `rejected` for failed shots. For a materially changed script, start a new ledger rather than silently reusing old approval.

### 3. Stitch the picture

Save approved takes as `T001_v01.mp4`, etc., in `media/source/takes/`. Edit the selection file to map each take ID to the selected version number or explicit filename.

~~~bash
python film.py stitch examples/generic/batch.json --selections examples/generic/selections.json --clips media/source/takes --output outputs/picture.mp4
~~~

This is deliberately **picture-only**. The original media remains intact. The example expects clips with actual durations of 6 and 8 seconds. Trim or conform mismatching sources before stitching.

### 4. Render end credits (optional)

Create a card manifest with your own titles, credit text, slide durations and optional moving footage. Pass the path to an installed font.

~~~powershell
python film.py credits examples/generic/credits.json --clips media/source/takes --font C:/Windows/Fonts/segoeui.ttf --output outputs/credits.mp4
~~~

On macOS/Linux, substitute a local font path. The result is a **picture-only credits sequence**. To append it, use a second shot manifest with one take per clip (the main picture and credits) and set their duration to the actual lengths; stitch as usual. Alternatively, append via your editor. Align the final audio stems to the complete picture including credits.

### 5. Mix audio

Supply full-length audio stems (including silence where appropriate), aligned to your picture. The voice stem can contain multiple speakers, or be omitted for a music-only film. The bed stem can contain pre-balanced music and natural sound, or be omitted for dialogue-only video.

~~~bash
python film.py mix --picture outputs/picture.mp4 --voice media/source/narration.wav --bed media/source/music-and-ambience.wav --output outputs/master.mp4
~~~

Control relative gain with `--voice-db` and `--bed-db`; control mastering targets with `--lufs` and `--true-peak`. Defaults are approximately −16 LUFS and −1.8 dBTP, not a guarantee of precise post-AAC loudness or a requirement for any platform. Loudness normalization is two-pass; the encoded picture is copied unchanged in the mixing step. Very quiet/silent stems may not be suitable for normalization. For silent projects use the picture-only output.

### 6. Review and audit

~~~bash
python film.py review outputs/master.mp4 --start 0 --seconds 14 --output outputs/review.mp4
python film.py audit outputs/master.mp4
~~~

The toolkit never intentionally overwrites existing output media. Inspect technical metadata and listening quality separately; a loudness audit cannot confirm correct pronunciation, emotional delivery, anatomical realism, or all copyright issues.

## Repository layout

~~~text
film.py                          Generic CLI and project initializer
ledger.py                        Local approval, spending and review ledger
credits.py                       Optional moving credit/title card renderer
demo.py                          No-subscription end-to-end technical demo
examples/generic/                Self-contained sample JSON manifests (no media)
docs/MANIFEST.md                 Configuration reference
docs/PRODUCTION-GUIDE.md         Production principles and quality gates
docs/SUBSCRIPTIONS.md            Optional services and budget planning
tests/                           Unit tests
.github/workflows/ci.yml          CI
requirements-optional.txt        Optional Pillow dependency
media/source/                    Local assets (ignored)
projects/                        Local project folders (ignored)
outputs/                         Rendered media (ignored)
LICENSE                          MIT license for the toolkit code
~~~

## Media, privacy and GitHub publishing

The example folder contains generic text and configuration only. Raw footage, images, music, voice samples, master videos, original production scripts, customer data, secrets, and generation ledgers are not included. Keep asset rights, source references and backup archives separate. Do not publish third-party assets without authorization. Keep media on local or authorized object storage rather than ordinary Git history.

The source code and included generic examples are available under the [MIT license](LICENSE). The license does not grant rights to any external model, service, generated media, fonts, or source assets. Follow their applicable terms. Never commit API keys, passwords, tokens, account cookies, personal paths, or private creative materials.

## Limitations

- AI generation and publishing remain manual; no particular vendor is required.
- Stills are not automatically animated. Provide video clips with real motion when the project needs it.
- The mixer expects aligned, already edited stems. It does not automatically transcribe, generate, clone or verify voices, perform scene-level score design, or remove old dialogue.
- Credit cards are simple configurable picture sequences; adapt styling or edit externally for advanced typography.
- The toolkit is independent of Mango Island and contains no project-specific files.
