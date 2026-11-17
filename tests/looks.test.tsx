import type { On } from 'claude-code'
import { expect, mock, test, type Engine } from 'claude-code/testing'

// What /look does, and how the moon is drawn. The engine beneath the mod is mocked:
// a store in memory that logs its writes, a theme noun that logs what it was given, a status line.

const LOOKS = ['glass', 'universe', 'necklace', 'black', 'lake'] as const
const ALIASES: Record<string, (typeof LOOKS)[number]> = {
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
// Names that exist on every plain object, which must never be taken for a look.
const INHERITED = ['constructor', 'toString', 'valueOf', '__proto__', 'hasOwnProperty']

type World = {
  sets: unknown[]
  writes: Array<{ key: string; value: unknown }>
  statuses: (string | undefined)[]
  kept: Map<string, unknown>
}

async function boot(
  $: Engine,
  on: On,
  options: { seed?: Record<string, unknown>; drawn?: boolean; reason?: string } = {},
): Promise<World> {
  const world: World = { sets: [], writes: [], statuses: [], kept: new Map(Object.entries(options.seed ?? {})) }
  const drawn = options.drawn ?? true

  on('command.register', () => ({ value: { command: 'look' } }) as never)
  on('store.get', (_$, e) => ({ value: world.kept.get(e.key) }) as never)
  on('store.set', (_$, e) => {
    world.writes.push({ key: e.key, value: e.value })
    world.kept.set(e.key, e.value)
    return { value: undefined } as never
  })
  on('theme.set', (_$, e) => {
    world.sets.push(JSON.parse(JSON.stringify(e)))
    return {
      value: drawn ? { isDrawn: true, requestId: 'r1' } : { isDrawn: false, reason: options.reason ?? 'no theme client' },
    } as never
  })
  on('ui.status', (_$, e) => {
    world.statuses.push(e.text)
    return { value: undefined } as never
  })
  on('session.start', (_$, e) => ({ cwd: e.cwd }) as never)
  return world
}

const startSession = ($: Engine) => $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true } as never)
const look = async ($: Engine, args: string) => ((await $.command.run({ command: 'look', args } as never)) as { text: string }).text

test('/look <name> and each alias stores the choice and sets that look; the five looks differ', async ($, on) => {
  const world = await boot($, on)
  const byName = new Map<string, string>()

  for (const [alias, canonical] of Object.entries(ALIASES)) {
    world.sets.length = 0
    world.writes.length = 0
    await look($, alias)
    expect(world.writes).toEqual([{ key: 'look', value: canonical }])
    expect(world.sets).toHaveLength(1)
    const sent = JSON.stringify(world.sets[0])
    // An alias sets exactly what its look's own name sets.
    if (byName.has(canonical)) {
      expect(sent).toBe(byName.get(canonical))
    } else {
      byName.set(canonical, sent)
    }
  }
  expect(byName.size).toBe(5)
  expect(new Set(byName.values()).size).toBe(5)
})

test('a new session applies the stored look, whichever look it is', async ($, on) => {
  const chosen = await boot($, on)
  const expected = new Map<string, string>()

  for (const name of LOOKS) {
    chosen.sets.length = 0
    await look($, name)
    expected.set(name, JSON.stringify(chosen.sets[0]))
  }
  for (const name of LOOKS) {
    chosen.sets.length = 0
    chosen.kept.set('look', name)
    await startSession($)
    expect(chosen.sets).toHaveLength(1)
    expect(JSON.stringify(chosen.sets[0])).toBe(expected.get(name))
  }
})

test('/look with no argument lists the five looks and marks the current one', async ($, on) => {
  const world = await boot($, on, { seed: { look: 'glass' } })
  const asGlass = (await look($, '')).split('\n')

  world.kept.set('look', 'black')
  const asBlack = (await look($, '')).split('\n')

  for (const name of LOOKS) {
    expect(asGlass.some(line => line.toLowerCase().includes(name))).toBe(true)
  }
  // The listing shows who is current: what changes between two stored looks is their own lines.
  const mentions = (lines: string[], name: string) => lines.filter(line => new RegExp(`\\b${name}\\b`, 'i').test(line))
  expect(mentions(asGlass, 'glass')).not.toEqual(mentions(asBlack, 'glass'))
  expect(mentions(asGlass, 'black')).not.toEqual(mentions(asBlack, 'black'))
  // The looks that are not current stay as they were.
  expect(mentions(asGlass, 'universe')).toEqual(mentions(asBlack, 'universe'))
  expect(mentions(asGlass, 'necklace')).toEqual(mentions(asBlack, 'necklace'))
  expect(mentions(asGlass, 'lake')).toEqual(mentions(asBlack, 'lake'))
  expect(world.writes).toEqual([])
  expect(world.sets).toEqual([])
})

for (const name of ['pond', 'nope', 'light', ...INHERITED]) {
  test(`an unknown name (${name}) changes nothing and lists the valid looks`, async ($, on) => {
    const world = await boot($, on, { seed: { look: 'universe' } })
    const text = await look($, name)

    expect(world.writes).toEqual([])
    expect(world.sets).toEqual([])
    expect(world.kept.get('look')).toBe('universe')
    for (const valid of LOOKS) {
      expect(text.toLowerCase(), `lists ${valid}`).toContain(valid)
    }
  })
}

