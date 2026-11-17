"""Builds the Lake scene: an alpine lake at night, drawn in SVG.

Snow-dusted granite peaks in moonlight, the Milky Way over the right of the range, a pine line with one
lit cabin, mist on the water, and a still lake mirroring the range (the mirror is a <use> of the range,
so it costs no second copy). Motion is CSS keyframes on whole groups: star sets twinkle, mist drifts,
the cabin's window flickers, ripples shimmer, a shooting star crosses now and then, and once in a long
while a small canoe paddles along the far shore. Every animation stops under reduced motion.

Each loop's delay is a mark that hooks/stamp.ts turns into a number from the engine clock at draw time. Deterministic:
a fixed seed.

Usage: python3 tools/make_lake.py hooks   writes hooks/scene-lake.ts (export const LAKE = `...`).
"""

import math
import random
import sys

from scene_common import REDUCED, mascot, mark, write

random.seed(2611)
W, H = 1600, 1000
SHORE = 560  # the far shoreline: the water starts here and the range is mirrored about it


def f(x):
    return str(round(x))


def pts(points):
    return " ".join(f"{f(x)},{f(y)}" for x, y in points)


out = []
add = out.append


# ---- the range: a ridge line by midpoint displacement, pinned to a few chosen peaks ----

def ridge(anchors, rough, depth=7):
    line = list(anchors)
    for d in range(depth):
        nxt = [line[0]]
        for (x0, y0), (x1, y1) in zip(line, line[1:]):
            amp = rough * (abs(x1 - x0) / 220) * (0.62 ** d)
            nxt.append(((x0 + x1) / 2, (y0 + y1) / 2 + random.uniform(-amp, amp)))
            nxt.append((x1, y1))
        line = nxt
    return line


MAIN = ridge([(-40, 300), (60, 210), (190, 120), (300, 230), (400, 175), (520, 290), (640, 215),
              (760, 260), (900, 140), (1010, 235), (1120, 290), (1230, 230), (1360, 270),
              (1450, 190), (1560, 255), (1660, 300)], 58, depth=5)
FAR = ridge([(-40, 360), (150, 320), (380, 300), (640, 335), (860, 310), (1120, 330), (1350, 300),
             (1660, 335)], 26, depth=4)
DIST = ridge([(-40, 330), (260, 280), (520, 300), (780, 270), (1040, 295), (1300, 262), (1660, 300)], 18, depth=4)
BASE = SHORE - 30
HILLS_L = ridge([(-40, BASE - 46), (120, BASE - 70), (300, BASE - 38), (470, BASE - 22), (560, BASE + 4)], 10, depth=3)
HILLS_R = ridge([(1020, BASE + 4), (1150, BASE - 30), (1330, BASE - 62), (1500, BASE - 44), (1660, BASE - 70)], 10, depth=3)


def peaks_of(line):
    return [p for i, p in enumerate(line[1:-1], 1) if p[1] < line[i - 1][1] and p[1] < line[i + 1][1]]


# snow: from the ridge down by a depth that is deep on the high peaks and frays into streaks
def snow_line(line):
    raw = [random.uniform(0.2, 1.4) for _ in line]
    smooth = [sum(raw[max(0, i - 2):i + 3]) / len(raw[max(0, i - 2):i + 3]) for i in range(len(raw))]
    lower = []
    for i, (x, y) in enumerate(line):
        height = max(0.0, (BASE - y) / (BASE - 120) - 0.28)
        depth = 6 + 150 * height ** 1.7 * smooth[i] * (1 + 0.6 * random.uniform(-1, 1))
        lower.append((x, y + max(4, depth)))
    return line + lower[::-1]


# shadow facets: from each high peak, a wedge falling to the right, away from the moon on the left
def facets(line):
    shapes = []
    for (x, y) in peaks_of(line):
        if y > 330:
            continue
        drop = BASE - y
        w = drop * random.uniform(0.35, 0.6)
        shapes.append([(x, y + 2), (x + w * 0.42, y + drop * 0.38), (x + w * 0.7, y + drop * 0.82), (x + w * 0.2, y + drop * 0.7),
                       (x + random.uniform(4, 14), y + drop * 0.4)])
    return shapes


