"""Builds the Glass scene: folds of colored light, like silk, flowing across a deep indigo ground.

The window can hold several sessions side by side and the backdrop spans them all, but only the pane being typed in
frosts, so every area stays lit: wide translucent folds run the full width at different heights, with soft edges from
stacked strokes rather than a blur filter. They are a little quieter in the lower middle, where reading happens above
the message box. Rarely a small pixel creature peeks up from the lower right edge and ducks back.
Motion is a few CSS @keyframes rules on whole groups in the scene's own <style>; each loop's delay is a mark that
hooks/stamp.ts turns into a number at draw time, and prefers-reduced-motion stops it all.
Original art: no logo, wallpaper or artwork of anyone else's.

Usage: python3 tools/make_glass.py hooks   writes hooks/scene-glass.ts (export const GLASS = `...`).
"""

import sys

from scene_common import REDUCED, mascot, mark, write

W, H = 1600, 1000
out = []
add = out.append

# Each fold: its center line, its width, its colors along its length, how strong, and its motion.
FOLDS = [
    # (center path, width, stops, peak opacity, sway class, breathe class, crest)
    # A broad violet-blue fold falling from the top left across to the right.
    ("M -300 40 C 200 60, 560 300, 1000 340 S 1600 200, 1950 60", 420,
     ["#3b5bff", "#7a3cff", "#c04dff", "#5a4dff"], 0.32, "s1", "b1", True),
    # A cyan-blue fold rising from the lower left, crossing the first, high on the right.
    ("M -300 820 C 300 760, 700 480, 1150 380 S 1700 330, 1950 420", 300,
     ["#14d6c8", "#1fa0ff", "#2f6bff", "#7a3cff"], 0.26, "s2", "b2", True),
    # A thin rose-violet thread low across the middle, the one warm note.
    ("M -300 640 C 260 700, 760 560, 1180 640 S 1650 760, 1950 680", 140,
     ["#7a3cff", "#ff4f9a", "#c04dff", "#5a4dff"], 0.16, "s3", "b3", False),
    # A deep blue fold along the foot, under the message box.
    ("M -300 1010 C 260 930, 700 1060, 1100 980 S 1650 900, 1950 990", 360,
     ["#2f6bff", "#5a4dff", "#14b8d6", "#3b5bff"], 0.28, "s1", "b2", False),
]

add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">')
# Each loop runs out and back in one keyframes rule: a sway per fold (period in seconds) and a breath of opacity.
SWAY = {"s1": (220, (-80, -18), (90, 22)), "s2": (280, (70, 16), (-90, -20)), "s3": (250, (-50, 14), (60, -16))}
BREATHE = {"b1": (46, ".75", "1"), "b2": (62, "1", ".7"), "b3": (54, ".8", "1")}
css = ["@keyframes drift{0%,100%{transform:translate(-120px,0)}50%{transform:translate(120px,0)}}"]
for k, (dur, (x0, y0), (x1, y1)) in SWAY.items():
    css.append(f"@keyframes {k}{{0%,100%{{transform:translate({x0}px,{y0}px)}}50%{{transform:translate({x1}px,{y1}px)}}}}"
               f".{k}{{animation:{k} {dur}s ease-in-out infinite}}")
for k, (dur, lo, hi) in BREATHE.items():
    css.append(f"@keyframes {k}{{0%,100%{{opacity:{lo}}}50%{{opacity:{hi}}}}}.{k}{{animation:{k} {dur}s ease-in-out infinite}}")
css.append(".dr{animation:drift 240s ease-in-out infinite}")
# The creature: below the lower edge for 91% of a 480 s loop, up for a few seconds, then back down.
css.append("@keyframes peek{0%,91%{transform:translateY(340px)}92.3%,93.8%{transform:translateY(0)}95%,100%{transform:translateY(340px)}}"
           ".pk{animation:peek 480s ease-in-out infinite;transform:translateY(340px)}")
css.append(REDUCED)
add(f"<style>{''.join(css)}</style>")
SWD = {k: v[0] for k, v in SWAY.items()}
BRD = {k: v[0] for k, v in BREATHE.items()}

add("<defs>")
add('<linearGradient id="ground" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0d0b2e"/>'
    '<stop offset=".5" stop-color="#090824"/><stop offset="1" stop-color="#0c0a2a"/></linearGradient>')