const NOT_LOOKS: unknown[] = [...INHERITED, 7, 0, true, null, {}, ['glass'], 'ghost']

for (const bad of NOT_LOOKS) {
  test(`a stored value that is not a look (${JSON.stringify(bad)}) falls back to the default look`, async ($, on) => {
    const world = await boot($, on)

    await startSession($)
    expect(world.sets).toHaveLength(1)
    const fallback = JSON.stringify(world.sets[0])

    world.sets.length = 0
    world.kept.set('look', bad)
    await startSession($)
    expect(world.sets).toHaveLength(1)
    expect(JSON.stringify(world.sets[0])).toBe(fallback)
  })
}

test('a theme that is not drawn: the reason goes on the status line and no error escapes', async ($, on) => {
  const world = await boot($, on, { seed: { look: 'necklace' }, drawn: false, reason: 'this terminal does not draw themes' })

  await startSession($)
  expect(world.statuses).toContain('this terminal does not draw themes')
})

test('once a desktop window draws the backdrop, the not-drawn reason leaves the status line', async ($, on) => {
  const world = await boot($, on, { seed: { look: 'lake' }, drawn: false, reason: 'no attached desktop or mobile client draws themes yet' })

  await startSession($)
  expect(world.statuses.at(-1)).toBe('no attached desktop or mobile client draws themes yet')
  const ui = await $.ui.mount({ ...BACKDROP('lake'), surface: 'desktop' } as never)
  await ui.drawn()
  await ui.unmount()
  expect(world.statuses.at(-1), 'cleared once drawn').toBe(undefined)
  expect(world.statuses.length, 'cleared once, not on every draw').toBe(2)
  const again = await $.ui.mount({ ...BACKDROP('lake'), surface: 'desktop' } as never)
  await again.drawn()
  await again.unmount()
  expect(world.statuses.length, 'no further status writes').toBe(2)
})

const BACKDROP = (scene: string, plugin = 'looks') =>
  ({
    plugin: 'looks',
    component: 'Backdrop',
    requestId: `bd-${scene}-${plugin}`,
    props: { scene, plugin, glass: { blur: 8, opacity: 0.3 } },
  }) as const

test('the backdrop passes through on surfaces that do not draw one, and for another plugin', async ($, on) => {
  await boot($, on)
  on('ui.render', ($$, e) => {
    const { Text } = $$.ui.resolve(e)

    return <Text>engine</Text>
  })

  for (const surface of ['terminal', 'vscode'] as const) {
    for (const scene of ['glass', 'universe', 'necklace', 'lake']) {
      const ui = await $.ui.mount({ ...BACKDROP(scene), surface } as never)

      expect((await ui.find({ type: 'Text', text: /engine/ } as never))?.text, `${surface} ${scene}`).toBe('engine')
      await ui.unmount()
    }
  }
  for (const scene of ['glass', 'universe', 'necklace', 'lake']) {
    const ui = await $.ui.mount({ ...BACKDROP(scene, 'someone-else'), surface: 'desktop' } as never)

    expect((await ui.find({ type: 'Text', text: /engine/ } as never))?.text, `other plugin ${scene}`).toBe('engine')
    await ui.unmount()
  }
})

test('the backdrop draws an Svg on desktop for each scene look', async ($, on) => {
  await boot($, on)
  on('ui.render', ($$, e) => {
    const { Text } = $$.ui.resolve(e)

    return <Text>engine</Text>
  })

  for (const scene of ['glass', 'universe', 'necklace', 'lake']) {
    const ui = await $.ui.mount({ ...BACKDROP(scene), surface: 'desktop' } as never)
    const tree = (await ui.drawn()) as unknown as { type: string; props: { source: string } }

    expect(tree.type, scene).toBe('Svg')
    expect(tree.props.source, scene).toContain('<svg')
    if (scene === 'lake') {
      const source = tree.props.source

      expect(source.length, 'lake is light').toBeLessThan(60000)
      expect(/<animate\w*[\s>/]|<set[\s>/]/.test(source), 'lake has no SMIL').toBe(false)
      expect(/@media\s*\(\s*prefers-reduced-motion\s*:\s*reduce\s*\)/.test(source), 'lake has the reduced-motion rule').toBe(true)
      expect(source, 'lake moves with CSS keyframes').toContain('@keyframes')
    }
    await ui.unmount()
  }
})

test('the necklace moon follows the engine clock', async ($, on) => {
  await boot($, on)
  const clock = mock.clock(on, { now: Date.parse('2026-11-01T12:00:00Z') })

  const drawnSource = async () => {
    const ui = await $.ui.mount({ ...BACKDROP('necklace'), surface: 'desktop' } as never)
    const tree = (await ui.drawn()) as unknown as { props: { source: string } }

    await ui.unmount()
    return tree.props.source
  }

  const first = await drawnSource()

  // Half a synodic month later the moon is in another phase.
  await clock.set(Date.parse('2026-11-15T12:00:00Z'))
  const later = await drawnSource()

  expect(later === first, 'two dates, one drawing').toBe(false)
  // The same date, drawn again, gives the same drawing: first the same hour, then another hour of that day.
  expect((await drawnSource()) === later, 'same date, drawn again').toBe(true)
  await clock.set(Date.parse('2026-11-15T20:00:00Z'))
  expect((await drawnSource()) === later, 'same date, another hour').toBe(true)
})
