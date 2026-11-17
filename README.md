<div align="center">

![Looks icon: a crescent moon over snowy peaks and a still lake at night](assets/icon.svg)

# Looks

**Five living dark themes for the Claude desktop app, from a Mumbai night to an alpine lake, that move with what Claude is doing.**

[**Install**](#get-started) · [The looks](#the-five-looks) · [Changelog](CHANGELOG.md) · [Report a bug](https://github.com/vayaan-labs/looks/issues)

[![CI](https://github.com/vayaan-labs/looks/actions/workflows/ci.yml/badge.svg)](https://github.com/vayaan-labs/looks/actions/workflows/ci.yml) [![Latest release](https://img.shields.io/github/v/release/vayaan-labs/looks?style=flat-square&label=release)](https://github.com/vayaan-labs/looks/releases/latest) ![Claude desktop app 5.11492 or later](https://img.shields.io/badge/Claude_desktop-5.11492+-d97757?style=flat-square) [![MIT licence](https://img.shields.io/github/license/vayaan-labs/looks?style=flat-square)](LICENSE) [![GitHub stars](https://img.shields.io/github/stars/vayaan-labs/looks?style=flat-square)](https://github.com/vayaan-labs/looks/stargazers)

![The Queen's Necklace look behind a Claude Code conversation in the desktop app: Marine Drive's curve of lamps, the city and the moon, frosted behind the chat column. A reply arrives, a question waits with the lamps glowing amber, and as the conversation fills its context the sky turns to dawn and the moon sets, then night returns after a compaction.](docs/previews/queens-necklace.webp)

*Queen's Necklace, sped up: a reply arrives, a question waits, and the night turns to dawn as the context fills.*

</div>

Looks gives the Claude desktop app's Code tab a scene that lives behind your conversation, frosted under the chat the way the app frosts its own panels: drifting folds of light, the Milky Way, Marine Drive at night with tonight's real moon, an alpine lake, or pure black for an OLED screen.

The scene also tells you what Claude is doing without you reading a word. It stirs while a reply is coming, glows amber when Claude is waiting on you, and settles once the answer lands. In Queen's Necklace and Lake, night slowly turns to dawn as your context fills, and goes back to night when it compacts.

## Get started

### In the Claude desktop app

1. **Add the Vayaan Labs catalogue.** Open the Directory, choose Plugins, press + and choose Add marketplace, then Add from a repository, and enter `vayaan-labs/plugins`.
2. **Install Looks.** Find it in the Vayaan Labs catalogue under Plugins and install it.
3. **Pick a look.** In the Code tab, type `/look` to see the five (in a conversation that was already open, run `/reload-plugins` first), then `/look lake` (or `glass`, `universe`, `queens-necklace`, `black`). The scene appears behind the chat at once, and every new session starts with the look you chose.

### In a terminal

1. **Add the Vayaan Labs catalogue.**

   ```
   claude plugin marketplace add vayaan-labs/plugins
   ```

2. **Install Looks.**

   ```
   claude plugin install looks@vayaan-labs
   ```

3. **Pick a look in the desktop app.** In the Code tab, run `/look lake`. If a conversation was already open, run `/reload-plugins` there first.

### Or paste this prompt to your agent

```
Install the Looks plugin for Claude Code
(https://github.com/vayaan-labs/looks).
Run these two commands:
claude plugin marketplace add vayaan-labs/plugins
claude plugin install looks@vayaan-labs
Check that `claude plugin list` shows it enabled,
then tell me to run /reload-plugins and then /look in
the Claude desktop app's Code tab. If the claude command
isn't found, tell me to add it from the Directory
instead, as the README shows.
```

## The five looks

Each preview below draws the look's own scene behind a drawn copy of the app window, sped up so you see in seconds what it does over a session.

**Glass.** Slow folds of blue, violet and teal light on deep indigo, softened under heavy frosted glass. Now and then Clawd peeks up from the bottom edge.

![The Glass look: folds of blue, violet and teal light behind a Claude Code conversation, with Clawd peeking up from the lower right.](docs/previews/glass.webp)

**Universe.** The Milky Way with its dust lanes, nebulae and a distant galaxy. Stars twinkle, a shooting star crosses, a comet drifts by, and once in a long while a small rocket flies past.

![The Universe look: the Milky Way, nebulae and a distant galaxy behind a Claude Code conversation, with a small rocket crossing the top of the sky.](docs/previews/universe.webp)

**Queen's Necklace.** Mumbai's Marine Drive at night from Malabar Hill, the preview at the top of this page: the drive's band of light sweeping from Nariman Point round the bay, traffic streaming both ways, the city and its towers behind, ships at anchor, and tonight's real moon in its real phase over the water. Every so often Clawd drives the whole curve in a red roadster.

**True Black.** Pure `#000` for OLED screens, with quiet greys and one phosphor-green accent. A tiny green visitor scuttles along the bottom now and then.

![The True Black look: a pure black window around a Claude Code conversation, with a small green pixel creature at the bottom.](docs/previews/black.webp)

**Lake.** An alpine lake at night: snowy peaks mirrored in still water, the Milky Way, mist, fireflies and one lit cabin with smoke from its chimney. Clawd paddles a canoe toward the cabin once in a while.

![The Lake look: snowy peaks mirrored in a still lake under the Milky Way, a lit cabin on the shore, behind a Claude Code conversation; the sky turns to dawn as the context fills.](docs/previews/lake.webp)

## What you get

- **It keeps moving.** Each look drifts gently and carries on where it left off when the app redraws it, so nothing jumps or restarts.
- **Claude's state at a glance.** A cue when a reply is coming, amber when Claude asks you something and waits, a soft pulse when it finishes.
- **Night to dawn.** In Queen's Necklace and Lake the sky starts to warm once your conversation is 40% of the way to compacting, and the dawn is full just before it compacts, whatever your auto-compact setting. Night comes back after the compaction.
- **Tonight's moon.** Queen's Necklace draws the moon in its real phase for the date.
- **Made for the frosted chat.** Each look sets its own glass, tint and colours, and plays its main moments to the sides of the chat column, where they stay sharp.
- **Easy on your machine.** Each scene is one light drawing animated with CSS, under 75,000 characters, with no scripts, images or network.
- **Respects reduced motion.** With Reduce motion on in your system settings, every look holds still, and its cues still show.
- **One command.** `/look` lists the five, `/look <name>` switches, and the choice carries to every new session.

## Supported

- The Claude desktop app 5.11492 or later on macOS, in the Code tab. The app runs its own Claude Code, so there is nothing else to update. If `/look` says the window does not draw themes, choose Claude > Check for Updates and start a new session.
- A single chat, or two and three side by side: the scene spans the whole window.
- The scenes draw only in the desktop app. A terminal has no backdrop, so there `/look` says so and keeps your choice for the app.

## Privacy

Looks makes no network requests and has no server, account or analytics. It saves one thing, the name of the look you picked, in the plugin's own data. To turn Queen's Necklace and Lake toward dawn it reads how full your context is, and where the session compacts, from the session on your machine, and keeps nothing of it.

## Good to know

- **Clawd is Anthropic's mascot.** The little creature in the rare visitors is our own drawing of Clawd, Anthropic's Claude Code mascot. Looks is not made by, affiliated with or endorsed by Anthropic.
- **A conversation that was open before you installed Looks** needs `/reload-plugins` once, then `/look` works there too.
- **With several chats side by side** there is one scene for the whole window, so the dawn follows whichever chat the app draws it for.

## Contributing

Found a bug? [Open an issue](https://github.com/vayaan-labs/looks/issues). Want to send a change? [CONTRIBUTING.md](CONTRIBUTING.md) has the checks to run and how the scenes are built. To report a security problem privately, see [SECURITY.md](SECURITY.md).

## Licence

MIT. Built by [@YaanFPV](https://github.com/YaanFPV).
