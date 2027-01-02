#!/usr/bin/env python3
"""Draw the two animated pictures of the README, each as dark, light and phone files.

    python scripts/build_pictures.py

The first question, the check codes and the names of the agents are checked against the
repo, so the script stops when one of them changes. The second picture tells how
docs/zoetrope-promo.mp4 was made. Its length, size and checks come from the CHANGELOG
(2.2.1); its beats and the two proof findings are those of that build (2026-10-29), so the
script stops for another file.
The terminal lines are what `claude plugin install` prints in a terminal (2026-12-31).
"""

from __future__ import annotations

import ast
import hashlib
import html
import re
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "readme"

THEMES = {
    "dark": {
        "canvas": "#0b1012",
        "paper": "#12191d",
        "edge": "rgba(255,255,255,.13)",
        "bar": "rgba(255,255,255,.15)",
        "text": "#eef2f5",
        "dim": "#9ba8b2",
        "accent": "#60a5fa",
        "tint": "rgba(96,165,250,.14)",
        "done": "#4ade80",
        "bad": "#f87171",
    },
    "light": {
        "canvas": "#f4f6f8",
        "paper": "#ffffff",
        "edge": "rgba(11,16,18,.16)",
        "bar": "rgba(11,16,18,.13)",
        "text": "#10181d",
        "dim": "#56636d",
        "accent": "#2563eb",
        "tint": "rgba(37,99,235,.09)",
        "done": "#15803d",
        "bad": "#b91c1c",
    },
}

SANS = (
    "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
)
MONO = (
    "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
)

Box = tuple[float, float, float, float]


# ------------------------------------------------------------------------ one picture


def num(value: float) -> str:
    return f"{value:.4f}".rstrip("0").rstrip(".")


def wrap(text: str, width: int) -> list[str]:
    lines = [""]
    for word in text.split(" "):  # a no-break space holds two words together
        if lines[-1] and len(lines[-1]) + 1 + len(word) > width:
            lines.append("")
        lines[-1] = f"{lines[-1]} {word}".strip()
    return lines


def say(x: float, y: float, text: str, kind: str = "", anchor: str = "") -> str:
    """One text. kind: m mono, b bold, d dim, a accent, and the size classes of write()."""
    label = f' class="{kind}"' if kind else ""
    place = f' text-anchor="{anchor}"' if anchor else ""
    return f'<text{label} x="{num(x)}" y="{num(y)}"{place}>{html.escape(text)}</text>'


def pair(
    x: float, y: float, kind: str, first: str, second: str, kinds: tuple[str, str]
) -> str:
    """Two texts in one line, the second right behind the first in every font."""
    return (
        f'<text class="{kind}" x="{num(x)}" y="{num(y)}">'
        f'<tspan class="{kinds[0]}">{html.escape(first)}</tspan>'
        f'<tspan class="{kinds[1]}" dx="7">{html.escape(second)}</tspan></text>'
    )


