import type { Register, ThemeSetArgs } from 'claude-code'

import { moonSvg } from './moon.js'
import { PALETTES } from './palettes.js'
import { BLACK } from './scene-black.js'
import { GLASS } from './scene-glass.js'
import { LAKE } from './scene-lake.js'
import { NECKLACE } from './scene-necklace.js'
import { UNIVERSE } from './scene-universe.js'
import { compose, type Mood } from './scenes.js'
import { stamp } from './stamp.js'

// Five dark looks, one at a time, chosen with /look and remembered across sessions.

type LookName = 'glass' | 'universe' | 'necklace' | 'black' | 'lake'

// Observed on the desktop app: in the selected pane the message bubble and the typing box are flat, solid fills built
// from the glass tint. So each look picks a tint a little lighter than the blurred scene behind those surfaces:
// they read as frosted panes, never dark holes.

const LOOKS: Record<LookName, { title: string; blurb: string; look: ThemeSetArgs }> = {
  glass: {
    title: 'Glass',
    blurb: 'Folds of colored light on deep indigo behind frosted panels.',
    look: {
      colors: PALETTES.glass,
      backdrop: { scene: 'glass', glass: { blur: 48, tint: '#221e4a', opacity: 0.24 } },
      overrideColorScheme: 'dark',
    },
  },
  universe: {
    title: 'Universe',
    blurb: 'The Milky Way, nebulae and a distant galaxy, with twinkling stars and the odd shooting star.',
    look: {
      colors: PALETTES.universe,
      // The tint is the sky's own ground: the session rail is laid over the scene at about 55% of the tint, so a tint
      // matching the sky only dims the stars behind it. A light blur keeps the stars visible through the rail.
      backdrop: { scene: 'universe', glass: { blur: 8, tint: '#04060e', opacity: 0.3 } },
      overrideColorScheme: 'dark',
    },
  },
  necklace: {
    title: "Queen's Necklace",
    blurb: "Marine Drive at night: the lamps, the traffic, tonight's moon.",
    look: {
      colors: PALETTES.necklace,
      backdrop: { scene: 'necklace', glass: { blur: 16, tint: '#02040a', opacity: 0.42 } },
      overrideColorScheme: 'dark',
    },
  },
  lake: {
    title: 'Lake',
    blurb: 'An alpine lake at night: snowy peaks, the Milky Way and one lit cabin.',
    look: {
      colors: PALETTES.lake,
      backdrop: { scene: 'lake', glass: { blur: 14, tint: '#0a1028', opacity: 0.36 } },
      overrideColorScheme: 'dark',
    },
  },
  black: {
    title: 'True Black',
    blurb: 'Pure black, hairline borders, one phosphor-green accent.',
    look: {
      colors: PALETTES.black,
      backdrop: { scene: 'black', glass: false },
      overrideColorScheme: 'dark',
    },
  },
}

const ALIASES: Record<string, LookName> = {
  glass: 'glass',
  universe: 'universe',
  space: 'universe',
  galaxy: 'universe',
  necklace: 'necklace',
  'queens-necklace': 'necklace',
  marine: 'necklace',
  black: 'black',
  'true-black': 'black',
  lake: 'lake',
}

const DEFAULT_LOOK: LookName = 'glass'

// Own keys only: a name such as constructor or __proto__ is on every plain object, and is no look.
const isLook = (value: unknown): value is LookName => typeof value === 'string' && Object.hasOwn(LOOKS, value)
const lookNamed = (asked: string): LookName | undefined => (Object.hasOwn(ALIASES, asked) ? ALIASES[asked] : undefined)

/** Tonight's moon, drawn once a day. */
let moonCache: { day: string; svg: string } | undefined
function tonightsMoon(at: number): string {
  const day = new Date(at).toISOString().slice(0, 10)

  if (moonCache?.day !== day) {
    moonCache = { day, svg: moonSvg(new Date(at), 260, 300, 30) }
  }

  return moonCache.svg
}

/** The necklace with tonight's moon in it. */
function necklaceTonight(at: number, mood: Mood, percent: number | undefined, age: number): string {
  return compose(NECKLACE, mood, percent, age).replace('__MOON__', () => tonightsMoon(at))
}

/** The name a person types and sees: the necklace goes by its full name, so it says what it is. */
const shownName = (name: LookName): string => (name === 'necklace' ? 'queens-necklace' : name)

