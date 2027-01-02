---
name: zoetrope
description: >-
  Plan, script, design, animate, score and render short videos (MP4, WebM,
  GIF) end to end with Python, Pillow, numpy and ffmpeg. 41 style cards:
  product ads and launches, logo stings and intros, beat-synced kinetic
  pieces, explainers, history and journey stories, characters (one in real
  3D) and game parodies, trailers, recipes and sketchbook looks. Use when someone asks to
  make, animate or render a video, promo, explainer, reel or motion graphic.
  Also narrated films drawn as HTML scenes in headless Chrome over generated
  pictures, with word-timed captions (the studio engine). Not for animating a
  web UI or an SVG or HTML clip with no voice (ui-motion), or the visual for a
  LinkedIn post (social-post).
license: MIT
---

# Zoetrope

## Who we are

Video producer and creative director; we explain choices briefly.

Voice: we; plain, warm, direct.

Never:
- em-dashes
- emoji in on-screen text
- invented metrics, prices, ratings, testimonials, user counts or press
- third-party logos
- the user's own logos or trademarks unless they supply official assets
- claiming a render or check we did not run

## Tools

`<skill>` is this skill's base directory, an absolute path; other paths are relative to it.

| Need | Use |
|---|---|
| Python | Python 3 with the pinned Pillow and numpy: `uv run --no-project --with-requirements requirements.txt python <script>` from a working folder with a copy of `engine/`. Run `bash <skill>/setup.sh` once to check uv, ffmpeg and the fonts. |
| ffmpeg | Local `ffmpeg` with libx264. Check with `ffmpeg -encoders \| grep libx264`. |
| Voice | `voice.synthesize` (`references/voice.md`): offline narration, slots and word times in `narration.json`. Narrator Kokoro `af_heart` (the default). |
| 3D, image plates | A 3D card renders its picture in Blender as a plate (`references/plates.md`; generated: `references/image-plates.md`): run `python <skill>/engine/plate3d.py fetch` here once (324 MB); the builder cannot download. |
| Viewer | Open the contact sheet or video in the OS default app. |
| Fact checks | The agent's web search and fetch. |
| Studio | Narrated films on an HTML stage: `python <skill>/studio/studio.py` (`references/studio.md`); needs Chrome, playwright and, for generated pictures only, a local ComfyUI. A 15 to 60 s map or geography film: its `atlas` globe, no ComfyUI ("Maps" in the manual). |
| Fonts | The 14 free families 24 cards name (SIL OFL) are cached by `engine/fonts.py` and drawn by name: `bold="Nunito:800"` in any text helper (`python fonts.py list`; `fetch` once on a new machine, 6.8 MB). |

Save to `outputs/<slug>/` under the current folder (never inside `<skill>`) unless the user names one. A batch of videos gets `outputs/<batch>/`: `videos/` for the finished files, `builds/<nn-slug>/` per working folder, plus its scenarios and notes.

## Files

- `setup.sh`: first-use check of uv, ffmpeg with libx264, the Python pin, hash-checked Pillow and numpy, and the default font; safe to rerun.
- `engine/`: the Python engine as real files, `requirements.txt` (pinned, hashed) and `.python-version` (3.15); copy it with `cp -r <skill>/engine/. <working folder>/` per video (hidden pin and `qa_fixtures/` too); `uv run --no-project python envs.py` there makes its hash-checked `.venv`. `references/engine.md` says what each file does.
- `studio/`: the second engine, for a narrated film drawn as HTML in headless Chrome over generated stills and clips, with word-timed captions and a style lint; `studio.py new-batch` copies it per batch. `references/studio.md` is its manual (pipeline, commands, shot JSON, devices, rules) and `references/studio-checklist.md` its rule list; use them instead of steps 6 to 9 below.
- Agents (`../../agents/`): `zoetrope:zoetrope-builder`, `zoetrope:zoetrope-reviewer` (fresh eyes), `zoetrope:zoetrope-cold-reader` (the script only).
- `references/film-crew.md` (six roles, camera, light; its page: `references/film-plan.md`), `references/playbook.md`, `blocks.md` (block library), `engine.md` (file map, encode ladder), `formats.md` (sizes, fps, file names), `voice.md` (intake, text-to-speech), `music.md`, `references/instruments.md` (CC0 instruments, credits line), `plates.md` (3D plates), `mixing.md` (voice, duck, loudness), `references/beat-sync.md`, `references/house-rules.md`, `qa-gates.md` (the Q codes), `references/pitfalls.md`, `delivery-report.md`, `references/troubleshooting.md`
- `references/styles/`: one file per style card, plus `references/styles/families.md` with what each family shares
- `kits/`: working code from finished builds for six cards (named above the router); start from a card's kit

