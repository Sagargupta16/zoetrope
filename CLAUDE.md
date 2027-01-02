# CLAUDE.md

> Stacks on the workspace root `CLAUDE.md`, which loads by itself. Only what the code does not show.

The public `zoetrope` Claude Code plugin (marketplace `Sagargupta16/zoetrope`). What each file does is in [README.md](README.md); every change and its reason is in [CHANGELOG.md](CHANGELOG.md).

## Repo rules

- **This folder is live while you edit it.** `~/.claude/skills/zoetrope` is a junction to `skills/zoetrope/` and `~/.claude/agents/zoetrope` one to `agents/`, so every save is the skill and another session may be building from it: keep `engine/` runnable at every save, and add a card, its kit and its router row in one step.
- **One name, one repo.** The skill, plugin, marketplace, folder and repo are all `zoetrope`; never a copy under another name. Skill text names no user's home folder: use `<skill>` (the skill folder as an absolute path, the base directory shown when the skill loads) or `~/.cache/zoetrope`; `scripts/check.py` fails on a home path (ZC004).
- **Keep the scrub clean.** Identifiers from before the repo went public were removed and the history squashed; do not add them back. Before every push, run the identifier grep kept in `~/.claude/projects/c--Code-GitHub/memory/zoetrope-internal-skill.md`; the only hits allowed are the English word "quick".
- **Keep it general** (owner's rule). zoetrope is a general video tool. Guidance made for one account or platform (its hooks, captions, end card, posting queue) lives with that project, and no card, reference or engine file names an account. An engine feature a project needed (photo plates, ambience beds, voice polish) belongs here when any video can use it.
- Every change gets a CHANGELOG line under a concrete version, and README wherever it describes the changed part. A release bumps `version` in `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` to the CHANGELOG head (ZC007).
- **The README's two animated pictures** (`docs/readme/*.svg`) are drawn by `python scripts/build_pictures.py`; never edit the SVGs. The script stops when the promo, a check code, an agent name or the skill's first question changes.
- **The README diagram** `docs/zoetrope-flow.svg` is exported from `docs/zoetrope-flow.workflow.json` with the archify skill. When the flow changes, edit the JSON and set `meta.repository.revision` to the new commit, run archify `finalize workflow` with `--repo-root .`, open the HTML in a Chrome DevTools page (the browser pane cannot open `file://`), run `Archify.exportMenu.run('svg')` while catching the blob from `URL.createObjectURL`, replace its two non-ASCII separators (U+203A, U+00B7) with `&gt;` and `|`, and look at it at 880 px in both themes.
- Files are LF (`.gitattributes` sets `eol=lf`), unlike most Windows repos in this workspace.
- Everything a build makes goes in `outputs/` (gitignored). The one exception is the README's promo in `docs/` (`.gitignore` lets `docs/*.mp4` and `docs/*.gif` through).

## Loading and agents

- Installed as a plugin, the agents are `zoetrope:zoetrope-builder`, `zoetrope:zoetrope-reviewer` and `zoetrope:zoetrope-cold-reader`; through the local junctions they load under the same names without the prefix. Claude Code reads `~/.claude/agents/` recursively, so the agents junction must point at `agents/` only: pointed at the whole folder, every `.md` here would load as an agent.
- A new or renamed agent type does not appear in a session that was already running. There, launch a general-purpose agent and tell it to follow the agent's file in `agents/`.
- To prove a fresh load, run this in the Terminal panel (a Bash child cannot use the Desktop-managed Bedrock login):
  `claude -p "Without running any tools, answer two lines only. Line 1: the first 12 words of the description of the skill named zoetrope, or NOT FOUND. Line 2: the names of your custom subagent types, comma separated."`

## Engine gotchas

- **Windows workers.** `run_all.py` work sits under `if __name__ == "__main__":`, and `render.py` imports `scenes` inside its functions, because each worker must set `E.W` and `E.H` before `scenes` reads them.
- **Fonts.** The cards name Mac fonts; `engine.py` lists Windows Arial first and raises on a missing font, because Pillow otherwise falls back to its 10 px default without a word. A variable font file is always set to the weight asked for: default instances differ (Nunito 200, Cormorant 300, Fraunces 900).
- **OpenBLAS threads.** `contract.py` sets `OPENBLAS_NUM_THREADS=1` before numpy loads; unset, parallel builds run out of memory.
- **9:16 text.** Size titles with `fit_size` against the short side (`min(W, H)`), or they overflow the safe area (Q201).
- **True peak.** The AAC encode adds up to 1.23 dB at 192k and 0.45 dB at 320k, so `audio.master` limits to -2.0 dBTP, the mux encodes 320k and `run_all.py` re-masters lower when the decoded MP4 reads over -1.3.
- **Cue sync (Q902).** Place sounds with `synth.place` by their landmark; a slow attack placed by its first sample is heard late.
- **Sample rates.** Every audio module runs at 44.1 kHz and only `audio.master` writes 48 kHz; mixing 48 kHz voice into a 44.1 kHz bed drifts.
- **File size.** Film grain drives it: std 2.6 gave 140 MB for 60 s, std 1.6 at CRF 20 gave 36 MB.
- **Parallel renders.** Frames leave the workers through a shared-memory ring, not a process pipe: raw 1080p frames through pipes failed with WinError 1450 under parallel builds.
- **Windows console and ffmpeg.** Rows print ASCII (`contract.line`), because a redirected console is cp1252. Every ffmpeg decode closes stdin (`-nostdin`) and checks its frame count: with a key waiting it stops early with exit 0.
- **str hash.** Never seed from `hash("text")`, which changes in every process; use `zlib.crc32` or `engine.rng`.
- **Refuse before you clean.** A stage that refuses (no ffmpeg, a stale picture, a budget with no video bitrate) does it before `clean()` and before `build.json` is written, or a refused run destroys the last good build. A file a gate cannot read gets NOT CHECKED, never a traceback.
- **Copy the engine with `engine/.`**: `cp -r engine/*` silently skips `.python-version`, and a proof and its render can then run on different interpreters.
- **Numbers in references** name their constant or are dated to a run; text rewritten from memory drifts from the code.
- **Windows locks and sleep.** A folder that is a process cwd or a watched folder cannot be moved or deleted, so keep shells out of `outputs/` subfolders. The app keeps the PC awake only while a session works (on battery only with "Keep awake on battery" on), and a closed lid sleeps anyway.

## 3D plates and recorded instruments

- **Blender.** `stage3d.py` uses the Khronos PBR Neutral view transform (AgX turns a card's palette pastel, Standard clips). Blender reads a relative `render.filepath` from the drive root, so `stage3d.run` resolves `--out`. `import bpy` comes before `bmesh`, `mathutils` and `bpy_extras`, so keep the `# isort: skip`.
- **Samples.** 64 paths a pixel is final quality; more did not look different after the denoiser and costs time.
- **uv.** `uv run --offline` keeps no `bpy` wheel an offline run can find, so `plate3d.missing()` reads the note `fetch()` leaves, not the cache. `uv run --with-requirements` does not check `--hash` lines, so `envs.py` builds every environment with `uv pip install --require-hashes`; a `uv run` with no `.venv` in its folder or a parent still gets an unchecked overlay. After a half-cleaned uv cache an import can fail once: retry before debugging.
- **The lint follows imports.** Q1202 reads every local module `scenes.py` imports, so those modules read no clock.
- **Sample tuning.** `sampler.py`'s manifest holds each recording's measured root and cents. Measure a new row the same way (FFT peak, median over the loud frames): file names mislead about the octave, and autocorrelation cannot read mallets or timpani.
- **Contact is measured from the rig, not worked out by hand.** Anything caught, held or handed over hangs at `S3.where(hand) + HOLD`, and `python plate3d.py run stage.py contact` prints the gap per frame without a render. Every gate can pass while a hand sits inside the object.
- **A re-render is not byte-identical.** Never render an approved plate again unless its stage changed: every frame would read as changed (Q1301).

## Studio engine

The second engine, `skills/zoetrope/studio/`. How to run it, and its film rules, are in `skills/zoetrope/references/studio.md` and `studio-checklist.md`. The skill description sends web UI animation and voiceless SVG or HTML clips to ui-motion and keeps narrated HTML-stage films here; keep both halves when it changes.

When you change the code:

- **Test remakes with `--only`** (`studio.py stills <build> --only s03`): a run that never names a shot proves nothing about remakes.
- **The studio and the audio engine share module names** (`qa.py`, `audio.py`, `render.py`), so `studio.py` runs narration, the mix and the file check as their own processes. Keep it that way.
- **`studio.py` builds its own environment** when playwright, Pillow or numpy is missing; a stage script run on its own does not and reads NOT CHECKED.
- **Every motion runs on its shot's or device's own clock**, never film time, or a gap earlier in the film changes a shot's pixels and `changed` flags it. A film's own `graphics.js` must do the same.
- **A new drawing device goes into `kit_graphics.js` (a large one into a file of its own beside it, as `kit_atlas.js` and `kit_character.js`), never into `TYPES`** in `kit.js`: a built-in type wins over a film's device of the same name (lint L19). A device that scales landed type caps its peak at the safe box, and `check frames` must shoot the frame where it lands.
- **Pair frames by number, not by timestamp**: container times are rounded to milliseconds, so pairing by time compares neighbours.
- **A caption-pager change moves every later page**, so a finished film keeps the engine it was made with.
- **Chrome's frames are not bit-stable**: type edges differ by 1 or 2 of 255 between runs. `selftest.py --render` compares by digest, then by 60 px block means.
- **A read-only agent type writes no file**: a research lane in a workflow script is followed by a `keep` agent that saves its reply.
- **Template folders are named `readers/`**, because `.gitignore` drops `review/` and `frames/` anywhere.
- Write long files (`shots.json`, `graphics.js`) with the file tool; a shell heredoc over about 8 kB is cut off.

When you run a film:

- A copy made with `cp -r` reads as stale and is refused: run `studio.py build` on it.
- A clip made outside `gen.py` needs its `fps` in `media/state.json`, or `build.py` reads it as 24 and it plays at the wrong speed.
- After `studio.py upgrade <batch>`, run `build` on every open film: the stale test does not look at `studio/`, so the old `timeline.json` is still accepted.
- Gates read the `check all: exit <n>` line or the exit code; no check ends on a `0 FIX` line.
- Rule on every row of the last fact trace that is not "holds" before `film.js` starts; after the voice, a change costs a second pass.
- All readers READY means no reader found a fault, not that the film is good: look at the sheets (`studio.py look <build>`) before queueing.
- A film that passed its readers gets `polish.js`, not another fix round (hours against minutes). Keep the fix round for a P0 or a NOT READY reader.
- To speed a film up, first measure where the agents' time went (`agent-*.jsonl` in the workflow's transcript folder): the commands are fast and the model time is the cost, so every stage of a workflow names a model and an effort.

## Process lessons

- Keep the reviewer step when the numbers pass: green still-frame gates have hidden real visual faults.
- Re-review after any change, however small: list each change with its times and have a fresh reviewer check those frames and about 0.5 s either side.
- Run `qa.py holds <scenario.md>` before building.
- The builder cannot browse: check facts in the main chat and put them, with sources, into the scenario.
- Calibrate a new gate on the approved samples and have a reviewer reproduce its edge cases before trusting it: lanes whose own planted faults pass still ship faults and false alarms.

## What a build costs

A 60 s 2D video: proof 39 to 46 min of agent time and 270k to 390k tokens, render 6.5 to 17 min, reviews 20 to 35 min; five built in parallel on 32 cores took about 1 h 16 min. A 3D card: the final plate is 17 to 20 min of GPU and each review may change the stage, so budget an hour of renders and settle every scene with stills first. The first studio film took 8.4 hours.

## Verify before a commit

- `bash skills/zoetrope/setup.sh` ends `SETUP: PASS`, with the lines that the 14 free font families, the speech model and the 14 recorded instruments are cached and Blender is fetched (`python skills/zoetrope/engine/fonts.py fetch`, `qa_speech.py fetch`, `sampler.py fetch`, `plate3d.py fetch` when they are not).
- Smoke render: copy the engine with `cp -r skills/zoetrope/engine/. outputs/smoke/` (so `qa_fixtures/` comes along) and run `uv run --no-project python envs.py` there (`ENV: OK`), then at `--size 1920x1080` and again at `--size 1080x1920`: `run_all.py proof` ends `PROOF: PASS`, `run_all.py full` ends with its `APPROVAL` line and one `DELIVERED` line, and `qa.py check out.mp4 --scenes . --size WxH --fps 30 --bpm 120` ends `QA: PASS` with 0 FIX and 0 NOT CHECKED.
- `qa.py selftest` (from the same folder) ends `SELFTEST: PASS (186 fixtures, 63 of 63 codes covered, 0 expected gaps)`; `--quick` skips the two full renders. The golden set is per font (`qa_fixtures/golden/arialbd/`, made on Windows), so on Linux CI the golden rows read `skip`. A change meant to move template pixels runs `--bless` in the same PR.
- A change under `studio/`: `uv run --no-project python -I skills/zoetrope/studio/selftest.py --quick`; add `--render` (in the studio's environment) for a change that draws.
- A change to `voice.py` or `qa_speech.py`: narrate a few lines and run `qa.py speech` on them (Q806 must read what the voice said), and run one narrated build to `DELIVERED` so Q807 finds the stem in the file. Calibration narrations are in `outputs/voice-samples-2026-11-03/` and `outputs/voice-samples-2026-10-29/`.
- A change to `plate3d.py` or `stage3d.py`: copy the engine and `skills/zoetrope/kits/toy-studio-3d/` into a scratch folder, render stills (`plate3d.py render stage.py --quality proof --stills 0,4.25,10.875`) and look at them, then the proof plate and `run_all.py proof --fps 24` to `PROOF: PASS`. `plate3d.py check` must name a missing frame, a `render.lock`, and a plate made stale by a touched `beats.py`. A change that could move pixels needs one final plate and `run_all.py full` to `DELIVERED` (about 20 minutes on the GPU).
- A change to `envs.py` or a lock: a copy of each lock with one package's hashes zeroed must end `ENV: FIX ... Hash mismatch` (the main lock through `envs.py`, a side lock through `envs.side` on a scratch `ZOETROPE_ENVS`), with nothing left at the target; then one narrated build and one 3D proof plate, which build the side venvs.
- A change to a `blocks_*.py` module: `python blocks_preview.py <scratch folder> --kits` and look at every sheet, then a scratch scenes.py that uses the changed block passes `run_all.py proof` at both sizes with 0 FIX (Q1201 purity, Q1202 and Q1205 follow the import into the block module).
- A change to `qa_scan.py`'s seam scan (Q1106): rerun the calibration over finished films before trusting new floors.
- A change to `qa_jumps.py`: `python qa_jumps.py selftest` ends `JUMPS SELFTEST: PASS (14 scenes)`, then run it over two or three finished films and look at the sheets: a new threshold that passes the drawn scenes can still flood a real film.
- A change to `qa_shots.py`: `python qa_shots.py selftest` ends `SHOTS SELFTEST: PASS (14 lists)`. Its columns and words are those of `references/film-crew.md` and `film-plan.md`: change them together.
- A change to `kit_character.js`: the studio selftest holds the movement; a limb that flips shows only in `studio.py jumps` on a film with the figure.
- A change to `sampler.py`: `python skills/zoetrope/engine/sampler.py demo outputs/scratch/demo.wav` twice gives the same bytes; the pitch, onset and seam scripts are in `outputs/scratch/sampler/` and `outputs/scratch/refute/` (gitignored: they go when that folder is cleaned).
- `python skills/zoetrope/engine/cards.py check` ends `CARDS: OK (41 cards ...)` after any change to a card, the router or a kit.
- `python scripts/check.py` ends `<n> files checked, 0 problems` (dashes, secret-shaped strings, home paths, the SKILL.md frontmatter, broken Markdown links, JSON, manifest versions, CR bytes). CI (`.github/workflows/ci.yml`) runs it, the engine selftest on a fresh copy and the studio's quick selftest.
- `claude plugin validate .` passes (its one warning is that a plugin does not load this file).
- `uvx ruff format --check skills/zoetrope/engine skills/zoetrope/studio` is clean. `uvx ruff check skills/zoetrope/engine skills/zoetrope/kits` is not (200 findings, checked 2026-12-29 with ruff 0.17.8: the template's `from engine import *` by design, plus lint debt in the kits), so compare its count before and after a change instead of expecting zero.
- `node ../../community/skillcheck/dist/cli.js lint skills/zoetrope` is clean (lint the folder by its own name: as `.`, a folder whose name is not `zoetrope` is an SC014 error).

## Open, waiting on the owner

- Voice: the narrator is Kokoro `af_heart`. Two hosts on one timeline work (a per-line `"voice"`); the default second voice waits for his pick by ear. Hindi narrates with word times, but Q806 cannot check it (base.en is English only).
- A 1 h prompt cache for the builder agent changes billing: not added without his yes.
- Under `BUDGET_MB` a CRF encode spends only about 70 percent of the budget on heavy grain; a two-pass encode is not built.
- 3D has one card and one build (16:9, 24 fps); more 3D cards wait for his call on whether that look is what he meant.
- Recorded instruments are measured, never heard; the score is mono.
- Researched and not built: more 2D looks (print, painting, documentary), a multilingual speech model, local music generation, image-to-video plates, interpolation, upscaling and two-speaker speech. Download nothing for them without his yes. The engine adds no MCP server and the builder fetches nothing; the parent session may make image plates through one before a build (`references/image-plates.md`).