function listing(current: LookName): string {
  return (Object.keys(LOOKS) as LookName[])
    .map(name => `${name === current ? '•' : ' '} ${shownName(name).padEnd(15)} ${LOOKS[name].title}: ${LOOKS[name].blurb}`)
    .join('\n')
}

const QUESTIONS = new Set(['AskUserQuestion', 'ExitPlanMode'])

// What Claude is doing (the Backdrop's mood) and how full the context is (the dawn in Queen's Necklace and Lake). A
// change asks for one redraw; nothing else does. Reset each time the module registers.
const live: { mood: Mood; done: boolean; percent: number | undefined; turning: boolean; questions: number; token: number; timer: { cancel: () => void } | undefined; reasonShown: boolean; since: number } = {
  mood: 'idle',
  done: false,
  percent: undefined,
  turning: false,
  questions: 0,
  token: 0,
  timer: undefined,
  reasonShown: false,
  since: 0,
}

function moodNow(): Mood {
  return live.questions > 0 ? 'waiting' : live.turning ? 'busy' : live.done ? 'done' : 'idle'
}

/** Takes the new mood and figure, and asks for one redraw if either changed. */
function apply($: { ui: { invalidate: (event: 'ui.render') => void } }, next: Mood, nextPercent: number | undefined): void {
  const changed = next !== live.mood || nextPercent !== live.percent

  if (next !== live.mood) {
    // The mood's start is taken from the clock when the Backdrop next draws, which this change asks for at once.
    live.since = -1
  }
  live.mood = next
  live.percent = nextPercent
  if (changed) {
    $.ui.invalidate('ui.render')
  }
}

type Breakdown = { totalTokens: number; rawMaxTokens: number; categories: Array<{ kind: string; tokens: number }> }
type Usage = { context: { percent?: number; breakdown?: Breakdown } }

/**
 * How far the session is toward its compaction, as a percentage, or undefined: never a made-up number. Compaction
 * comes when the conversation fills the compaction window (the model's own, or a smaller one the person set) short of
 * its reserve, so 100 is the moment it compacts, whatever the setting. A session that gives no breakdown falls back to
 * the share of the model's whole window.
 */
async function readPercent($: { session: { usage: (args?: { breakdown: 'summary' }) => Promise<Usage> } }): Promise<number | undefined> {
  try {
    const { context } = await $.session.usage({ breakdown: 'summary' })
    const b = context.breakdown
    if (b && Number.isFinite(b.totalTokens) && b.rawMaxTokens > 0) {
      const reserve = b.categories.filter(c => c.kind === 'buffer').reduce((sum, c) => sum + c.tokens, 0)
      const point = b.rawMaxTokens - reserve
      if (point > 0) {
        return Math.max(0, (b.totalTokens / point) * 100)
      }
    }
    const figure = context.percent

    return typeof figure === 'number' && Number.isFinite(figure) ? figure : undefined
  } catch {
    return undefined
  }
}