# ---- stars: three sets that twinkle as wholes, denser along the Milky Way ----

BAND = lambda x: 560 - 0.42 * x  # the Milky Way's spine, rising to the right


def star(near_band):
    while True:
        x = random.uniform(0, W)
        y = random.uniform(0, 330)
        if near_band:
            y = BAND(x) + random.gauss(0, 60)
            if not (0 < y < 330) or x < 700:
                continue
        if y < min(330, BAND(x) + 600):
            return x, y


star_sets = []
for s in range(3):
    dots = []
    for _ in range(60):
        x, y = star(False)
        dots.append((x, y, random.choice([0.55, 0.7, 0.9, 1.15, 1.5])))
    for _ in range(85):
        x, y = star(True)
        dots.append((x, y, random.choice([0.45, 0.6, 0.8])))
    star_sets.append(dots)


# ---- the pine line, two rows, and the cabin on the right ----

def pines(y0, count, hmin, hmax, xs=(0, W)):
    shapes = []
    for _ in range(count):
        x = random.uniform(*xs)
        h = random.uniform(hmin, hmax)
        w = h * random.uniform(0.32, 0.42)
        tiers = []
        for t in range(2):
            ty = y0 - h + t * h * 0.4
            tw = w * (0.6 + 0.4 * t)
            tiers.append(f"M{f(x)} {f(ty)}l{f(tw / 2)} {f(h * 0.6)}h{f(-tw)}z")
        shapes.append("".join(tiers))
    return shapes


BACK_PINES = pines(SHORE - 12, 110, 22, 46)
FRONT_PINES = pines(SHORE + 2, 70, 34, 70, xs=(0, 520)) + pines(SHORE + 2, 80, 34, 74, xs=(1080, W))
CABIN_X, CABIN_Y = 1372, SHORE - 6


# ---- foreground stones along the bottom, kept out of the reading column's middle ----

def stone(cx, cy, rx, ry):
    n = 9
    ps = []
    for i in range(n):
        a = math.pi + i * math.pi / (n - 1)
        r = random.uniform(0.85, 1.08)
        ps.append((cx + math.cos(a) * rx * r, cy + math.sin(a) * ry * r))
    return f"M{pts(ps)}Z".replace(" ", "L", 0)


STONES = [(70, 1004, 140, 80), (215, 1012, 95, 52), (18, 930, 60, 34), (1490, 1008, 150, 70),
          (1345, 1012, 80, 38), (1585, 950, 52, 30), (640, 1014, 60, 18), (960, 1015, 66, 16)]


# ---- assemble ----

STYLE = (
    "@keyframes tw{0%,100%{opacity:1}50%{opacity:.18}}"
    "@keyframes mist{from{transform:translateX(-160px)}to{transform:translateX(160px)}}"
    "@keyframes glow{0%,100%{opacity:.82}37%{opacity:1}61%{opacity:.9}}"
    "@keyframes shimmer{0%,100%{opacity:.18;transform:translateX(0)}50%{opacity:.58;transform:translateX(30px)}}"
    "@keyframes meteor{0%,96.5%{opacity:0;transform:translate(0,0)}97%{opacity:1}99.4%{opacity:0;transform:translate(-520px,260px)}100%{opacity:0}}"
    "@keyframes canoe{0%,88%{opacity:0;transform:translateX(0)}89%{opacity:1}99%{opacity:1;transform:translateX(330px)}100%{opacity:0;transform:translateX(340px)}}"
    "@keyframes paddle{0%,100%{transform:rotate(-24deg)}50%{transform:rotate(22deg)}}"
    ".s{animation:tw ease-in-out infinite}"
    ".mt{animation:meteor 40s linear infinite}.gl{animation:glow 4s ease-in-out infinite}"
    ".mi{animation:mist 48s ease-in-out infinite alternate}.mj{animation:mist 67s ease-in-out infinite alternate-reverse}.sm{animation:shimmer ease-in-out infinite}"
    ".cn{animation:canoe 300s linear infinite}"
    "@keyframes smoke{0%{opacity:0;transform:translate(0,0)}15%{opacity:.35}100%{opacity:0;transform:translate(26px,-60px) scale(2.4)}}"
    ".sk{animation:smoke 9s ease-out infinite}"
    "@keyframes ring{0%{opacity:0;transform:scale(.12)}10%{opacity:.7}100%{opacity:0;transform:scale(1)}}"
    ".rg{transform-box:fill-box;transform-origin:center;animation:ring ease-out infinite}"
    ".dring{transform-box:fill-box;transform-origin:center;animation:ring 3s ease-out 1 both}"
    "@keyframes ff{0%,100%{opacity:0;transform:translate(0,0)}30%{opacity:.95}55%{transform:translate(9px,-12px)}75%{opacity:.5}88%{transform:translate(-7px,-5px)}}"
    ".ff{animation:ff ease-in-out infinite}"
    "@keyframes br{0%,100%{opacity:.78}50%{opacity:1}}.br{animation:br 16s ease-in-out infinite}"
    + REDUCED
)

