"""Builds the Queen's Necklace scene: Mumbai's Marine Drive at night, seen from Malabar Hill.

Writes hooks/scene-necklace.ts (export const NECKLACE = `...`) into the folder given. Deterministic: a fixed seed.
The scene text holds a __MOON__ slot, which the Backdrop render fills with tonight's moon (hooks/moon.ts).

The view: the drive runs from Nariman Point's towers at the far left along the horizon, sweeps round the bend on the
right and comes down toward the bottom right corner, the bay inside the curve and the city outside it. The necklace
is a band of sodium light that widens as it nears, lamps along both edges and traffic streaming both ways; trees and
lit blocks crowd the inland side, low cloud glows warm over the city, and the lamps and towers shine on the water.
Everything is sized by its distance: a point's scale is how far it sits below the horizon.

Motion is slow and light: CSS @keyframes on whole groups (the traffic's dash offsets, shimmer on the water, drifting
cloud and ripples, a boat), with long durations, no filters and no animated gradients. Each loop's delay is a mark that
hooks/stamp.ts turns into a number from the engine clock at draw time, and prefers-reduced-motion stops it all. Every
eight minutes Clawd drives the whole drive in a red roadster, in from the far left and out at the near corner.

Usage: python3 tools/make_necklace.py hooks
"""

import math
import random
import sys

from scene_common import REDUCED, mascot, mark, write

random.seed(1931)
W, H = 1600, 1000
HORIZON = 600

out = []
add = out.append


def f(x):
    return f"{x:.1f}".rstrip("0").rstrip(".")


def g(y):
    """The scale of a point on the ground: 1 at 100 units below the horizon, growing toward the viewer."""
    return max(0.22, (y - 596) / 100)


# The drive's centre line, a cubic Bezier: from past the left edge beyond Nariman Point, along the far shore, round
# the bend and out past the bottom right corner.
P0, C1, C2, P3 = (-80, 622), (760, 606), (1470, 598), (1720, 1080)


def cub(t):
    u = 1 - t
    return (u ** 3 * P0[0] + 3 * u * u * t * C1[0] + 3 * u * t * t * C2[0] + t ** 3 * P3[0],
            u ** 3 * P0[1] + 3 * u * u * t * C1[1] + 3 * u * t * t * C2[1] + t ** 3 * P3[1])


def tangent(t):
    u = 1 - t
    dx = 3 * u * u * (C1[0] - P0[0]) + 6 * u * t * (C2[0] - C1[0]) + 3 * t * t * (P3[0] - C2[0])
    dy = 3 * u * u * (C1[1] - P0[1]) + 6 * u * t * (C2[1] - C1[1]) + 3 * t * t * (P3[1] - C2[1])
    n = math.hypot(dx, dy)
    return dx / n, dy / n


# Arc length along the line, so points can be placed at even distances.
N = 1200
LEN = [0.0]
for k in range(1, N + 1):
    (ax, ay), (bx, by) = cub((k - 1) / N), cub(k / N)
    LEN.append(LEN[-1] + math.hypot(bx - ax, by - ay))
TOTAL = LEN[-1]


def t_at(length):
    length = min(max(length, 0), TOTAL)
    lo, hi = 0, N
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if LEN[mid] < length:
            lo = mid
        else:
            hi = mid
    a, b = LEN[lo], LEN[hi]
    return (lo + (length - a) / (b - a if b > a else 1)) / N


def side(t, k):
    """The point k road-widths to the sea side of the centre line (negative k: inland)."""
    x, y = cub(t)
    tx, ty = tangent(t)
    w = WIDTH * g(y)
    return x - ty * w * k, y + tx * w * k


WIDTH = 10  # the road's width at scale 1


def ribbon(k_in, k_sea, samples=40):
    """A band along the drive between two side offsets, as one closed path."""
    ts = [t_at(TOTAL * i / samples) for i in range(samples + 1)]
    a = [side(t, k_in) for t in ts]
    b = [side(t, k_sea) for t in reversed(ts)]
    pts = a + b
    return "M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in pts) + "Z"


def dots(points):
    """Round dots as one path of zero-length segments (each drawn by the round line cap)."""
    return "".join(f"M{x:.0f} {y:.0f}h0" for x, y in points)


add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">')

CSS = [
    "@keyframes tw{0%,100%{opacity:1}50%{opacity:.25}}.tw{animation:tw 8s ease-in-out infinite}",
    "@keyframes sh{0%,100%{opacity:1}50%{opacity:.35}}.sh{animation:sh 6s ease-in-out infinite}",
    "@keyframes fl{0%,100%{opacity:1}40%{opacity:.35}55%{opacity:1}}.fl{animation:fl 24s linear infinite}",
    "@keyframes av{0%{opacity:1}12%,100%{opacity:0}}.av{animation:av 4s linear infinite}",
    "@keyframes rip{0%,100%{transform:translateX(-18px)}50%{transform:translateX(18px)}}.rip{animation:rip 72s ease-in-out infinite}",
    "@keyframes cl{0%,100%{transform:translateX(-40px)}50%{transform:translateX(40px)}}.cl{animation:cl 300s ease-in-out infinite}",
    "@keyframes boat{0%,100%{transform:translateX(40px)}50%{transform:translateX(__BOATX__px)}}.boat{animation:boat 288s ease-in-out infinite}",
    "@keyframes bb{0%,100%{transform:translateY(0)}50%{transform:translateY(1.6px)}}.bb{animation:bb 5s ease-in-out infinite}",
    "@keyframes go{to{stroke-dashoffset:-1000}}.go{animation:go 60s linear infinite}",
    "@keyframes fly{0%{transform:translate(1700px,90px)}100%{transform:translate(-120px,40px)}}.fly{animation:fly 240s linear infinite}",
    "@keyframes sw{0%,100%{transform:rotate(-1.2deg)}50%{transform:rotate(1.2deg)}}.sw{animation:sw 12s ease-in-out infinite;transform-origin:-40px 78px}",
    "@keyframes sp{to{transform:rotate(360deg)}}.sp{animation:sp .5s linear infinite;transform-box:fill-box;transform-origin:center}",
]
PERIOD = {"tw": 8, "sh": 6, "fl": 24}


def phased(cls, items, phases=4):
    """Emit items in `phases` groups, each on the same loop but a different part of it, so they never pulse together."""
    for k in range(phases):
        group = items[k::phases]
        if group:
            add(f'<g class="{cls}" style="{mark(PERIOD[cls], PERIOD[cls] * k // phases)}">{"".join(group)}</g>')