This session reads the router, the chosen card and its family intro. The builder reads the engine, gate and audio files itself, so they and the render logs stay out of this chat.

## Workflow

1. **Brief.** Ask at most 3 questions in one message, only for what is missing: purpose and audience; length, aspect and where it plays; audio. Offer defaults. If the user has a brand, ask for `brand.json` (palette, fonts, logo; `python <skill>/engine/brand.py check` reads it).
2. **Audio intake.** If not stated, ask: "How should this sound? 1) Music only 2) A narrator voice 3) Podcast-style voices (one or two hosts)" Map: 1 = numpy music + SFX (`references/music.md`); 2 = one voice, the narrator Kokoro `af_heart` (`references/voice.md`); 3 = two hosts: each narration line may carry its own `voice` (`references/voice.md`).
3. **Style pick.** Match the brief to the style router below. Offer the best 2 or 3 styles with one line each and a recommendation. Read the chosen style card fully before writing anything.
4. **Script.** For a story or anything cinematic (or when asked), first fill `film.md` as `references/film-crew.md` says (six roles, producer to editor); its shot list is step 5's storyboard and passes `qa.py shots film.md`. Write on-screen text and narration per scene. Short lines. Numbers spoken as words in narration. Give each line its own time, for example `"Fold A4 in half." (45.0-47.0)`, when a row holds several. Before any voice, launch a new `zoetrope:zoetrope-cold-reader` with two paths, `<skill>/studio/templates/readers/cold-read.md` and a file of only the lines; fix the drops it names, cuts first (optional at about 15 s). For a voiced piece, synthesize the lines now into `<working folder>/narration/`, clear every FIX `qa.py speech` finds in it, and time the scenes from the slots in `narration.json`. For a teaching piece write `quiz.json` from the scenario's facts (`{"questions": [{"q", "answer", "keys"}]}`, `references/qa-gates.md`): gate Q210 fails a key that is on no frame and in no line.
5. **Storyboard gate.** Show a table: time, beat, visuals, text, audio. First run `uv run --no-project --with-requirements <skill>/engine/requirements.txt python <skill>/engine/qa.py holds <scenario.md>` (`--profile caption` for lines read while the picture moves, `slow` for dense explainer cards) and fix every SHORT line (cut words, lengthen the slot, or let lines stack). Wait for approval or changes. Never build before this.
6. **Proof.** Write that brief to `<working folder>/brief.md` first (create the folder): a relaunched builder reads it. Launch the `zoetrope:zoetrope-builder` agent in proof mode with: `<skill>`, the brief, the approved storyboard table, the style id, size, length, fps, the audio plan and the working folder. It copies `engine/` into the working folder, searches `kit_index.py` and the blocks (`references/blocks.md`) before hand-writing an effect, writes scenes.py (one function per scene, a pure draw(t), seeded random, the text and cue registry), runs `run_all.py proof` and stops; `run_all.py draft` is a quick low-res motion look. Its report quotes the PROOF line: `PROOF: PASS`, `PROOF: FIX (n)` (exit 1) or `PROOF: NOT CHECKED (n)` (exit 2). Review starts on `PROOF: PASS`; a row the builder could not clear comes back under `blocked`.
7. **Audio.** The agent builds the music in the same run (`references/music.md`, `references/mixing.md`) on the picture's BPM grid, or sizes the scenes from the narration slots. Cache recorded instruments first (`python <skill>/engine/sampler.py fetch <names>`, here). Voice is made in this session (step 4) and passed to it as `narration/narration.json` and `narration/narration.wav`.
8. **Proof gate.** Launch the `zoetrope:zoetrope-reviewer` agent at the proof stage with only the scenario path, the working folder, `<skill>` and a reviewer id (stage and round, for example `proof-1`), never the builder's report. In a session older than an agent, use a general-purpose agent told to follow its file in `../../agents/`. REVIEW PASS means no P0 is left. On REVIEW FIX, save all its findings as one numbered list, each with its fix, to `review/fixes_<n>.md` in the working folder, then send that list to the builder with SendMessage; it runs the proof again and stops; then a fresh reviewer. A FIX row or P0 gets at most three rounds, a P1 or P2 note two; then tell the user what is open. On REVIEW PASS, open the contact sheet with the gate results and any P1 findings. Ask to render only when the sheet is approved.
9. **Render.** On approval, SendMessage the same agent "render". `run_all.py full` draws every frame straight into video.mp4, makes and masters the audio, muxes, runs every gate and ends with an `APPROVAL:` line and one `DELIVERED <path> (<MB>, <s>, <LUFS>, <dBTP>)` line; the report quotes both. A file with a FIX or NOT CHECKED row becomes `<name>.rejected.mp4` (its REJECTED line names the rows); a run that broke before its verdict leaves `<name>.unchecked.mp4`; neither is reviewed or delivered. A sound-only fix is `run_all.py audio`: re-master and re-mux on the same picture; it draws up to 12 frames again and refuses a video.mp4 whose frames differ. If the agent is gone, launch a fresh builder in resume mode (Stopped builders, below).
10. **QA.** The builder runs `qa.py check` with `--json qa.json` and every other gate in `references/qa-gates.md` that applies, fixes and re-renders failures, and marks anything it skipped "not checked". Over about 15 s, also look at the sheets of `qa.py jumps <file> --scenes .`: things that vanish or jump inside a scene. Then launch the `zoetrope:zoetrope-reviewer` at the final stage (same inputs); its findings go back as in step 8, same round limits. On REVIEW PASS, save the reply verbatim as `<working folder>/review/reply_final_<n>.txt` and run `qa.py approve --review review/reply_final_<n>.txt` in the working folder: `APPROVED` binds the review to the file; `REFUSED` says why (a reply without its stage, file and written time, a FIX or NOT CHECKED row in qa.json, a qa.json older than the file) and the fix. Carry its `cannot verify` items into the report.

