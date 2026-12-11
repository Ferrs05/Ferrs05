#!/usr/bin/env python3
"""Pixel-art SVG graphics for the Ferrs05 profile README.

    python scripts/pixelart.py static assets                # header, banners, footer (committed)
    python scripts/pixelart.py card dist/player-card.svg    # live player card (GitHub Action)

The card needs GITHUB_TOKEN in the environment. Standard library only.
"""
from __future__ import annotations

import json
import os
import random
import sys
import urllib.request
from collections import Counter
from pathlib import Path

LOGIN = "Ferrs05"

# ---------------------------------------------------------------- palette
NIGHT = "#0d0b1e"
NIGHT2 = "#15112e"
NIGHT3 = "#1f1640"
NIGHT4 = "#2b1a4f"
CITY = "#08061a"
HILL = "#3b2a6e"
PURPLE = "#5b2a86"
LIME = "#d4ff3a"
HEAT = "#ff4f1f"
BONE = "#ece7da"
DIM = "#8f86b3"
GOLD = "#ffd23f"
PINK = "#ff5fa2"
CYAN = "#4de8ff"

# ---------------------------------------------------------------- 5x7 font
_GLYPHS = """
A .###. #...# #...# ##### #...# #...# #...#
B ####. #...# #...# ####. #...# #...# ####.
C .###. #...# #.... #.... #.... #...# .###.
D ####. #...# #...# #...# #...# #...# ####.
E ##### #.... #.... ####. #.... #.... #####
F ##### #.... #.... ####. #.... #.... #....
G .###. #...# #.... #.### #...# #...# .####
H #...# #...# #...# ##### #...# #...# #...#
I .###. ..#.. ..#.. ..#.. ..#.. ..#.. .###.
J ..### ...#. ...#. ...#. ...#. #..#. .##..
K #...# #..#. #.#.. ##... #.#.. #..#. #...#
L #.... #.... #.... #.... #.... #.... #####
M #...# ##.## #.#.# #.#.# #...# #...# #...#
N #...# #...# ##..# #.#.# #..## #...# #...#
O .###. #...# #...# #...# #...# #...# .###.
P ####. #...# #...# ####. #.... #.... #....
Q .###. #...# #...# #...# #.#.# #..#. .##.#
R ####. #...# #...# ####. #.#.. #..#. #...#
S .#### #.... #.... .###. ....# ....# ####.
T ##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..
U #...# #...# #...# #...# #...# #...# .###.
V #...# #...# #...# #...# #...# .#.#. ..#..
W #...# #...# #...# #.#.# #.#.# #.#.# .#.#.
X #...# #...# .#.#. ..#.. .#.#. #...# #...#
Y #...# #...# .#.#. ..#.. ..#.. ..#.. ..#..
Z ##### ....# ...#. ..#.. .#... #.... #####
0 .###. #...# #..## #.#.# ##..# #...# .###.
1 ..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.
2 .###. #...# ....# ...#. ..#.. .#... #####
3 ####. ....# ....# .###. ....# ....# ####.
4 ...#. ..##. .#.#. #..#. ##### ...#. ...#.
5 ##### #.... ####. ....# ....# #...# .###.
6 .###. #.... #.... ####. #...# #...# .###.
7 ##### ....# ...#. ..#.. .#... .#... .#...
8 .###. #...# #...# .###. #...# #...# .###.
9 .###. #...# #...# .#### ....# ....# .###.
. ..... ..... ..... ..... ..... .##.. .##..
: ..... .##.. .##.. ..... .##.. .##.. .....
- ..... ..... ..... .###. ..... ..... .....
! ..#.. ..#.. ..#.. ..#.. ..#.. ..... ..#..
? .###. #...# ....# ...#. ..#.. ..... ..#..
> #.... ##... ###.. ####. ###.. ##... #....
/ ....# ....# ...#. ..#.. .#... #.... #....
* ..#.. .###. ##### .###. .#.#. #...# .....
+ ..... ..#.. ..#.. ##### ..#.. ..#.. .....
' ..#.. ..#.. .#... ..... ..... ..... .....
( ...#. ..#.. .#... .#... .#... ..#.. ...#.
) .#... ..#.. ...#. ...#. ...#. ..#.. .#...
& .##.. #..#. #.#.. .#... #.#.# #..#. .##.#
% ##..# ##..# ...#. ..#.. .#... #..## #..##
= ..... ..... ##### ..... ##### ..... .....
@ .###. #...# #.### #.#.# #.### #.... .###.
"""
FONT: dict[str, list[str]] = {}
for _line in _GLYPHS.strip().splitlines():
    _ch, *_rows = _line.split()
    FONT[_ch] = _rows
