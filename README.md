# Zoetrope

Ask for a short video in plain words and get a finished MP4. Zoetrope is a Claude Code plugin that plans, scripts, animates, scores and renders it with Python, Pillow, numpy and ffmpeg: 41 style cards, a builder, a fresh-eyes reviewer and a cold reader for the script, and QA gates that measure the finished file.

[![The 15 s zoetrope promo: five jobs, one prompt, 58 checks, a delivered file](docs/zoetrope-promo.gif)](docs/zoetrope-promo.mp4)

This promo was made with the skill itself, through the same storyboard, proof, two fresh-eyes reviews and gates as any other video. The GIF is a silent 960 px preview; it links to [the MP4](docs/zoetrope-promo.mp4) with sound (15 s, 1920x1080, -14.1 LUFS, 5.1 MB). It says 58 checks, the number on the day it was made; there are 63 now.

<p>
<picture>
  <source media="(max-width: 1011px) and (prefers-color-scheme: dark)" srcset="docs/readme/install-dark-phone.svg">
  <source media="(max-width: 1011px)" srcset="docs/readme/install-light-phone.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/install-dark.svg">
  <img src="docs/readme/install-light.svg" width="880" alt="Left, a terminal: claude plugin install zoetrope --marketplace Sagargupta16/zoetrope adds the marketplace and installs the plugin. Now in Claude Code: the zoetrope skill, the zoetrope-builder agent that draws and renders, the zoetrope-reviewer agent that checks the result, and the zoetrope-cold-reader agent that reads the script cold. Right, Claude Code: asked to make a 15 second launch video for my app, it loads the zoetrope skill and asks: How should this sound? 1) Music only 2) A narrator voice 3) Podcast-style voices (one or two hosts). Then a storyboard you approve, a proof sheet you approve, and the video, rendered, checked and delivered.">
</picture>
</p>

```bash
claude plugin install zoetrope --marketplace Sagargupta16/zoetrope
```

Then start a new session and ask for a video. It asks at most three questions, shows you a storyboard, then a proof sheet, and renders only after you approve both.

