# qa_jumps.py : the jump finder. It reads a finished file and lists the moments inside a scene where part of the
# picture changes in a single frame: a thing that blinks out, appears from nothing or jumps to another place. Stills
# never show it, and the other scans do not look for it: Q1101 wants a frame that differs from both neighbours (a
# thing that leaves and stays away does not), Q1103 a cut of the whole frame. A report for a person, not a gate:
# a stamp that lands hard is the same measurement as a fault, so nothing here fails or renames a file.
#   python qa.py jumps out.mp4 --scenes .          the cuts come from scenes.py (SCHEDULE, CUTS, WINDOWS)
#   python qa_jumps.py film.mp4 --cuts 2.1,5.4     the cuts as a list (studio.py jumps does this)
#   python qa_jumps.py selftest                    planted faults are found, a clean scene stays quiet
# Exit 0 when the film was read, whatever was found; 2 when it was not.
import argparse
import subprocess
import sys
from pathlib import Path

import contract as C
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SHORT = 270  # the short side of the frames that are compared, px
TILE = 18  # and their tiles, px (72 px of a 1080 px frame)
REACH = 5  # steps either side that say how much this part of the picture moves anyway
LEVEL = 7.0  # mean change of a tile, in levels of 255, under which nobody sees it
TIMES = 3.0  # a jump is this many times the movement around it
RAMP = 0.3  # a neighbouring step this share of the jump is an entrance over two frames or more, not a jump
POWER = (
    60.0  # levels summed over the tiles of one jump: one small faint tile is no finding
)
WHOLE = 0.6  # a change in this share of the tiles is a change of the whole picture
LIGHT = 0.9  # correlation across a whole-picture change: over it the same picture got brighter or darker
RUN = 4  # this many changes, each within REACH steps of the last, are one row: a grid that fills, a count
NEAR = 3  # steps within which changes in the same place are one event (a blink of up to 3 frames)
ROWS = 6  # events on one sheet
CELL = 300  # width of a frame on a sheet, px


def read(path, ff=None):
    """The film's frames, small, one at a time: yields (fps, width, height) first, then uint8 (h, w, 3) arrays.
    Raises RuntimeError when ffmpeg is missing or stops before the end."""
    ff = ff or C.find_ffmpeg()
    if ff is None:
        raise RuntimeError("no ffmpeg on PATH")
    if not Path(path).is_file():
        raise RuntimeError(f"no file {path}")
    try:
        info = C.ffprobe_json(
            path,
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,r_frame_rate,nb_frames,nb_read_packets",
            "-count_packets",
            ffprobe=C.ffprobe_of(ff),
        )["streams"][0]
    except (subprocess.CalledProcessError, OSError, IndexError, KeyError) as e:
        raise RuntimeError(f"ffprobe read no picture in {path}") from e
    up, down = info["r_frame_rate"].split("/")
    w, h = info["width"], info["height"]
    k = SHORT / min(w, h) / TILE
    sw, sh = round(w * k) * TILE, round(h * k) * TILE
    yield float(up) / float(down), sw, sh
    cmd = [ff, "-v", "error", "-nostdin", "-i", str(path), "-an"]
    cmd += ["-vf", f"scale={sw}:{sh}:flags=area", "-fps_mode", "passthrough"]
    cmd += ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    run = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
    got = 0
    try:
        while len(raw := run.stdout.read(sw * sh * 3)) == sw * sh * 3:
            got += 1
            yield np.frombuffer(raw, np.uint8).reshape(sh, sw, 3)
        # a cut file can end on a whole frame with exit 0: its header still says how many there were (give or take one)
        want = max(int(info.get(n) or 0) for n in ("nb_frames", "nb_read_packets"))
        if raw or run.wait() or abs(got - want) > 1:
            raise RuntimeError(f"ffmpeg read {got} of the {want} frames of {path}")
    finally:
        run.kill()
        run.wait()


