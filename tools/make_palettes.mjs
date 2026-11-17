// Computes each look's colour theme once, at build time, and writes hooks/palettes.ts.
//
//   node tools/make_palettes.mjs <path to the kit's make-colors.js>
//
// The kit's makeColors turns a few anchor colours into a whole theme and reports problem lines: a refusal
// (the desktop app would not paint the theme) or a contrast note. This script calls it once per look, in the
// order glass, universe, necklace, black, lake. On any refusal it exits non-zero and writes nothing, so a refused
// palette never ships; notes are printed and the theme is kept. The plugin itself holds only the computed values.
import { existsSync, renameSync, writeFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const kitPath = process.argv[2]
if (!kitPath) {
  console.error("usage: node tools/make_palettes.mjs <path to the kit's make-colors.js>")
  process.exit(2)
}
if (!existsSync(resolve(kitPath))) {
  console.error(`not found: ${resolve(kitPath)}`)
  process.exit(2)
}
const { makeColors } = await import(pathToFileURL(resolve(kitPath)).href)

// Each look's colour inputs. The surfaces and text steps are anchors; the kit derives the rest.
const LOOKS = [
  [
    'glass',
    {
      label: 'Glass',
      only: 'dark',
      roles: { accent: '#0a84ff', danger: '#ff453a', success: '#30d158', warning: '#ff9f0a', pro: '#bf5af2' },
      dark: {
        gray: {
          anchors: {
            // Deep indigo from the scene's own ground, so a solid side panel reads as part of the scene
            // rather than a black slab.
            'surface-0': '#0a0920',
            'surface-1': '#110f2c',
            'surface-2': '#161336',
            'surface-3': '#1e1a44',
            'text-primary': '#f5f5f7',
            'text-secondary': '#c9c8dc',
            'text-muted': '#9e9cb8',
          },
        },
      },
    },
  ],
  [
    'universe',
    {
      label: 'Universe',
      only: 'dark',
      roles: { accent: '#0a84ff', danger: '#ff453a', success: '#30d158', warning: '#ff9f0a', pro: '#bf5af2' },
      dark: {
        gray: {
          anchors: {
            // The sky's own ground (#03050d). The selected session's side panes are solid in surface-1 (a page
            // color with alpha fell back to the stock color), so matching the sky makes them read as empty night.
            'surface-0': '#03050d',
            'surface-1': '#04060e',
            'surface-2': '#0e1224',
            'surface-3': '#151a30',
            'text-primary': '#f2f3f8',
            'text-secondary': '#c4c7d8',
            'text-muted': '#9497ad',
          },
        },
      },
    },
  ],
  [
    'necklace',
    {
      label: "Queen's Necklace",
      only: 'dark',
      roles: { accent: '#ffb547', danger: '#ff5a5f', success: '#3ddc97', warning: '#ff8a3d', pro: '#a78bfa' },
      dark: {
        gray: {
          anchors: {
            'surface-0': '#02040a',
            'surface-1': '#050913',
            'surface-2': '#080d1a',
            'surface-3': '#101828',
            'text-primary': '#eef2f8',
            'text-secondary': '#b6c1d2',
            'text-muted': '#8794aa',
          },
        },
      },
    },
  ],
  [
    'black',
    {
      label: 'True Black',
      only: 'dark',
      roles: { accent: '#28fe14', danger: '#ff453a', success: '#1fd1a5', warning: '#ffb020', pro: '#b18cff' },
      dark: {
        gray: {
          anchors: {
            'surface-0': '#000000',
            'surface-1': '#000000',
            'surface-2': '#000000',
            'surface-3': '#121212',
            'text-primary': '#f0f0f0',
            'text-secondary': '#b4b4b4',
            'text-muted': '#8c8c8c',
          },
        },
        git: { added: '#1fd1a5', removed: '#ff453a', modified: '#ffb020', merged: '#b18cff' },
      },
    },
  ],
  [
    'lake',
    {
      label: 'Lake',
      only: 'dark',
      roles: { accent: '#6ea8ff', danger: '#ff5a5f', success: '#3ddc97', warning: '#ff9f43', pro: '#a78bfa' },
      dark: {
        gray: {
          anchors: {
            // The lake scene's own navy ground, with slate-blue mid tones and cool white text.
            'surface-0': '#060a1f',
            'surface-1': '#0a1028',
            'surface-2': '#10173a',
            'surface-3': '#1a2248',
            'text-primary': '#eaf0ff',
            'text-secondary': '#b9c3e0',
            'text-muted': '#8c97b8',
          },
        },
      },
    },
  ],
]

// A problem line that starts "Desktop won't paint" means the app would refuse the whole theme: that fails the
// build. Any other line is a contrast note (a hairline border a hundredth under its target, say), printed and
// kept. A malformed input makes makeColors throw, which also ends the run before anything is written.
const REFUSED = /^Desktop won't paint/
const palettes = {}
const refused = []
for (const [name, definition] of LOOKS) {
  const made = makeColors(definition)
  for (const line of made.problems ?? []) {
    if (REFUSED.test(line)) refused.push(`${name}: ${line}`)
    else console.error(`note: ${name}: ${line}`)
  }
  palettes[name] = made.theme
}
if (refused.length > 0) {
  console.error(`a palette would be refused; nothing written:\n${refused.join('\n')}`)
  process.exit(1)
}

const here = dirname(fileURLToPath(import.meta.url))
const out = join(here, '..', 'hooks', 'palettes.ts')
const body =
  "// Generated by tools/make_palettes.mjs: each look's computed colour theme. Edit the generator, not this.\n" +
  "// Regenerate: node tools/make_palettes.mjs <path to the kit's make-colors.js>\n" +
  "import type { ThemeColors } from 'claude-code'\n\n" +
  `export const PALETTES: Record<'glass' | 'universe' | 'necklace' | 'black' | 'lake', ThemeColors> = ${JSON.stringify(palettes, null, 2)}\n`
const temp = `${out}.tmp`
writeFileSync(temp, body)
renameSync(temp, out)
console.log(`wrote ${out}`)