**[How it works](#how-a-video-gets-made)** | **[What to ask for](#run-it)** | **[Style cards](#style-cards)** | **[Install](#install)** | **[Requirements](#requirements)** | **[What is in it](#what-is-in-it)** | **[Studio](#studio)**

## How a video gets made

<p>
<picture>
  <source media="(max-width: 1011px) and (prefers-color-scheme: dark)" srcset="docs/readme/how-it-works-dark-phone.svg">
  <source media="(max-width: 1011px)" srcset="docs/readme/how-it-works-light-phone.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/how-it-works-dark.svg">
  <img src="docs/readme/how-it-works-light.svg" width="880" alt="How the promo video was made, one film four times. 1, the storyboard in the chat: six beats with their times, Problem, Ask, Drop, Payoff, Who does it and End card. You approve, or nothing is built. 2, the proof sheet: the builder draws a still of each beat. Its checks first say PROOF: FIX (2), two stills are fixed, then PROOF: PASS; the reviewer looks, and you approve. 3, the render: frames, music and effects become one .mp4 of 450 frames. 4, the checks: 44 checks with 0 FIX, among them safe area, contrast, reading time, flashes, loudness and sound sync. DELIVERED, 15 s, 5.1 MB, and then a reviewer looks at the file.">
</picture>
</p>

1. **Storyboard.** A table of time, beat, visuals, text and audio, with every line's reading time checked. Nothing is built until you approve it.
2. **Proof sheet.** The builder agent draws stills of every scene and runs the still-frame gates. A reviewer agent that never sees the builder's report looks at them, and then you do.
3. **Render.** Every frame, the music and the effects, in one H.264 file mastered to -14 LUFS.
4. **Checks.** Every gate that applies runs on the finished file. One that fails renames it `<name>.rejected.mp4`; a clean file is `DELIVERED` and gets a fresh review before you see it.

The picture is the real build of the promo. Its first proof came back with two texts whose reveal stopped 4 px short, so the builder fixed both and ran the proof again.

<details>
<summary><b>The six steps in detail</b></summary>

1. **Brief and style.** The main chat asks at most three questions (purpose, length and aspect, audio) and offers two or three of the 41 style cards.
2. **Storyboard gate.** A table of time, beat, visuals, text and audio. `qa.py holds` checks every line's reading time first; nothing is built until you approve it.
3. **Proof.** The `zoetrope-builder` agent copies `engine/`, writes `scenes.py` (one function per scene, a pure `draw(t)`, a registry of every text and cue) and runs `run_all.py proof`. The proof gates run on drawn frames: first frame, text registry, a purity check across processes and a lint. The run ends with one `PROOF:` line and the review sheets.
4. **Proof review.** The `zoetrope-reviewer` agent sees only the scenario and the sheets: numbered key cells, frame strips and the whole film as lanes on one time axis. `REVIEW FIX` goes back to the builder; `REVIEW PASS` goes to you for approval.
5. **Render.** `run_all.py full` pipes every frame into one H.264 encode, synthesizes and masters the sound, muxes, and runs every gate on the file. A clean file ends with an `APPROVAL:` line and one `DELIVERED` line; a failing one becomes `<name>.rejected.mp4`.
6. **Final review and approval.** A fresh reviewer checks the encoded file. `qa.py approve` binds that review to the file's content hashes, and `qa.py verify` must say `SAME` before delivery. Any later change reopens review by itself: `qa.py diff --expect` names exactly the frames and sound that changed.

</details>

<details>
<summary><b>Who does what: main chat, builder, reviewer and gates in one diagram</b></summary>

[![How zoetrope makes a video: main chat, builder agent, reviewer agent and gates, from brief to delivered file](docs/zoetrope-flow.svg)](docs/zoetrope-flow.svg)

On a phone, open the picture to zoom in. Its source is `docs/zoetrope-flow.workflow.json` (an archify workflow with source line references at commit `d29e830`, 2.7.0, which added the optional image-plate step; the two counts in it are today's).

</details>

## Run it

Ask in your own words, or name the skill first: `/zoetrope:zoetrope a 30 second launch video for <product>`. Say the length, the shape and the sound if you know them. If you leave them out it asks, and offers 30 s, 16:9 at 1920x1080 and 30 fps, with music at 120 BPM. It stops at the storyboard and at the proof sheet for your approval. Videos land in `outputs/<slug>/` under your current folder unless you name another.

| You say | What fits |
| --- | --- |
| "make a 15 second launch video for my app" | [g03-15s-product-ad](skills/zoetrope/references/styles/g03-15s-product-ad.md) or [signal](skills/zoetrope/references/styles/signal.md) |
| "a short logo sting for our brand" | [g05-logo-animation](skills/zoetrope/references/styles/g05-logo-animation.md) or [marquee](skills/zoetrope/references/styles/marquee.md) |
| "explain what git is to someone who has never used it" | [g14-what-is-git](skills/zoetrope/references/styles/g14-what-is-git.md), narrated |
| "show how our system works as a diagram that draws itself" | [blueprint](skills/zoetrope/references/styles/blueprint.md) |
| "turn these numbers into a data story, with the sources" | [ledger](skills/zoetrope/references/styles/ledger.md) |
| "a fun fact video for Reels" | [bonus-rectangle](skills/zoetrope/references/styles/bonus-rectangle.md), 9:16 |
| "an 8-bit parody of our release" | [cartridge](skills/zoetrope/references/styles/cartridge.md) |
| "a two minute narrated film about a lost city" | the [Studio](#studio) engine |
| "a 30 second map film of a famous voyage" | the Studio's globe |

It offers the two or three cards that fit best with a recommendation, and you pick.

<details>
<summary><b>Run the stages by hand</b></summary>

From a working folder that holds a copy of the engine (`cp -r skills/zoetrope/engine/. <folder>/`, then `uv run --no-project python envs.py` there once), each command run as `uv run --no-project --with-requirements requirements.txt python <command>`:

| Command | Result |
| --- | --- |
| `run_all.py proof --size 1920x1080` | Proof gates and review sheets; ends `PROOF: PASS`, `FIX` or `NOT CHECKED`. |
| `run_all.py full --size 1920x1080` | Frames, sound, master, mux and every gate; ends with `APPROVAL:` and `DELIVERED`. |
| `run_all.py audio` | Re-master and re-mux only, on the same picture. |
| `run_all.py draft` | A quick low-size motion preview to `draft.mp4`; the build files stay as they were. |
| `run_all.py full --loudness podcast`, `run_all.py alpha`, `run_all.py batch --sizes 1920x1080,1080x1920 full` | A loudness target (youtube, podcast, broadcast or a number), a transparent WebM or MOV from `draw_rgba(t)`, and one build per size in `variants/`. |
| `qa.py check out.mp4 --scenes . --size 1920x1080 --fps 30 --bpm 120` | Every gate on a finished file, one coded row each. |
| `qa.py speech narration/narration.json` | Q806 alone, right after narrating: each line transcribed by a speech model and held against its script. |
| `qa.py shots film.md` | The shot list of a film plan, before anything is drawn: every shot needs a size, a camera move, a reason and its place on the clock; then what the list lacks (nothing close, no wide, a camera that never rests). |
| `qa.py jumps out.mp4 --scenes .` | What blinks out, pops in or jumps in a single frame inside a scene, with the frames before and after (`review/jumps_NN.png`). A report: you decide which ones are meant. |
| `qa.py audiostrip out.mp4 --scenes .` | `review/audio.png`: spectrogram, loudness and cue timing for a reviewer who cannot hear. |
| `qa.py approve --review <reply>`, `qa.py diff --expect 2.5-5`, `qa.py verify` | Bind a review to the file, name what changed since, re-hash before delivery. |
| `qa.py selftest` | Every gate against its planted fault: `SELFTEST: PASS (186 fixtures, 63 of 63 codes covered, 0 expected gaps)`. `--bless` rewrites the golden frames after an intended change. |
| `plate3d.py render stage.py [--quality proof]`, `plate3d.py check --final` | Render a 3D plate for a build (half size for the proof, full for delivery), and ask whether every plate is current and final. |

From the root of a clone of this repo, with plain `python`:

| Command | Result |
| --- | --- |
| `python skills/zoetrope/engine/cards.py check` | The style router in SKILL.md, its kit list and every card count against the cards' `**Spec:**` lines: `CARDS: OK (41 cards ...)`. |
| `python scripts/check.py` | The repo gate: en or em dashes, secret-shaped strings, absolute home paths, the SKILL.md frontmatter, broken relative links in Markdown, JSON that does not parse, plugin manifest versions against the CHANGELOG head, and CR line ends. |
| `python scripts/build_pictures.py` | Draws the two animated pictures at the top of this page again. |

</details>

Each gate code, what it measures and its status on failure are in [qa-gates.md](skills/zoetrope/references/qa-gates.md); the engine's files and stages are in [engine.md](skills/zoetrope/references/engine.md).

## Style cards

A card is one look written down: its scenes with their times, palette, type, motion, sound, and what to watch out for. The skill reads the card you pick before it writes a storyboard.

<details>
<summary><b>See the 41 style cards</b>, by family</summary>

The length, shape and sound are each card's defaults; you can ask for others. "(kit)" means that working code from a finished build comes with it.

**Launch and promo** (9)

| Card | What it is | Length | Shape | Sound |
| --- | --- | --- | --- | --- |
| [g02-promo-any-tools](skills/zoetrope/references/styles/g02-promo-any-tools.md) | Noise-to-calm app promo | 48 s | 16:9 | music |
| [g03-15s-product-ad](skills/zoetrope/references/styles/g03-15s-product-ad.md) | 15 s paste-and-get product ad | 15 s | 16:9 | music |
| [g04-best-launch](skills/zoetrope/references/styles/g04-best-launch.md) (kit) | 50 s app launch film | 50 s | 16:9 | music |
| [g08-product-showreel-15s](skills/zoetrope/references/styles/g08-product-showreel-15s.md) | Brand showreel, 7 chapters in 15 s | 15 s | 16:9 | music |
| [g09-showreel-15s](skills/zoetrope/references/styles/g09-showreel-15s.md) | Generic motion-design showreel | 15 s | 16:9 | music |
| [g10-showreel-spec](skills/zoetrope/references/styles/g10-showreel-spec.md) | Spec-sheet resume reel | 15 s | 16:9 | music |
| [g23-brand-future-55s](skills/zoetrope/references/styles/g23-brand-future-55s.md) | Brand vision film with archive and 3D | 55 s | 16:9 | voice and music |
| [mobiles-deals](skills/zoetrope/references/styles/mobiles-deals.md) | 9:16 narrated deals roundup | 30 to 90 s | 9:16 | voice and music |
| [signal](skills/zoetrope/references/styles/signal.md) | Product or feature launch on interface panels | 15 to 30 s | 16:9 | music |

**Logo and titles** (5)

| Card | What it is | Length | Shape | Sound |
| --- | --- | --- | --- | --- |
| [g01-intro-masterpiece](skills/zoetrope/references/styles/g01-intro-masterpiece.md) | Brand intro, a loud day, then a quiet nook | 45 s | 16:9 | music |
| [g05-logo-animation](skills/zoetrope/references/styles/g05-logo-animation.md) | Elastic logo sting with shape morphing | 8.5 s | 16:9 | music |
| [g11-movie-credits](skills/zoetrope/references/styles/g11-movie-credits.md) (kit) | Film-style opening credits | 30 to 45 s | 16:9 | music |
| [g30-structured-self-intro](skills/zoetrope/references/styles/g30-structured-self-intro.md) | Structured 15-second self-introduction reel | 15 s | 16:9 | music |
| [marquee](skills/zoetrope/references/styles/marquee.md) | Logo sting or title card from flat parts | 4 to 10 s | 16:9 | music |

**Music-driven** (5)

| Card | What it is | Length | Shape | Sound |
| --- | --- | --- | --- | --- |
| [g06-go-crazy-30s](skills/zoetrope/references/styles/g06-go-crazy-30s.md) | Sound-as-picture motion showcase | 30 s | 16:9 | music |
| [g12-beat-sync-spec](skills/zoetrope/references/styles/g12-beat-sync-spec.md) | Minimal beat-locked product spot | 20 s | 16:9 | music |
| [g13-steam-news-60s](skills/zoetrope/references/styles/g13-steam-news-60s.md) | Music-led news roundup | 60 s | 16:9 | music |
| [g27-mosaic-film](skills/zoetrope/references/styles/g27-mosaic-film.md) | Glass and gold-leaf mosaic film | 80 s | 1:1 | music |
| [pulse](skills/zoetrope/references/styles/pulse.md) | Beat-locked kinetic type reel | 15 to 30 s | 9:16 | music |

**Explainer** (8)

| Card | What it is | Length | Shape | Sound |
| --- | --- | --- | --- | --- |
| [g07-research-40s](skills/zoetrope/references/styles/g07-research-40s.md) | Product showreel with technique HUD | 40 s | 16:9 | music |
| [g14-what-is-git](skills/zoetrope/references/styles/g14-what-is-git.md) | Warm-paper beginner explainer with narration | 60 to 90 s | 16:9 | voice and music |
| [g15-recursion-styles](skills/zoetrope/references/styles/g15-recursion-styles.md) | Self-referential Droste dive through nine styles | 69 s | 16:9 | music |
| [g17-manim-derivative](skills/zoetrope/references/styles/g17-manim-derivative.md) (kit) | Dark-ink math explainer with think pauses | 60 to 120 s | 16:9 | voice and music |
| [bonus-rectangle](skills/zoetrope/references/styles/bonus-rectangle.md) (kit) | Fun-fact vertical film with an honest counter | 40 to 45 s | 9:16 | music |
| [blueprint](skills/zoetrope/references/styles/blueprint.md) | Technical explainer, a diagram that draws itself | 45 to 90 s | 16:9 | music |
| [ledger](skills/zoetrope/references/styles/ledger.md) | Sourced data story, counters and charts on the beat | 30 to 60 s | 16:9 | music |
| [deep-dive](skills/zoetrope/references/styles/deep-dive.md) | Narrated deep dive over photo plates | 60 to 180 s | 9:16 | voice and music |

**Story and journey** (4)

| Card | What it is | Length | Shape | Sound |
| --- | --- | --- | --- | --- |
| [g16-dinosaurs-to-jomon](skills/zoetrope/references/styles/g16-dinosaurs-to-jomon.md) | Deep-time globe and map explainer | 60 to 128 s | 16:9 | music |
| [g24-new-york-5min](skills/zoetrope/references/styles/g24-new-york-5min.md) | Narrated city tour over footage | 300 to 330 s | 16:9 | voice and music |
| [g25-sand-us-history](skills/zoetrope/references/styles/g25-sand-us-history.md) | Sand animation across 250 years | 2 min | 16:9 | music |
| [g28-camera-evolution](skills/zoetrope/references/styles/g28-camera-evolution.md) | Futuristic hologram milestones | 15 s | 16:9 | music |

**Character and game** (6)

| Card | What it is | Length | Shape | Sound |
| --- | --- | --- | --- | --- |
| [g19-neon-knight](skills/zoetrope/references/styles/g19-neon-knight.md) | Pixel-art neon city reveal | 26 s | 16:9 | music |
| [g21-anime-remix](skills/zoetrope/references/styles/g21-anime-remix.md) | Anime-style compressed-learning short | 46.5 s | 9:16 | music |
| [g29-nes-rpg-battle](skills/zoetrope/references/styles/g29-nes-rpg-battle.md) (kit) | Retro console RPG battle theme | 75.2 s | 16:9 | music |
| [g31-alien-planet-trailer](skills/zoetrope/references/styles/g31-alien-planet-trailer.md) | Cinematic series trailer | 60 to 90 s | 16:9 | voice and music |
| [toy-studio-3d](skills/zoetrope/references/styles/toy-studio-3d.md) (kit) | Toy-studio 3D character short | 15 to 30 s | 16:9 | music |
| [cartridge](skills/zoetrope/references/styles/cartridge.md) | Retro 8-bit side-scroller parody with chip music | 20 to 40 s | 16:9 | music |

**Handmade** (4)

| Card | What it is | Length | Shape | Sound |
| --- | --- | --- | --- | --- |
| [g18-cocktail-recipe](skills/zoetrope/references/styles/g18-cocktail-recipe.md) | Recipe explainer with live measurements | 30 s | 16:9 | music |
| [g20-overthinking](skills/zoetrope/references/styles/g20-overthinking.md) | Abstract motion-design showreel | 15 s | 16:9 | music |
| [g22-photo-to-3d](skills/zoetrope/references/styles/g22-photo-to-3d.md) | Photo to cel-shaded 3D scene | 19 s | 16:9 | music |
| [g26-claude-sketchbook](skills/zoetrope/references/styles/g26-claude-sketchbook.md) | Hand-drawn sketchbook flip-through | 60 to 156 s | 1:1 | music |

</details>

## Install

<details open>
<summary><b>Claude Code</b>, the whole plugin</summary>

```bash
claude plugin install zoetrope --marketplace Sagargupta16/zoetrope
```

In a shell this needs Claude Code 2.1.292 or later. Inside a session, 2.1.275 or later takes it in one line as well:

```text
/plugin install zoetrope --marketplace Sagargupta16/zoetrope
```

On an older version it is two:

```text
/plugin marketplace add Sagargupta16/zoetrope
/plugin install zoetrope@zoetrope
```

Start a new session after installing, so the skill and the three agents (`zoetrope:zoetrope-builder`, `zoetrope:zoetrope-reviewer`, `zoetrope:zoetrope-cold-reader`) load. On first use the skill runs `bash <skill>/setup.sh`, which ends `SETUP: PASS` or prints one FIX line per gap.

To update or remove it:

```bash
claude plugin update zoetrope@zoetrope
claude plugin uninstall zoetrope@zoetrope
```

</details>

<details>
<summary><b>Codex, Grok Build (formerly Cursor), GitHub Copilot, Gemini CLI</b>, the skill alone</summary>

```bash
npx skills add Sagargupta16/zoetrope -a codex
npx skills add Sagargupta16/zoetrope -a grok
npx skills add Sagargupta16/zoetrope -a github-copilot
npx skills add Sagargupta16/zoetrope -a gemini-cli
```

Use the line for your agent. It copies `skills/zoetrope/` into `.agents/skills/` of your project; leave out `-a` to pick from a list. How you call it by name differs: `$zoetrope` in [Codex](https://learn.chatgpt.com/docs/build-skills), and the docs of [Grok Build](https://docs.grok.com/build/agents-window/skills) and [GitHub Copilot](https://docs.github.com/en/copilot/concepts/customizations/agent-skills) say how there.

What you get: the workflow, both engines, all style cards and kits, the gates and `setup.sh`. What is missing: the three agents. The skill hands the build to `zoetrope-builder`, the review to `zoetrope-reviewer` and the script to `zoetrope-cold-reader`, and those files are outside the folder that is copied. Your agent then builds in the same chat and reviews its own work, unless you give it their texts as roles: [zoetrope-builder.md](agents/zoetrope-builder.md), [zoetrope-reviewer.md](agents/zoetrope-reviewer.md) and [zoetrope-cold-reader.md](agents/zoetrope-cold-reader.md).

Checked on 2026-12-31 from such a copy: `setup.sh` ends `SETUP: PASS` and the template's proof ends `PROOF: PASS`. A whole video made in one of these agents has not been tested.

</details>

<details>
<summary><b>From a clone</b>, to change it</summary>

```bash
git clone https://github.com/Sagargupta16/zoetrope
claude plugin marketplace add ./zoetrope
claude plugin install zoetrope@zoetrope
```

[CONTRIBUTING.md](CONTRIBUTING.md) says what a change must pass.

</details>

## Requirements

- [uv](https://docs.astral.sh/uv/): every engine script runs as `uv run --no-project --with-requirements requirements.txt python ...`, with Pillow and numpy pinned and hashed and Python pinned in `engine/.python-version`. In a working folder that runs inside the `.venv` that `uv run --no-project python envs.py` built there, each wheel checked against its sha256 (`uv run` alone does not check them). Nothing is installed globally.
- [ffmpeg](https://ffmpeg.org/) with libx264, and ffprobe beside it (Windows: `winget install Gyan.FFmpeg`; macOS: `brew install ffmpeg`; Linux: a static build of ffmpeg 9.0 or newer, since older distro packages such as Ubuntu 24.04's 6.1 overshoot the true peak in the AAC encode enough to fail the template's loudness gate).
- A default font: Arial on Windows and macOS, Liberation Sans or DejaVu Sans on Linux (`fonts-liberation`, `fonts-dejavu-core`).
- Git Bash on Windows for `setup.sh` and the copy commands.

<details>
<summary><b>Optional downloads</b>: fonts, narration, speech check, recorded instruments, Blender</summary>

Each is fetched on demand into `~/.cache/zoetrope/`, pinned to one commit and checked by sha256 (each folder can be moved with its environment variable). Their side Python environments, Blender's included, are venvs in `~/.cache/zoetrope/envs/` built from exact-pinned locks, `engine/requirements-kokoro.txt`, `requirements-speech.txt` and `requirements-bpy.txt`, each wheel checked against the lock's sha256 (`engine/envs.py`):

| What | Fetch | Size, license | Needed for |
| --- | --- | --- | --- |
| 14 free font families 24 cards name (Inter, Nunito, IBM Plex Mono and 11 more) | `python engine/fonts.py fetch` | 6.8 MB, SIL OFL | drawing those cards in their own type |
| Narration: Kokoro-82M (timestamped ONNX export) and its voices, in a side Python 3.13 environment | see `references/voice.md` | 325.5 MB plus 0.5 MB a voice, Apache-2.0 | a narrated video |
| Speech check: faster-whisper `base.en`, on the CPU in a side Python 3.14 environment | `python engine/qa_speech.py fetch` | 147.8 MB, MIT | checking what the narration says (Q806, Q807) |
| 14 recorded instruments from VSCO 2 CE and VCSL | `python engine/sampler.py fetch <names>` | 232.8 MB for all 14, CC0 1.0 | scores that play them |
| Blender 5.2.4 LTS as a Python module (`bpy`, pinned in `engine/requirements-bpy.in`), in a side Python 3.13 environment | `python engine/plate3d.py fetch` | 324 MB, GPL-3.0-or-later | 3D cards only; renders with Cycles, on the GPU when there is one |

The `fetch` paths are relative to the skill folder, `skills/zoetrope/`.

</details>

## What is in it

| Part | What it does |
| --- | --- |
| Style cards | 41 style cards in `skills/zoetrope/references/styles/`, from 15 s product ads and logo stings to explainers, history films, game parodies, sketchbooks and one 3D character short. 34 were proven by a build; six (signal, ledger, blueprint, marquee, pulse, cartridge) were designed from the engine and pass `qa.py holds`; one (deep-dive, 60 to 180 s narrated over photo plates) was written from our first six deep-dive builds. Six come with working code in `skills/zoetrope/kits/`. |
| Builder agent | Builds, renders and checks one video in its own context, so the engine and the logs stay out of the main chat (`agents/zoetrope-builder.md`). |
| Film crew | For a story or anything cinematic: one page, `film.md`, written by six roles in order (producer, scriptwriter, director, cinematographer, sound designer, editor), from the one-sentence message to a checked shot list (`references/film-crew.md`). Clips of about 15 s use a short form. |
| Cold reader agent | Reads only the script's lines, as four different strangers, before any voice is made: where each one leaves, why, and the smallest fix (`agents/zoetrope-cold-reader.md`). |
| Reviewer agent | Fresh eyes on the sheets and the file, never the builder's report; findings ranked P0, P1, P2 (`agents/zoetrope-reviewer.md`). |
| Drawing | `engine.py` helpers with one integer frame clock, `compile_schedule` for scenes, transitions and cues, nine pure transitions, seeded randomness, motion blur (sub-frames averaged in linear light), seeded noise and wobble, and 19 easings beside a spring. |
| Blocks | A library of ready blocks a builder drops into a scene, each a pure draw with its text-registry twin: lower thirds, word-synced captions, hand-drawn markers, end card, chat and notification cards, code typing and diffs (`blocks_text.py`); bar race, line, pie and donut, counter, ring, progress bar, route arc, audio visualizer (`blocks_data.py`); seven animated backgrounds, light leak, five more transitions and camera moves (`blocks_fx.py`). `blocks_preview.py` draws them all as a gallery (`references/blocks.md`). |
| Sound | Numpy instruments and 14 recorded ones (`sampler.py`: glockenspiel, marimba, harp, strings, flute, horn, timpani and percussion, all CC0), placed by their perceptual landmark (onset, peak, end or pad), a cue sheet and stems, and a 4x true-peak master to -14 LUFS. |
| 3D plates | A card can render its picture in Blender (Cycles on the GPU) as a plate that `scenes.py` reads like footage: real light, depth of field and a small character rig, under the same gates and approval (`plate3d.py`, `stage3d.py`, `references/plates.md`). `run_all.py` refuses a stale, unfinished or draft-quality plate. |
| Image plates | Photo-like pictures (planets, landscapes, food) from an image model run before the build, a local FLUX.1 schnell through ComfyUI (about 15 s a plate on an 8 GB laptop GPU) or a hosted Space; the engine animates them and draws every word and number on top (`references/image-plates.md`). |
| Render | Frames pass from worker processes through shared memory into ffmpeg; no PNGs on disk. BT.709 tagged. |
| QA gates | 63 coded checks (`qa.py check`): safe area, overlap, contrast, reading holds, WCAG 2.2 flashes, pops and freezes, motion that reverses across a cut, whether the facts of a `quiz.json` are on screen, true peak, what the narration says, cue sync on the stems, the mux, colour tags, size. |
| Approval | `approved/` keeps the hashes of what the reviewer passed; stale approval, regressions and changed frames are found mechanically. |
| Selftest | `qa.py selftest` plants a fault for every one of the 63 codes (186 fixtures), proves each gate still catches it, and compares template frames with a golden set by PSNR. |
| Narration | Offline narration in Kokoro's `af_heart` voice, one cached file per part with word times for cues (`voice.py`): respellings for names (`lexicon=`), exact pauses inside a line (`[pause 300ms]`), and lines held to their storyboard time (`fit=`). A speech model checks what it says (Q806 on the stem, Q807 in the file). Two hosts on one timeline by naming a voice per line. |
| Studio | A second engine for narrated films and map films drawn on an HTML stage ([below](#studio)). |

## Studio

A second engine, `skills/zoetrope/studio/`, for narrated films drawn on an HTML stage instead of with Pillow: each frame is a page in headless Chrome that is a pure function of time, over stills and clips made on a local ComfyUI (Z-Image Turbo, LTX-2.5), with a Kokoro voice, captions lit word by word, 13 overlay types and 22 drawn devices. One more device, `atlas`, is a globe that fills the frame: with it a map film of 15 to 60 s needs no generated picture. Another, `figure`, is a character that moves like one: it blinks, its eyes turn before its head, its feet stay planted when it walks, and it settles after a hop; a film's own characters can use the same movement (`Kit.character`). `studio.py jumps` finds what blinks out or jumps inside a shot. A style lint (19 rules, `L01` to `L19`) and a per-still checklist (`C1` to `C6`) run before any reader sees the film, and one command line, `studio.py`, takes a film from script to a packaged file. It needs Chrome, playwright (pinned in `studio/requirements.in`), ffmpeg and, for generated pictures and clips only, ComfyUI; the audio comes from a copy of `engine/`.

<details>
<summary><b>Run a film with it</b></summary>

```text
python skills/zoetrope/studio/studio.py new-batch outputs/<batch> --config skills/zoetrope/studio/batch.example.json
python outputs/<batch>/studio/studio.py new outputs/<batch> 01-slug --title "..." --topic "..."
python outputs/<batch>/studio/studio.py check outputs/<batch>/builds/01-slug all
```

`studio.py` starts its pinned environment through uv for the commands that need playwright, Pillow or numpy. Each batch copies the studio, so a kit change moves pixels only in new batches. Exit codes are 0 PASS, 1 FIX, 2 NOT CHECKED or a missing input, 3 refused and 64 a wrong argument; a check, `render` or `package` refuses (3) while `timeline.json` is older than its inputs, so run `build` again after any change. `python -I skills/zoetrope/studio/selftest.py --quick` checks the engine itself.

</details>

The manual is [references/studio.md](skills/zoetrope/references/studio.md) (pipeline, every command, `batch.json`, the shot JSON, every device with its settings, the house rules) and the rule list is [references/studio-checklist.md](skills/zoetrope/references/studio-checklist.md).

## Layout

<details>
<summary><b>Every folder and what is in it</b></summary>

| Path | What |
| --- | --- |
| `.claude-plugin/` | `plugin.json` and `marketplace.json` (one plugin, `source: "./"`). |
| `skills/zoetrope/SKILL.md` | The skill: brief, style pick, storyboard and proof approvals, delivery, and the style router linking every card. |
| `skills/zoetrope/setup.sh` | First-use check of uv, ffmpeg with libx264 (found as the engine finds it) and ffprobe beside it, the Python pin in `engine/.python-version`, Pillow and numpy against their `requirements.in` pins, and the default font as the engine loads it. Safe to run again. |
| `skills/zoetrope/engine/` | The Python engine as real files. Drawing: `engine.py` (helpers, frame clock, `compile_schedule`), `scenes.py` (the per-video template), `transitions.py`, `grain.py`, `plates.py` (photo plates: Ken Burns shots, a cutout's parallax over its plate, depth blur, haze and vignette), `fonts.py` (the free fonts the cards name, by family), `plate3d.py` and `stage3d.py` (3D plates rendered by Blender), `footage.py` (video clips as plates), `blocks_text.py`, `blocks_data.py`, `blocks_fx.py` and `blocks_preview.py` (the block library and its gallery), `brand.py` (brand kits). Sound: `audio.py` (template bed, cue sheet and stems, the true-peak master), `synth.py` (instruments, ambience beds, landmark placement), `sampler.py` (recorded CC0 instruments, fetched on demand), `voice.py` and `voice_samples.py` (offline narration and its broadcast polish). Build: `render.py` (frames piped into ffmpeg through shared memory), `run_all.py` (`proof`, `full`, `audio` stages), `proof.py` (review sheets). Checks: `qa.py` (the gate CLI: `check`, `look`, `holds`, `purity`, `lint`, `owner`, `approve`, `diff`, `verify`, `calib`, `speech`, `audiostrip`, `jumps`, `shots`, `selftest`) with its gate modules `qa_scan.py`, `qa_stack.py`, `qa_sync.py`, `qa_speech.py`, `qa_registry.py`, `qa_approve.py`, `qa_purity.py`, `qa_lint.py`, `qa_audiostrip.py`, `qa_jumps.py` (the jump finder), `qa_shots.py` (the shot list), `qa_quiz.py`, `qa_selftest.py` and `qa_fixtures/` (with `golden/`). `cards.py` reads the style cards' spec lines and checks the router against them. `contract.py` is what they all share (frame clock, the QA row, file formats, the Q code table). `kit_index.py` lists every helper. `requirements.txt` pins Pillow and numpy with hashes and `.python-version` pins Python 3.15 for every build folder; `requirements-kokoro.in`, `requirements-speech.in` and `requirements-bpy.in` pin the narrator's, the speech check's and Blender's side environments, locked with every dependency pinned in the matching `.txt`. `envs.py` builds each environment from its lock with `uv pip install --require-hashes`, so a wheel whose sha256 differs from the lock's is refused. The builder copies the folder into each video's working folder. |
| `skills/zoetrope/references/` | Small topic files (playbook, engine, formats, voice, music, instruments, plates, image plates, mixing, beat sync, house rules, QA gates, pitfalls, delivery report, troubleshooting). |
| `skills/zoetrope/studio/` | The studio engine: `studio.py` (the command line), `batch.py`, `build.py` (timeline), `gen.py` (ComfyUI stills and clips), `audio.py` (voice and mix), `render.py` (headless Chrome to H.264), `lint.py`, `checklist.py` and `qa.py` (the checks), `shotkit.py`, the stage and kit (`runtime.js`, `kit.js`, `kit_graphics.js`, `kit_atlas.js` for maps, `kit_character.js` for characters, CSS), `templates/`, `workflows/`, `comfy/` and `selftest.py`. |
| `skills/zoetrope/references/styles/` | One file per style card (41) plus `families.md`, the intro each family shares. |
| `skills/zoetrope/kits/` | Working code from finished builds for six cards, one folder each with a README of what to reuse. |
| `agents/zoetrope-builder.md` | The agent the skill launches for build, proof sheet, render and the measured QA gates. |
| `agents/zoetrope-cold-reader.md` | The cold reader of a script: reads the lines and nothing else, and says where strangers leave. Its method is in `skills/zoetrope/studio/templates/readers/cold-read.md`. |
| `agents/zoetrope-reviewer.md` | The fresh-eyes reviewer the skill launches after the proof and after the render: REVIEW PASS or REVIEW FIX with coded findings. |
| `scripts/check.py` | The repo gate (ZC001 to ZC008), no LLM: run it before every commit; CI runs it too. |
| `scripts/build_pictures.py` | Draws the two animated pictures of this README into `docs/readme/`, from facts it checks against the repo. |
| `docs/` | The README's pictures (`readme/`), the flow diagram (`zoetrope-flow.svg`) and its archify source, and the 15 s promo made with the skill (`zoetrope-promo.mp4`) with its GIF preview. The MP4 and the GIF are the only video files committed: `.gitignore` lets `docs/*.mp4` and `docs/*.gif` through. |
| `.github/workflows/ci.yml` | The repo gate, the engine self test on a fresh copy of the engine, and the studio's quick self test, on Ubuntu. |
| `CHANGELOG.md` | Every change, with the reason. |
| `outputs/` | Videos made in this folder, gitignored (the promo in `docs/` is the one exception). |

</details>

Build lessons and repo rules for Claude are in `CLAUDE.md`; how to contribute is in [CONTRIBUTING.md](CONTRIBUTING.md), and how to report a vulnerability in [SECURITY.md](SECURITY.md).

## License

MIT, see [LICENSE](LICENSE). `stage3d.py` and every stage script call Blender's API (GPL-3.0-or-later); MIT is GPL-compatible. Fonts, models and recorded instruments keep their own licenses, listed in the references.

Every change, with its reason, is in [CHANGELOG.md](CHANGELOG.md).