add("<style>" + "".join(CSS) + "@keyframes car{__CAR__}.car{animation:car 480s linear infinite;opacity:0;offset-path:path('__ROAD__');offset-rotate:auto}" + REDUCED + "</style>")
add('<defs>'
    '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#020309"/>'
    '<stop offset=".6" stop-color="#0b0d1c"/><stop offset="1" stop-color="#2a1d24"/></linearGradient>'
    '<linearGradient id="sea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0d1222"/>'
    '<stop offset=".4" stop-color="#05080f"/><stop offset="1" stop-color="#010204"/></linearGradient>'
    '<linearGradient id="cloud" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0a0c16" stop-opacity="0"/>'
    '<stop offset=".55" stop-color="#2a2230"/><stop offset="1" stop-color="#7a5040"/></linearGradient>'
    '<linearGradient id="dawnSky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1b2450"/>'
    '<stop offset=".55" stop-color="#7a5a8e"/><stop offset=".85" stop-color="#d98a86"/><stop offset="1" stop-color="#f4b08a"/>'
    '</linearGradient><linearGradient id="dawnSea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e9a283" '
    'stop-opacity=".55"/><stop offset="1" stop-color="#3a3a66" stop-opacity="0"/></linearGradient>'
    '<radialGradient id="moonGlow"><stop offset="0" stop-color="#f6ecd4" stop-opacity=".22"/>'
    '<stop offset="1" stop-color="#f6ecd4" stop-opacity="0"/></radialGradient>'
    '<radialGradient id="lampGlow"><stop offset="0" stop-color="#ffbe5c" stop-opacity=".55"/>'
    '<stop offset="1" stop-color="#ffbe5c" stop-opacity="0"/></radialGradient>'
    '<radialGradient id="cityGlow" cx=".5" cy="1" r=".62"><stop offset="0" stop-color="#ff9f43" stop-opacity=".26"/>'
    '<stop offset="1" stop-color="#ff9f43" stop-opacity="0"/></radialGradient>'
    '<linearGradient id="refl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffb347" stop-opacity=".55"/>'
    '<stop offset="1" stop-color="#ffb347" stop-opacity="0"/></linearGradient>'
    '<linearGradient id="reflW" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#dfe6ff" stop-opacity=".4"/>'
    '<stop offset="1" stop-color="#dfe6ff" stop-opacity="0"/></linearGradient>'
    '<linearGradient id="reflB" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7fa8ff" stop-opacity=".4"/>'
    '<stop offset="1" stop-color="#7fa8ff" stop-opacity="0"/></linearGradient>'
    '<linearGradient id="haze" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3b3550" stop-opacity="0"/>'
    '<stop offset=".5" stop-color="#3b3550" stop-opacity=".45"/><stop offset="1" stop-color="#3b3550" stop-opacity="0"/></linearGradient>'
    '<linearGradient id="moonRefl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f3e7c8" stop-opacity=".35"/>'
    '<stop offset="1" stop-color="#f3e7c8" stop-opacity="0"/></linearGradient>'
    f'<clipPath id="aboveH"><rect width="{W}" height="{HORIZON}"/></clipPath>'
    '</defs>')

# Sky and sea.
add(f'<rect width="{W}" height="{HORIZON}" fill="url(#sky)"/>')
add(f'<rect y="{HORIZON}" width="{W}" height="{H - HORIZON}" fill="url(#sea)"/>')

# A few faint stars over the sea, where the city's light thins; none over the glow.
stars = []
for _ in range(40):
    x, y = random.uniform(0, 900), random.uniform(10, 330)
    stars.append((x, y, random.choice([1.2, 1.5, 1.9]), random.uniform(0.2, 0.6)))
still = {}
twinkling = []
for i, (x, y, r, o) in enumerate(stars):
    if i % 4 == 0:
        twinkling.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r / 2}" fill="#e9eefb" opacity="{o:.2f}"/>')
    else:
        still.setdefault((r, round(o * 5) / 5), []).append((x, y))
for (r, o), pts in sorted(still.items()):
    add(f'<path d="{dots(pts)}" stroke="#e9eefb" stroke-width="{r}" stroke-linecap="round" opacity="{o}"/>')
phased("tw", twinkling)

# A plane crossing high over the bay, very slowly, its beacon blinking.
add(f'<g class="fly" style="{mark(240)}"><circle r="1.2" fill="#f2f4ff"/>'
    f'<circle class="av" style="{mark(4)}" cx="3" r="1.4" fill="#ff4b3e"/></g>')

# Dawn: as the context fills, a warm sky over the stars and its light on the sea (the __DAWN__ slot).
add("__DAWN__")

# The moon over the bay, with its path on the water. It sinks behind the horizon as dawn comes (__SET__).
MX, MY = 260, 300  # hooks/register.tsx draws tonight's disc here
add('<g clip-path="url(#aboveH)"><g id="moonset" transform="translate(0 __SET__)">')
add(f'<circle cx="{MX}" cy="{MY}" r="150" fill="url(#moonGlow)"/>')
add("__MOON__")
add("</g></g>")

