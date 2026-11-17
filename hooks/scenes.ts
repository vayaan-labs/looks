// A scene is its drawing and the cue the Backdrop adds to it for each mood. The drawing carries slots that `compose`
// fills: __MOOD__ always; a scene that turns toward dawn as the context fills also carries __DAWN__, __DAWNBELOW__,
// __SET__ (how far the moon has sunk) and __FADE__ (what is left of the night's light). The context figure itself is
// never written out: the app shows it already.
export type Mood = 'idle' | 'busy' | 'done' | 'waiting'

export type SceneParts = {
  svg: string
  busy: string
  done: string
  waiting: string
  /** Dawn's layers for the __DAWN__ and __DAWNBELOW__ slots, __D__ their amount; only scenes that turn to dawn. */
  dawn?: string
  dawnBelow?: string
}

/** How far the moon sinks at full dawn: from its place in the sky to below the horizon. */
const MOON_DROP = 450

/**
 * How far toward dawn the scene is, 0 to 1: night up to 40% of the way to compaction, full dawn at 95%. No figure is night.
 */
export function dawnAmount(percent: number | undefined): number {
  if (percent === undefined) {
    return 0
  }
  const figure = Math.max(0, Math.min(100, Math.round(percent)))

  return Math.min(1, Math.max(0, (figure - 40) / 55))
}

/** A number as an attribute: at most two decimals, no trailing zeros. */
const written = (value: number): string => String(Number(value.toFixed(2)))

/**
 * The scene with its mood cue and its dawn. `age`: seconds since the mood began; a cue eases in from that moment and a
 * done cue rises and fades once, so a redraw part-way through carries on rather than playing them again.
 */
export function compose(scene: SceneParts, mood: Mood, percent?: number, age = 0): string {
  const since = age > 0 ? `-${Number(age.toFixed(1))}` : '0'
  const cue =
    mood === 'idle'
      ? ''
      : `<g style="animation:cuein .9s ease-out both;animation-delay:${since}s">${scene[mood].replaceAll('{{AGE}}', since)}</g>`
  const d = scene.dawn === undefined ? 0 : dawnAmount(percent)
  const layer = (template: string | undefined) => (d > 0 && template ? template.replaceAll('__D__', written(d)) : '')

  return scene.svg
    .replace('__MOOD__', cue)
    .replace('__DAWN__', layer(scene.dawn))
    .replace('__DAWNBELOW__', layer(scene.dawnBelow))
    .replaceAll('__SET__', String(Math.round(d * MOON_DROP)))
    .replaceAll('__FADE__', written(1 - d))
}