class Picture:
    """Opens on its finished state, clears it, and builds it again on one clock."""

    def __init__(
        self, ident: str, theme: str, phone: bool, clock: float, clear: float
    ) -> None:
        self.ident = ident
        self.color = THEMES[theme]
        self.phone = phone
        self.file = f"-{theme}{'-phone' if phone else ''}"
        self.width = 340 if phone else 880
        self.clock = clock
        self.clear = clear
        self.parts: list[str] = []

    def add(self, *parts: str) -> None:
        self.parts.extend(parts)

    def track(self, name: str, points: list[tuple], jump: bool = False) -> str:
        """One attribute over the whole loop. It holds a value or eases to the next one."""
        points = [*points, (self.clock, points[-1][1])]
        times = ";".join(num(at / self.clock) for at, _ in points)
        values = ";".join(
            " ".join(map(num, value)) if isinstance(value, tuple) else num(value)
            for _, value in points
        )
        mode = 'calcMode="discrete"'
        if not jump:
            eases = [
                "0 0 1 1" if a[1] == b[1] else ".3 .7 .2 1" for a, b in pairwise(points)
            ]
            mode = f'calcMode="spline" keySplines="{";".join(eases)}"'
        return (
            f'<animate attributeName="{name}" dur="{num(self.clock)}s" '
            f'repeatCount="indefinite" keyTimes="{times}" values="{values}" {mode}/>'
        )

    def enter(
        self, at: float, content: str, back: tuple[float, float] | None = None
    ) -> str:
        """There at rest, gone at the clear, in again at its beat. `back` dims it."""
        points = [
            (0, 1),
            (self.clear, 1),
            (self.clear + 0.3, 0),
            (at, 0),
            (at + 0.3, 1),
        ]
        if back:
            start, end = back
            points += [(start, 1), (start + 0.3, 0.4), (end, 0.4), (end + 0.3, 1)]
        return f'<g opacity="1">{self.track("opacity", points)}{content}</g>'

    def carry(
        self, leave: float, start: Box, place: Box, content: str, late: float = 0
    ) -> str:
        """Like enter, but it travels with the frame from one box to its own place."""
        gone, way = self.clear + 0.3, (start[0] - place[0], start[1] - place[1])
        shown = [
            (0, 1),
            (self.clear, 1),
            (gone, 0),
            (leave + late, 0),
            (leave + 0.3 + late, 1),
        ]
        moves = [(0, (0, 0)), (gone, (0, 0)), (gone + 0.01, way), (leave, way)]
        moves.append((leave + 0.6, (0, 0)))
        slide = self.track("transform", moves).replace(
            "<animate ", '<animateTransform type="translate" ', 1
        )
        return f'<g opacity="1">{self.track("opacity", shown)}{slide}{content}</g>'

    def typed(
        self, name: str, box: Box, beat: Box, count: int, content: str, stays: bool
    ) -> str:
        """Uncovers a line character by character. beat: start, end, gone, back."""
        x, y, width, height = box
        start, end, gone, back = beat
        steps = [
            (start + (end - start) * i / count, width * i / count)
            for i in range(1, count + 1)
        ]
        clip = [(0, width), (back, 0), *steps] if stays else [(0, 0), *steps, (gone, 0)]
        shown = [(0, 1), (gone, 1), (gone + 0.3, 0), (back, 0), (back + 0.02, 1)]
        fade = self.track("opacity", shown) if stays else ""
        ident = f"{self.ident}-{name}"
        return (
            f'<clipPath id="{ident}"><rect x="{num(x)}" y="{num(y)}" '
            f'width="{num(clip[0][1])}" height="{num(height)}">'
            f"{self.track('width', clip, jump=True)}</rect></clipPath>"
            f'<g clip-path="url(#{ident})"><g opacity="1">{fade}{content}</g></g>'
        )

    def frame(self, stops: list[tuple[float, Box]]) -> str:
        """The one blue frame: it fades in at the first stop and moves to the others."""
        rest, gone = stops[-1][1], self.clear + 0.3
        shown = stops[0][0]
        moves = self.track(
            "opacity",
            [(0, 1), (self.clear, 1), (gone, 0), (shown - 0.3, 0), (shown, 1)],
        )
        for i, name in enumerate(("x", "y", "width", "height")):
            points = [(0, rest[i]), (gone, rest[i]), (gone + 0.01, stops[0][1][i])]
            for (_, before), (at, box) in pairwise(stops):
                points += [(at - 0.6, before[i]), (at, box[i])]
            if len({value for _, value in points}) > 1:
                moves += self.track(name, points)
        return self.box(
            rest, 6, "tint", f'{self.color["accent"]}" stroke-width="1.5', moves
        )

    def box(
        self, box: Box, radius: float, fill: str, stroke: str = "", inside: str = ""
    ) -> str:
        x, y, width, height = map(num, box)
        return (
            f'<rect x="{x}" y="{y}" width="{width}" height="{height}" '
            f'rx="{num(radius)}" fill="{self.color[fill]}" '
            f'stroke="{stroke or self.color["edge"]}"'
            f"{f'>{inside}</rect>' if inside else '/>'}"
        )

    def line(
        self, path: str, color: str = "edge", width: float = 1, fill: str = "none"
    ) -> str:
        return (
            f'<path d="{path}" fill="{self.color.get(fill, fill)}" '
            f'stroke="{self.color[color]}" stroke-width="{width}" '
            'stroke-linecap="round" stroke-linejoin="round"/>'
        )

    def check(self, x: float, y: float) -> str:
        return self.line(f"M{num(x)} {num(y)}l3.6 3.8 7-8", "done", 2.2)

    def cross(self, x: float, y: float) -> str:
        return self.line(f"M{num(x + 1)} {num(y - 4)}l8 8m0-8l-8 8", "bad", 2.2)

    def sheet(self, box: Box) -> str:
        """A page with its corner turned down."""
        x, y, width, height = box
        edge = (
            f"M{num(x)} {num(y)}h{num(width - 14)}l14 14v{num(height - 14)}"
            f"h-{num(width)}z"
        )
        fold = f"M{num(x + width - 14)} {num(y)}v14h14"
        return self.line(edge, fill="paper") + self.line(fold)

    def bars(self, x: float, y: float, *widths: float, gap: float = 9) -> str:
        """Lines of text too small to read."""
        return "".join(
            f'<rect x="{num(x)}" y="{num(y + i * gap)}" width="{num(width)}" '
            f'height="3" rx="1.5" fill="{self.color["bar"]}"/>'
            for i, width in enumerate(widths)
        )

    def panel(self, box: Box, head: float, pad: float, title: str, where: str) -> str:
        """A paper card with a title on the left and its place on the right."""
        x, y, width, _ = box
        low = y + head / 2 + 5
        return (
            self.box(box, 10, "paper")
            + self.line(f"M{num(x)} {num(y + head + 0.5)}h{num(width)}")
            + say(x + pad, low, title, "t b")
            + say(x + width - pad, low, where, "s d", "end")
        )

    def write(
        self, name: str, height: float, title: str, about: str, sizes: dict
    ) -> None:
        """sizes: class name to font size in px. about: the whole story in words."""
        width, color, ident = self.width, self.color, self.ident
        size = "".join(f".{key}{{font-size:{value}px}}" for key, value in sizes.items())
        body = "\n".join(self.parts)
        text = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
            f'height="{num(height)}" viewBox="0 0 {width} {num(height)}" role="img" '
            f'aria-labelledby="{ident}-t {ident}-d">\n'
            f'<title id="{ident}-t">{html.escape(title)}</title>\n'
            f'<desc id="{ident}-d">{html.escape(about)}</desc>\n'
            f"<style>text{{font-family:{SANS};fill:{color['text']}}}"
            f".m{{font-family:{MONO}}}.d{{fill:{color['dim']}}}"
            f".a{{fill:{color['accent']}}}.x{{fill:{color['bad']}}}"
            f".b{{font-weight:600}}{size}</style>\n"
            f"{self.box((0.5, 0.5, width - 1, height - 1), 14, 'canvas')}\n"
            f"{body}\n</svg>\n"
        )
        OUT.mkdir(parents=True, exist_ok=True)
        path = OUT / f"{name}{self.file}.svg"
        path.write_bytes(text.encode("utf-8"))
        print(f"{path.name}: {len(text.encode('utf-8')) / 1024:.1f} KB")