# Low cloud over the city, lit warm from below by its lights, drifting.
add(f'<ellipse clip-path="url(#aboveH)" cx="1250" cy="{HORIZON}" rx="760" ry="260" fill="url(#cityGlow)"/>')
add(f'<g class="cl" style="{mark(300)}">')
# Over the city on the right and thinly on the left; none behind the conversation, where the frost would turn a
# cloud into a dark smear across the open bay.
def cloud(cx, cy, width, height, o):
    """A cloud as a run of overlapping puffs along a soft base, each puff lit warm on its underside."""
    parts = [f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{width / 2:.0f}" ry="{height * .32:.0f}" fill="url(#cloud)"/>']
    n = random.randint(6, 9)
    for i in range(n):
        u = (i + .5) / n - .5
        r = height * random.uniform(.45, .8) * (1 - (2 * u) ** 2 * .45)
        parts.append(f'<circle cx="{cx + u * width * .9 + random.uniform(-6, 6):.0f}" cy="{cy - r * .35:.0f}" r="{r:.0f}" fill="url(#cloud)"/>')
    add(f'<g opacity="{o}">{"".join(parts)}</g>')


for args in [(1430, 262, 330, 70, .9), (1530, 352, 230, 48, .85), (1320, 168, 200, 36, .6), (180, 150, 230, 30, .4),
             (780, 190, 360, 20, .3), (980, 330, 300, 16, .25)]:
    cloud(*args)
add("</g>")

# The land: behind the far stretch and inside the bend, from the road's inland edge out to the right edge and up
# to the horizon.
edge = [side(t_at(TOTAL * i / 72), -0.55) for i in range(73)]
land = "M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in edge) + f"L1800 1100L1800 {HORIZON}L-120 {HORIZON}Z"
add(f'<path d="{land}" fill="#03050b"/>')

# The city: Nariman Point's towers at the drive's far end, medium-rise blocks along the far shore between them, and the
# city's towers behind the bend.
lit, flicker = {}, []


# The middle of the window: under a single chat's frosted column. Tall dark towers and heavy cloud stay out of it,
# since a frosted dark mass becomes a dark slab behind the chat. Lights stay in it: with two chats side by side the
# middle is in clear view, and under one chat a light only blurs to a glow.
FROSTED = (430, 1170)


def windows(x, top, w, h, s, chance):
    """Lit windows of a block, a grid at the block's scale; each colour and brightness one path."""
    # Window panes 2.4 wide and 3 tall on a 7 by 11 grid for the distant towers, larger on nearer blocks.
    k = max(1, round(s * 2) / 2)
    wl, wh, step_x, step_y = 2.4 * k, 3 * k, 7 * k, 11 * k
    yy = top + 6 * k
    while yy < top + h - wh - 2:
        xx = x + 4 * k
        while xx < x + w - wl - 3 * k:
            if random.random() < chance:
                c = random.choice(["#ffd08a", "#ffc46b", "#f2f4ff", "#ffd9a0"])
                o = random.choice([.5, .85])
                if random.random() < 0.06:
                    flicker.append(f'<rect x="{xx:.0f}" y="{yy:.0f}" width="{wl:.1f}" height="{wh:.0f}" fill="{c}" opacity="{o}"/>')
                else:
                    lit.setdefault((c, wh, o), []).append(f"M{xx:.0f} {yy + wh / 2:.1f}h{wl:.1f}")
            xx += step_x
        yy += step_y


def flush_windows():
    """Draws the windows gathered so far, so each layer's lights sit on its own buildings."""
    for (c, size, o), segs in sorted(lit.items()):
        add(f'<path d="{"".join(segs)}" stroke="{c}" stroke-width="{size}" opacity="{o}"/>')
    lit.clear()


def silhouettes(rects, fill):
    """A layer of buildings as one path of rectangles."""
    d = "".join(f"M{x:.0f} {top:.0f}h{w:.0f}v{h:.0f}h-{w:.0f}z" for x, top, w, h, *_ in rects)
    add(f'<path d="{d}" fill="{fill}"/>')


blocks = []
x = FROSTED[1] - 30
while x < W:
    w = random.uniform(14, 34)
    h = random.uniform(18, 70) * (1.6 if random.random() < 0.15 else 1)
    blocks.append((x, HORIZON + 4 - h, w, h + 4, .45))
    x += w + random.uniform(-4, 6)
x = 380
while x < FROSTED[1] - 30:  # the far shore between them: medium-rise blocks, lit, never tall dark towers
    w = random.uniform(16, 36)
    h = random.uniform(28, 82)
    blocks.append((x, HORIZON + 4 - h, w, h + 4, .45))
    x += w + random.uniform(-3, 4)
x = -10
ANTILIA_X = 212
while x < 420:  # Nariman Point, with a gap left for Antilia
    w = random.uniform(16, 32)
    h = random.uniform(90, 225)
    if not (x < ANTILIA_X + 25 and x + w > ANTILIA_X - 30):  # neighbours come up to its sides, none behind it
        blocks.append((x, 620 - h, w, h, .55))
    x += w + random.uniform(-2, 8)
tops, spires, beacons = [], [], []
for bx, top, w, h, s_ in blocks:
    if h < 60 or FROSTED[0] < bx + w / 2 < FROSTED[1]:
        continue
    pick = random.random()
    if pick < 0.35:
        tw = w * random.uniform(.45, .7)
        th = random.uniform(5, 12)
        tops.append((bx + (w - tw) / 2, top - th, tw, th + 1))
        if random.random() < 0.5:
            tw2 = tw * .5
            tops.append((bx + (w - tw2) / 2, top - th - 5, tw2, 6))
    elif pick < 0.55:
        sh = random.uniform(10, 26)
        spires.append(f"M{bx + w / 2:.0f} {top:.0f}v-{sh:.0f}")
        beacons.append((bx + w / 2, top - sh))
silhouettes(blocks + tops, "#04060d")
if spires:
    add(f'<path d="{"".join(spires)}" stroke="#04060d" stroke-width="1.6"/>')
    add(f'<path class="av" style="{mark(4, 2)}" d="{dots(beacons)}" stroke="#ff4b3e" stroke-width="2.4" stroke-linecap="round"/>')
for bx, top, w, h, s in blocks:
    windows(bx, top, w, h, s, 0.17)
flush_windows()
tallest = min(blocks, key=lambda b: b[1])


# A small nod to Antilia in Nariman Point's skyline: its spine, stacked glass storeys between overhanging slabs, the
# stilted open floor and the open crown.
def antilia(cx, base, k=1.0):
    def box(x, y, w, h):
        return f"M{cx + x * k:.1f} {base - y * k:.1f}h{w * k:.1f}v{h * k:.1f}h{-w * k:.1f}z"

    dark, lit, garden, mullions, stilts = [], [], [], [], []
    dark.append(box(10, 248, 15, 248))  # the spine, full height on the right
    dark.append(box(-18, 44, 43, 44))  # the podium
    stilts.append("".join(f"M{cx + a * k:.1f} {base - 44 * k:.1f}L{cx + b * k:.1f} {base - 66 * k:.1f}"
                          for a, b in [(-14, -20), (-14, -6), (0, -6), (0, 8), (6, 8)]))
    y = 66
    for kind, x, w, h in [("slab", -20, 45, 5), ("lit", -18, 28, 30), ("slab", -24, 49, 6), ("garden", -27, 37, 6),
                          ("lit", -27, 37, 26), ("slab", -31, 56, 9), ("open", 0, 0, 12), ("lit", -20, 30, 34),
                          ("slab", -22, 47, 6), ("lit", -18, 28, 24), ("slab", -24, 49, 6)]:
        y += h
        if kind == "slab":
            dark.append(box(x, y, w, h))
        elif kind == "lit":
            lit.append(box(x, y, w, h))
            mullions.append("".join(f"M{cx + x * k:.1f} {base - (y - f) * k:.1f}h{w * k:.1f}" for f in range(6, h, 6)))
        elif kind == "garden":
            garden.append(box(x, y, w, h))
        else:  # an open floor: two thin columns under the slab above
            stilts.append(f"M{cx - 24 * k:.1f} {base - (y - h) * k:.1f}v{-h * k:.1f}M{cx - 6 * k:.1f} {base - (y - h) * k:.1f}v{-h * k:.1f}")
    # the crown: a roof plate on thin columns, open beneath, a small lit room at its back
    top = y + 16
    dark.append(box(-26, top, 50, 3))
    stilts.append(f"M{cx - 24 * k:.1f} {base - y * k:.1f}v{-13 * k:.1f}M{cx - 4 * k:.1f} {base - y * k:.1f}v{-13 * k:.1f}")
    lit.append(box(-2, y + 11, 12, 11))
    spine_lights = "".join(f"M{cx + 13 * k:.1f} {base - h_ * k:.1f}h{3 * k:.1f}M{cx + 19 * k:.1f} {base - (h_ - 3) * k:.1f}h{2 * k:.1f}"
                           for h_ in range(54, 244, 9))
    add(f'<path d="{"".join(lit)}" fill="#f0bf6a" opacity=".72"/>'
        f'<path d="{"".join(mullions)}" stroke="#3a2a18" stroke-width=".7"/>'
        f'<path d="{"".join(dark)}" fill="#0b0e18"/>'
        f'<path d="{"".join(garden)}" fill="#24502f"/>'
        f'<path d="{"".join(stilts)}" stroke="#0b0e18" stroke-width="{2 * k:.1f}"/>'
        f'<path d="{spine_lights}" stroke="#ffcf87" stroke-width="{1.6 * k:.1f}" opacity=".7"/>'
        f'<circle class="av" style="{mark(4, 1)}" cx="{cx + 17 * k:.0f}" cy="{base - (top + 8) * k:.0f}" r="1.6" fill="#ff4b3e"/>'
        f'<path d="M{cx + 17 * k:.0f} {base - top * k:.0f}v{-7 * k:.0f}" stroke="#0b0e18" stroke-width="1.2"/>')

antilia(ANTILIA_X, 622, .9)
# The row along the far stretch of the drive: low blocks on the road's inland edge, growing as the road nears.
row = []
length = TOTAL * 0.12
while length < TOTAL * 0.66:
    t = t_at(length)
    ex, ey = side(t, -0.75)
    s = g(ey)
    w = random.uniform(30, 52) * s
    h = random.uniform(40, 80) * s
    row.append((ex - w / 2, ey - h, w, h + 2, s))
    length += w * random.uniform(0.9, 1.15)
silhouettes(row, "#05070e")
for bx, top, w, h, s in row:
    windows(bx, top, w, h - 2, s, 0.22)
flush_windows()
add(f'<circle class="av" style="{mark(4)}" cx="{tallest[0] + tallest[2] / 2:.0f}" cy="{tallest[1] - 4:.0f}" r="2.2" fill="#ff4b3e"/>')
# Coloured lights along a few rooftops, the signs and crowns the towers wear at night.
crowns_lit = [b for b in blocks if b[3] > 60 and not FROSTED[0] < b[0] < FROSTED[1]]
for bx, top, w, h, s_ in random.sample(crowns_lit, min(9, len(crowns_lit))):
    c = random.choice(["#ff4b3e", "#5fa8ff", "#ffd08a", "#7be0c0"])
    add(f'<rect x="{bx + 2:.0f}" y="{top + 1:.0f}" width="{w - 4:.0f}" height="1.6" fill="{c}" opacity=".85"/>')


# The blocks inland of the bend, in rows from the far side to the near one, so nearer ones stand in front.
def edge_x_at(y):
    """Where the drive's inland edge crosses the height y on its way down to the corner (None above the bend)."""
    best = None
    for ex, ey in edge:
        if ex > 1300 and abs(ey - y) < 12:
            best = ex if best is None else min(best, ex)
    return best


inland = []
yb = 612
while yb < 1080:
    s = g(yb)
    start = edge_x_at(yb)
    x = (start if start is not None else 1300) + 18 * s
    while x < W + 20:
        w = random.uniform(34, 60) * s
        h = random.uniform(14, 40) * s
        inland.append((x, yb - h, w, h, s))
        x += w + random.uniform(4, 14) * s
    yb += 30 * s
# The city's scattered lights over the land, densest near the drive and thinning toward the horizon.
spots = {}
for _ in range(150):
    y = HORIZON + 4 + random.random() ** 1.4 * 470
    start = edge_x_at(y) if y > 640 else None
    x0 = (start + 6 * g(y)) if start is not None else (1180 if y > 630 else 960)
    x = random.uniform(max(x0, FROSTED[1]), W + 10)
    sz = max(1.2, round((.7 + random.random() * .6) * g(y)))
    c = random.choice(["#ffc46b", "#ffd08a", "#f2f4ff"])
    spots.setdefault((c, sz, .7), []).append((x, y))
for (c, sz, o), pts in sorted(spots.items()):
    add(f'<path d="{dots(pts)}" stroke="{c}" stroke-width="{sz}" stroke-linecap="round" opacity="{o}"/>')
# A floodlit cricket stadium behind the bend; of its four masts the far two stand behind the bowl, the near two in front.
SX, SY = 1452, 640
SS = g(SY + 10)


def mast(mx, base):
    top = base - 46 * SS
    return (f'<path d="M{SX + mx:.0f} {base:.0f}V{top:.0f}" stroke="#1d212b" stroke-width="{1.6 * SS:.1f}"/>'
            f'<circle cx="{SX + mx:.0f}" cy="{top:.0f}" r="{14 * SS:.0f}" fill="url(#lampGlow)"/>'
            f'<rect x="{SX + mx - 5 * SS:.0f}" y="{top - 2 * SS:.0f}" width="{10 * SS:.0f}" height="{3.4 * SS:.1f}" fill="#fffbe8"/>')


def stadium():
    rx, ry, wall = 64 * SS, 17 * SS, 11 * SS
    return (
        f'<ellipse cx="{SX}" cy="{SY - 10 * SS:.0f}" rx="{110 * SS:.0f}" ry="{50 * SS:.0f}" fill="url(#lampGlow)" opacity=".45"/>'
        + mast(-rx * .78, SY - ry * .55) + mast(rx * .78, SY - ry * .55) +
        # the outer wall: the bowl's lower half, dropped to the ground
        f'<path d="M{SX - rx:.0f} {SY}A{rx:.0f} {ry:.0f} 0 0 0 {SX + rx:.0f} {SY}v{wall:.0f}A{rx:.0f} {ry:.0f} 0 0 1 {SX - rx:.0f} {SY + wall:.0f}Z" fill="#0c0f18"/>'
        f'<path d="M{SX - rx * .8:.0f} {SY + ry * .62 + wall * .5:.0f}A{rx:.0f} {ry:.0f} 0 0 0 {SX + rx * .8:.0f} {SY + ry * .62 + wall * .5:.0f}" '
        f'fill="none" stroke="#ffd08a" stroke-width="{1.2 * SS:.1f}" stroke-dasharray="{2 * SS:.1f} {3 * SS:.1f}" opacity=".7"/>'
        # the roof rim and the stands inside it
        f'<ellipse cx="{SX}" cy="{SY}" rx="{rx:.0f}" ry="{ry:.0f}" fill="#161b29"/>'
        f'<ellipse cx="{SX}" cy="{SY + 1:.0f}" rx="{rx * .86:.0f}" ry="{ry * .8:.0f}" fill="#232a3c"/>'
        f'<ellipse cx="{SX}" cy="{SY + 1:.0f}" rx="{rx * .86:.0f}" ry="{ry * .8:.0f}" fill="none" stroke="#5f9bff" stroke-width="{1.4 * SS:.1f}" opacity=".85"/>'
        f'<ellipse cx="{SX}" cy="{SY + 2 * SS:.0f}" rx="{rx * .62:.0f}" ry="{ry * .5:.0f}" fill="#3d8a4c"/>'
        f'<ellipse cx="{SX}" cy="{SY + 2 * SS:.0f}" rx="{rx * .36:.0f}" ry="{ry * .28:.0f}" fill="#4fa05c"/>'
        f'<rect x="{SX - 1.5 * SS:.0f}" y="{SY + 2 * SS - 4 * SS:.0f}" width="{3 * SS:.1f}" height="{8 * SS:.1f}" fill="#c9b27a" opacity=".8"/>'
        + mast(-rx * .92, SY + ry * .7 + wall) + mast(rx * .92, SY + ry * .7 + wall))


stadium_drawn = False
# Each row is drawn with its windows before the nearer row in front of it.
rows = {}
for b in inland:
    rows.setdefault(b[1] + b[3], []).append(b)
for base in sorted(rows):
    if not stadium_drawn and base > SY + 17 * SS + 11 * SS:
        add(stadium())
        stadium_drawn = True
    # blocks the stadium stands on are cleared from its footprint
    rows[base] = [b for b in rows[base] if not (abs(b[0] + b[2] / 2 - SX) < 90 * SS and SY - 20 * SS < base < SY + 110 * SS)]
    silhouettes(rows[base], "#060812")
    for bx, top, w, h, s in rows[base]:
        windows(bx, top, w, h, s * .9, 0.38)
    flush_windows()
for k in range(3):
    group = flicker[k::3]
    if group:
        add(f'<g class="fl" style="{mark(24, 8 * k)}">{"".join(group)}</g>')

# Trees along the inland side of the drive, dark crowns against the city.
crowns = {}
length = TOTAL * 0.45
while length < TOTAL:
    t = t_at(length)
    x, y = side(t, -0.95)
    s = g(y)
    r = max(2, round(random.uniform(4.5, 7) * s / 3) * 3)
    crowns.setdefault(r, []).append((x + random.uniform(-2, 2) * s, y))
    length += 9 * s
for r, pts in sorted(crowns.items()):
    add(f'<path d="{dots(pts)}" stroke="#08100c" stroke-width="{r * 2}" stroke-linecap="round"/>')

# A few palms along the inland side of the bend, their fronds catching the lamps' light.
palm = ('<path d="M0 0Q2 -18 6 -34" fill="none" stroke="#0a0d0b" stroke-width="2.4" stroke-linecap="round"/>'
        '<path d="M6 -34q-10 -4 -18 5M6 -34q-7 -9 -16 -9M6 -34q2 -10 10 -12M6 -34q10 -4 17 3M6 -34q9 2 12 12M6 -34q-5 4 -8 13" '
        'fill="none" stroke="#0b120d" stroke-width="2.2" stroke-linecap="round"/>'
        '<path d="M6 -34q-10 -4 -18 5M6 -34q10 -4 17 3" fill="none" stroke="#5a4426" stroke-width=".8" opacity=".6"/>')
add(f'<defs><g id="palm">{palm}</g></defs>')
length = TOTAL * 0.58
while length < TOTAL * 0.97:
    t = t_at(length)
    x, y = side(t, -1.15)
    s_ = g(y) * random.uniform(.9, 1.15)
    if x > FROSTED[1]:
        add(f'<use href="#palm" transform="translate({x:.0f} {y:.0f}) scale({s_:.2f})"/>')
    length += TOTAL * random.uniform(.035, .06)

# Tetrapods along the sea wall where the drive is near: dark blocks stacked against the water, the sea foaming on them.
pods, foam = {}, []
length = TOTAL * 0.5
while length < TOTAL:
    t = t_at(length)
    x, y = side(t, 0.82)
    s_ = g(y)
    if s_ > 0.9 and x < W + 10:
        pods.setdefault(max(2, round(2.6 * s_)), []).append((x + random.uniform(-1, 1) * s_, y + random.uniform(0, 1.5) * s_))
        if random.random() < 0.5:
            foam.append(side(t, 1.05))
    length += max(4, 3 * s_)
for size, pts in sorted(pods.items()):
    add(f'<path d="{dots(pts)}" stroke="#16130f" stroke-width="{size}" stroke-linecap="square"/>')
# The foam shimmers in three groups out of step, each one path of dots.
phased("sh", [f'<path d="{dots(foam[k::3])}" stroke="#e8eef8" stroke-width="2.4" stroke-linecap="round" opacity=".5"/>'
              for k in range(3)], 3)

# Ships at anchor off the shore, on the horizon: dark hulls with deck and mast lights, a few blinking.
for k in range(8):
    hx = random.uniform(20, 1550)
    hw = random.uniform(10, 22)
    add(f'<path d="M{hx:.0f} {HORIZON + 2}h{hw:.0f}l-2 3h-{hw - 4:.0f}z" fill="#0a0d16"/>'
        f'<path d="M{hx + 2:.0f} {HORIZON + 2}h0M{hx + hw * .6:.0f} {HORIZON + 1}h0" stroke="#ffe2b0" stroke-width="1.4" stroke-linecap="round"/>')
    if k % 3 == 0:
        add(f'<circle class="av" style="{mark(4, k)}" cx="{hx + hw / 2:.0f}" cy="{HORIZON - 4}" r="1.3" fill="#ff4b3e"/>')

def dash_rows(x, y, length, rows, spread, shrink, jitter):
    """A reflection broken by the swell: short dashes stacked downward under a light, narrowing as they go."""
    out = []
    for i in range(rows):
        w = length * (shrink ** i) * random.uniform(.6, 1.2)
        out.append(f"M{x - w / 2 + random.uniform(-jitter, jitter):.1f} {y + i * spread:.1f}h{w:.1f}")
    return out


# The bay's surface: short glints scattered across it, drifting.
glints = []
for _ in range(28):
    y = HORIZON + 14 + random.random() ** 1.3 * 380
    x = random.uniform(-40, 1340)
    glints.append(f"M{x:.0f} {y:.0f}h{random.uniform(5, 22) * g(y) ** .5:.0f}")
add(f'<g class="rip" style="{mark(72)}"><path d="{"".join(glints)}" stroke="#2a3a5c" stroke-width="1.1" opacity=".55"/></g>')

# A haze where the bay meets the far shore, softening the towers' feet.
add(f'<rect y="{HORIZON - 28}" width="{W}" height="62" fill="url(#haze)"/>')

# The moon's path: a column of dashes that widens toward the viewer and shimmers.
moon = []
for k in range(21):
    y = HORIZON + 22 + k * 8 + k * k * .3
    for _ in range(random.randint(1, 3)):
        w = random.uniform(6, 16) + k * 2.2
        moon.append(f"M{MX - w / 2 + random.gauss(0, 6 + k * .9):.0f} {y:.0f}h{w:.0f}")
add('<g opacity="__FADE__">')
phased("sh", [f'<path d="{"".join(moon[k::3])}" stroke="#f3e7c8" stroke-width="1.7" stroke-linecap="round" opacity=".42"/>'
              for k in range(3)], 3)
add("</g>")

# Reflections: each lit tower and each lamp breaks into a column of dashes on the water, shimmering out of step.
refl = {}
for bx, top, w, h, s_ in blocks:
    if bx < 430 and random.random() < 0.45:
        c = random.choice(["#ffc46b", "#f2f4ff", "#7fa8ff", "#ffb347"])
        refl.setdefault((c, 1.6), []).extend(dash_rows(bx + w * random.uniform(.3, .7), 630, random.uniform(5, 10), random.randint(5, 10), 7, .86, 1.5))
length = 0
while length < TOTAL:
    t = t_at(length)
    x, y = side(t, 0.75)
    s_ = g(y)
    if 0 < x < W:
        refl.setdefault(("#ffb347", max(1.2, round(s_ * .8 * 2) / 2)), []).extend(
            dash_rows(x, y + 3 * s_, 4 * s_, 4 if s_ > 1 else 2, 3.2 * s_, .75, .8 * s_))
    length += max(32, 17 * s_)
# Antilia's warm light on the water, broken by the swell.
refl.setdefault(("#f0bf6a", 1.8), []).extend(dash_rows(ANTILIA_X - 4, 632, 14, 9, 7, .85, 2))
groups = []
for (c, width), segs in sorted(refl.items()):
    random.shuffle(segs)
    for k in range(3):
        if segs[k::3]:
            groups.append((k, f'<path d="{"".join(segs[k::3])}" stroke="{c}" stroke-width="{width}" stroke-linecap="round" opacity=".5"/>'))
for k in range(3):
    add(f'<g class="sh" style="{mark(6, 2 * k)}">{"".join(g_ for kk, g_ in groups if kk == k)}</g>')

# The necklace's light spilling onto the water beside the sea wall.
add(f'<path d="{ribbon(.5, 2.6)}" fill="#ff8a1e" opacity=".08"/>')
# The necklace: a soft halo over the drive and the road beneath it, lit warm by its lamps but dim enough that the lamps
# and the cars read as separate points of light, as the eye sees them from the hill.
add(f'<path d="{ribbon(-2.4, 2.4)}" fill="#ff9a2e" opacity=".07"/>')
add(f'<path d="{ribbon(-1.1, 1.1)}" fill="#ffb347" opacity=".06"/>')
add(f'<path d="{ribbon(-.5, .5)}" fill="#3a2a18" opacity=".9"/>')
add(f'<path d="{ribbon(-.5, .5)}" fill="#ffb347" opacity=".07"/>')
add(f'<path d="{ribbon(-.035, .035)}" fill="#3a2a14" opacity=".55"/>')
add(f'<path d="{ribbon(.6, .74)}" fill="#1a150f" opacity=".85"/>')

# Lamps along both edges at even distances, larger and further apart as they near; the near ones carry a glow.
glows, cores, poles = [], {}, {}
for k_side, gap in [(0.62, 14), (-0.62, 20)]:
    length = 4
    while length < TOTAL:
        t = t_at(length)
        x, y = side(t, k_side)
        s = g(y)
        if -10 < x < W + 10:
            head = y - 7 * s
            if s > 0.9:
                poles.setdefault(max(1, round(.45 * s)), []).append(f"M{x:.0f} {y:.0f}V{head:.0f}")
            cores.setdefault(max(1.6, round(1.7 * s)), []).append((x, head))
        length += max(12, gap * s)
for width, segs in sorted(poles.items()):
    add(f'<path d="{"".join(segs)}" stroke="#3a2c1a" stroke-width="{width}"/>')
for size, pts in sorted(cores.items()):
    add(f'<path d="{dots(pts)}" stroke="#ffb347" stroke-width="{size * 2.8}" stroke-linecap="round" opacity=".3"/>')
    add(f'<path d="{dots(pts)}" stroke="#fff3d6" stroke-width="{size}" stroke-linecap="round"/>')

# Traffic both ways: headlights coming toward the hill, tail lights going away. Each lane is cut into lengths by
# distance, each with streaks sized and paced for that distance, so they shrink and slow as they go.
def lane_path(k, t0, t1, n=8):
    pts = [side(t0 + (t1 - t0) * i / n, k) for i in range(n + 1)]
    return "M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in pts)


def streak_pattern(seed, s):
    """Cars along a lane: two round lights per car (zero-length dashes), the cars spaced unevenly, repeating every
    1000 units so the dash offset loops cleanly."""
    r = random.Random(seed)
    pair = max(2.5, round(3.2 * s, 1))
    parts, used = [], 0
    while used < 1000 - 300 * s - 40:
        gap = round(r.choice([26, 44, 70, 120]) * s + 10)
        parts += ["0", str(pair), "0", str(gap)]
        used += pair + gap
    parts += ["0", str(pair), "0", f"{1000 - used - pair:.1f}"]
    return " ".join(parts)


# A loop length that divides an hour evenly, so the scene drawn at any hour of a day is the same drawing.
HOURLY = [d for d in range(8, 400) if 3600 % d == 0]


def hourly(seconds):
    return min(HOURLY, key=lambda d: abs(d - seconds))


cuts = [0, .3, .5, .66, .8, 1]
for k_lane, colour, direction, seed in [(0.2, "#ffffff", 1, 7), (-0.2, "#ff4636", -1, 11)]:
    for a, b in zip(cuts, cuts[1:]):
        ta, tb = t_at(TOTAL * a), t_at(TOTAL * b)
        s = g(cub((ta + tb) / 2)[1])
        width = max(2.2, 2 * s)
        period = hourly(70 / s ** .6)
        d = lane_path(k_lane, ta, tb) if direction > 0 else lane_path(k_lane, tb, ta)
        add(f'<path class="go" style="animation-duration:{period}s;{mark(period)}" d="{d}" fill="none" stroke="{colour}" '
            f'stroke-width="{width:.1f}" stroke-linecap="round" stroke-dasharray="{streak_pattern(seed, s)}"/>')
        seed += 1

# Fishing boats at anchor in the middle of the bay, bobbing, each with a lantern and its light on the water.
for k, (fx, fy, fs) in enumerate([(610, 668, .7), (820, 712, .9), (1010, 662, .65), (700, 780, 1.15)]):
    hull = f"M{fx - 10 * fs:.0f} {fy:.0f}h{20 * fs:.0f}l-{4 * fs:.0f} {5 * fs:.0f}h-{12 * fs:.0f}z"
    mast_ = f"M{fx - 2 * fs:.0f} {fy:.0f}v-{12 * fs:.0f}"
    lx, ly = fx + 4 * fs, fy - 5 * fs
    ripple = "".join(dash_rows(lx, fy + 6 * fs, 6 * fs, 4, 3 * fs, .75, 1.2))
    add(f'<g class="bb" style="{mark(5, k)}"><circle cx="{lx:.0f}" cy="{ly:.0f}" r="{9 * fs:.0f}" fill="url(#lampGlow)"/>'
        f'<path d="{hull}" fill="#080b14"/><path d="{mast_}" stroke="#0c1020" stroke-width="{max(.8, fs):.1f}"/>'
        f'<circle cx="{lx:.0f}" cy="{ly:.0f}" r="{1.3 * fs:.1f}" fill="#ffd08a"/>'
        f'<path d="{ripple}" stroke="#ffb347" stroke-width="{max(1, fs):.1f}" stroke-linecap="round" opacity=".55"/></g>')

# A lit boat drifting across the bay, very slowly: hull, cabin light and its glow on the water.
by = HORIZON + 96
# How far the boat may sail: short of where the sea wall crosses its line, with room for its glow.
wall = min(x for x, y in (side(t_at(TOTAL * i / 400), 1.3) for i in range(401)) if abs(y - by - 8) < 10 and x > 700)
BOATX = round(wall - 60)
add(f'<g class="boat" style="{mark(288)}"><ellipse cx="0" cy="{by + 12}" rx="14" ry="8" fill="url(#lampGlow)"/>'
    f'<path d="M-9 {by}h18l-4 5h-10z" fill="#0a1020" stroke="#ffd9a0" stroke-width=".6"/>'
    f'<rect x="-3" y="{by - 4}" width="6" height="4" fill="#ffe2b0"/><circle cx="0" cy="{by - 7}" r="1.4" fill="#fff1d0"/>'
    f'<rect x="-1" y="{by + 6}" width="2" height="12" fill="url(#moonRefl)"/></g>')

# The egg: every eight minutes Clawd drives the whole drive in a red roadster, in from beyond Nariman Point and out at
# the near corner, sized by distance and leaning with the road.
# Time along the drive, as seen from the hill: Clawd creeps along the distant shore and quickens smoothly as the road
# comes nearer (his speed on screen grows with nearness), hurrying only through the stretch hidden behind the
# conversation, the hurry eased over the frost's soft edge. Many small steps, so the change of pace is smooth.
def hidden(x):
    ramp = lambda v: min(1, max(0, v / 80))
    return ramp(x - FROSTED[0] + 30) * ramp(FROSTED[1] + 30 - x)


FINE = 600
times = [0.0]
for i in range(FINE):
    t = t_at(TOTAL * (i + .5) / FINE)
    x, y = cub(t)
    speed = g(y) ** .35 * (1 + 2.5 * hidden(x))
    times.append(times[-1] + 1 / speed)
DRIVE = 13.0  # share of the 480 s loop the drive takes, in percent: about a minute
STEPS = 60
frames = ["0%,9%{opacity:0}"]
j = 0
for k in range(STEPS + 1):
    target = times[-1] * k / STEPS
    while j < FINE and times[j + 1] < target:
        j += 1
    a, b = times[j], times[min(j + 1, FINE)]
    along = (j + (target - a) / (b - a if b > a else 1)) / FINE
    t = t_at(TOTAL * along)
    scale = 0.82 * g(cub(t)[1])
    op = "opacity:0;" if k == 0 else "opacity:1;" if k in (1, STEPS) else ""
    frames.append(f"{9 + DRIVE * k / STEPS:.2f}%{{offset-distance:{along * 100:.2f}%;transform:scale({scale:.2f});{op}}}")
frames.append(f"{9 + DRIVE + .1:.1f}%,100%{{opacity:0}}")
# A branch of the hill's trees overhanging the top left corner, swaying a little: the view is from under a tree.
leaves = []
for i in range(22):
    u = i / 21
    bx, by = -30 + u * 300, 66 + 46 * u * u + random.uniform(-6, 6)
    ang = random.uniform(-.9, 2.4)
    ln = random.uniform(16, 30) * (1.15 - u * .5)
    ex, ey = bx + math.cos(ang) * ln, by + math.sin(ang) * ln
    nx, ny = -(ey - by) * .28, (ex - bx) * .28
    leaves.append(f"M{bx:.0f} {by:.0f}Q{(bx + ex) / 2 + nx:.0f} {(by + ey) / 2 + ny:.0f} {ex:.0f} {ey:.0f}"
                  f"Q{(bx + ex) / 2 - nx:.0f} {(by + ey) / 2 - ny:.0f} {bx:.0f} {by:.0f}Z")
add(f'<g class="sw" style="{mark(12)}"><path d="M-40 78Q100 66 280 116" fill="none" stroke="#030407" stroke-width="5" stroke-linecap="round"/>'
    f'<path d="{"".join(leaves)}" fill="#030508"/></g>')

# The cues glow along the necklace, so they go under the car: Clawd drives in front of them, never behind.
add("__MOOD__")

SPOKES = "M-4 0H4M0-4V4M-3.46-2L3.46 2M-2-3.46L2 3.46M3.46-2L-3.46 2M2-3.46L-2 3.46"


def wheel(cx):
    """A wire wheel: tyre, rim, twelve spokes that spin, a chrome hub."""
    return (f'<g transform="translate({cx} -6)"><circle r="6" fill="#0d0f14"/>'
            '<circle r="4.2" fill="#2a2e37" stroke="#dfe4ec" stroke-width=".6"/>'
            f'<path class="sp" d="{SPOKES}" stroke="#c9d0db" stroke-width=".3"/>'
            '<circle r="1.2" fill="#eef1f5" stroke="#9aa3b1" stroke-width=".3"/></g>')


# A red roadster with its wheels on the road line. Clawd sits in the open cockpit, with the windscreen ahead of him and
# the fairing behind, both clear of his face.
BODY = ("M-30.5 -4.6L-31.3 -8.2C-31.6 -11.2-29.6 -13.4-25.6 -14C-21.6 -14.6-16.4 -14.4-13.6 -13.4H8.8"
        "C14 -13.4 18.5 -13.1 22 -12.5C27.5 -11.6 31.6 -9.8 32.6 -7.2V-4.8L27.02 -4"
        "A7.3 7.3 0 1 0 12.98 -4H-11.98A7.3 7.3 0 1 0 -26.02 -4Z")
add(f'<g class="car" style="{mark(480)}">'
    '<defs><linearGradient id="cbody" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff5a52"/>'
    '<stop offset=".35" stop-color="#e0242f"/><stop offset=".8" stop-color="#a8141d"/><stop offset="1" stop-color="#7c0d14"/>'
    '</linearGradient><linearGradient id="cbeam"><stop offset="0" stop-color="#fff1c4" stop-opacity=".25"/>'
    '<stop offset="1" stop-color="#fff1c4" stop-opacity="0"/></linearGradient></defs>'
    '<ellipse cx=".5" cy=".2" rx="31" ry="1.6" fill="#000" opacity=".5"/>'
    '<path d="M30.5 -10.6L72 -16.5V-1.5Z" fill="url(#cbeam)"/>'
    + mascot(-3, -10, 0.36, body="#ff8a3d") +
    '<path d="M-21 -13.9C-20.5 -18.5-15 -18.8-14.2 -13.6Z" fill="url(#cbody)"/>'
    '<ellipse cx="4.2" cy="-14.6" rx=".6" ry="2.3" fill="none" stroke="#1b1b22" stroke-width=".8" transform="rotate(-20 4.2 -14.6)"/>'
    f'<path d="{BODY}" fill="url(#cbody)"/>'
    '<path d="M-28 -12.2C-24 -13.4-18 -13.3-14 -12.4M10 -12.4C18 -12.4 25 -11.4 30 -9" fill="none" stroke="#ffb3ad" '
    'stroke-width=".8" stroke-linecap="round" opacity=".7"/>'
    '<path d="M-29 -8.4L31.5 -7.6" stroke="#e9edf3" stroke-width=".55" opacity=".9"/>'
    '<path d="M-12.6 -12.8V-5M7.8 -12.8L7.4 -5M15 -10.5h3M15.4 -9.5h3M15.8 -8.5h3" stroke="#6d0b12" stroke-width=".45"/>'
    '<rect x="-10.5" y="-11.3" width="2.2" height=".6" rx=".3" fill="#e9edf3"/>'
    '<path d="M9 -13.4L6.2 -19.6H7.4L10.4 -13.4Z" fill="#cfe3ff" opacity=".35"/>'
    '<path d="M9 -13.4L6.2 -19.6H7.4" fill="none" stroke="#e9edf3" stroke-width=".6" stroke-linecap="round"/>'
    '<circle cx="29.6" cy="-10.4" r="4" fill="url(#lampGlow)"/>'
    '<circle cx="29.6" cy="-10.4" r="1.5" fill="#fffbe8" stroke="#e9edf3" stroke-width=".5"/>'
    '<circle cx="-31" cy="-9.6" r="3" fill="#ff3b30" opacity=".25"/><circle cx="-31" cy="-9.6" r=".9" fill="#ff3b30"/>'
    '<rect x="31.2" y="-6.2" width="2.2" height="1.3" rx=".6" fill="#e9edf3"/>'
    '<rect x="-31.9" y="-7" width="2" height="1.3" rx=".6" fill="#e9edf3"/>'
    '<rect x="-31.6" y="-5.2" width="1.8" height=".9" rx=".45" fill="#b8bfca"/>' + wheel(-19) + wheel(20) + '</g>')

add("</svg>")
ROAD = "M{} {}C{} {} {} {} {} {}".format(*P0, *C1, *C2, *P3)
svg = "".join(out).replace("__CAR__", "".join(frames)).replace("__BOATX__", str(BOATX)).replace("__ROAD__", ROAD)
assert svg.count("__MOON__") == 1
out_dir = sys.argv[1] if len(sys.argv) > 1 else "."
glow_band = ribbon(-1.1, 1.1, 40)
busy_band = ribbon(-.7, .7, 40)
core_band = ribbon(-.3, .3, 40)
CUES = {
    # busy: a warm glow breathes along the necklace while Claude works
    "busy": f'<path class="pl" style="{mark(6)}" d="{busy_band}" fill="#ffe2b0" fill-opacity=".05"/>',
    # done: the whole necklace brightens once and settles
    "done": f'<g class="fl1" style="animation-delay:{{{{AGE}}}}s"><path d="{glow_band}" fill="#fff0c8" opacity=".3"/>'
            f'<path d="{core_band}" fill="#fff6dc" opacity=".6"/></g>',
    # waiting: the necklace breathes amber
    "waiting": f'<path class="pl" style="{mark(6)}" d="{glow_band}" fill="#ff9a1a" fill-opacity=".28"/>',
}
write(out_dir, "scene-necklace.ts", "NECKLACE", svg, "python3 tools/make_necklace.py hooks",
      "Generated by tools/make_necklace.py: Marine Drive at night, seen from Malabar Hill. Edit the generator, not this.\n"
      "// __MOON__ is replaced when the backdrop is drawn with tonight's moon (hooks/moon.ts).",
      CUES,
      ('<g id="dawn" opacity="__D__"><rect width="1600" height="600" fill="url(#dawnSky)"/>'
       '<rect y="600" width="1600" height="400" fill="url(#dawnSea)"/></g>', ''))
