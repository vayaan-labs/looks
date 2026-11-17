"""Builds the Universe scene: the Milky Way across a deep night sky, nebulae, a distant galaxy, twinkling stars, and
now and then a shooting star, a slow comet, or a tiny rocket with a small pixel creature at its window.

One light drawing: a few large gradient shapes for the light (the band, its warm core, the dust lanes, the nebulae),
the stars as dots in a few sets, no filters. Motion is a few CSS @keyframes rules on whole groups in the scene's
own <style>. Each loop's delay is a mark that hooks/stamp.ts turns into a number from the engine clock at draw time,
so a redraw resumes at phase, and prefers-reduced-motion stops it all and leaves the still sky.

The band runs from the lower left to the upper right; its core sits high and to the right. The lower middle, where
text is read above the message box, keeps only the faint outer arm, and the moving things keep to the sky's edges.
Nothing copies any particular photograph.

Usage: python3 tools/make_universe.py hooks   writes hooks/scene-universe.ts (export const UNIVERSE = `...`).
"""

import math
import random
import sys

from scene_common import REDUCED, mascot, mark, write

W, H = 1600, 1000
rng = random.Random(1987)

A, B = (-200.0, 1100.0), (1800.0, -80.0)
dx, dy = B[0] - A[0], B[1] - A[1]
LEN = math.hypot(dx, dy)
ANGLE = math.degrees(math.atan2(dy, dx))
ux, uy = dx / LEN, dy / LEN
nx, ny = -uy, ux
CORE = 0.66
FRAME = f"translate({A[0]:.0f} {A[1]:.0f}) rotate({ANGLE:.2f})"


def to_screen(u, v):
    return A[0] + ux * u + nx * v, A[1] + uy * u + ny * v


out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">']
add = out.append

css = [
    "@keyframes tw{0%,100%{opacity:1}50%{opacity:.4}}.tw{animation:tw 9s ease-in-out infinite}",
    # A shooting star flies along its own +x for a moment out of each loop (its own period and delay are inline).
    "@keyframes ms{0%,90%{opacity:0;transform:translate(0,0)}91%{opacity:1}94%{opacity:.8}96%,100%{opacity:0;transform:translate(-330px,0)}}"
    ".ms{opacity:0;animation:ms 20s linear infinite}",
    # The comet: a slow crossing along the top, on screen for a fifth of a 720 s loop.
    "@keyframes comet{0%,6%{opacity:0;transform:translate(0,0)}8%{opacity:1}26%{opacity:1}28%,100%{opacity:0;transform:translate(-1900px,300px)}}"
    ".comet{opacity:0;animation:comet 720s linear infinite}",
    # The rocket: across the top edge once every ten minutes, for about 25 s.
    "@keyframes rocket{0%,60%{opacity:0;transform:translateX(0)}60.4%{opacity:1}64%{opacity:1}64.4%,100%{opacity:0;transform:translateX(1900px)}}"
    ".rocket{opacity:0;animation:rocket 600s linear infinite}",
    # The large stars breathe, each on its own few-second clock, so the sky is never still for long.
    "@keyframes brth{0%,100%{transform:scale(.8);opacity:.7}50%{transform:scale(1.15);opacity:1}}"
    ".brth{transform-box:fill-box;transform-origin:center;animation:brth ease-in-out infinite}",
    "@keyframes flame{0%{transform:scaleX(.7);opacity:.7}100%{transform:scaleX(1.15);opacity:1}}"
    ".flame{transform-box:fill-box;transform-origin:100% 50%;animation:flame .35s ease-in-out infinite alternate}",
    REDUCED,
]
add(f"<style>{''.join(css)}</style>")

add('<defs><linearGradient id="sp" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#020309"/>'
    '<stop offset=".6" stop-color="#050816"/><stop offset="1" stop-color="#03040b"/></linearGradient>')


def radial(id_, color, a0, mid=0.5, a1=0):
    add(f'<radialGradient id="{id_}"><stop offset="0" stop-color="{color}" stop-opacity="{a0}"/>'
        f'<stop offset=".5" stop-color="{color}" stop-opacity="{mid}"/><stop offset="1" stop-color="{color}" stop-opacity="{a1}"/></radialGradient>')


radial("band", "#9fb3e6", .42, .16)
radial("core", "#ffd9a6", .7, .26)
radial("dust", "#02030a", .85, .45)
radial("np", "#e0568a", .5, .2)
radial("nr", "#d04a5e", .45, .18)
radial("nb", "#5f86e0", .42, .16)
radial("gal", "#cfd6f4", .85, .25)
for k, c in {"s": "#ffffff", "c": "#cfdcff", "y": "#ffe0b0", "b": "#9fb8ff"}.items():
    add(f'<radialGradient id="h{k}"><stop offset="0" stop-color="{c}"/><stop offset=".3" stop-color="{c}" stop-opacity=".35"/>'
        f'<stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>')