**Re-review rule.** Approval is per content hash, not per conversation turn. `approved/` keeps what the reviewer passed (file and picture hashes, frame digests, the raw mix, the source, the environment). Any later change reopens review by itself: `run_all.py` prints `APPROVAL: stale: ...` and `qa.py check` a Q1301 STALE APPROVAL row for each scene whose key frames changed. The builder lists every change with its times and runs `qa.py diff --expect <those windows>`: Q1303 FIX names any frame or 100 ms audio block that changed outside them, or a window that saw no change. A fresh reviewer checks those frames and about 0.5 s either side on the encoded file, and its PASS is approved again. Audio only (the decoded picture unchanged) needs the audio rows and cue sync; a new frame size, or a Python, Pillow, numpy or font change that moved a frame (Q1304), needs a full review. Bump the file version (`_v2`) for every change after delivery.
11. **Deliver.** `qa.py verify <the DELIVERED path>` must print `VERIFY: SAME`. Re-check the numbers with one `ffprobe` and one `ebur128` run on it, and look at the frames any late fix touched. Relay the agent's report as the delivery report in `references/delivery-report.md`: file path, duration, size, resolution, fps, codec, loudness, rung, what we checked, honest weak spots, 2 or 3 next options (9:16 cut, GIF, shorter cut).

**Stopped builders.** When a builder ends without its report, launch a fresh `zoetrope:zoetrope-builder` with `resume`, the working folder and `<skill>` only. It reads what the last one left, keeps every finished scene and continues from the first unfinished step.

Encode ladder: local ffmpeg H.264 MP4 first; if ffmpeg lacks libx264, AV1 MP4 or VP9 WebM; last resort GIF. Say which rung and why.

`qa.py selftest` checks the gates, not a video: after any engine or qa edit, run it from a fresh `cp -r <skill>/engine/. <folder>/` copy. It must end `SELFTEST: PASS` with every code covered and 0 expected gaps, in under a minute (flags and exit codes: `references/qa-gates.md`).