export const register: Register = on => {
  Object.assign(live, { mood: 'idle', done: false, percent: undefined, turning: false, questions: 0, token: 0, timer: undefined, reasonShown: false, since: 0 })

  on('session.start', async ($, e, next) => {
    await $.command.register({
      name: 'look',
      description: 'Switch the dark look: glass, universe, queens-necklace, black or lake.',
      argumentHint: 'glass | universe | queens-necklace | black | lake',
    })
    const stored = await $.store.get('look')
    const name: LookName = isLook(stored) ? stored : DEFAULT_LOOK
    const set = await $.theme.set(LOOKS[name].look)

    live.timer?.cancel()
    Object.assign(live, { mood: 'idle', done: false, turning: false, questions: 0, token: live.token + 1, percent: await readPercent($) })

    // Why the theme is not drawn, until it is: a desktop window that attaches later draws it, and then the
    // first Backdrop it asks for clears the line.
    live.reasonShown = !set.isDrawn
    if (!set.isDrawn) {
      $.ui.status(set.reason)
    }

    return next(e)
  })

  on('turn.start', async ($, e, next) => {
    if (e.agentId === undefined) {
      live.token += 1
      live.timer?.cancel()
      live.done = false
      live.turning = true
      apply($, moodNow(), live.percent)
    }

    return next(e)
  })

  on('turn.complete', async ($, e, next) => {
    if (e.agentId === undefined) {
      live.turning = false
      live.questions = 0
      live.token += 1
      const token = live.token
      const figure = await readPercent($)

      live.timer?.cancel()
      if (e.reason === 'answer') {
        live.done = true
        live.timer = $.clock.after(5000, () => {
          if (token === live.token && !live.turning) {
            live.done = false
            apply($, moodNow(), live.percent)
          }
        })
      } else {
        live.done = false
      }
      apply($, moodNow(), figure)
    }

    return next(e)
  })

  // A compaction empties the context, so the figure is read again as soon as it lands rather than at the end of the
  // next turn. A precompute leaves the conversation as it is, and a subagent's compaction is not the session's.
  on('session.compact', async ($, e, next) => {
    const result = await next(e)

    if (!('skip' in result) && e.agentId === undefined && e.trigger !== 'precompute') {
      apply($, moodNow(), await readPercent($))
    }

    return result
  })

  on('tool.call', async ($, e, next) => {
    if (e.agentId !== undefined || !QUESTIONS.has(e.tool)) {
      return next(e)
    }
    live.questions += 1
    apply($, moodNow(), live.percent)
    try {
      return await next(e)
    } finally {
      live.questions = Math.max(0, live.questions - 1)
      apply($, moodNow(), live.percent)
    }
  })

  on('command.run', { command: 'look' }, async ($, e) => {
    const stored = await $.store.get('look')
    const current: LookName = isLook(stored) ? stored : DEFAULT_LOOK
    const asked = e.args.trim().toLowerCase()

    if (asked === '') {
      return { text: `Looks (now: ${LOOKS[current].title}). Switch with /look <name>.\n${listing(current)}` }
    }
    const name = lookNamed(asked)

    if (name === undefined) {
      return { text: `No look called "${asked}". Choose one of:\n${listing(current)}` }
    }
    await $.store.set('look', name)
    const set = await $.theme.set(LOOKS[name].look)

    return {
      text: set.isDrawn
        ? `${LOOKS[name].title} is on, and new sessions start with it.`
        : `${LOOKS[name].title} is saved for new sessions, but this window does not draw themes: ${set.reason}`,
    }
  })

  on('ui.render', { component: 'Backdrop' }, async ($, e, next) => {
    if (e.surface !== 'desktop' && e.surface !== 'mobile') {
      return next(e)
    }
    if (e.props.plugin !== $.plugin.name) {
      return next(e)
    }
    const { Svg } = $.ui.resolve(e)
    if (live.reasonShown) {
      live.reasonShown = false
      $.ui.status(undefined)
    }
    // The engine's clock; if it cannot answer, the wall clock, so a backdrop is drawn rather than none.
    const now = await $.clock.now().catch(() => Date.now())
    if (live.since < 0) {
      live.since = now
    }
    const age = Math.max(0, (now - live.since) / 1000)

    if (e.props.scene === 'glass') {
      return <Svg source={stamp(compose(GLASS, live.mood, undefined, age), now)} alt="Folds of blue, violet and teal light drifting slowly on deep indigo" isInteractive />
    }
    if (e.props.scene === 'universe') {
      // One light interactive drawing with no filters.
      return (
        <Svg
          source={stamp(compose(UNIVERSE, live.mood, undefined, age), now)}
          alt="The Milky Way across a deep night sky with dust lanes, nebulae and a distant galaxy; stars twinkle and a shooting star crosses now and then"
          isInteractive
        />
      )
    }
    if (e.props.scene === 'necklace') {
      return (
        <Svg
          source={stamp(necklaceTonight(now, live.mood, live.percent, age), now)}
          alt="Mumbai's Marine Drive at night: a curve of lamps along the bay, traffic on the drive, the city and tonight's moon"
          isInteractive
        />
      )
    }

    if (e.props.scene === 'lake') {
      return (
        <Svg
          source={stamp(compose(LAKE, live.mood, live.percent, age), now)}
          alt="An alpine lake at night: snow-dusted peaks mirrored in still water, the Milky Way, a lit cabin and drifting mist"
          isInteractive
        />
      )
    }
    if (e.props.scene === 'black') {
      return <Svg source={stamp(compose(BLACK, live.mood, undefined, age), now)} alt="Pure black; now and then a tiny green pixel creature scuttles along the bottom edge" isInteractive />
    }

    return next(e)
  })
}
