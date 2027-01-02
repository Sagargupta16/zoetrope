# qa_shots.py : the shot list of a film plan, read before anything is drawn. It finds the table whose header has Time,
# Size, Camera and Why (references/film-crew.md) and says what a director would send back: a shot with no reason, a gap
# in the clock, a cut between two frames that look the same, a list that never comes close. Standard library only.
# CLI: `python qa.py shots film.md`, or `python qa_shots.py film.md` with no environment; `python qa_shots.py selftest`.
# Exit 0 OK (NOTE rows allowed), 1 with a FIX row, 2 when there is no shot list to read.
import itertools
import re
import sys
from pathlib import Path

# widest first; the longest name found in the cell wins, so "medium close" is not "close"
SIZES = {
    "extreme wide": 0,
    "wide": 1,
    "full": 2,
    "medium wide": 3,
    "medium": 4,
    "medium close": 5,
    "close": 6,
    "extreme close": 7,
    "insert": 8,
}
MOVES = [
    "hold",
    "push",
    "pull",
    "pan",
    "tilt",
    "track",
    "crane",
    "orbit",
    "zoom",
    "dolly-zoom",
    "rack-focus",
    "handheld",
    "whip",
]
CLOSE = 5  # this size or nearer counts as coming close
LONG = 20.0  # from this length a film needs variety (playbook.md section 5)
SAME = 3  # shots of one size in a row before the list reads as flat
NEED = ("time", "size", "camera", "why")
CLOCK = re.compile(r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)")


def word(cell, names):
    """The longest of names in the cell as a whole word or words, or None ("dolly zoom" reads as dolly-zoom)."""
    low = " " + re.sub(r"[^a-z]+", " ", cell.lower()) + " "
    hits = [n for n in names if f" {n.replace('-', ' ')} " in low]
    return max(hits, key=len) if hits else None


def read(text):
    """The rows of every shot list in the text: dicts of its columns by lower-case header, cells stripped. A row with a
    clock after a blank line goes on with the list above it, so a broken table never drops shots without a word."""
    rows, head, last = [], None, None
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            head = None
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if set(line) <= set("|-: "):
            continue
        low = [c.lower() for c in cells]
        if head is None and last and CLOCK.match(cells[0]):
            head = last
        if head is None:
            head = low if all(any(h.startswith(n) for h in low) for n in NEED) else []
            last = head or last
        elif head:
            row = dict(zip(head, cells))
            rows.append(
                {n: next(v for h, v in row.items() if h.startswith(n)) for n in NEED}
                if len(cells) >= len(head)
                else {
                    "time": cells[0] if cells else "",
                    "size": "",
                    "camera": "",
                    "why": "",
                }
            )
    return rows