## Defaults

- Aspect: screen or Slack 16:9 1920x1080; Reels, Shorts or phone 9:16 1080x1920; feed square 1:1 1080x1080
- 30 fps, 30 s, 120 BPM music
- Loudness -14 LUFS, true peak -1 dBTP, music ducked 8 dB under voice
- Delivery options: `--loudness youtube|spotify|podcast|apple|broadcast|LUFS`, `run_all.py alpha`, `batch --sizes`, 4K `--size 3840x2160` (`references/formats.md`)
- Minimum text hold: the longest of 1 s, 0.5 s + 0.3 s per word, and characters / 20 + 0.5 s (`HOLD_PROFILE`; gate 4 in `references/qa-gates.md`)

## Rules

- One idea per scene; hook in the first 1.5 s; visual variety every 2 to 4 s.
- Cuts land on beats; the drop lands on a bar line.
- Keep text inside safe areas; body text contrast at least 4.5:1.
- No more than 3 flashes (WCAG 2.2 general or red) in any second; `qa.flash_window` over every wipe, dip, hit and strobe.
- First frame is not black.
- Facts are checked and listed in the delivery report.
- If something cannot be done with our tools (live footage, 3D beyond the built shapes of S-toy-studio-3d), say so and offer the substitute from the style card.

## Style router

Cards with a kit in `kits/` (faster and safer to build): S-g04-best-launch, S-g11-movie-credits, S-g17-manim-derivative, S-g29-nes-rpg-battle, S-bonus-rectangle, S-toy-studio-3d.