FONT[" "] = ["....."] * 7
FONT["·"] = [".....", ".....", ".....", "..#..", ".....", ".....", "....."]


def text_width(s: str, scale: int) -> int:
    return (len(s) * 6 - 1) * scale if s else 0


def text(s: str, x: float, y: float, scale: int, fill: str, cls: str = "", anchor: str = "start") -> str:
    """Render s as one <path> of merged pixel runs. anchor: start | middle | end."""
    s = s.upper()
    if anchor == "middle":
        x -= text_width(s, scale) / 2
    elif anchor == "end":
        x -= text_width(s, scale)
    x, y = round(x), round(y)
    d = []
    for i, ch in enumerate(s):
        glyph = FONT.get(ch, FONT["?"])
        gx = x + i * 6 * scale
        for r, row in enumerate(glyph):
            c = 0
            while c < 5:
                if row[c] == "#":
                    start = c
                    while c < 5 and row[c] == "#":
                        c += 1
                    w = (c - start) * scale
                    d.append(f"M{gx + start * scale} {y + r * scale}h{w}v{scale}h-{w}z")
                else:
                    c += 1
    cls_attr = f' class="{cls}"' if cls else ""
    return f'<path{cls_attr} fill="{fill}" d="{"".join(d)}"/>'


# ---------------------------------------------------------------- sprites
SPRITES = {
    "coin": (
        ["..oooo..", ".oyyyyo.", "oyyooyyo", "oyyoyyyo", "oyyoyyyo", "oyyooyyo", ".oyyyyo.", "..oooo.."],
        {"o": "#b86b00", "y": GOLD},
    ),
    "heart": (
        [".RR.RR.", "RWRRRRR", "RRRRRRR", ".RRRRR.", "..RRR..", "...R..."],
        {"R": PINK, "W": "#ffffff"},
    ),
    "sword": (
        ["......WW", ".....WBW", "....WBW.", "...WBW..", "G.WBW...", ".GBW....", ".gG.....", "g.G....."],
        {"W": BONE, "B": "#9fb4d8", "G": GOLD, "g": "#8a4b2a"},
    ),
    "star": (
        ["...Y...", "...Y...", "YYYYYYY", ".YYYYY.", "..YYY..", ".YY.YY.", "Y.....Y"],
        {"Y": GOLD},
    ),
    "scroll": (
        [".oooooo.", "oWWWWWWo", ".WddddW.", ".WWWWWW.", ".WddddW.", ".WWWWWW.", "oWWWWWWo", ".oooooo."],
        {"o": "#8a4b2a", "W": BONE, "d": DIM},
    ),
    "chest": (
        [".oooooo.", "oGGGGGGo", "oGGGGGGo", "oooYYooo", "oGGYYGGo", "oGGGGGGo", "oGGGGGGo", "oooooooo"],
        {"o": "#4a2416", "G": "#a35a2f", "Y": GOLD},
    ),
    "flag": (
        ["P.......", "PRRRR...", "PRRRRRR.", "PRRRR...", "P.......", "P.......", "P.......", "PPP....."],
        {"P": BONE, "R": HEAT},
    ),
    "pad": (
        ["..pppppp..", ".pppppppp.", "pp#ppppcpp", "p###ppcpcp", "pp#ppppcpp", ".pppppppp.", ".pp....pp."],
        {"p": "#7c4dff", "#": BONE, "c": LIME},
    ),
}