add('<linearGradient id="tr" x1="0" x2="1"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
add('<linearGradient id="ct" x1="0" x2="1"><stop offset="0" stop-color="#d7ecff"/><stop offset=".3" stop-color="#8fc4ff" stop-opacity=".5"/>'
    '<stop offset="1" stop-color="#6aa0ff" stop-opacity="0"/></linearGradient></defs>')

add(f'<rect width="{W}" height="{H}" fill="url(#sp)"/>')

# The band, its warm core and the dust lanes down its middle: a few large ellipses in the band's own frame.
add(f'<g transform="{FRAME}">')
add(f'<ellipse cx="{LEN * .5:.0f}" cy="0" rx="{LEN * .52:.0f}" ry="250" fill="url(#band)" opacity=".7"/>')
add(f'<ellipse cx="{LEN * CORE:.0f}" cy="0" rx="560" ry="230" fill="url(#core)"/>')
add(f'<ellipse cx="{LEN * .42:.0f}" cy="6" rx="620" ry="34" fill="url(#dust)" opacity=".8"/>')
add(f'<ellipse cx="{LEN * .72:.0f}" cy="10" rx="520" ry="26" fill="url(#dust)" opacity=".9"/>')
add(f'<ellipse cx="{LEN * .58:.0f}" cy="-26" rx="300" ry="16" fill="url(#dust)" opacity=".7"/>')
add("</g>")
for t, side, g, rx, ry in ((0.57, -1.0, "np", 190, 140), (0.73, 0.9, "nr", 150, 120), (0.82, -0.75, "np", 120, 90),
                           (0.46, 1.15, "nb", 170, 130)):
    x, y = to_screen(LEN * t, side * 150)
    add(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{rx}" ry="{ry}" fill="url(#{g})"/>')
gx, gy = 290, 170
add(f'<g transform="rotate(-28 {gx} {gy})"><ellipse cx="{gx}" cy="{gy}" rx="105" ry="27" fill="url(#gal)"/>'
    f'<ellipse cx="{gx + 6}" cy="{gy - 5}" rx="78" ry="5" fill="#03040a" opacity=".45"/>'
    f'<ellipse cx="{gx}" cy="{gy}" rx="9" ry="4" fill="#fff8ec"/></g>')
for x, y, r, a in ((1470, 770, 20, 35), (170, 610, 13, -50)):
    add(f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r / 3:.0f}" transform="rotate({a} {x} {y})" fill="url(#gal)" opacity=".7"/>')

# Small stars: dots in sets by size and color, thicker along the band. Three of the sets twinkle, as whole groups.
sets = {}
for i in range(2100):
    if rng.random() < 0.55:
        t = rng.random() if rng.random() < 0.6 else rng.gauss(CORE, 0.12)
        x, y = to_screen(LEN * t, rng.gauss(0, 110))
    else:
        x, y = rng.uniform(0, W), rng.uniform(0, H)
    if not (0 <= x <= W and 0 <= y <= H):
        continue
    size = rng.choices([1.0, 1.4, 1.9], weights=[60, 30, 10])[0]
    color = rng.choices(["#ffffff", "#d6e2ff", "#ffe6c8", "#b5c9ff"], weights=[45, 25, 18, 12])[0]
    sets.setdefault((size, color), []).append(f"M{x:.0f} {y:.0f}h0")
TW = [(9, 0), (9, 3), (9, 6)]
for n, ((size, color), d) in enumerate(sorted(sets.items())):
    body = f'<path d="{"".join(d)}" stroke="{color}" stroke-width="{size}" stroke-linecap="round" opacity=".85"/>'
    if size == 1.0:
        add(f'<g class="tw" style="{mark(*TW[n % 3])};animation-duration:{(9, 11, 13)[n % 3]}s">{body}</g>'.replace(mark(*TW[n % 3]), mark((9, 11, 13)[n % 3], 3 * n)))
    else:
        add(body)

# Bright stars with halos, in six patches of sky, each patch on its own slow clock.
patches = [[] for _ in range(6)]
for i in range(52):
    if rng.random() < 0.45:
        x, y = to_screen(LEN * rng.random(), rng.gauss(0, 140))
    else:
        x, y = rng.uniform(0, W), rng.uniform(0, H)
    if not (10 <= x <= W - 10 and 10 <= y <= H - 10):
        continue
    g = rng.choices(["s", "c", "y", "b"], weights=[4, 3, 2, 1])[0]
    r = rng.uniform(4, 9.5)
    star = (f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" fill="url(#h{g})"/><circle cx="{x:.0f}" cy="{y:.0f}" r="1.3" fill="#fff"/>')
    if r > 7.5:
        s = r * 2.6
        star += f'<path d="M{x - s:.0f} {y:.0f}H{x + s:.0f}M{x:.0f} {y - s:.0f}V{y + s:.0f}" stroke="#fff" stroke-width=".5" opacity=".4"/>'
        period = 4 + i % 4
        star = f'<g class="brth" style="animation-duration:{period}s;{mark(period, i % period)}">{star}</g>'
    patches[min(2, int(x // 534)) + 3 * min(1, int(y // 500))].append(star)
PER = [8, 10, 12, 9, 15, 16]
for k, stars in enumerate(patches):
    if stars:
        add(f'<g class="tw" style="{mark(PER[k], k * 2)};animation-duration:{PER[k]}s">{"".join(stars)}</g>')

# Shooting stars: each rests, then flies a short way along its own line. (x, y, angle, period)
for k, (x, y, ang, per) in enumerate(((1230, 110, 20, 14), (330, 70, 150, 20), (1010, 230, 25, 28), (560, 120, 160, 36))):
    add(f'<g transform="translate({x} {y}) rotate({ang})"><g class="ms" style="animation-duration:{per}s;{mark(per, 5 * k)}">'
        '<line x1="0" y1="0" x2="120" y2="0" stroke="url(#tr)" stroke-width="1.8" stroke-linecap="round"/>'
        '<circle r="1.7" fill="#fff"/></g></g>')

# The comet: a bright head, a soft tail, crossing the top of the sky slowly.
add(f'<g transform="translate(1750 150) rotate(-9)"><g class="comet" style="{mark(720, 0)}">'
    '<path d="M0 0L300 -9L300 9z" fill="url(#ct)" opacity=".8"/><path d="M0 0L170 -22L170 22z" fill="url(#ct)" opacity=".35"/>'
    '<circle r="14" fill="url(#hs)"/><circle r="3.2" fill="#fff"/></g></g>')

# The egg: a tiny rocket across the top edge, a small terracotta pixel creature at its window, its flame flickering.
rk = ('<g class="flame"><path d="M-2 -5L-26 0L-2 5z" fill="#ff8a1f"/><path d="M-2 -3L-15 0L-2 3z" fill="#ffe08a"/></g>'
      '<path d="M0 -8H26Q40 -8 46 0Q40 8 26 8H0z" fill="#e8ecf6"/><path d="M26 -8Q40 -8 46 0Q40 8 26 8z" fill="#e0453a"/>'
      '<path d="M2 -8L-9 -17L10 -8zM2 8L-9 17L10 8z" fill="#e0453a"/>'
      '<circle cx="19" cy="0" r="6.2" fill="#13203a" stroke="#9fb3d6" stroke-width="1"/>' + mascot(19, 4, .17))
add(f'<g transform="translate(-120 280) rotate(3)"><g class="rocket" style="{mark(600, 0)}">{rk}</g></g>')
add("</svg>")

svg = "".join(out)
d = sys.argv[1] if len(sys.argv) > 1 else "."
extra = "".join(
    f'<g transform="translate({x} {y}) rotate({ang})"><g class="ms" style="animation-duration:{per}s;{mark(per, 3)}">'
    '<line x1="0" y1="0" x2="120" y2="0" stroke="url(#tr)" stroke-width="1.8" stroke-linecap="round"/><circle r="1.7" fill="#fff"/></g></g>'
    for x, y, ang, per in ((700, 90, 20, 9), (1400, 160, 155, 11), (200, 220, 25, 13)))
CUES = {
    # busy: more shooting stars
    "busy": extra,
    # done: one bright shooting star crosses
    "done": '<g transform="translate(1180 120) rotate(24)"><g class="once" style="animation-delay:{{AGE}}s"><line x1="0" y1="0" x2="280" y2="0" stroke="url(#tr)" stroke-width="3.4" stroke-linecap="round"/><circle r="3.6" fill="#fff"/></g></g>',
    # waiting: one star pulsing amber
    "waiting": f'<g class="pl" style="{mark(6)}"><circle cx="1180" cy="150" r="18" fill="#ff9a1a" opacity=".25"/><circle cx="1180" cy="150" r="8" fill="#ff9a1a" opacity=".5"/><circle cx="1180" cy="150" r="2.6" fill="#ffd9a0"/></g>',
}
write(d, "scene-universe.ts", "UNIVERSE", svg, "python3 tools/make_universe.py hooks",
      "Generated by tools/make_universe.py: the Milky Way, nebulae and a distant galaxy, one light drawing. Edit the generator, not this.",
      CUES)