# ---------------------------------------------------------------------------- install


@dataclass
class Install:
    """Left: what is typed, what it prints, what is there now. Right: one ask."""

    lines: list[tuple[str, str]]  # ("run", command), ("ok", output), ("out", output)
    lands: str  # what the list below the output is
    items: list[tuple[str, str]]  # name, a few words
    pick: int  # the item that the ask uses
    request: str
    chip: str  # what happens to the picked item: "skill loaded", "tool called"
    answer: list[tuple[str, str]]  # kind, text. kinds: "", b, d, m, ok, bad, gap, next
    prompt: str = "$"
    title: str = "Install once"
    where: str = "your terminal"
    then: str = "Then just ask"
    agent: str = "your agent"
    about: str = field(default="", kw_only=True)


def install(data: Install, theme: str, phone: bool, name: str = "install") -> None:
    if phone:
        x, y, width, ax, awidth, pad = 10, 10, 320, 10, 320, 14
        head, mono, small, row, field_h, space, line = 36, 11, 11, 20, 32, 12, 18
        sizes = {"t": 14, "s": 11, "c": 11, "n": 11, "r": 12.5, "k": 11}
    else:
        x, y, width, ax, awidth, pad = 20, 20, 412, 446, 414, 16
        head, mono, small, row, field_h, space, line = 40, 13, 12, 23, 34, 16, 21
        sizes = {"t": 15, "s": 12.5, "c": 13, "n": 12, "r": 13.5, "k": 12.5}
    char = 0.6 * mono
    columns = int((width - 2 * pad - 2 * char) / char)

    # The beats: every line of the terminal, the list, the ask, the answer.
    rows, at = [], 1.4
    for kind, text in data.lines:
        parts = wrap(text, columns)
        if kind == "run":
            took = min(max(len(text) / 30, 0.8), 2.2)
            rows.append((kind, parts, at, at + took))
            at += took + 0.35
        else:
            rows.append((kind, parts, at, at))
            at += 0.35
    listed, picked = at + 0.1, at + 1.2
    ask = picked + 0.4
    sent = ask + min(max(len(data.request) / 26, 0.8), 1.6) + 0.2
    chosen, answered = sent + 0.9, sent + 1.3
    later = 0.9 * sum(kind == "next" for kind, _ in data.answer)
    pic = Picture(name[:2], theme, phone, round(answered + later + 4, 1), 0.9)

    # The terminal.
    ink, low = x + pad, y + head + (24 if phone else 29)
    under, last = [], (0.0, 0.0, 0.0, 0.0)
    for i, (kind, parts, start, end) in enumerate(rows):
        if kind == "run":
            if i:
                low += 6
            under.append(say(ink, low, data.prompt, "m c a"))
            total = sum(map(len, parts))
            for j, part in enumerate(parts):
                took = (end - start) * len(part) / total
                under.append(
                    pic.typed(
                        f"c{i}{j}",
                        (ink + 2 * char - 1, low - mono - 2, len(part) * char + 14, 20),
                        (start, start + took, 0.9, 1.25),
                        len(part),
                        say(ink + 2 * char, low, part, "m c b"),
                        stays=True,
                    )
                )
                start += took
                low += row
        else:
            mark = pic.check(ink, low - 0.34 * mono) if kind == "ok" else ""
            texts = "".join(
                say(ink + 2 * char + 3, low + j * (row - 3), part, "m c d")
                for j, part in enumerate(parts)
            )
            under.append(pic.enter(start, mark + texts))
            last = (
                ink - 6,
                low - mono - 3,
                width - 2 * pad + 12,
                (row - 3) * len(parts) + 5,
            )
            low += (row - 3) * len(parts) + 4
    top = low - 4

    # The answer.
    ay = 0.0 if phone else y
    left, right = ax + pad - 2, ax + awidth - pad + 2
    wide = min(len(data.request) * (6.3 if phone else 6.9) + 28, right - left)
    pitch = 24 if phone else 27
    list_h = 30 + pitch * len(data.items)
    steps = {"gap": 8, "next": 0}
    note_h = sum(steps.get(kind, line) for kind, _ in data.answer) + 18
    end = top + list_h + 12
    if phone:
        ay = end + 10
    bubble: Box = (right - wide, ay + head + space, wide, field_h)
    chip: Box = (left, bubble[1] + field_h + space, 0, field_h - 5)
    note_y = chip[1] + chip[3] + space
    done = note_y + note_h + space + field_h + 12
    if not phone:
        end = done = max(end, done)
    field_y = done - 12 - field_h
    note_h = field_y - space - note_y
    list_h = end - 12 - top
    pitch = min((list_h - 34) / len(data.items), pitch + 16)

    pic.add(
        pic.panel((x, y, width, end - y), head, pad, data.title, data.where),
        pic.panel((ax, ay, awidth, done - ay), head, pad, data.then, data.agent),
    )
    shelf: Box = (ink - 6, top, width - 2 * pad + 12, list_h)
    names = max(len(item) for item, _ in data.items) * 0.6 * small + 14
    spots = [
        (ink - 1, top + 27 + pitch * i, width - 2 * pad + 2, pitch - 2)
        for i in range(len(data.items))
    ]
    chip_w = (len(data.items[data.pick][0]) * 0.6 + len(data.chip) * 0.52) * small + 48
    chip = (*chip[:2], min(chip_w, right - left), chip[3])
    stops = [(rows[-1][3] + 0.3, last), (picked, spots[data.pick]), (chosen, chip)]
    cards = pic.box(shelf, 8, "canvas") + say(ink + 6, top + 18, data.lands, "s d")
    words = "".join(
        say(ink + 8, spot[1] + pitch / 2 + 3, item, "m n b")
        + say(ink + 8 + names, spot[1] + pitch / 2 + 3, text, "s d")
        for spot, (item, text) in zip(spots, data.items)
    )
    pic.add(pic.enter(listed, cards), pic.frame(stops), *under)
    pic.add(pic.enter(listed, words))

    base = field_y + field_h / 2 + 4.6
    hint = [(0, 1), (ask - 0.02, 1), (ask, 0), (sent, 0), (sent + 0.3, 1)]
    icon_x, icon_y = chip[0] + 11, chip[1] + chip[3] / 2
    icon = f"M{num(icon_x)} {num(icon_y - 6.5)}h6l4 4v9h-10zm6 0v4h4"
    pic.add(
        pic.box((left, field_y, right - left, field_h), field_h / 2, "canvas"),
        f'<g opacity="1">{pic.track("opacity", hint)}'
        f"{say(left + 16, base, 'Ask for anything', 'r d')}</g>",
        pic.typed(
            "ask",
            (left + 12, field_y + 2, right - left - 24, field_h - 4),
            (ask, sent - 0.2, sent, 0),
            len(data.request),
            say(left + 16, base, data.request, "r"),
            stays=False,
        ),
        pic.enter(
            sent,
            pic.box(bubble, 12, "canvas")
            + say(
                bubble[0] + bubble[2] / 2,
                bubble[1] + field_h / 2 + 4.6,
                data.request,
                "r",
                "middle",
            ),
        ),
        pic.carry(
            chosen - 0.6,
            (ink + 8, spots[data.pick][1] + pitch / 2 + 3, 0, 0),
            (icon_x + 18, icon_y + 4.4, 0, 0),
            pic.line(icon, "accent", 1.3)
            + pair(
                icon_x + 18,
                icon_y + 4.4,
                "k",
                data.items[data.pick][0],
                data.chip,
                ("m b", "d"),
            ),
        ),
    )
    reply, low = pic.box((left, note_y, right - left, note_h), 8, "canvas"), note_y + 24
    for kind, text in data.answer:
        if kind == "next":  # what follows comes a beat later
            pic.add(pic.enter(answered, reply))
            reply, answered = "", answered + 0.9
        if kind in steps:
            low += steps[kind]
            continue
        mark = {"ok": pic.check, "bad": pic.cross}.get(kind)
        if mark:
            reply += mark(left + 13, low - 4)
        look = {"b": "k b", "d": "k d", "m": "m n"}.get(kind, "k")
        reply += say(left + (31 if mark else 13), low, text, look)
        low += line
    pic.add(pic.enter(answered, reply))
    pic.write(
        name, done + (10 if phone else 20), f"{data.title}, then ask", data.about, sizes
    )