def sprite(name: str, x: float, y: float, scale: int, cls: str = "") -> str:
    grid, pal = SPRITES[name]
    paths: dict[str, list[str]] = {}
    for r, row in enumerate(grid):
        c = 0
        while c < len(row):
            ch = row[c]
            if ch == ".":
                c += 1
                continue
            start = c
            while c < len(row) and row[c] == ch:
                c += 1
            w = (c - start) * scale
            paths.setdefault(pal[ch], []).append(f"M{x + start * scale} {y + r * scale}h{w}v{scale}h-{w}z")
    cls_attr = f' class="{cls}"' if cls else ""
    body = "".join(f'<path fill="{col}" d="{"".join(d)}"/>' for col, d in paths.items())
    return f"<g{cls_attr}>{body}</g>"


def sprite_size(name: str, scale: int) -> tuple[int, int]:
    grid, _ = SPRITES[name]
    return len(grid[0]) * scale, len(grid) * scale


# ---------------------------------------------------------------- shared pieces
STYLE = """<style>
.tw{animation:tw 2.6s steps(1) infinite}
@keyframes tw{50%{opacity:.15}}
.blink{animation:blink 1.1s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
.bob{animation:bob 1.6s steps(1) infinite}
@keyframes bob{50%{transform:translateY(-6px)}}
.far{animation:scroll 90s linear infinite}
.near{animation:scroll 45s linear infinite}
@keyframes scroll{to{transform:translateX(-1000px)}}
.spin{transform-box:fill-box;transform-origin:center;animation:spin 1.2s steps(1) infinite}
@keyframes spin{25%{transform:scaleX(.6)}50%{transform:scaleX(.15)}75%{transform:scaleX(.6)}}
.nudge{animation:nudge 1.2s steps(1) infinite}
@keyframes nudge{50%{transform:translateY(4px)}}
.pop{animation:pop .35s steps(2) both}
@keyframes pop{from{opacity:0}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
</style>"""

SCANLINES = (
    '<defs><pattern id="sl" width="4" height="4" patternUnits="userSpaceOnUse">'
    '<rect width="4" height="1" fill="#000" opacity=".22"/></pattern></defs>'
)


def svg(w: int, h: int, body: str, title: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'shape-rendering="crispEdges" role="img" aria-label="{title}"><title>{title}</title>'
        f"{STYLE}{SCANLINES}{body}"
        f'<rect width="{w}" height="{h}" fill="url(#sl)" pointer-events="none"/></svg>\n'
    )


def sky(w: int, h: int) -> str:
    bands = [NIGHT, NIGHT2, NIGHT3, NIGHT4]
    step = h // len(bands)
    out = [f'<rect width="{w}" height="{h}" fill="{NIGHT}"/>']
    for i, col in enumerate(bands[1:], start=1):
        out.append(f'<rect y="{i * step}" width="{w}" height="{h - i * step}" fill="{col}"/>')
    return "".join(out)


def stars(rng: random.Random, w: int, bands: list[tuple[int, int]], n: int) -> str:
    out = []
    for i in range(n):
        y0, y1 = bands[i % len(bands)]
        x, y = rng.randrange(0, w, 6), rng.randrange(y0, y1, 6)
        delay = f"{rng.random() * 2.6:.2f}s"
        col = rng.choice([BONE, BONE, CYAN, GOLD])
        if rng.random() < 0.18:  # bigger plus-shaped star
            out.append(
                f'<path class="tw" style="animation-delay:{delay}" fill="{col}" '
                f'd="M{x} {y - 3}h3v9h-3zM{x - 3} {y}h9v3h-9z"/>'
            )
        else:
            out.append(f'<rect class="tw" style="animation-delay:{delay}" x="{x}" y="{y}" width="3" height="3" fill="{col}"/>')
    return "".join(out)