add(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">')
add(f"<style>{STYLE}</style>")
add("<defs>")
add('<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#060a1f"/><stop offset=".55" stop-color="#151a3d"/><stop offset="1" stop-color="#3a2f5e"/></linearGradient>')
add('<radialGradient id="mw" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#e9d7ff" stop-opacity=".5"/><stop offset=".45" stop-color="#9b7fd1" stop-opacity=".22"/><stop offset="1" stop-color="#5a4a9a" stop-opacity="0"/></radialGradient>')
add('<radialGradient id="mwc" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ffe9d6" stop-opacity=".55"/><stop offset="1" stop-color="#c79fd8" stop-opacity="0"/></radialGradient>')
add('<linearGradient id="rock" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8d98b3"/><stop offset=".55" stop-color="#3d4766"/><stop offset="1" stop-color="#1b2138"/></linearGradient>')
add('<linearGradient id="far" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5f6a8c"/><stop offset="1" stop-color="#262c48"/></linearGradient>')
add('<linearGradient id="snow" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f4f7fc"/><stop offset=".6" stop-color="#c9d3e6"/><stop offset="1" stop-color="#9aa7c2" stop-opacity=".2"/></linearGradient>')
add('<linearGradient id="lake" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1c2240" stop-opacity=".55"/><stop offset=".35" stop-color="#0c1027" stop-opacity=".82"/><stop offset="1" stop-color="#05070f" stop-opacity=".97"/></linearGradient>')
add('<radialGradient id="dust" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#070a1c" stop-opacity=".45"/><stop offset="1" stop-color="#070a1c" stop-opacity="0"/></radialGradient>')
add('<radialGradient id="mist" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#c7cfe6" stop-opacity=".2"/><stop offset="1" stop-color="#c7cfe6" stop-opacity="0"/></radialGradient>')
add('<radialGradient id="warm" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ffcf7a" stop-opacity=".75"/><stop offset="1" stop-color="#ff9a3c" stop-opacity="0"/></radialGradient>')
add('<linearGradient id="streak" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffc56b" stop-opacity=".6"/><stop offset="1" stop-color="#ffc56b" stop-opacity="0"/></linearGradient>')
add('<linearGradient id="haze" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8a93b8" stop-opacity="0"/><stop offset=".7" stop-color="#8a93b8" stop-opacity=".26"/><stop offset="1" stop-color="#8a93b8" stop-opacity=".05"/></linearGradient>')
add('<linearGradient id="tail" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>')
add('<linearGradient id="dawnSky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1b2450"/><stop offset=".55" stop-color="#7a5a8e"/><stop offset=".85" stop-color="#d98a86"/><stop offset="1" stop-color="#f4b08a"/></linearGradient><linearGradient id="dawnSea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e9a283" stop-opacity=".55"/><stop offset="1" stop-color="#3a3a66" stop-opacity="0"/></linearGradient>')
add('<linearGradient id="stone" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a4258"/><stop offset="1" stop-color="#0d1019"/></linearGradient>')
# the range, defined once and drawn twice: as itself and as its reflection in the lake
add('<g id="range">')
add(f'<path d="M{pts(DIST)}L1660,{BASE}L-40,{BASE}Z" fill="#7d86ab" opacity=".32"/>')
add(f'<path d="M{pts(FAR)}L1660,{BASE}L-40,{BASE}Z" fill="url(#far)" opacity=".85"/>')
add(f'<rect x="-40" y="{BASE - 120}" width="1700" height="130" fill="url(#haze)"/>')
add(f'<path d="M{pts(MAIN)}L1660,{BASE + 10}L-40,{BASE + 10}Z" fill="url(#rock)"/>')
for shape in facets(MAIN):
    add(f'<path d="M{pts(shape)}Z" fill="#141a33" opacity=".38"/>')
add(f'<path d="M{pts(snow_line(MAIN))}Z" fill="url(#snow)" opacity=".92"/>')
add(f'<path d="M{pts(MAIN)}" fill="none" stroke="#eef3ff" stroke-opacity=".55" stroke-width="1.6"/>')
add(f'<rect x="-40" y="{BASE - 70}" width="1700" height="90" fill="url(#haze)"/>')
add(f'<path d="M{pts(HILLS_L)}L560,{SHORE}L-40,{SHORE}Z" fill="#0e1820"/>')
add(f'<path d="M{pts(HILLS_R)}L1660,{SHORE}L1020,{SHORE}Z" fill="#0e1820"/>')
add(f'<path d="M-40,{BASE + 10}L1660,{BASE + 10}L1660,{SHORE}L-40,{SHORE}Z" fill="#121a24"/>')
add(f'<path fill="#0f1a1d" d="{"".join(BACK_PINES)}"/>')
add("</g>")
add("</defs>")

# sky, Milky Way, stars (the heavens group is mirrored faintly in the lake below)
add(f'<rect width="{W}" height="{H}" fill="url(#sky)"/>')
add('<g id="heavens">')
add(f'<g transform="rotate(-23 1180 230)" opacity="__FADE__"><g class="br" style="{mark(16)}">')
for cx, cy, rx, ry in [(1180, 230, 620, 120), (1080, 260, 380, 80), (1330, 190, 300, 70), (1230, 215, 200, 44), (980, 300, 260, 60)]:
    add(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#mw)"/>')
add('<ellipse cx="1210" cy="220" rx="170" ry="30" fill="url(#mwc)"/><ellipse cx="1160" cy="240" rx="280" ry="16" fill="url(#dust)"/><ellipse cx="1290" cy="206" rx="150" ry="11" fill="url(#dust)"/>')
add("</g></g>")
add("</g>")
for i, dots in enumerate(star_sets):
    dur = 5 + i * 2
    add(f'<g class="s" fill="#f4f1ff" style="animation-duration:{dur}s;{mark(dur, dur - i * 2)}">')
    add("".join(f'<circle cx="{f(x)}" cy="{f(y)}" r="{r}"/>' for x, y, r in dots))
    add("</g>")
# a shooting star now and then
add(f'<g class="mt" style="{mark(40, 29)}">')
add('<line x1="1310" y1="70" x2="1440" y2="6" stroke="url(#tail)" stroke-width="1.6" transform="rotate(180 1375 38)"/>')
add("</g>")

# dawn over the sky as the context fills (the __DAWN__ slot), under the range
add("__DAWN__")

# the range and its mirror
add('<use href="#range" xlink:href="#range"/>')
add(f'<g transform="translate(0 {2 * SHORE}) scale(1 -1)" opacity=".42"><use href="#range" xlink:href="#range"/></g>')
add(f'<g transform="translate(0 {2 * SHORE}) scale(1 -1)" opacity=".22"><use href="#heavens" xlink:href="#heavens"/></g>')
add(f'<rect y="{SHORE}" width="{W}" height="{H - SHORE}" fill="url(#lake)"/>')
# and its light on the water (__DAWNBELOW__)
add("__DAWNBELOW__")

# the near pine line and the cabin, with its light and its streak on the water
add(f'<path fill="#081114" d="{"".join(FRONT_PINES)}"/>')
cx, cy = CABIN_X, CABIN_Y
add(f'<path d="M{cx - 22},{cy}L{cx - 22},{cy - 18}L{cx},{cy - 33}L{cx + 22},{cy - 18}L{cx + 22},{cy}Z" fill="#1d1712"/>')
add(f'<path d="M{cx - 26},{cy - 17}L{cx},{cy - 36}L{cx + 26},{cy - 17}" fill="none" stroke="#3a3f52" stroke-width="3"/>')
add(f'<rect x="{cx + 9}" y="{cy - 34}" width="5" height="10" fill="#2a2420"/>')
# chimney smoke: three puffs, each rising and fading on the same 9 s loop, a third of a loop apart
add("".join(f'<ellipse class="sk" cx="{cx + 12}" cy="{cy - 40}" rx="{4 + i}" ry="{3 + i}" fill="#aab3c9" opacity="0" style="{mark(9, (9 - i * 3) % 9)}"/>' for i in range(3)))
add(f'<g class="gl" style="{mark(4)}">')
add(f'<ellipse cx="{cx}" cy="{cy - 10}" rx="46" ry="30" fill="url(#warm)"/>')
add(f'<rect x="{cx - 12}" y="{cy - 15}" width="9" height="8" fill="#ffd27a"/><rect x="{cx + 3}" y="{cy - 15}" width="9" height="8" fill="#ffc35c"/>')
add(f'<rect x="{cx - 5}" y="{SHORE + 4}" width="10" height="150" fill="url(#streak)"/>')
add("</g>")

# mist over the water near the far shore
add(f'<g class="mi" style="{mark(140)}">')
for mx, my, rx, ry in [(250, SHORE + 8, 420, 28), (820, SHORE + 2, 520, 24), (1350, SHORE + 12, 380, 26)]:
    add(f'<ellipse cx="{mx}" cy="{my}" rx="{rx}" ry="{ry}" fill="url(#mist)"/>')
add("</g>")

# a second mist bank, drifting the other way
add(f'<g class="mj" style="{mark(67)}">')
for mx, my, rx, ry in [(560, SHORE + 26, 460, 20), (1180, SHORE + 30, 420, 18)]:
    add(f'<ellipse cx="{mx}" cy="{my}" rx="{rx}" ry="{ry}" fill="url(#mist)"/>')
add("</g>")

# rings spreading where a fish rose, now and then, in the open water beside the reading column; hidden when still
for rx, ry, dur, off in [(300, 690, 13, 2), (1270, 660, 19, 11), (430, 830, 29, 21)]:
    add(f'<g class="rg" opacity="0" fill="none" stroke="#b8c6ea" stroke-width="1.2" style="animation-duration:{dur}s;{mark(dur, off)}">'
        f'<ellipse cx="{rx}" cy="{ry}" rx="70" ry="8"/><ellipse cx="{rx}" cy="{ry}" rx="40" ry="4.5"/></g>')

# fireflies drifting by the cabin's shore; hidden when still
for i, (fx, fy) in enumerate([(1300, 540), (1330, 520), (1415, 548), (1440, 515), (1255, 528), (1480, 538)]):
    dur = 7 + i % 3 * 2
    add(f'<circle class="ff" cx="{fx}" cy="{fy}" r="1.7" fill="#fff3c4" opacity="0" style="animation-duration:{dur}s;{mark(dur, i * 3 % dur)}"/>')

# ripples: thin glints in three sets, each shimmering as a whole
for i in range(3):
    glints = []
    for _ in range(8):
        x = random.uniform(40, W - 40)
        y = random.uniform(SHORE + 30, 930)
        if 520 < x < 1080 and y < 880:
            continue
        glints.append(f'<rect x="{f(x)}" y="{f(y)}" width="{f(random.uniform(30, 120))}" height="1.2" rx=".6"/>')
    dur = 9 + i * 3
    add(f'<g class="sm" fill="#9fb0d6" style="animation-duration:{dur}s;{mark(dur, (dur - i * 4 % dur) % dur)}">{"".join(glints)}</g>')

# the Easter egg: once in a long while a small canoe paddles along the far shore, under the cabin's light,
# with Clawd aboard, drawn here as a small terracotta pixel creature
ex, ey = 1085, SHORE + 22  # in the clear margin right of the reading column, toward the cabin
egg = [f'<g class="cn" style="{mark(300, 260)}">']
egg.append(f'<path d="M{ex - 30},{ey}Q{ex},{ey + 11} {ex + 30},{ey}L{ex + 24},{ey + 6}Q{ex},{ey + 13} {ex - 24},{ey + 6}Z" fill="#4a2e1d"/>')
egg.append(mascot(ex - 1, ey - 2, 0.34))
egg.append(f'<g style="transform-origin:{ex + 12}px {ey - 6}px;animation:paddle 1.6s ease-in-out infinite"><line x1="{ex + 12}" y1="{ey - 12}" x2="{ex + 12}" y2="{ey + 10}" stroke="#8a6a4a" stroke-width="1.6"/></g>')
egg.append("</g>")
add("".join(egg))

peb = []
for _ in range(26):
    px_ = random.uniform(0, W)
    py_ = random.uniform(905, 995)
    peb.append(f'<ellipse cx="{f(px_)}" cy="{f(py_)}" rx="{f(random.uniform(5, 16))}" ry="{f(random.uniform(2, 5))}"/>')
add(f'<g fill="#2a3248" opacity=".45">{"".join(peb)}</g>')

# stones in the foreground, out of the reading column's middle
for cx_, cy_, rx, ry in STONES:
    n = 8
    ps = [(cx_ + math.cos(math.pi + i * math.pi / (n - 1)) * rx * random.uniform(.78, 1.06),
           cy_ + math.sin(math.pi + i * math.pi / (n - 1)) * ry * random.uniform(.8, 1.1)) for i in range(n)]
    add(f'<path d="M{pts(ps)}Z" fill="url(#stone)" stroke="#8e9bbd" stroke-opacity=".28" stroke-width="1.5"/>')

add("</svg>")
svg = "".join(out)
CUES = {
    # busy: one more bank of mist drifting on the water
    "busy": f'<g class="mi" style="animation-duration:60s;{mark(60)}"><ellipse cx="800" cy="{SHORE + 40}" rx="640" ry="34" fill="url(#mist)" opacity=".9"/></g>',
    # done: the cabin's light swells once and a ring of it spreads on the water
    "done": f'<g class="fl1" style="animation-delay:{{{{AGE}}}}s"><ellipse cx="{CABIN_X}" cy="{CABIN_Y - 10}" rx="60" ry="40" fill="#ffcf7a" opacity=".22"/></g>'
            f'<g class="dring" style="animation-delay:{{{{AGE}}}}s" opacity="0" fill="none" stroke="#ffd9a0">'
            f'<ellipse cx="{CABIN_X}" cy="{SHORE + 34}" rx="150" ry="14" stroke-opacity=".5" stroke-width="1.4"/><ellipse cx="{CABIN_X}" cy="{SHORE + 34}" rx="90" ry="8" stroke-opacity=".35"/></g>',
    # waiting: the cabin's light swells amber
    "waiting": f'<g class="pl" style="{mark(6)}"><ellipse cx="{CABIN_X}" cy="{CABIN_Y - 10}" rx="110" ry="70" fill="#ff9a1a" opacity=".22"/><ellipse cx="{CABIN_X}" cy="{CABIN_Y - 10}" rx="52" ry="34" fill="#ff9a1a" opacity=".3"/></g>',
}
d = sys.argv[1] if len(sys.argv) > 1 else "."
write(d, "scene-lake.ts", "LAKE", svg, "python3 tools/make_lake.py hooks",
      "Generated by tools/make_lake.py: an alpine lake at night under the Milky Way. Edit the generator, not this.",
      CUES,
      (f'<rect id="dawn" width="{W}" height="{SHORE}" fill="url(#dawnSky)" opacity="__D__"/>',
       f'<rect y="{SHORE}" width="{W}" height="{H - SHORE}" fill="url(#dawnSea)" opacity="__D__"/>'))