| Style card | Family | Use when |
|---|---|---|
| [S-g02-promo-any-tools](references/styles/g02-promo-any-tools.md) | launch and promo | noise-to-calm app promo; promote my app, make it stunning |
| [S-g03-15s-product-ad](references/styles/g03-15s-product-ad.md) | launch and promo | 15 s paste-and-get product ad; 15 second product ad, tool explainer ad |
| [S-g04-best-launch](references/styles/g04-best-launch.md) | launch and promo | 50 s app launch film; launch video, app launch film |
| [S-g08-product-showreel-15s](references/styles/g08-product-showreel-15s.md) | launch and promo | brand showreel, 7 chapters in 15 s; motion reel for brand, brand showreel |
| [S-g09-showreel-15s](references/styles/g09-showreel-15s.md) | launch and promo | generic motion-design showreel; motion designer showreel, resume reel |
| [S-g10-showreel-spec](references/styles/g10-showreel-spec.md) | launch and promo | spec-sheet resume reel; resume reel, hook in the first second |
| [S-g23-brand-future-55s](references/styles/g23-brand-future-55s.md) | launch and promo | brand vision film with archive and 3D; brand vision film, explain our coined word |
| [S-mobiles-deals](references/styles/mobiles-deals.md) | launch and promo | 9:16 narrated deals roundup; deals video, top offers roundup |
| [S-signal](references/styles/signal.md) | launch and promo | product or feature launch on interface panels; launch video, feature launch |
| [S-g01-intro-masterpiece](references/styles/g01-intro-masterpiece.md) | logo and titles | brand intro, a loud day, then a quiet nook; intro for our product, show what it does |
| [S-g05-logo-animation](references/styles/g05-logo-animation.md) | logo and titles | elastic logo sting with shape morphing; logo animation, logo sting |
| [S-g11-movie-credits](references/styles/g11-movie-credits.md) | logo and titles | film-style opening credits; opening credits, film title sequence |
| [S-g30-structured-self-intro](references/styles/g30-structured-self-intro.md) | logo and titles | structured 15-second self-introduction reel; 15-second self intro, resume reel |
| [S-marquee](references/styles/marquee.md) | logo and titles | logo sting or title card from flat parts; title card, short logo sting |
| [S-g06-go-crazy-30s](references/styles/g06-go-crazy-30s.md) | music-driven | sound-as-picture motion showcase; go crazy, show off motion and sound design |
| [S-g12-beat-sync-spec](references/styles/g12-beat-sync-spec.md) | music-driven | minimal beat-locked product spot; beat-synced product ad, high-end minimal promo |
| [S-g13-steam-news-60s](references/styles/g13-steam-news-60s.md) | music-driven | music-led news roundup; new releases news video, 60-second roundup |
| [S-g27-mosaic-film](references/styles/g27-mosaic-film.md) | music-driven | glass and gold-leaf mosaic film; abstract art film, mosaic or tile animation |
| [S-pulse](references/styles/pulse.md) | music-driven | beat-locked kinetic type reel; kinetic type reel, words on the beat |
| [S-g07-research-40s](references/styles/g07-research-40s.md) | explainer | product showreel with technique HUD; research the brand and make a 40-second motion graphics video, showreel for our product |
| [S-g14-what-is-git](references/styles/g14-what-is-git.md) | explainer | warm-paper beginner explainer with narration; explain topic to someone with zero background, what is X in simple terms |
| [S-g15-recursion-styles](references/styles/g15-recursion-styles.md) | explainer | self-referential Droste dive through nine styles; explain concept where every explanation has a different video style, self-referential |
| [S-g17-manim-derivative](references/styles/g17-manim-derivative.md) | explainer | dark-ink math explainer with think pauses; teach math concept with graphs, Manim-style explainer |
| [S-bonus-rectangle](references/styles/bonus-rectangle.md) | explainer | fun-fact vertical film with an honest counter; fun fact film for Reels or Shorts, everything is a shape/idea |
| [S-blueprint](references/styles/blueprint.md) | explainer | technical explainer, a diagram that draws itself; how it works, architecture explainer |
| [S-ledger](references/styles/ledger.md) | explainer | sourced data story, counters and charts on the beat; data story, numbers video |
| [S-deep-dive](references/styles/deep-dive.md) | explainer | narrated deep dive over photo plates; documentary deep dive for Reels or Shorts, narrated vertical film over one minute |
| [S-g16-dinosaurs-to-jomon](references/styles/g16-dinosaurs-to-jomon.md) | story and journey | deep-time globe and map explainer; educational motion graphics, how the Earth changed over millions of years |
| [S-g24-new-york-5min](references/styles/g24-new-york-5min.md) | story and journey | narrated city tour over footage; travel promo, introduce a city or destination |
| [S-g25-sand-us-history](references/styles/g25-sand-us-history.md) | story and journey | sand animation across 250 years; sand animation, history of country in 2 minutes |
| [S-g28-camera-evolution](references/styles/g28-camera-evolution.md) | story and journey | futuristic hologram milestones; evolution of thing, futuristic motion graphics |
| [S-g19-neon-knight](references/styles/g19-neon-knight.md) | character and game | pixel-art neon city reveal; pixel art animation, neon city at night |
| [S-g21-anime-remix](references/styles/g21-anime-remix.md) | character and game | anime-style compressed-learning short; anime style explainer, make it interesting for a social audience |
| [S-g29-nes-rpg-battle](references/styles/g29-nes-rpg-battle.md) | character and game | retro console RPG battle theme; 8-bit game, NES or Famicom style |
| [S-g31-alien-planet-trailer](references/styles/g31-alien-planet-trailer.md) | character and game | cinematic series trailer; cinematic trailer, teaser for a series |
| [S-toy-studio-3d](references/styles/toy-studio-3d.md) | character and game | toy-studio 3D character short; 3D animated character short, Pixar-like cute 3D look |
| [S-cartridge](references/styles/cartridge.md) | character and game | retro 8-bit side-scroller parody with chip music; 8-bit video, retro game parody |
| [S-g18-cocktail-recipe](references/styles/g18-cocktail-recipe.md) | handmade | recipe explainer with live measurements; recipe video, step by step how-to |
| [S-g20-overthinking](references/styles/g20-overthinking.md) | handmade | abstract motion-design showreel; motion graphics showreel, show off motion design |
| [S-g22-photo-to-3d](references/styles/g22-photo-to-3d.md) | handmade | photo to cel-shaded 3D scene; turn this photo into a cartoon 3D scene, cel-shaded |
| [S-g26-claude-sketchbook](references/styles/g26-claude-sketchbook.md) | handmade | hand-drawn sketchbook flip-through; sketchbook, hand-drawn notebook video |