def draw(*pictures) -> None:
    """Every picture as dark, light, dark for phones and light for phones."""
    for theme in THEMES:
        for phone in (False, True):
            for picture in pictures:
                picture(theme, phone)


# ------------------------------------------------------------------------- this repo

SKILL = (ROOT / "skills/zoetrope/SKILL.md").read_text(encoding="utf-8")
PROMO = (ROOT / "docs/zoetrope-promo.mp4").read_bytes()
CONTRACT = (ROOT / "skills/zoetrope/engine/contract.py").read_text(encoding="utf-8")
CODES = next(
    {
        key.value: ast.unparse(row)
        for key, row in zip(node.value.keys, node.value.values)
    }
    for node in ast.parse(CONTRACT).body
    if isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) == "CODES"
)
AGENTS = sorted(path.stem for path in ROOT.glob("agents/*.md"))

assert AGENTS == ["zoetrope-builder", "zoetrope-cold-reader", "zoetrope-reviewer"]
ASKS = "How should this sound?"
CHOICES = "1) Music only 2) A narrator voice 3) Podcast-style voices (one or two hosts)"
assert f'"{ASKS} {CHOICES}"' in SKILL
assert "Wait for approval or changes. Never build before this." in SKILL
assert "Ask to render only when the sheet is approved." in SKILL

