import type { On } from 'claude-code'
import { expect, mock, test, type Engine } from 'claude-code/testing'

// The Backdrop shows what Claude is doing (mood), and Queen's Necklace
// and Lake answer how full the context is by turning toward dawn. The engine beneath the mod is mocked: a clock that moves only when a test moves it, a store,
// a theme noun, usage the test sets, and tool calls the test can hold open.
//
// How a mood is seen (what matters is the cue, not its markup), so every check reads the drawn Svg source:
//   - two moods are different when their sources differ once every `animation-delay` value is replaced by a fixed
//     token (the delays are stamped from the clock and so differ between draws on purpose);
//   - the reduced-motion "still" is the source with `@keyframes` blocks, `animation*` declarations and SMIL
//     elements removed;

const SCENES = ['glass', 'universe', 'necklace', 'black', 'lake'] as const
type Scene = (typeof SCENES)[number]
type Surface = 'desktop' | 'mobile'

const T0 = Date.parse('2026-11-16T12:00:00Z')

const normalise = (source: string) => source.replace(/animation-delay\s*:\s*[^;}"']+/g, 'animation-delay:#')

const still = (source: string) =>
  normalise(source)
    .replace(/@keyframes[^{]+\{(?:[^{}]|\{[^{}]*\})*\}/g, '')
    .replace(/animation[\w-]*\s*:[^;}"']*;?/g, '')
    .replace(/<animate\w*\b[^>]*\/>/g, '')
    .replace(/<animate\w*\b[^>]*>[\s\S]*?<\/animate\w*>/g, '')
    .replace(/<set\b[^>]*\/?>/g, '')

const delays = (source: string): number[] =>
  [...source.matchAll(/animation-delay\s*:\s*(-?[\d.]+)\s*(ms|s)?/g)].map(m => (m[2] === 'ms' ? Number(m[1]) / 1000 : Number(m[1])))

const BACKDROP = (scene: Scene, surface: Surface) =>
  ({
    plugin: 'looks',
    component: 'Backdrop',
    requestId: `bd-${scene}-${surface}`,
    surface,
    props: { scene, plugin: 'looks', glass: { blur: 8, opacity: 0.3 } },
  }) as never

type Rig = Awaited<ReturnType<typeof rig>>

const SUMMARY = { role: 'user', text: 'summary', toolUses: [] } as const

async function rig($: Engine, on: On, options: { percent?: number } = {}) {
  const clock = mock.clock(on, { now: T0 })
  const state = {
    percent: options.percent as number | undefined,
    breakdown: undefined as { totalTokens: number; rawMaxTokens: number; categories: Array<{ kind: string; tokens: number }> } | undefined,
    redraws: 0,
    hold: undefined as Promise<void> | undefined,
  }
  let turn = 0

  on('command.register', () => ({ value: { command: 'look' } }) as never)
  on('store.get', () => ({ value: undefined }) as never)
  on('store.set', () => ({ value: undefined }) as never)
  on('theme.set', () => ({ value: { isDrawn: true, requestId: 'r1' } }) as never)
  on('ui.status', () => ({ value: undefined }) as never)
  on('session.start', (_$, e) => ({ cwd: e.cwd }) as never)
  on('session.usage', () => ({
    value: {
      startedAt: 0,
      rateLimits: [],
      context: { window: 200000, ...(state.percent === undefined ? {} : { percent: state.percent }), ...(state.breakdown ? { breakdown: state.breakdown } : {}) },
    },
  }) as never)
  on('ui.invalidate', (_$, e) => {
    if ((e as { event: string }).event === 'ui.render') {
      state.redraws += 1
    }
    return { value: undefined } as never
  })
  on('turn.start', (_$, e) => ({ turnId: e.turnId }) as never)
  on('turn.complete', () => ({ text: '' }) as never)
  on('session.compact', () => ({ messages: [SUMMARY] }) as never)
  on('tool.call', async (_$, e) => {
    if (state.hold && (e.tool === 'AskUserQuestion' || e.tool === 'ExitPlanMode')) {
      await state.hold
    }
    return { result: {} } as never
  })
  on('turn.step', async function* (_$, e) {
    yield { kind: 'stop', ref: 1, stopReason: 'end_turn', usage: null } as never
    return { turnId: e.turnId, index: e.index, answer: '', toolUses: [], stopReason: 'end_turn', usage: null } as never
  })

  const settle = () => clock.settle()
  const r = {
    clock,
    state,
    async startSession() {
      await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true } as never)
      await settle()
    },
    async draw(scene: Scene, surface: Surface = 'desktop') {
      const ui = await $.ui.mount(BACKDROP(scene, surface))
      const tree = (await ui.drawn()) as unknown as { type: string; props: { source: string } }

      await ui.unmount()
      expect(tree.type, `${scene} ${surface} draws an Svg`).toBe('Svg')
      return tree.props.source
    },
    async sees(scene: Scene, surface: Surface = 'desktop') {
      return normalise(await r.draw(scene, surface))
    },
    async start(agentId?: string) {
      turn += 1
      await $.turn.start({ text: 'go', turnId: `t${turn}`, ...(agentId ? { agentId } : {}) } as never)
      await settle()
      return `t${turn}`
    },
    async step(turnId: string) {
      for await (const _chunk of $.turn.step({ turnId, index: 0, model: 'm', messageCount: 1 } as never)) {
        // drained
      }
      await settle()
    },
    async complete(reason: 'answer' | 'aborted' | 'error' | 'refusal', agentId?: string, turnId = `t${turn}`) {
      await $.turn.complete({
        answer: reason === 'answer' ? 'ok' : '',
        durationMs: 1,
        isAborted: reason === 'aborted',
        turnId,
        reason,
        ...(reason === 'refusal' ? { refusal: { category: null, explanation: null } } : {}),
        ...(agentId ? { agentId } : {}),
      } as never)
      await settle()
    },
    async tool(name: string) {
      await $.tool.call({ tool: name } as never)
      await settle()
    },
    /** Opens a tool call that stays open until `release()`. */
    async open(name: string, agentId?: string) {
      let release!: () => void

      state.hold = new Promise<void>(resolve => {
        release = resolve
      })
      const call = $.tool.call({ tool: name, ...(agentId ? { agentId } : {}) } as never)

      await settle()
      return {
        async release() {
          release()
          await call
          state.hold = undefined
          await settle()
        },
      }
    },
  }

  return r
}

const eachScene = (name: string, body: (scene: Scene, $: Engine, on: On) => Promise<void>) => {
  for (const scene of SCENES) {
    test(`${name} (${scene})`, async ($, on) => body(scene, $, on))
  }
}

// ---------------------------------------------------------------- the mood follows the main turn

eachScene('busy while a main turn runs; done for 5 s on the clock after an answer, then idle', async (scene, $, on) => {
  const r = await rig($, on)

  await r.startSession()
  const idle = await r.sees(scene)

  await r.start()
  const busy = await r.sees(scene)
  expect(busy === idle, 'busy differs from idle').toBe(false)

  await r.complete('answer')
  const done = await r.sees(scene)
  expect(done === idle, 'done differs from idle').toBe(false)
  expect(done === busy, 'done differs from busy').toBe(false)

  await r.clock.advance(4999)
  expect(await r.sees(scene), 'still done a moment before 5 s').toBe(done)
  await r.clock.advance(1)
  expect(await r.sees(scene), 'idle at 5 s').toBe(idle)
  await r.clock.advance(60000)
  expect(await r.sees(scene), 'idle stays idle').toBe(idle)
})

eachScene('a turn that ends any way but an answer goes straight to idle and stays there', async (scene, $, on) => {
  const r = await rig($, on)

  await r.startSession()
  const idle = await r.sees(scene)

  for (const reason of ['aborted', 'error', 'refusal'] as const) {
    await r.start()
    expect((await r.sees(scene)) === idle, `${reason}: busy first`).toBe(false)
    await r.complete(reason)
    expect(await r.sees(scene), `${reason}: idle at once`).toBe(idle)
    await r.clock.advance(5000)
    expect(await r.sees(scene), `${reason}: still idle after 5 s`).toBe(idle)
  }
})

eachScene('a new turn inside the done window is busy, and the old 5 s timer does not drop it to idle', async (scene, $, on) => {
  const r = await rig($, on)

  await r.startSession()
  const idle = await r.sees(scene)

  await r.start()
  const busy = await r.sees(scene)
  expect(busy === idle, 'busy differs from idle').toBe(false)
  await r.complete('answer')
  await r.clock.advance(2000)
  await r.start()
  expect(await r.sees(scene), 'busy again').toBe(busy)
  await r.clock.advance(10000)
  expect(await r.sees(scene), 'still busy after the first answer would have expired').toBe(busy)
  await r.complete('error')
  expect(await r.sees(scene), 'then idle').toBe(idle)
})

eachScene('waiting while AskUserQuestion or ExitPlanMode is open, back to busy when its result returns', async (scene, $, on) => {
  const r = await rig($, on)

  await r.startSession()
  const idle = await r.sees(scene)

  await r.start()
  const busy = await r.sees(scene)

  for (const name of ['AskUserQuestion', 'ExitPlanMode']) {
    const open = await r.open(name)
    const waiting = await r.sees(scene)

    expect(waiting === busy, `${name}: waiting differs from busy`).toBe(false)
    expect(waiting === idle, `${name}: waiting differs from idle`).toBe(false)
    await r.clock.advance(30000)
    expect(await r.sees(scene), `${name}: waiting does not time out`).toBe(waiting)
    await open.release()
    expect(await r.sees(scene), `${name}: busy again once the result returns`).toBe(busy)
  }
  // Any other tool call is not a question to the person.
  const bash = await r.open('Bash')
  expect(await r.sees(scene), 'a Bash call leaves busy as it was').toBe(busy)
  await bash.release()
})

eachScene("a subagent's turn events change nothing", async (scene, $, on) => {
  const r = await rig($, on)

  await r.startSession()
  const idle = await r.sees(scene)

  // While idle: a subagent's whole turn leaves idle alone, an answer included.
  await r.start('agent-1')
  expect(await r.sees(scene), 'subagent start while idle').toBe(idle)
  await r.complete('answer', 'agent-1', 'sub-1')
  expect(await r.sees(scene), 'subagent answer while idle is not a done').toBe(idle)

  // While the main turn is busy: a subagent finishing is not the main turn finishing.
  await r.start()
  const busy = await r.sees(scene)
  expect(busy === idle, 'busy differs from idle').toBe(false)
  await r.start('agent-2')
  expect(await r.sees(scene), 'subagent start while busy').toBe(busy)
  await r.complete('answer', 'agent-2', 'sub-2')
  expect(await r.sees(scene), 'subagent answer while busy').toBe(busy)
  await r.complete('aborted', 'agent-3', 'sub-3')
  expect(await r.sees(scene), 'subagent abort while busy').toBe(busy)
  await r.clock.advance(10000)
  expect(await r.sees(scene), 'and no timer turns it idle').toBe(busy)
})

eachScene("a subagent's AskUserQuestion or ExitPlanMode (agentId set) changes nothing", async (scene, $, on) => {
  const r = await rig($, on)

  await r.startSession()
  const idle = await r.sees(scene)

  for (const name of ['AskUserQuestion', 'ExitPlanMode']) {
    const open = await r.open(name, 'agent-1')
    expect(await r.sees(scene), `${name} from a subagent while idle`).toBe(idle)
    await open.release()
  }
  await r.start()
  const busy = await r.sees(scene)
  expect(busy === idle, 'busy differs from idle').toBe(false)
  for (const name of ['AskUserQuestion', 'ExitPlanMode']) {
    const open = await r.open(name, 'agent-1')
    expect(await r.sees(scene), `${name} from a subagent while busy`).toBe(busy)
    await open.release()
    expect(await r.sees(scene), `${name} subagent result returns`).toBe(busy)
  }
})

test('mobile draws the moods too', async ($, on) => {
  const r = await rig($, on, { percent: 42 })

  await r.startSession()
  for (const scene of SCENES) {
    const idle = await r.sees(scene, 'mobile')
    await r.start()
    expect((await r.sees(scene, 'mobile')) === idle, `${scene}: busy on mobile`).toBe(false)
    const open = await r.open('AskUserQuestion')
    expect((await r.sees(scene, 'mobile')) === idle, `${scene}: waiting on mobile`).toBe(false)
    await open.release()
    await r.complete('aborted')
    expect(await r.sees(scene, 'mobile'), `${scene}: idle on mobile`).toBe(idle)
  }
})

// ---------------------------------------------------------------- the figure is true or absent
//
// The figure is never written out (the app shows it already): no scene draws it as text, and only Queen's Necklace
// and Lake answer it, by turning toward dawn (the dawn checks below).

const PERCENTS = [0, 42, 79, 80, 100]

eachScene('no scene draws the figure', async (scene, $, on) => {
  const r = await rig($, on)

  await r.startSession()
  const bare = await r.sees(scene)
  // Up to 40% every scene is the one without a figure; past it Queen's Necklace and Lake turn toward dawn (the dawn
  // checks below), so from there this checks only that no scene writes the figure out.
  for (const percent of [20, 40, 42, 90]) {
    r.state.percent = percent
    await r.start()
    await r.complete('aborted')
    const drawn = await r.draw(scene)
    expect(/context\s*\d/i.test(drawn), `${percent}%: no figure in the scene`).toBe(false)
    if (percent <= 40 || !TURNS_TO_DAWN.has(scene)) {
      expect(normalise(drawn), `${percent}%: the scene is the one without a figure`).toBe(bare)
    }
  }
})

const TURNS_TO_DAWN = new Set<Scene>(['necklace', 'lake'])

test('a mood or context-figure change asks the Backdrop to draw once; nothing else does', async ($, on) => {
  const r = await rig($, on, { percent: 42 })

  await r.startSession()
  const redraws = () => r.state.redraws
  let mark = redraws()
  const delta = () => {
    const d = redraws() - mark

    mark = redraws()
    return d
  }

  const t = await r.start()
  expect(delta(), 'turn.start: busy').toBe(1)
  await r.step(t)
  await r.step(t)
  await r.step(t)
  expect(delta(), 'turn.step').toBe(0)
  await r.tool('Bash')
  await r.tool('Bash')
  await r.tool('Read')
  expect(delta(), 'repeated tool calls').toBe(0)
  await r.start()
  expect(delta(), 'a second main turn.start while busy changes nothing').toBe(0)

  const open = await r.open('AskUserQuestion')
  expect(delta(), 'waiting').toBe(1)
  await open.release()
  expect(delta(), 'back to busy').toBe(1)

  await r.start('agent-1')
  await r.complete('answer', 'agent-1', 'sub-1')
  await r.tool('Read')
  const sub = await r.open('AskUserQuestion', 'agent-1')
  await sub.release()
  expect(delta(), 'subagent events').toBe(0)

  await r.complete('answer') // done, the figure is unchanged
  expect(delta(), 'done').toBe(1)
  await r.clock.advance(4999)
  expect(delta(), 'nothing while done waits').toBe(0)
  await r.clock.advance(1)
  expect(delta(), 'idle after 5 s').toBe(1)
  await r.clock.advance(60000)
  expect(delta(), 'nothing while idle').toBe(0)

  // Same mood, same figure: an end that changes neither draws nothing.
  await r.complete('error')
  expect(delta(), 'idle to idle with the same figure').toBe(0)

  // A turn that ends with a new figure: the mood and the figure both change.
  await r.start()
  delta()
  r.state.percent = 61
  await r.complete('aborted')
  const both = delta()
  expect(both, 'mood and figure changed together: exactly one redraw').toBe(1)
})

eachScene('a cue eases in from the moment its mood began, so a later redraw carries on instead of playing it again', async (scene, $, on) => {
  const r = await rig($, on)
  const easeIn = (source: string) => source.match(/animation:cuein[^"]*animation-delay:(-?[\d.]+)s/)?.[1]

  await r.startSession()
  await r.start()
  expect(easeIn(await r.draw(scene)), 'busy: the cue starts easing in now').toBe('0')
  await r.clock.advance(3000)
  expect(easeIn(await r.draw(scene)), 'drawn again 3 s later: 3 s into the ease, already done').toBe('-3')
  const open = await r.open('AskUserQuestion')
  expect(easeIn(await r.draw(scene)), 'a new mood: its cue starts easing in afresh').toBe('0')
  await open.release()
  await r.complete('answer')
  expect(easeIn(await r.draw(scene)), 'done: drawn as the answer lands (the app draws at once)').toBe('0')
  await r.clock.advance(1500)
  const done = await r.draw(scene)
  expect(easeIn(done), 'done, 1.5 s in').toBe('-1.5')
  expect(done.includes('{{AGE}}'), 'no unfilled mark').toBe(false)
})

eachScene('looping animation delays are stamped from the engine clock, so a redraw carries on at its phase', async (scene, $, on) => {
  const r = await rig($, on)

  await r.startSession()
  const first = delays(await r.draw(scene))

  expect(first.length, 'the scene has looping animations with a stamped delay').toBeGreaterThan(0)
  const again = delays(await r.draw(scene))

  expect(again, 'two draws at one clock time stamp the same delays').toEqual(first)
  await r.clock.advance(7137)
  const later = delays(await r.draw(scene))

  expect(later.length).toBe(first.length)
  expect(later, 'delays advance with the clock').not.toEqual(first)
  await r.clock.advance(7137)
  expect(delays(await r.draw(scene)), 'and keep following it').not.toEqual(later)

  // A mood change does not restart the loops: the drawing after it is stamped from the clock now.
  await r.start()
  const busyNow = delays(await r.draw(scene))
  expect(busyNow.length).toBeGreaterThan(0)
  await r.clock.advance(3001)
  expect(delays(await r.draw(scene)), 'busy delays follow the clock too').not.toEqual(busyNow)
})

// A redraw part way through a second lands each loop where it already was: a stamp in whole seconds put every loop
// back by up to a second at each redraw, which showed as Queen's Necklace's car jumping back and driving on again.
eachScene('a redraw part way through a second carries every loop on by exactly that much', async (scene, $, on) => {
  const r = await rig($, on)

  await r.startSession()
  const first = delays(await r.draw(scene))
  await r.clock.advance(900)
  const later = delays(await r.draw(scene))

  expect(later.length).toBe(first.length)
  // Loop periods are whole seconds, so a loop that wrapped round still moved on by 0.9 s within its second.
  const moved = first.map((d, i) => Number((((d - (later[i] ?? Number.NaN)) % 1) + 1) % 1).toFixed(3))
  expect(moved, 'every loop 0.9 s further on').toEqual(first.map(() => '0.900'))
})

// ---------------------------------------------------------------- reduced motion keeps the information

eachScene('the scene carries a reduced-motion rule that stops motion, and no SMIL', async (scene, $, on) => {
  const r = await rig($, on)

  await r.startSession()
  const source = await r.draw(scene)
  const rule = source.match(/@media\s*\(\s*prefers-reduced-motion\s*:\s*reduce\s*\)\s*\{((?:[^{}]|\{[^{}]*\})*)\}/)

  expect(rule, 'a @media (prefers-reduced-motion: reduce) rule').not.toBeNull()
  expect(/animation(-name|-play-state)?\s*:\s*(none|paused)/.test(rule?.[1] ?? ''), 'which stops the animation').toBe(true)
  // SMIL ignores the media query, so any left would keep moving.
  expect(/<animate\w*[\s>/]/.test(source), 'no SMIL animate element').toBe(false)
  expect(/<set[\s>/]/.test(source), 'no SMIL set element').toBe(false)
})

eachScene('under reduced motion the mood cues still show: they are not animation-only', async (scene, $, on) => {
  const r = await rig($, on)

  await r.startSession()
  const idle = still(await r.draw(scene))

  await r.start()
  await r.complete('answer')
  expect(still(await r.draw(scene)) === idle, 'done shows in the still picture').toBe(false)
  await r.clock.advance(5000)

  await r.start()
  const open = await r.open('AskUserQuestion')
  const waiting = still(await r.draw(scene))
  expect(waiting === idle, 'waiting shows in the still picture').toBe(false)
  await open.release()
  await r.complete('aborted')
})

// ---------------------------------------------------------------- dawn
//
// The necklace and lake scenes drift from night toward dawn as the reported context figure rises, and return to
// night when it drops. d(p) = min(1, max(0, (p - 40) / 55)), p rounded to a whole percent, written with at most two
// decimals and trailing zeros dropped. The dawn is an element with id="dawn" whose opacity is d; the necklace moon
// is an element with id="moonset" carrying transform="translate(0 Y)". The rig allows one engine per test, so each
// check moves the figure with main turns (the mod reads it after each) and draws after each.

const DAWN_SCENES = ['necklace', 'lake'] as const
const SURFACES = ['desktop', 'mobile'] as const

const dawnOf = (percent: number) => Math.min(1, Math.max(0, (Math.round(percent) - 40) / 55))
const dawnWritten = (percent: number) => String(Number(dawnOf(percent).toFixed(2)))

const tagWithId = (source: string, id: string) => source.match(new RegExp(`<[^<>]*\\bid\\s*=\\s*["']${id}["'][^<>]*>`))?.[0]
const attr = (tag: string | undefined, name: string) => tag?.match(new RegExp(`\\s${name}\\s*=\\s*["']([^"']*)["']`))?.[1]

/** The figure the next main turn reports (none when undefined), the turn run, then the scene drawn. */
const atFigure = async (r: Rig, scene: Scene, percent: number | undefined, surface: Surface = 'desktop') => {
  r.state.percent = percent
  await r.start()
  await r.complete('aborted')
  return r.draw(scene, surface)
}

const moonY = (source: string) => {
  const m = attr(tagWithId(source, 'moonset'), 'transform')?.match(/^translate\(\s*0\s+(-?[\d.]+)\s*\)$/)

  return m ? Number(m[1]) : undefined
}

for (const scene of DAWN_SCENES) {
  for (const surface of SURFACES) {
    test(`dawn: night holds to 40%, identical with no figure, 0%, 20% and 40% (${scene}, ${surface})`, async ($, on) => {
      const r = await rig($, on)

      await r.startSession()
      const none = normalise(await r.draw(scene, surface))

      expect(normalise(await atFigure(r, scene, undefined, surface)), 'a turn with no figure').toBe(none)
      for (const percent of [0, 20, 40]) {
        expect(normalise(await atFigure(r, scene, percent, surface)), `${percent}% draws the night`).toBe(none)
      }
    })

    test(`dawn: the dawn layer carries d(p) at 50, 70, 95 and 100 and is absent at night (${scene}, ${surface})`, async ($, on) => {
      const r = await rig($, on)

      await r.startSession()
      for (const percent of [undefined, 0, 20, 40]) {
        const source = await atFigure(r, scene, percent, surface)

        expect(tagWithId(source, 'dawn'), `${percent ?? 'no figure'}: no dawn layer at night`).toBeUndefined()
        expect(/id\s*=\s*["']dawn["']/.test(source), `${percent ?? 'no figure'}: no id="dawn" anywhere`).toBe(false)
      }
      let last = -1

      for (const percent of [50, 70, 95, 100]) {
        const opacity = attr(tagWithId(await atFigure(r, scene, percent, surface), 'dawn'), 'opacity')

        expect(opacity, `${percent}%: a dawn element with an opacity attribute`).toBeDefined()
        expect(opacity, `${percent}%: opacity is d(p) as written`).toBe(dawnWritten(percent))
        expect(Number(opacity) >= last, `${percent}%: the dawn never decreases`).toBe(true)
        last = Number(opacity)
      }
    })
  }
}

for (const scene of DAWN_SCENES) {
  test(`dawn: the figure read at session start already draws the dawn (${scene})`, async ($, on) => {
    const r = await rig($, on, { percent: 70 })

    await r.startSession()
    expect(attr(tagWithId(await r.draw(scene), 'dawn'), 'opacity'), `${scene} at 70% before any turn`).toBe(dawnWritten(70))
  })
}

for (const surface of SURFACES) {
  test(`dawn: the moon sets as the figure rises (necklace, ${surface})`, async ($, on) => {
    const r = await rig($, on)

    await r.startSession()
    for (const percent of [undefined, 0, 20, 40]) {
      const y = moonY(await atFigure(r, 'necklace', percent, surface))

      expect(y, `${percent ?? 'no figure'}: a moonset element, translate(0 0)`).toBe(0)
    }
    const ys: number[] = []

    for (const percent of [50, 70, 95, 100]) {
      const y = moonY(await atFigure(r, 'necklace', percent, surface))

      expect(y, `${percent}%: a moonset element with transform="translate(0 Y)"`).toBeDefined()
      // Y = round(d x 450); d unrounded or as written both pass.
      expect([Math.round(dawnOf(percent) * 450), Math.round(Number(dawnWritten(percent)) * 450)], `${percent}%: Y`).toContain(y)
      ys.push(y as number)
    }
    expect(ys[0]! < ys[1]! && ys[1]! < ys[2]!, 'strictly increasing over 50, 70 and 95').toBe(true)
    expect(ys[2]! >= 440, '95%: the moon is gone below the horizon').toBe(true)
    expect(ys[3]! >= 440, '100%: still gone').toBe(true)
  })
}

for (const scene of DAWN_SCENES) {
  test(`dawn: back to dusk once the figure drops or is not reported (${scene})`, async ($, on) => {
    const r = await rig($, on)

    await r.startSession()
    await atFigure(r, scene, 0)
    const night = await r.sees(scene)

    await atFigure(r, scene, 95)
    expect((await r.sees(scene)) === night, '95% differs from the night').toBe(false)

    await atFigure(r, scene, 10)
    expect(await r.sees(scene), 'a turn that reports 10% draws the 0% source').toBe(night)

    await atFigure(r, scene, 95)
    expect((await r.sees(scene)) === night, 'dawn again at 95%').toBe(false)

    await atFigure(r, scene, undefined)
    expect(await r.sees(scene), 'a turn that reports no figure draws the 0% source').toBe(night)
  })

  test(`dawn: a compaction draws the night at once, before the next turn (${scene})`, async ($, on) => {
    const r = await rig($, on)

    await r.startSession()
    await atFigure(r, scene, 0)
    const night = await r.sees(scene)

    await atFigure(r, scene, 95)
    r.state.percent = 10
    await $.session.compact({ trigger: 'auto', messages: [SUMMARY, SUMMARY] } as never)
    await r.clock.settle()
    expect(await r.sees(scene), 'right after the compaction, the 0% source').toBe(night)

    await atFigure(r, scene, 95)
    r.state.percent = 10
    await $.session.compact({ trigger: 'auto', agentId: 'a1', messages: [SUMMARY, SUMMARY] } as never)
    await r.clock.settle()
    expect((await r.sees(scene)) === night, "a subagent's compaction leaves the dawn").toBe(false)
  })
}

for (const scene of ['glass', 'universe', 'black'] as const) {
  test(`dawn: ${scene} ignores the figure`, async ($, on) => {
    const r = await rig($, on)

    await r.startSession()
    const low = normalise(await atFigure(r, scene, 0))
    const high = normalise(await atFigure(r, scene, 95))

    expect(high, `${scene} at 95% is the source at 0%`).toBe(low)
    expect(/id\s*=\s*["'](dawn|moonset)["']/.test(high), `${scene} holds no dawn or moonset`).toBe(false)
  })
}

test('dawn: the lake stays under 60,000 characters at 100% in every mood', async ($, on) => {
  const r = await rig($, on, { percent: 100 })
  const LIMIT = 60000

  await r.startSession()
  expect((await r.draw('lake')).length, 'idle').toBeLessThan(LIMIT)
  await r.start()
  expect((await r.draw('lake')).length, 'busy').toBeLessThan(LIMIT)
  const open = await r.open('AskUserQuestion')

  expect((await r.draw('lake')).length, 'waiting with AskUserQuestion open').toBeLessThan(LIMIT)
  await open.release()
  await r.complete('answer')
  expect((await r.draw('lake')).length, 'done after an answer').toBeLessThan(LIMIT)
})

test('the dawn measures the context against where the session compacts, not the model\'s whole window', async ($, on) => {
  const r = await rig($, on)
  const dawn = async (scene: Scene) => (await r.draw(scene)).match(/id="dawn"[^>]*opacity="([\d.]+)"|opacity="([\d.]+)"[^>]*id="dawn"/)?.slice(1).find(Boolean)

  await r.startSession()
  // A 1M-token model compacting at 400k (no reserve): 300k in use is 30% of the model's window, night by that figure,
  // and 75% of the way to compaction: (75 - 40) / 55 = 0.64 of the dawn.
  r.state.percent = 30
  r.state.breakdown = { totalTokens: 300_000, rawMaxTokens: 400_000, categories: [{ kind: 'used', tokens: 300_000 }] }
  await r.start()
  await r.complete('aborted')
  expect(await dawn('lake'), 'measured against the 400k compaction window').toBe('0.64')
  expect(await dawn('necklace'), 'the same for Queen\'s Necklace').toBe('0.64')

  // The compaction reserve comes off the window: 200k window, 40k reserve, 144k in use is 90% of the way.
  r.state.breakdown = { totalTokens: 144_000, rawMaxTokens: 200_000, categories: [{ kind: 'used', tokens: 144_000 }, { kind: 'buffer', tokens: 40_000 }] }
  await r.start()
  await r.complete('aborted')
  expect(await dawn('lake'), 'the reserve is taken off: (90 - 40) / 55').toBe('0.91')

  // No breakdown from the session: the share of the model's whole window, as before.
  r.state.breakdown = undefined
  r.state.percent = 70
  await r.start()
  await r.complete('aborted')
  expect(await dawn('lake'), 'falls back to the whole-window figure').toBe('0.55')
})

