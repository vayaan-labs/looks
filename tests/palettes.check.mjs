// No kit code ships, and tools/make_palettes.mjs builds hooks/palettes.ts.
//
//   node tests/palettes.check.mjs <path to the kit's make-colors.js>
//
// The kit path may also come from LOOKS_KIT_MAKE_COLORS. The kit file is never tracked here.
// Exits 0 when every row passes, 1 otherwise. Needs node 22 or later and git.

import { createHash } from 'node:crypto'
import { spawnSync } from 'node:child_process'
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const KIT_ARG = process.argv[2] ?? process.env.LOOKS_KIT_MAKE_COLORS
const LOOKS = ['glass', 'universe', 'necklace', 'black', 'lake']
const KIT_SHA256 = 'eb982201d391d85c2ace60cb1f012f9bd87dd2ce5bd5f38312bb749e105613be'
const KIT_HEADER = '// make-colors.js: copy this file into your mod'

if (!KIT_ARG) {
  console.error('usage: node tests/palettes.check.mjs <path to the kit make-colors.js>')
  process.exit(2)
}
const KIT = resolve(KIT_ARG)

if (!existsSync(KIT)) {
  console.error(`kit file not found: ${KIT}`)
  process.exit(2)
}

const rows = []
const row = (name, fn) => {
  try {
    fn()
    rows.push({ name, ok: true })
  } catch (error) {
    rows.push({ name, ok: false, why: error instanceof Error ? error.message : String(error) })
  }
}
const need = (cond, why) => {
  if (!cond) throw new Error(why)
}

const git = args => spawnSync('git', args, { cwd: ROOT, encoding: 'utf8' })
const tracked = git(['ls-files']).stdout.split('\n').filter(f => f !== '' && existsSync(join(ROOT, f)))
const textOf = f => readFileSync(join(ROOT, f))

row('the kit file is the one this check names (sha256)', () => {
  need(createHash('sha256').update(readFileSync(KIT)).digest('hex') === KIT_SHA256, `the kit file at ${KIT} is not the build this check was written against`)
})

row('no tracked file is the kit make-colors.js (by header or sha256)', () => {
  // This check quotes the kit's header line to search for it, so its own file is left out of the search.
  const found = tracked.filter(f => f !== 'tests/palettes.check.mjs').filter(f => {
    const bytes = textOf(f)
    return createHash('sha256').update(bytes).digest('hex') === KIT_SHA256 || bytes.toString('utf8').includes(KIT_HEADER)
  })
  need(found.length === 0, `shipped: ${found.join(', ')}`)
})

row('no hook imports a make-colors module', () => {
  const found = tracked.filter(f => f.startsWith('hooks/') && /\b(import|from|require)\b[^\n]*make-colors/.test(textOf(f).toString('utf8')))
  need(found.length === 0, `imports it: ${found.join(', ')}`)
})

row('no tracked file names the kit folder of a Claude Code build', () => {
  const found = tracked.filter(f => /bundled-skills/.test(textOf(f).toString('utf8')) && f !== 'tests/palettes.check.mjs')
  need(found.length === 0, found.join(', '))
})

// A scratch copy of the repo's files, so the generator writes nowhere near the working tree.
const scratch = mkdtempSync(join(tmpdir(), 'looks-palettes-'))
const copyTree = name => {
  const dir = join(scratch, name)
  const files = git(['ls-files', '--cached', '--others', '--exclude-standard']).stdout.split('\n').filter(f => f !== '' && existsSync(join(ROOT, f)))
  for (const f of files) {
    mkdirSync(dirname(join(dir, f)), { recursive: true })
    copyFileSync(join(ROOT, f), join(dir, f))
  }
  mkdirSync(join(dir, 'hooks'), { recursive: true })
  return dir
}
const generate = (dir, kit) => spawnSync('node', ['tools/make_palettes.mjs', kit], { cwd: dir, encoding: 'utf8', timeout: 60_000 })