INSTALL = Install(
    lines=[
        (
            "run",
            "claude plugin install zoetrope --marketplace Sagargupta16/zoetrope",
        ),
        (
            "ok",
            "Added marketplace: zoetrope (declared\u00a0in\u00a0user\u00a0settings)",
        ),
        ("ok", "Installed plugin: zoetrope@zoetrope (scope:\u00a0user)"),
    ],
    lands="Now in Claude Code",
    items=[
        ("zoetrope", "the skill you talk to"),
        ("zoetrope-builder", "agent: draws and renders"),
        ("zoetrope-reviewer", "agent: checks the result"),
        ("zoetrope-cold-reader", "agent: reads the script cold"),
    ],
    pick=0,
    request="make a 15 second launch video for my app",
    agent="Claude Code",
    chip="skill loaded",
    answer=[
        ("b", ASKS),
        ("", "1) Music only\u00a0 2) A narrator voice"),
        ("", "3) Podcast-style voices (one or two hosts)"),
        ("gap", ""),
        ("next", ""),
        ("ok", "Storyboard: you approve it"),
        ("next", ""),
        ("ok", "Proof sheet: you approve it"),
        ("next", ""),
        ("ok", "Video: rendered, checked and delivered"),
    ],
    about="In a terminal, claude plugin install zoetrope --marketplace Sagargupta16/zoetrope adds the skill zoetrope and three agents, "
    "zoetrope-builder, zoetrope-reviewer and zoetrope-cold-reader. Then someone asks: make a 15 second launch video for "
    f"my app. The skill loads and asks: {ASKS} {CHOICES}. Next come a storyboard to approve, a "
    "proof sheet to approve, and the video, rendered, checked and delivered.",
)

