"""Shared by the scene generators: stamped delays, the reduced-motion rule, the mascot and the .ts writer.

A looping animation's delay is written as a mark, {{period:offset}}, in whole seconds. hooks/stamp.ts turns each mark
into a plain negative number from the engine clock when the backdrop is drawn, so a redraw resumes every loop at
its phase instead of starting over.
"""

import sys

# Shared keyframes for the mood cues, then the rule that stops all motion. The cues' base styles (opacity and
# position) are their still picture, so under reduced motion a cue shows and only the movement goes. A cue eases in
# (cuein) and a done cue rises and fades away (fl1); both are timed from the moment the mood began ({{AGE}}, filled
# in by hooks/scenes.ts), so a redraw never plays them again. A breathing cue (pl) animates opacity, which replaces any
# opacity written on that same element: give its own faintness as fill-opacity, or on shapes inside a breathing group.
REDUCED = (
    "@keyframes cuein{from{opacity:0}}"
    "@keyframes fl1{0%{opacity:0}30%{opacity:1}100%{opacity:0}}.fl1{animation:fl1 2.8s ease-in-out 1 both}"
    "@keyframes pls{0%,100%{opacity:.4}50%{opacity:1}}.pl{animation:pls 6s ease-in-out infinite}"
    "@keyframes once{0%{opacity:0;transform:translate(300px,-60px)}12%{opacity:1}85%{opacity:1}"
    "100%{opacity:0;transform:translate(-560px,120px)}}.once{animation:once 4s ease-out 1 forwards}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
)


def mark(period, offset=0):
    return f"animation-delay:{{{{{int(period)}:{int(offset)}}}}}s"


def mascot(x, y, s=1.0, body="#d97757", eye="#1a0f0a"):
    """A small pixel creature of our own drawing: a blocky terracotta body, two dark eyes, side nubs, four short legs.
    About 54 units wide and 27 tall at s=1, its feet on y."""
    t = f'transform="translate({x:.0f} {y:.0f}) scale({s:.2f})"'
    legs = "".join(f'<rect x="{lx}" y="-6" width="3" height="6"/>' for lx in (-15, -6, 3, 12))
    return (f'<g {t} fill="{body}"><rect x="-21" y="-27" width="42" height="21"/>'
            f'<rect x="-27" y="-18" width="6" height="6"/><rect x="21" y="-18" width="6" height="6"/>{legs}'
            f'<g fill="{eye}"><rect x="-12" y="-21" width="3" height="6"/><rect x="9" y="-21" width="3" height="6"/></g></g>')


def write(out_dir, filename, const, svg, command, comment, cues, dawn=None):
    """Writes hooks/<filename>. A scene that turns toward dawn also gives `dawn`: its layers for the __DAWN__ and
    __DAWNBELOW__ slots, each with __D__ for the dawn amount."""
    assert svg.endswith("</svg>") and len(svg) < 75000
    # The cues go on top of the scene, unless the scene placed the slot itself (a visitor that must stay in front).
    if "__MOOD__" not in svg:
        svg = svg[:-6] + "__MOOD__</svg>"
    assert svg.count("__MOOD__") == 1
    esc = lambda t: t.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")
    parts = {"svg": svg, "busy": cues["busy"], "done": cues["done"], "waiting": cues["waiting"]}
    if dawn:
        parts["dawn"], parts["dawnBelow"] = dawn
    body = ",\n".join(f"  {k}: `{esc(v)}`" for k, v in parts.items())
    open(f"{out_dir}/{filename}", "w").write(
        f"// {comment}\n// Regenerate: {command}\nimport type {{ SceneParts }} from './scenes.js'\n\nexport const {const}: SceneParts = {{\n{body},\n}}\n")
    print(f"{filename}: {len(svg)} characters (budget 75000)", file=sys.stderr)