add('<radialGradient id="haze" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#4b3cff" stop-opacity=".22"/>'
    '<stop offset="1" stop-color="#4b3cff" stop-opacity="0"/></radialGradient>')
add('<radialGradient id="haze2" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#14c6d6" stop-opacity=".16"/>'
    '<stop offset="1" stop-color="#14c6d6" stop-opacity="0"/></radialGradient>')
add('<linearGradient id="sheen" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
    '<stop offset=".3" stop-color="#eef4ff" stop-opacity=".55"/><stop offset=".65" stop-color="#eef4ff" stop-opacity=".2"/>'
    '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
for i, (_, _, stops, _, _, _, _) in enumerate(FOLDS):
    n = len(stops) - 1
    s = "".join(f'<stop offset="{k / n:.2f}" stop-color="{c}"/>' for k, c in enumerate(stops))
    add(f'<linearGradient id="f{i}" x1="0" y1="0" x2="1" y2="0">{s}</linearGradient>')
add("</defs>")

# The ground, with two large hazes drifting across it so no part of the window is ever flat.
add(f'<rect width="{W}" height="{H}" fill="url(#ground)"/>')
add(f'<g class="dr" style="{mark(240)}">'
    '<ellipse cx="420" cy="380" rx="700" ry="520" fill="url(#haze)"/>'
    '<ellipse cx="1250" cy="640" rx="680" ry="520" fill="url(#haze2)"/>'
    '</g>')

# The folds, back to front. Each soft edge is ten strokes of falling width; the crest rides the fold's upper side.
for i, (path, width, _, peak, sway_, breathe_, crest) in enumerate(FOLDS):
    add(f'<g class="{sway_}" style="{mark(SWD[sway_], 37 * i)}"><g class="{breathe_}" style="{mark(BRD[breathe_], 11 * i)}">')
    steps = 10
    for k in range(steps):
        w_ = width * (1 - k / steps)
        add(f'<path d="{path}" fill="none" stroke="url(#f{i})" stroke-width="{w_:.0f}" stroke-linecap="round" '
            f'opacity="{peak / steps * 1.6:.3f}"/>')
    if crest:
        add(f'<path d="{path}" fill="none" stroke="url(#sheen)" stroke-width="1.6" stroke-linecap="round" '
            f'opacity=".6" transform="translate(0 {-width * 0.16:.0f})"/>')
    add("</g></g>")

# The egg: a small pixel creature at the lower right, clear of the reading column in the middle.
add(f'<g class="pk" style="{mark(480, 0)}">{mascot(1250, 740, 1.5)}</g>')
add("</svg>")

svg = "".join(out)
d = sys.argv[1] if len(sys.argv) > 1 else "."
CUES = {
    # busy: one more broad fold, drifting faster than the rest
    "busy": f'<g class="s2" style="animation-duration:60s;{mark(60)}"><path d="M -300 520 C 300 440, 700 660, 1200 520 S 1700 470, 1950 560" fill="none" stroke="url(#f1)" stroke-width="120" stroke-linecap="round" opacity=".18"/></g>',
    # done: one soft crest of light along a fold rises and fades
    "done": '<g class="fl1" style="animation-delay:{{AGE}}s" fill="none" stroke-linecap="round">'
            '<path d="M -300 470 C 300 390, 700 610, 1200 470 S 1700 420, 1950 510" stroke="#dfe6ff" stroke-width="90" opacity=".07"/>'
            '<path d="M -300 470 C 300 390, 700 610, 1200 470 S 1700 420, 1950 510" stroke="#eef2ff" stroke-width="22" opacity=".16"/></g>',
    # waiting: a slow amber glow along the lower edge
    "waiting": f'<g class="pl" style="{mark(6)}"><rect y="880" width="1600" height="120" fill="#ff9a1a" opacity=".1"/><rect y="940" width="1600" height="60" fill="#ff9a1a" opacity=".14"/></g>',
}
write(d, "scene-glass.ts", "GLASS", svg, "python3 tools/make_glass.py hooks",
      "Generated by tools/make_glass.py: folds of colored light on deep indigo, for clear glass. Edit the generator, not this.",
      CUES)
