// Tonight's moon: the lit part of a disc for a given date, as SVG.
// Phase from the mean synodic month counted from a known new moon (6 Jan 2000, 18:14 UTC), which is
// within about a day of the true phase: plenty for a backdrop. Seen from Mumbai, the lit side of a
// waxing moon is on the right.

const SYNODIC_DAYS = 29.530588853
const NEW_MOON_2000_MS = Date.UTC(2000, 0, 6, 18, 14)

/** Age of the moon in [0, 1): 0 new, 0.25 first quarter, 0.5 full, 0.75 last quarter. */
export function moonAge(at: Date): number {
  const days = (at.getTime() - NEW_MOON_2000_MS) / 86_400_000
  const cycles = days / SYNODIC_DAYS

  return cycles - Math.floor(cycles)
}

/** The moon at (cx, cy) with radius r for `at`: a faint full disc (earthshine) and the lit part over it. */
export function moonSvg(at: Date, cx: number, cy: number, r: number): string {
  const age = moonAge(at)
  const waxing = age < 0.5
  // The terminator is an ellipse whose half-width runs from r down to 0 and back to r as the lit part grows from nothing to half to all.
  const k = Math.cos(2 * Math.PI * age)
  const rx = Math.abs(k) * r
  const top = `${cx} ${cy - r}`
  const bottom = `${cx} ${cy + r}`
  // The outer edge of the lit side, then back along the terminator.
  const outerSweep = waxing ? 1 : 0
  const innerSweep = k > 0 ? (waxing ? 0 : 1) : waxing ? 1 : 0
  const lit =
    age < 0.02 || age > 0.98
      ? ''
      : `<path d="M ${top} A ${r} ${r} 0 0 ${outerSweep} ${bottom} A ${rx.toFixed(2)} ${r} 0 0 ${innerSweep} ${top} Z" fill="#f4ead2"/>`

  return (
    `<circle cx="${cx}" cy="${cy}" r="${r}" fill="#1a2238" opacity=".55"/>` +
    lit +
    `<circle cx="${cx - r * 0.25}" cy="${cy - r * 0.15}" r="${(r * 0.2).toFixed(1)}" fill="#e6d9bb" opacity=".18"/>` +
    `<circle cx="${cx + r * 0.25}" cy="${cy + r * 0.3}" r="${(r * 0.13).toFixed(1)}" fill="#e6d9bb" opacity=".16"/>`
  )
}
