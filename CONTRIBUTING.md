# Contributing to Looks

## Reporting a bug

Open an [issue](https://github.com/vayaan-labs/looks/issues/new/choose) and say what you saw and what you expected. Include your Claude desktop app version (Claude > About Claude), which look you were on, and your operating system. A screenshot of the window helps a lot.

A security problem goes through [SECURITY.md](SECURITY.md) instead, never a public issue.

## Making a change

1. Fork the repository and branch from `main`.
2. Try your change without installing it: `claude --plugin-dir /path/to/looks`, then `/look` in the desktop app's Code tab.
3. Before you open a pull request, run both checks and make sure they pass:

   ```
   claude plugin validate --strict .claude-plugin/plugin.json
   claude plugin test
   ```

4. If a user would notice the change, add a line under `## [Unreleased]` in [CHANGELOG.md](CHANGELOG.md).
5. Open the pull request against `main` and say what changed and why. Pull requests are squash-merged, so the title becomes the commit message: write it as a short instruction, such as "Slow the Lake's mist".

## How the scenes are built

Each scene is one SVG drawing, written by a Python script in `tools/` into `hooks/` as a TypeScript constant. Edit the script, never the generated file, and run it again:

```
python3 tools/make_lake.py hooks
```

The others are `make_glass.py`, `make_universe.py`, `make_necklace.py` and `make_black.py`. Keep to what makes a scene work behind the chat:

- One light drawing, animated only with CSS `@keyframes` on whole groups, no SMIL, scripts or images, under 75,000 characters.
- Each loop's delay written as a clock mark (`mark()` in `tools/scene_common.py`), so a redraw carries on where it was.
- The `prefers-reduced-motion` rule kept, so the scene holds still when the system asks.
- The rare visitors and a scene's main moments played to the sides of the middle column, where a single chat frosts the scene. Nothing tall and dark behind that column, which the frost turns into a dark slab; lights there are fine, and with two chats side by side the middle is in view.

The colour themes in `hooks/palettes.ts` come from `tools/make_palettes.mjs`, which needs `make-colors.js` from Claude Code's plugin authoring kit; pass its path as the argument. `node tests/palettes.check.mjs <the same path>` checks that the generator still builds every look and refuses a palette the app would not paint.

## Code of conduct

Everyone taking part follows the [code of conduct](CODE_OF_CONDUCT.md).