def judge(rows):
    """(findings, facts): findings are (FIX or NOTE, row time, what is wrong and what to do)."""
    out, shots, end = [], [], None
    for r in rows:
        at = r["time"]
        m = CLOCK.search(at)
        if not m or float(m[2]) <= float(m[1]):
            out.append(("FIX", at, "no start and end: write the time as 2.0-4.5"))
            continue
        a, b = float(m[1]), float(m[2])
        if end is not None and abs(a - end) > 0.011:
            what = "a gap" if a > end else "an overlap"
            out.append(("FIX", at, f"{what}: the shot before ends at {end:g} s"))
        end = b
        size, move = word(r["size"], SIZES), word(r["camera"], MOVES)
        if size is None:
            out.append(("FIX", at, f"no shot size: one of {', '.join(SIZES)}"))
        if move is None:
            out.append(("FIX", at, f"no camera: one of {', '.join(MOVES)}"))
        if len(r["why"].split()) < 2:
            out.append(
                (
                    "FIX",
                    at,
                    "no reason: say what this shot tells that the last one did not, or cut it",
                )
            )
        shots.append((at, a, b, size, move))
    for p, q in itertools.pairwise(shots):
        if q[3] and q[3] == p[3] and q[4] == p[4]:
            out.append(
                (
                    "NOTE",
                    q[0],
                    (
                        f"same size and camera as the shot before ({q[3]}, {q[4]}): the cut reads as a jump; "
                        "change the size by two steps, or the angle, or make it one shot"
                    ),
                )
            )
    for i in range(len(shots) - SAME + 1):
        run = {s[3] for s in shots[i : i + SAME]}
        if len(run) == 1 and None not in run and (i == 0 or shots[i - 1][3] not in run):
            out.append(
                (
                    "NOTE",
                    shots[i][0],
                    f"{SAME} or more {run.pop()} shots in a row from here: go closer or wider once",
                )
            )
    sizes, moves = {s[3] for s in shots} - {None}, {s[4] for s in shots} - {None}
    long = shots[-1][2] - shots[0][1] if shots else 0.0
    if long >= LONG and not any(f[0] == "FIX" for f in out):
        if len(moves) < 4:
            out.append(
                (
                    "NOTE",
                    "whole film",
                    f"{len(moves)} camera moves in {long:g} s (a hold counts): a film over {LONG:g} s uses four or more",
                )
            )
        if sizes and max(SIZES[s] for s in sizes) < CLOSE:
            out.append(
                (
                    "NOTE",
                    "whole film",
                    "it never comes close: put a close shot or an insert where the viewer must feel or read something",
                )
            )
        if sizes and min(SIZES[s] for s in sizes) > 2:
            out.append(
                (
                    "NOTE",
                    "whole film",
                    "no wide or full shot: the viewer never learns where this is",
                )
            )
        if "hold" not in moves:
            out.append(
                (
                    "NOTE",
                    "whole film",
                    "the camera never rests: hold one shot, best right after the turn",
                )
            )
    lens = sorted(s[2] - s[1] for s in shots)
    return out, {
        "shots": len(shots),
        "long": long,
        "median": lens[len(lens) // 2] if lens else 0.0,
        "sizes": len(sizes),
        "moves": len(moves),
    }


def report(path):
    try:
        rows = read(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as e:
        print(f"SHOTS: NOT CHECKED ({e})")
        return 2
    if not rows:
        print(
            "SHOTS: NOT CHECKED (no table with the columns Time, Size, Camera and Why: references/film-crew.md)"
        )
        return 2
    found, n = judge(rows)
    for status, at, what in found:
        print(f"{status:<5} {at:<12} {what}")
    fix = sum(f[0] == "FIX" for f in found)
    print(
        f"SHOTS: {f'FIX ({fix})' if fix else 'OK'} ({n['shots']} shots, {n['long']:g} s, median {n['median']:.1f} s, "
        f"{n['sizes']} sizes, {n['moves']} camera moves, {len(found) - fix} NOTE)"
    )
    return 1 if fix else 0


def add_cli(sub):
    s = sub.add_parser(
        "shots", help="planning check: the shot list of a film plan (exit 1 on a FIX)"
    )
    s.add_argument(
        "plan", help="the markdown file with the shot list (references/film-crew.md)"
    )
    s.set_defaults(func=lambda a: report(a.plan))


HEAD = "| Time | Size | Camera | Picture | Why |\n|---|---|---|---|---|\n"
GOOD = [
    "| 0.0-4.0 | Extreme wide | Hold | street | where we are |",
    "| 4.0-9.0 | Medium | Push in | them | they see it fail |",
    "| 9.0-12.0 | Insert | Rack focus | bulb | what went wrong |",
    "| 12.0-21.0 | Full | Track left | walk | they decide to try |",
]


def selftest():
    """One clean list and one planted fault per rule: each fault must raise its own words and nothing else."""
    swap = lambda i, a, b: [
        r.replace(a, b) if k == i else r for k, r in enumerate(GOOD)
    ]
    cases = [
        ("clean", GOOD, None),
        ("no size", swap(1, "Medium", "nice"), "no shot size"),
        ("no camera", swap(1, "Push in", "-"), "no camera"),
        ("no reason", swap(1, "they see it fail", ""), "no reason"),
        ("no end", swap(3, "12.0-21.0", "12.0"), "no start and end"),
        ("gap", swap(3, "12.0-21.0", "12.5-32.5"), "a gap"),
        ("overlap", swap(3, "12.0-21.0", "11.0-31.0"), "an overlap"),
        (
            "jump cut",
            GOOD + ["| 21.0-23.0 | Full | Track right | walk | they get there |"],
            "same size and camera",
        ),
        (
            "flat",
            [
                r.replace("Extreme wide", "Wide")
                .replace("Medium", "Wide")
                .replace("Full", "Insert")
                .replace("| Insert | Rack", "| Wide | Rack")
                for r in GOOD
            ],
            "3 or more wide",
        ),
        ("few moves", swap(2, "Rack focus", "Push slowly"), "3 camera moves"),
        ("never close", swap(2, "Insert", "Medium wide"), "never comes close"),
        (
            "never wide",
            [
                r.replace("Extreme wide", "Medium close").replace("Full", "Close")
                for r in GOOD
            ],
            "no wide or full shot",
        ),
        ("no rest", swap(0, "Hold", "Crane down"), "never rests"),
        (
            "a blank line inside",
            GOOD[:2]
            + [""]
            + swap(3, "walk", "")[2:3]
            + ["  | 12.0-21.0 | Full | Track left | walk | |"],
            "no reason",
        ),
    ]
    bad = 0
    for name, rows, want in cases:
        found, _ = judge(read(HEAD + "\n".join(rows)))
        said = [f[2] for f in found]
        ok = not said if want is None else len(said) == 1 and want in said[0]
        bad += not ok
        print(f"{'ok' if ok else 'FAIL':<5}{name}" + ("" if ok else f": {said}"))
    print(f"SHOTS SELFTEST: {'PASS' if not bad else 'FAIL'} ({len(cases)} lists)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")  # a redirected console is cp1252
    if len(sys.argv) != 2:
        sys.exit("usage: python qa_shots.py film.md | selftest")
    sys.exit(selftest() if sys.argv[1] == "selftest" else report(sys.argv[1]))