def tiles(a):
    """Means over TILE x TILE px; the sides are whole tiles (read sees to it)."""
    h, w = a.shape
    across = a.reshape(h, w // TILE, TILE).sum(2, np.uint32)
    return across.reshape(h // TILE, TILE, -1).sum(1) / np.float32(TILE * TILE)


def differ(a, b):
    """Per tile the mean change between two frames, each pixel by its channel that changed most."""
    d = np.maximum(a, b) - np.minimum(a, b)
    return tiles(np.maximum(np.maximum(d[:, :, 0], d[:, :, 1]), d[:, :, 2]))


def measure(frames):
    """Per step (frame s to s + 1) the change of each tile; per frame its change across (s - 1 to s + 1), its
    detail (the spread of the pixels in a tile), and a tiny grey copy."""
    step, across, detail, small = [], [], [], []
    last = before = None
    for now in frames:
        green = now[:, :, 1].astype(np.uint16)
        mean = tiles(green)
        detail.append(np.sqrt(np.maximum(0, tiles(green * green) - mean * mean)))
        small.append(now[::6, ::6].mean(2, np.float32).ravel())
        if last is not None:
            step.append(differ(now, last))
        if before is not None:
            across.append(differ(now, before))
        before, last = last, now
    return np.array(step), np.array(across), np.array(detail), np.array(small)


def around(step, skip):
    """For every step the movement of each tile's 3 x 3 neighbourhood in the REACH steps either side: the largest
    but one, and the larger of the two steps next to it. Steps in skip (cuts) say nothing about movement."""
    n, h, w = step.shape
    quiet = step.copy()
    quiet[list(skip)] = 0
    p = np.pad(quiet, ((REACH, REACH), (1, 1), (1, 1)))
    wide = np.max(
        [p[:, i : i + h, j : j + w] for i in range(3) for j in range(3)], axis=0
    )
    near = [wide[REACH + k : REACH + k + n] for k in range(-REACH, REACH + 1) if k]
    second = np.sort(near, axis=0)[-2]
    beside = np.maximum(
        wide[REACH - 1 : REACH - 1 + n], wide[REACH + 1 : REACH + 1 + n]
    )
    return second, beside


def regions(hit):
    """The connected groups of True tiles (corners touch), as boolean masks."""
    left = set(zip(*(x.tolist() for x in np.nonzero(hit))))
    while left:
        todo, mask = [left.pop()], np.zeros_like(hit)
        while todo:
            r, c = todo.pop()
            mask[r, c] = True
            beside = {(r + i, c + j) for i in (-1, 0, 1) for j in (-1, 0, 1)} & left
            left -= beside
            todo += beside
        yield mask


def join(rows, what):
    """Rows as one: from the first frame to the last, in the box that holds all of them."""
    low = [min(f["box"][i] for f in rows) for i in (0, 1)]
    high = [max(f["box"][i] for f in rows) for i in (2, 3)]
    end = max(f["end"] for f in rows)
    return {"frame": rows[0]["frame"], "end": end, "what": what, "box": low + high}


def find(frames, cuts=(), blind=()):
    """The jumps of a film: [{frame, end, what, box}], frame the first one that shows the change, box in tiles
    (r0, c0, r1, c1). cuts: the (first, last) frames of each planned change of scene, or None when they are not
    known, and then a change of the whole picture counts as a cut. blind: tile rows (r0, r1) left out.
    Also returns (steps read, cuts left out, changes of light left out)."""
    step, across, detail, small = measure(frames)
    if len(step) < 2:
        raise RuntimeError("the film has fewer than three frames")
    n = len(step)
    planned = {s for a, b in cuts or () for s in range(a - 2, b + 1) if 0 <= s < n}
    share = (step > LEVEL).mean((1, 2))
    lights, whole = 0, set()
    mean = step.mean((1, 2))
    for s in np.flatnonzero(share >= WHOLE):
        near = np.delete(mean[max(0, s - REACH) : s + REACH + 1], min(s, REACH))
        if s in planned or mean[s] < TIMES * np.median(near):
            continue
        # a dissolve takes several steps; a single foreign frame takes two, and the picture is back after it
        side = max((k for k in (s - 1, s + 1) if 0 <= k < n), key=mean.__getitem__)
        if mean[side] > RAMP * mean[s] and across[min(s, side)].mean() > 0.5 * mean[s]:
            continue
        a, b = small[s] - small[s].mean(), small[s + 1] - small[s + 1].mean()
        alike = (a * b).sum() / max(1e-6, np.sqrt((a * a).sum() * (b * b).sum()))
        if alike > LIGHT:
            lights += 1
            planned.add(s)
        else:
            whole.add(int(s))
    unknown = cuts is None
    if unknown:
        planned |= whole
    second, beside = around(step, planned | whole)
    hit = (step >= LEVEL) & (step >= TIMES * second + 2)
    # a one-frame blink has its twin right beside it; an entrance over some frames does too, but does not go back
    back = np.zeros_like(hit)
    if len(across):
        gone = across < 0.35 * np.minimum(step[:-1], step[1:])
        back[:-1] |= gone
        back[1:] |= gone
    hit &= (beside < RAMP * step) | back
    for a, b in blind:
        hit[:, a:b] = False
    for s in planned | whole:
        hit[s] = False
    found = [
        {
            "frame": s + 1,
            "end": s + 1,
            "what": "most of the picture changes",
            "mask": None,
        }
        for s in (() if unknown else sorted(whole))
    ]
    for s in np.flatnonzero(hit.any((1, 2))):
        for mask in regions(hit[s]):
            if step[s][mask].sum() < POWER:
                continue
            twin = next(
                (
                    f
                    for f in found
                    if f["mask"] is not None
                    and s + 1 - f["end"] <= NEAR
                    and (f["mask"] & mask).any()
                ),
                None,
            )
            if twin:  # the same place again: out and back in, or a jump there and back
                if s + 1 > twin["end"]:
                    twin["what"] = (
                        f"changes and changes again {s + 1 - twin['frame']} frame(s) later"
                    )
                twin["end"], twin["mask"] = int(s + 1), twin["mask"] | mask
                continue
            was, now = detail[s][mask].sum(), detail[s + 1][mask].sum()
            what = (
                "something goes"
                if now < 0.5 * was
                else "something appears"
                if was < 0.5 * now
                else "something moves or changes"
            )
            found.append(
                {"frame": int(s + 1), "end": int(s + 1), "what": what, "mask": mask}
            )
    # parts of one change that do not touch (a thing leaves here and stands there) are one row
    rows = []
    for f in sorted(found, key=lambda f: f["frame"]):
        mask = f.pop("mask")
        f["box"] = None
        if mask is not None:
            r, c = np.nonzero(mask)
            f["box"] = [int(v) for v in (r.min(), c.min(), r.max() + 1, c.max() + 1)]
        if rows and rows[-1]["box"] and f["box"] and rows[-1]["frame"] == f["frame"]:
            what = {rows[-1]["what"], f["what"]}
            what = "something moves or changes" if len(what) > 1 else what.pop()
            rows[-1] = join([rows[-1], f], what)
        else:
            rows.append(f)
    runs = []
    for f in rows:
        chained = runs and runs[-1][-1]["box"] and f["box"]
        if chained and f["frame"] - runs[-1][-1]["end"] <= REACH:
            runs[-1].append(f)
        else:
            runs.append([f])
    rows = []
    for run in runs:
        several = f"{len(run)} changes in a row, like a grid that fills or a count"
        rows += [join(run, several)] if len(run) >= RUN else run
    return rows, (n, len(cuts) if cuts is not None else len(whole), lights)


def sheets(path, rows, out, ff=None):
    """review/jumps_NN.png: one row a find, two frames before the change and two after it, the place boxed."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("jumps_*.png"):
        old.unlink()
    if not rows:
        return []
    stream = read(path, ff)
    fps, w, h = next(stream)
    for r in rows:  # two frames before, the first changed one, and the one that ends the event (or the next)
        r["show"] = [r["frame"] + k for k in (-2, -1, 0)]
        r["show"].append(max(r["frame"] + 1, r["end"]))
    want = {f for r in rows for f in r["show"]}
    kept = {n: f.copy() for n, f in enumerate(stream) if n in want}
    tall, head = round(h * CELL / w), 30
    font, pages = ImageFont.load_default(18), []
    for first in range(0, len(rows), ROWS):
        part = rows[first : first + ROWS]
        page = Image.new(
            "RGB",
            (2 * (4 * (CELL + 4) + 16), -(-len(part) // 2) * (tall + head)),
            (20, 20, 20),
        )
        draw = ImageDraw.Draw(page)
        for i, r in enumerate(part):
            x0, y0 = i % 2 * (4 * (CELL + 4) + 16), i // 2 * (tall + head)
            draw.text(
                (x0 + 4, y0 + 4),
                f"{first + i + 1}. {r['frame'] / fps:.2f} s: {r['what']}",
                font=font,
                fill=(255, 230, 0),
            )
            for k, f in enumerate(r["show"]):
                if f not in kept:
                    continue
                x, y = x0 + k * (CELL + 4), y0 + head
                page.paste(Image.fromarray(kept[f]).resize((CELL, tall)), (x, y))
                if r["box"]:
                    b, z = r["box"], TILE * CELL / w
                    spot = (
                        x + b[1] * z,
                        y + b[0] * z,
                        x + min(b[3] * z, CELL - 1),
                        y + min(b[2] * z, tall - 1),
                    )
                    draw.rectangle(
                        spot,
                        outline=(255, 60, 60) if k > 1 else (120, 200, 255),
                        width=2,
                    )
                draw.text(
                    (x + 6, y + 4),
                    f"{f / fps:.2f}",
                    font=font,
                    fill=(255, 230, 0),
                    stroke_width=2,
                    stroke_fill=(0, 0, 0),
                )
        pages.append(out / f"jumps_{len(pages) + 1:02d}.png")
        page.save(pages[-1])
    return pages


def report(path, cuts=None, blind=(), out="review", ff=None):
    """Find, draw and print. cuts: [(first, last)] in seconds or None; blind: [(top, bottom)] as shares of the
    height. Returns 0, or 2 when the film could not be read."""
    try:
        stream = read(path, ff)
        fps, _, h = next(stream)
        frames = (
            None
            if cuts is None
            else [(round(a * fps), round(b * fps)) for a, b in cuts]
        )
        rows = [(int(a * h / TILE), -int(-b * h // TILE)) for a, b in blind]
        found, (steps, left, lights) = find(stream, frames, rows)
        pages = sheets(path, found, out, ff)
    except (RuntimeError, OSError) as e:
        print(f"JUMPS: NOT CHECKED ({e})")
        return 2
    for n, r in enumerate(found, 1):
        where = ""
        if r["box"]:
            z = 100 * TILE / h
            where = f", {r['box'][0] * z:.0f} to {min(100, r['box'][2] * z):.0f}% down the frame"
        print(f"{n:3}. {r['frame'] / fps:7.2f} s  {r['what']}{where}")
    for p in pages:
        print(p)
    print(
        f"JUMPS: {len(found)} sudden changes to look at ({steps} steps read; left out: {left} cuts, {lights} changes of light"
        + (f", {len(blind)} band(s) of captions" if blind else "")
        + ")"
    )
    return 0


def plan(scenes, fps):
    """The planned changes of scene of a scenes.py, in seconds: every SCHEDULE start, CUTS time and WINDOW, in every
    form the gates read."""
    import qa
    import qa_registry

    one = 1 / fps
    starts = [a for a, _ in scenes.SCHEDULE.values()] + qa.cut_times(scenes)[0]
    wins = [(a - one, b + one) for a, b in qa_registry._windows(scenes)]
    return sorted({(t, t) for t in starts if t > 0} | set(wins))


def run(a):
    cuts = None
    if a.scenes:
        folder = Path(a.scenes).resolve()
        if not (folder / "scenes.py").is_file():
            print(f"JUMPS: NOT CHECKED (no scenes.py in {folder})")
            return 2
        sys.path.insert(0, str(folder))
        try:
            import engine
            import scenes

            cuts = plan(scenes, engine.FPS)
        except Exception as e:  # noqa: BLE001 (scenes.py can raise anything)
            print(f"JUMPS: NOT CHECKED (the cuts of scenes.py cannot be read: {e})")
            return 2
    return report(a.video, cuts, out=a.out)


def add_cli(sub):
    s = sub.add_parser(
        "jumps",
        help="a report: where part of the picture changes in one frame inside a scene, with the frames either side",
    )
    s.add_argument("video")
    s.add_argument(
        "--scenes", help="folder holding the video's scenes.py (its cuts are left out)"
    )
    s.add_argument("--out", default="review")
    s.set_defaults(func=run)


def selftest():
    """Draws small scenes, plants one fault in each, and reads them back. The clean ones must stay quiet."""
    w, h, n = 486, 270, 32
    rng = np.random.default_rng(7)
    grain = rng.normal(0, 1.5, (5, h, w, 3)).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ground = (90 + 30 * np.sin(xx / 37) + 20 * np.cos(yy / 23))[..., None] * np.array(
        [0.6, 0.8, 1.0], np.float32
    )
    other = (120 + 60 * np.sin(yy / 9))[..., None] * np.array(
        [1.0, 0.7, 0.4], np.float32
    )

    def film(
        box=None,
        size=46,
        seen=lambda f: 1.0,
        light=lambda f: 1.0,
        back=lambda f: ground,
    ):
        for f in range(n):
            a = np.roll(back(f), 2 * f, 1) * light(f)  # the camera pans all the time
            if box:
                x, y = (round(v) for v in box(f))
                a[y : y + size, x : x + size] += (
                    np.array([250, 210, 40]) - a[y : y + size, x : x + size]
                ) * seen(f)
            yield np.clip(a + grain[f % 5], 0, 255).astype(np.uint8)

    still = lambda f: (200, 110)
    walk = lambda f: (60 + 7 * f, 110 - abs(30 * np.sin(f / 4)))
    spring = lambda f: (200, 110 - 60 * np.exp(-f / 5) * np.cos(f / 2))
    cases = [  # name, film, planned cuts, the frames that must be found
        ("clean: a pan and a walker", film(walk), (), []),
        ("clean: a spring that settles", film(spring), (), []),
        (
            "clean: a fade over 4 frames",
            film(still, seen=lambda f: np.clip((f - 20) / 4, 0, 1)),
            (),
            [],
        ),
        (
            "clean: an entrance over 2 frames",
            film(still, seen=lambda f: np.clip((f - 20) / 2, 0, 1)),
            (),
            [],
        ),
        (
            "clean: a flash",
            film(still, light=lambda f: 1.7 if f in (20, 21) else 1.0),
            (),
            [],
        ),
        (
            "clean: a planned cut",
            film(back=lambda f: ground if f < 20 else other),
            [(20, 20)],
            [],
        ),
        (
            "clean: a cut nobody told it about",
            film(back=lambda f: ground if f < 20 else other),
            None,
            [],
        ),
        (
            "fault: blinks out and stays away",
            film(still, seen=lambda f: float(f < 20)),
            (),
            [20],
        ),
        (
            "fault: gone for one frame",
            film(still, seen=lambda f: float(f != 20)),
            (),
            [20],
        ),
        (
            "fault: gone for three frames",
            film(still, seen=lambda f: float(not 20 <= f < 23)),
            (),
            [20],
        ),
        (
            "fault: jumps sideways",
            film(lambda f: (200 if f < 20 else 290, 110)),
            (),
            [20],
        ),
        (
            "fault: a walker skips",
            film(lambda f: (40 + 5 * f + 60 * (f >= 20), 110)),
            (),
            [20],
        ),
        (
            "fault: a small thing blinks out",
            film(still, 16, lambda f: float(f < 20)),
            (),
            [20],
        ),
        (
            "fault: the picture changes inside a scene",
            film(back=lambda f: ground if f < 20 else other),
            (),
            [20],
        ),
    ]
    bad = 0
    for name, frames, cuts, want in cases:
        got = [r["frame"] for r in find(frames, cuts)[0]]
        bad += got != want
        print(
            f"{'ok  ' if got == want else 'FAIL'} {name}"
            + ("" if got == want else f": found {got}, not {want}")
        )
    print(f"JUMPS SELFTEST: {'FAIL' if bad else 'PASS'} ({len(cases)} scenes)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        sys.exit(selftest())
    p = argparse.ArgumentParser(
        description="Where part of the picture changes in one frame inside a scene"
    )
    p.add_argument("video")
    p.add_argument(
        "--cuts",
        help="the cuts in seconds: 2.1,5.4 (a transition: 7.0-7.4); none: --cuts ''",
    )
    p.add_argument(
        "--blind",
        default="",
        help="bands to leave out, as shares of the height: 0.55-0.7",
    )
    p.add_argument("--out", default="review")
    args = p.parse_args()

    def spans(text):
        pairs = [x.split("-") for x in text.split(",") if x]
        return [(float(x[0]), float(x[-1])) for x in pairs]

    sys.exit(
        report(
            args.video,
            None if args.cuts is None else spans(args.cuts),
            spans(args.blind),
            args.out,
        )
    )