# The promo: its six beats, as the storyboard had them.
assert hashlib.sha256(PROMO).hexdigest().startswith("368cc74bc701501e")
BEATS = [
    ("0.0-2.5", "Problem"),
    ("2.5-6.0", "Ask"),
    ("6.0-8.0", "Drop"),
    ("8.0-10.0", "Payoff"),
    ("10.0-12.5", "Who does it"),
    ("12.5-15.0", "End card"),
]
SENT_BACK = (
    1,
    5,
)  # Q404 in its first proof: two texts stopped before they were complete
FPS, SECONDS, MB, PASSED = re.search(
    r"promo\.mp4` \(\S+ (\d+) fps, (\d+)\.0 s, ([\d.]+) MB,.+?QA: PASS, (\d+) checks, 0 FIX",
    (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"),
).groups()
SIZE = f"{SECONDS} s, {MB} MB"
FRAMES = int(FPS) * int(SECONDS)
assert f"{len(PROMO) / 1e6:.1f}" == MB
CHECKS = [
    ("Q201", "Safe area", "safe area"),
    ("Q301", "Contrast", "contrast"),
    ("Q401", "Reading time", "reading hold"),
    ("Q601", "Flashes", "flashes"),
    ("Q801", "Loudness", "loudness"),
    ("Q902", "Sound sync", "cue late"),
]
for code, _, says in CHECKS:
    assert says in CODES[code], f"{code} no longer says {says}"

STILL_W, STILL_H = 82, 46


def stills(pic: Picture) -> str:
    """The six pictures of the promo, small, each drawn once and used again and again."""
    c = pic.color
    ink, dim, blue = c["text"], c["dim"], c["accent"]

    def bar(x, y, w, h, fill, r=1.5):
        return (
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'
        )

    lines = "".join(
        bar(8, 5 + 5 * i, w, 1.6, c["bar"])
        for i, w in enumerate((58, 44, 62, 50, 60, 40, 55, 48))
    )
    cards = "".join(
        f'<rect x="{9 + 22 * i}" y="11" width="19" height="25" rx="2" fill="{c["paper"]}" stroke="{c["edge"]}"/>'
        + bar(12 + 22 * i, 15, 13, 2.6, ink)
        for i in range(3)
    )
    art = [
        bar(17, 7, 48, 5, ink)
        + bar(20, 16, 16, 6, dim, 3)
        + bar(39, 15, 24, 6, dim, 3)
        + bar(27, 24, 22, 6, dim, 3)
        + bar(17, 37, 48, 1.4, c["bar"])
        + bar(17, 37, 20, 1.4, dim)
        + bar(36, 33, 1.6, 9, ink),
        bar(13, 12, 34, 5, ink)
        + f'<rect x="13" y="22" width="56" height="10" rx="5" fill="{c["paper"]}" stroke="{c["edge"]}"/>'
        + bar(18, 26, 34, 2, ink)
        + f'<circle cx="64" cy="27" r="3" fill="{dim}"/>',
        f'<rect width="{STILL_W}" height="{STILL_H}" rx="3" fill="{blue}" fill-opacity=".5"/>'
        + bar(9, 9, 36, 6.5, c["paper"])
        + bar(9, 19.5, 22, 6.5, c["paper"])
        + bar(9, 30, 28, 6.5, c["paper"])
        + bar(51, 20, 23, 16, c["canvas"]),
        lines
        + f'<rect x="22" y="14" width="38" height="18" rx="3" fill="{c["paper"]}" stroke="{c["edge"]}"/>'
        + bar(27, 19.5, 10, 7, blue)
        + bar(40, 21, 15, 4, ink),
        cards
        + bar(12, 24, 13, 7, dim, 1)
        + f'<ellipse cx="40.5" cy="27.5" rx="6" ry="3.6" fill="none" stroke="{dim}" stroke-width="1.6"/>'
        + f'<circle cx="62.5" cy="27.5" r="4.4" fill="{blue}"/>',
        bar(19, 13, 44, 8, ink)
        + bar(22, 25, 38, 5.5, blue, 1)
        + bar(31, 35, 20, 1.8, dim),
    ]
    return "".join(
        f'<g id="how-s{i}"><rect width="{STILL_W}" height="{STILL_H}" rx="3" '
        f'fill="{c["canvas"]}" stroke="{c["edge"]}"/>{part}</g>'
        for i, part in enumerate(art)
    )


def use(i: int, x: float, y: float, scale: float = 1) -> str:
    big = "" if scale == 1 else f" scale({num(scale)})"
    return f'<use href="#how-s{i}" transform="translate({num(x)} {num(y)}){big}"/>'


def blink(pic: Picture, start: float, end: float, content: str) -> str:
    """Never there at rest: comes at start, goes at end."""
    points = [(0, 0), (start, 0), (start + 0.25, 1), (end, 1), (end + 0.25, 0)]
    return f'<g opacity="0">{pic.track("opacity", points)}{content}</g>'


def film(pic: Picture, x: float, y: float, width: float, high: float) -> str:
    """The strip with its frames in order, and the sound under it with a hit on every cut."""
    c, count = pic.color, 6 if pic.phone else 12
    pitch = width / count
    scale = (pitch - 3) / STILL_W
    tall = STILL_H * scale + 14
    out = pic.line(f"M{num(x)} {num(y)}h{num(width)}v{num(tall)}h-{num(width)}z", "dim")
    holes = "".join(
        f"M{num(x + 4 + 9 * i)} {num(y + at)}h4.5"
        for at in (3.5, tall - 3.5)
        for i in range(int((width - 4) / 9))
    )
    out += f'<path d="{holes}" stroke="{c["dim"]}" stroke-width="2.4"/>'
    out += "".join(
        use(i * 6 // count, x + 1.5 + pitch * i, y + 7, scale) for i in range(count)
    )
    beats = round(width / 5.2)
    middle, wave = y + tall + 6 + high / 2, ""
    for i in range(beats):
        since = i / beats * 6 % 1
        loud = max(1 - since * 1.6, 0.22 + 0.16 * (i % 3 == 0) + 0.1 * (i % 4 == 1))
        half = max(high / 2 * loud, 1)
        wave += f"M{num(round(x + 2 + i * width / beats, 1))} {num(round(middle - half, 1))}v{num(round(2 * half, 1))}"
    return (
        out
        + f'<path d="{wave}" stroke="{c["dim"]}" stroke-width="2" stroke-linecap="round"/>'
    )


def how_it_works(theme: str, phone: bool) -> None:
    """One film, the promo, four times: as words, as stills, as a file, as checks."""
    pic = Picture("how", theme, phone, clock=15, clear=0.9)
    starts = (1.6, 3.9, 8.2, 10.6)
    fixed = 6.3
    if phone:
        x, width, top, inner, cell, gap, across = 10, 320, 38, 22, 94, 7, 3
        sizes = {"t": 14, "s": 11, "n": 11, "r": 12}
        heights, scale, head = (131, 167, 114, 126), 94 / STILL_W, 43
        cells_x = inner
    else:
        x, width, top, inner, cell, gap, across = 20, 840, 56, 36, 82, 6, 6
        sizes = {"t": 15, "s": 12.5, "n": 12, "r": 13}
        heights, scale, head = (64, 70, 88, 68), 1, 0
        cells_x = 176
    total = across * cell + (across - 1) * gap
    right = x + width - 12 if phone else 718
    bands, y = [], top + 6
    for height in heights:
        bands.append((x + 6, y, width - 12, height))
        y += height
    bottom = y + 6

    title = "How the promo video was made"
    if phone:
        pic.add(say(x + 4, 25, title, "t b"))
    else:
        pic.add(
            say(x + 4, 37, title, "t b"),
            say(
                x + width - 4,
                37,
                "one film, four times: words, stills, frames, checks",
                "s d",
                "end",
            ),
        )
    pic.add(
        f"<defs>{stills(pic)}</defs>",
        pic.box((x, top, width, bottom - top), 10, "paper"),
        *(pic.line(f"M{x + 14} {num(band[1])}h{width - 28}") for band in bands[1:]),
        pic.frame([(at, band) for at, band in zip(starts, bands)]),
    )

    rows = [
        ("Storyboard", ("in your chat",), "You approve", "or nothing is built"),
        (
            "Proof sheet",
            ("builder draws,", "reviewer looks"),
            "You approve",
            "PROOF: PASS",
        ),
        ("Render", ("frames, music", "and effects"), "One .mp4", f"{FRAMES} frames"),
        ("Checks", (f"{PASSED} checks, 0 FIX,", "then a reviewer"), "DELIVERED", SIZE),
    ]
    done = (3.0, 7.2, 9.9, 12.2)
    for i, (name, who, gate, note) in enumerate(rows):
        _, y, _, height = bands[i]
        mono = "n m d" if i == 1 else "s d"
        if phone:
            pic.add(pair(inner, y + 20, "t b", str(i + 1), name, ("d", "")))
            pic.add(say(inner, y + 35, " ".join(who), "s d"))
            passed = pic.check(right - 11, y + 16) + say(
                right - 18, y + 20, gate, "r b", "end"
            )
            under = say(right, y + 35, note, mono, "end")
            wrong = say(right, y + 35, "PROOF: FIX (2)", "n m x", "end")
        else:
            low = y + height / 2 - (7 if len(who) > 1 else 2)
            pic.add(pair(inner, low, "t b", str(i + 1), name, ("d", "")))
            pic.add(
                *(
                    say(inner, low + 17 + 15 * j, text, "s d")
                    for j, text in enumerate(who)
                )
            )
            low = y + height / 2 - 3
            passed = pic.check(right, low - 4) + say(right + 17, low, gate, "r b")
            under = say(right, low + 19, note, mono)
            wrong = say(right, low + 19, "PROOF: FIX (2)", "n m x")
        if i == 1:
            pic.add(
                blink(pic, 5.4, fixed, wrong),
                pic.enter(fixed + 0.3, under),
                pic.enter(done[i], passed),
            )
        else:
            pic.add(pic.enter(done[i], passed + under))

    def place(band: int, i: int, tall: float) -> tuple[float, float]:
        _, y, _, height = bands[band]
        start = y + head if phone else y + (height - tall) / 2
        return cells_x + (cell + gap) * (i % across), start + (tall + gap) * (
            i // across
        )

    for i, (time, beat) in enumerate(BEATS):
        cx, cy = place(0, i, 36 if phone else 44)
        words = pic.box((cx, cy, cell, 36 if phone else 44), 5, "canvas") + (
            say(cx + 7, cy + 15, time, "n m d") + say(cx + 7, cy + 29, beat, "r")
            if phone
            else say(cx + 7, cy + 18, time, "n m d") + say(cx + 7, cy + 35, beat, "r")
        )
        pic.add(pic.enter(starts[0] + 0.18 * i, words))
    for i in range(6):
        cx, cy = place(1, i, STILL_H * scale)
        pic.add(pic.enter(starts[1] + 0.2 * i, use(i, cx, cy, scale)))
        if i in SENT_BACK:
            mark = (
                f'<rect x="{num(cx)}" y="{num(cy)}" width="{cell}" height="{num(STILL_H * scale)}" '
                f'rx="3" fill="none" stroke="{pic.color["bad"]}" stroke-width="2"/>'
            ) + pic.cross(cx + cell - 16, cy + 11)
            pic.add(blink(pic, 5.4, fixed, mark))
    y = bands[2][1] + (head if phone else 9)
    strip = film(pic, cells_x, y, total, 14 if phone else 18)
    pic.add(
        pic.typed(
            "film",
            (cells_x, y - 2, total, heights[2] - (head if phone else 9)),
            (starts[2] + 0.2, starts[2] + 1.7, 0.9, 1.25),
            24,
            strip,
            stays=True,
        )
    )
    for i, (code, label, _) in enumerate(CHECKS):
        cx, cy = place(3, i, 34 if phone else 44)
        ok = pic.check(cx + 5, cy + (11 if phone else 14)) + say(
            cx + 21, cy + (15 if phone else 18), code, "n m d"
        )
        pic.add(
            pic.enter(
                starts[3] + 0.22 * i,
                ok + say(cx + 5, cy + (29 if phone else 35), label, "r"),
            )
        )

    pic.write(
        "how-it-works",
        bottom + (10 if phone else 20),
        "How the zoetrope promo was made",
        f"One {SIZE} film, four times. First as a storyboard in the chat, six beats with their times: "
        + ", ".join(f"{beat} {time}" for time, beat in BEATS)
        + ". You approve it, or nothing is built. Then as a proof sheet of stills: the first try came "
        "back with PROOF: FIX (2), the builder fixed both, PROOF: PASS, and you approve the sheet. "
        f"Then rendered: {FRAMES} frames, music and effects in one .mp4. Then checked: "
        f"{PASSED} checks with 0 FIX, among them "
        + ", ".join(label.lower() for _, label, _ in CHECKS)
        + ". The file is DELIVERED, and then a reviewer agent looks at it.",
        sizes,
    )


def install_once(theme: str, phone: bool) -> None:
    install(INSTALL, theme, phone)


draw(install_once, how_it_works)