def frame(w: int, h: int, border: str = PURPLE, fill: str = NIGHT, b: int = 4) -> str:
    """Rectangle with notched (pixel-rounded) corners."""
    def notched(x0, y0, x1, y1, col):
        return (
            f'<path fill="{col}" d="M{x0 + b} {y0}H{x1 - b}V{y0 + b}H{x1}V{y1 - b}H{x1 - b}V{y1}'
            f'H{x0 + b}V{y1 - b}H{x0}V{y0 + b}H{x0 + b}z"/>'
        )
    return notched(0, 0, w, h, border) + notched(b, b, w - b, h - b, fill)


# ---------------------------------------------------------------- header
def skyline_tile(rng: random.Random, base: int) -> tuple[str, str]:
    """One 1000px-wide tile of far hills and near city that wraps seamlessly."""
    peaks = [(rng.randrange(0, 1000), rng.randrange(28, 66), rng.randrange(70, 160)) for _ in range(7)]
    hills = []
    for x in range(0, 1000, 10):
        h = 0
        for px, ph, pw in peaks:
            dist = min(abs(x - px), 1000 - abs(x - px))
            h = max(h, ph - ph * dist / pw)
        h = int(h // 6 * 6)
        if h > 0:
            hills.append(f"M{x} {base - h}h10v{h}h-10z")
    far = f'<path fill="{HILL}" d="{"".join(hills)}"/>'

    blocks, windows = [], []
    x = 0
    while x < 1000:
        w = min(rng.choice([30, 40, 50, 60, 70]), 1000 - x)
        h = rng.choice([16, 24, 32, 40, 48])
        blocks.append(f"M{x} {base - h}h{w}v{h}h-{w}z")
        for wx in range(x + 6, x + w - 6, 10):
            for wy in range(base - h + 6, base - 6, 10):
                if rng.random() < 0.3:
                    cls = ' class="tw"' if rng.random() < 0.25 else ""
                    windows.append(f'<rect{cls} x="{wx}" y="{wy}" width="4" height="4" fill="{GOLD}"/>')
        x += w + rng.choice([0, 0, 10])
    near = f'<path fill="{CITY}" d="{"".join(blocks)}"/>{"".join(windows)}'
    return far, near


def header() -> str:
    W, H, BASE = 1000, 320, 300
    rng = random.Random(5)
    far, near = skyline_tile(rng, BASE)
    title_x = (W - text_width("FERRY", 14)) / 2
    moon = (
        f'<path fill="#fff1b8" d="M852 66h36v6h12v6h6v12h6v24h-6v12h-6v6h-12v6h-36v-6h-12v-6h-6v-12h-6v-24h6v-12h6v-6h12z"/>'
        f'<path fill="#e8d48a" d="M858 84h12v12h-12zM882 108h12v6h-12zM894 84h6v6h-6z"/>'
    )
    body = [
        sky(W, H),
        stars(rng, W, [(54, 250)], 46),
        moon,
        f'<g class="far"><g>{far}</g><g transform="translate(1000 0)">{far}</g></g>',
        f'<g class="near"><g>{near}</g><g transform="translate(1000 0)">{near}</g></g>',
        f'<rect y="{BASE}" width="{W}" height="{H - BASE}" fill="{CITY}"/>',
        f'<rect y="{BASE}" width="{W}" height="4" fill="{LIME}"/>',
        text("P1  FERRS05", 24, 20, 3, LIME),
        text("CREDIT 01", W - 24, 20, 3, BONE, anchor="end"),
        '<g class="bob">',
        text("FERRY", title_x + 14, 82, 14, PURPLE),
        text("FERRY", title_x + 7, 75, 14, HEAT),
        text("FERRY", title_x, 68, 14, LIME),
        "</g>",
        text("FULL-STACK DEV · WEB · ANDROID · ODOO", W / 2, 196, 3, BONE, anchor="middle"),
        text("> PRESS START", W / 2, 236, 3, GOLD, cls="blink", anchor="middle"),
    ]
    return svg(W, H, "".join(body), "FERRY: full-stack developer for web, Android and Odoo")


# ---------------------------------------------------------------- menu
# Collapsible menu buttons: shown inside <summary>, so each one reads as "click to open".
MENU = {
    "stages": ("flag", "STAGE SELECT", "4 STAGES"),
    "side": ("scroll", "SIDE QUESTS", "4 BONUS"),
    "inventory": ("chest", "INVENTORY", "LOADOUT"),
    "rules": ("heart", "HOUSE RULES", "3 RULES"),
    "scores": ("star", "HIGH SCORES", "STREAK"),
}


def menu_item(icon: str, label: str, tag: str) -> str:
    W, H = 1000, 64
    iw, ih = sprite_size(icon, 4)
    body = [
        frame(W, H),
        sprite(icon, 24 + (32 - iw) // 2, (H - ih) // 2, 4),
        text(label, 76, 18, 4, LIME),
        text(tag, W - 72, 22, 3, DIM, anchor="end"),
        # pixel "open" arrow on the right, nudging down
        f'<path class="nudge" fill="{GOLD}" d="M944 24h30v6h-30zM950 30h18v6h-18zM956 36h6v6h-6z"/>',
    ]
    return svg(W, H, "".join(body), f"{label.title()}: click to open")


def quest_strip() -> str:
    W, H = 1000, 64
    iw, ih = sprite_size("sword", 4)
    body = [
        frame(W, H, LIME, NIGHT),
        sprite("sword", 24 + (32 - iw) // 2, (H - ih) // 2, 4),
        text("QUEST:", 76, 22, 3, GOLD),
        text("ODOO 16 @ WABE", 76 + text_width("QUEST: ", 3), 22, 3, BONE),
        text("IN PROGRESS", W - 28, 22, 3, LIME, cls="blink", anchor="end"),
    ]
    return svg(W, H, "".join(body), "Current quest: Odoo 16 at WABE, in progress")


# ---------------------------------------------------------------- footer
def footer() -> str:
    W, H = 1000, 220
    rng = random.Random(11)
    msg = "THANKS FOR PLAYING!"
    cw, _ = sprite_size("coin", 6)
    tx = (W - text_width(msg, 6)) / 2
    body = [
        sky(W, H),
        stars(rng, W, [(12, 34), (150, 172)], 26),
        sprite("coin", round(tx - cw - 36), 40, 6, cls="spin"),
        sprite("coin", round(tx + text_width(msg, 6) + 36), 40, 6, cls="spin"),
        text(msg, tx + 6, 50, 6, PURPLE),
        text(msg, tx, 44, 6, LIME),
        text("> INSERT COIN TO CONNECT", W / 2, 124, 3, GOLD, cls="blink", anchor="middle"),
        f'<rect y="180" width="{W}" height="40" fill="{CITY}"/>',
        f'<rect y="180" width="{W}" height="4" fill="{LIME}"/>',
        text("FERRS05 · BALI · ID", W / 2, 196, 2, DIM, anchor="middle"),
    ]
    return svg(W, H, "".join(body), "Thanks for playing")


# ---------------------------------------------------------------- live player card
QUERY = """query($login:String!){user(login:$login){
  createdAt
  contributionsCollection{contributionCalendar{totalContributions}}
  repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100){
    nodes{name primaryLanguage{name color}}}}}"""


def fetch_stats(token: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-pixel-card"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if payload.get("errors"):
        raise SystemExit(f"GraphQL error: {payload['errors']}")
    user = payload["data"]["user"]
    repos = [r for r in user["repositories"]["nodes"] if r["name"].lower() != LOGIN.lower()]
    langs = Counter()
    colors = {}
    for r in repos:
        lang = r["primaryLanguage"]
        if lang:
            langs[lang["name"]] += 1
            colors[lang["name"]] = lang["color"] or BONE
    return {
        "since": user["createdAt"][:4],
        "contrib": user["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "quests": len(repos),
        "langs": [(n, c, colors[n]) for n, c in langs.most_common()],
    }


def player_card(stats: dict) -> str:
    W, H = 1000, 404
    body = [frame(W, H)]
    # title bar
    body += [
        sprite("pad", 32, 24, 3),
        text("PLAYER 1", 78, 24, 4, LIME),
        text("STATUS:", 836, 28, 3, DIM, anchor="end"),
        text("READY", 968, 28, 3, LIME, cls="blink", anchor="end"),
    ]
    body.append(f'<path fill="{PURPLE}" d="{"".join(f"M{x} 68h8v4h-8z" for x in range(24, W - 24, 16))}"/>')

    # left column: profile
    rows = [
        ("NAME", "FERRY SAPUTRA"),
        ("CLASS", "FULL-STACK DEV"),
        ("GUILD", "WABE · IT INTERN"),
        ("BASE", "BALI · ID"),
        ("SINCE", stats["since"]),
    ]
    for i, (k, v) in enumerate(rows):
        y = 96 + i * 40
        body += [text(k, 40, y, 3, DIM), text(v, 160, y, 3, BONE)]
    body.append(f'<path fill="{PURPLE}" d="{"".join(f"M496 {y}h4v8h-4z" for y in range(92, 296, 16))}"/>')

    # right column: repos by primary language
    body += [text("SKILL TREE", 530, 96, 3, GOLD), text("REPOS BY LANGUAGE", 968, 100, 2, DIM, anchor="end")]
    langs = stats["langs"][:6]
    top = max((c for _, c, _ in langs), default=1)
    seg_i = 0
    for i, (name, count, color) in enumerate(langs):
        y = 136 + i * 28
        label = name.upper().replace("JUPYTER NOTEBOOK", "JUPYTER")[:10]
        body.append(text(label, 530, y + 2, 2, BONE))
        filled = max(1, round(count / top * 10))
        for s in range(10):
            x = 664 + s * 22
            if s < filled:
                body.append(
                    f'<rect class="pop" style="animation-delay:{seg_i * 0.05:.2f}s" x="{x}" y="{y}" '
                    f'width="18" height="18" fill="{color}"/>'
                )
                seg_i += 1
            else:
                body.append(f'<rect x="{x}" y="{y}" width="18" height="18" fill="{NIGHT3}"/>')
        body.append(text(f"x{count}", 968, y + 2, 2, BONE, anchor="end"))

    # bottom counters
    boxes = [
        ("flag", "QUESTS", str(stats["quests"])),
        ("star", "CONTRIB · 1Y", str(stats["contrib"])),
        ("sword", "LANGUAGES", str(len(stats["langs"]))),
    ]
    for i, (icon, label, value) in enumerate(boxes):
        bx = 32 + i * 316
        iw, ih = sprite_size(icon, 4)
        body.append(f'<g transform="translate({bx} 316)">{frame(304, 64, PURPLE, NIGHT2)}</g>')
        body.append(sprite(icon, bx + 16 + (32 - iw) // 2, 316 + (64 - ih) // 2, 4))
        body += [text(label, bx + 64, 328, 2, DIM), text(value, bx + 64, 348, 3, LIME)]
    return svg(W, H, "".join(body), f"Player card for {LOGIN}")


# ---------------------------------------------------------------- cli
def main(argv: list[str]) -> None:
    if len(argv) != 3 or argv[1] not in {"static", "card"}:
        raise SystemExit(__doc__)
    target = Path(argv[2])
    if argv[1] == "static":
        target.mkdir(parents=True, exist_ok=True)
        (target / "header.svg").write_text(header(), encoding="utf-8")
        (target / "footer.svg").write_text(footer(), encoding="utf-8")
        (target / "quest.svg").write_text(quest_strip(), encoding="utf-8")
        for key, args in MENU.items():
            (target / f"menu-{key}.svg").write_text(menu_item(*args), encoding="utf-8")
        print(f"wrote {3 + len(MENU)} files to {target}")
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("GITHUB_TOKEN is not set")
        stats = fetch_stats(token)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(player_card(stats), encoding="utf-8")
        print(f"wrote {target}: {stats}")


if __name__ == "__main__":
    main(sys.argv)