// The kit's own makeColors, wrapped so that its Nth call is given a dark surface-3 too light for the
// text over it: the kit reports "Desktop won't paint this theme" lines for that palette, as its notes say.
const wrapperFor = n => {
  const file = join(scratch, `refuse-${n}.mjs`)
  writeFileSync(
    file,
    `import * as kit from ${JSON.stringify(pathToFileURL(KIT).href)}
export * from ${JSON.stringify(pathToFileURL(KIT).href)}
let calls = 0
export function makeColors(def) {
  const mine = calls++
  if (mine !== ${n}) return kit.makeColors(def)
  const dark = def.dark ?? {}
  const anchors = { ...(dark.gray?.anchors ?? {}), 'surface-3': '#6a6880', 'text-muted': '#9e9cb8' }
  return kit.makeColors({ ...def, dark: { ...dark, gray: { ...(dark.gray ?? {}), anchors } } })
}
`,
  )
  return file
}

try {
  const good = copyTree('good')
  let run

  row('make_palettes.mjs <kit> exits 0 and writes hooks/palettes.ts', () => {
    need(existsSync(join(good, 'tools/make_palettes.mjs')), 'tools/make_palettes.mjs does not exist')
    run = generate(good, KIT)
    need(run.status === 0, `exit ${run.status}: ${(run.stderr || run.stdout || '').slice(0, 300)}`)
    need(existsSync(join(good, 'hooks/palettes.ts')), 'hooks/palettes.ts was not written')
  })

  row('hooks/palettes.ts exports PALETTES with one entry per look', () => {
    const file = join(good, 'hooks/palettes.ts')
    need(existsSync(file), 'hooks/palettes.ts does not exist')
    const text = readFileSync(file, 'utf8')
    need(/export\s+const\s+PALETTES\b/.test(text), 'no `export const PALETTES`')
    const copy = join(scratch, 'palettes-check.mts')
    writeFileSync(copy, text)
    const loaded = spawnSync('node', ['--input-type=module', '-e', `import('${pathToFileURL(copy).href}').then(m => console.log(JSON.stringify(Object.keys(m.PALETTES).sort())))`], { encoding: 'utf8' })
    need(loaded.status === 0, `palettes.ts did not load: ${loaded.stderr.slice(0, 300)}`)
    need(loaded.stdout.trim() === JSON.stringify([...LOOKS].sort()), `keys are ${loaded.stdout.trim()}, want one per look: ${LOOKS.join(', ')}`)
  })

  for (const n of [0, 1, 2, 3, 4]) {
    row(`a problem line for look ${n + 1} of 5: non-zero exit, hooks/palettes.ts not written`, () => {
      const dir = copyTree(`refuse-${n}`)
      // The plugin ships the generated palettes.ts, so the copy starts without it: this row judges that a
      // refused run writes none (the next row judges that one already there is left as it was).
      rmSync(join(dir, 'hooks/palettes.ts'), { force: true })
      need(existsSync(join(dir, 'tools/make_palettes.mjs')), 'tools/make_palettes.mjs does not exist')
      const run = generate(dir, wrapperFor(n))
      need(run.status !== 0, `exit 0 although the kit reported a refused palette: ${(run.stdout || '').slice(0, 200)}`)
      need(!existsSync(join(dir, 'hooks/palettes.ts')), 'hooks/palettes.ts was written')
    })

    row(`a problem line for look ${n + 1} of 5: a palettes.ts already there is left as it was`, () => {
      const dir = copyTree(`keep-${n}`)
      need(existsSync(join(dir, 'tools/make_palettes.mjs')), 'tools/make_palettes.mjs does not exist')
      const sentinel = 'export const PALETTES = { sentinel: true }\n'
      writeFileSync(join(dir, 'hooks/palettes.ts'), sentinel)
      const run = generate(dir, wrapperFor(n))
      need(run.status !== 0, 'exit 0 although the kit reported a refused palette')
      need(readFileSync(join(dir, 'hooks/palettes.ts'), 'utf8') === sentinel, 'hooks/palettes.ts was overwritten')
    })
  }
} finally {
  rmSync(scratch, { recursive: true, force: true })
}

let failed = 0
for (const r of rows) {
  console.log(`${r.ok ? 'ok  ' : 'FAIL'} ${r.name}${r.ok ? '' : `\n       ${r.why}`}`)
  if (!r.ok) failed++
}
console.log(`${rows.length - failed} ok, ${failed} failed`)
process.exit(failed === 0 ? 0 : 1)
