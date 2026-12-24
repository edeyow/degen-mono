# Degen Mono and Degen Sans

**Fonts that color crypto text: `$TICKERS`, green and red PnL, `0x` addresses, and a red squiggle under `100x leverage`. No JavaScript, no ANSI codes.**

![A post reading "aped $HYPE with 50x leverage, already up +$14,200", and the reply an hour later: "-$19,400 (-98%). liquidated. gn". Everything is colored by the font.](docs/og-image.png)

**[Open the terminal →](https://edeyow.github.io/degen-mono/)** · **[Chrome extension for X, Discord and Etherscan →](https://github.com/edeyow/degen-mono-extension)**

The rules are compiled into the font files, so this works on any website, even in a plain `<textarea>`, and in terminals and editors that draw color fonts. Your text never changes, and a word that lights up keeps its width, so nothing jumps while you type.

| | For | Files |
| --- | --- | --- |
| **Degen Mono** | Terminals, logs, code. Built on Geist Mono. | [`.ttf`](dist/DegenMono-Regular.ttf) · [`.woff2`](dist/DegenMono-Regular.woff2) (37 KB) |
| **Degen Sans** | X, Discord, dashboards. Built on Geist, with digits that line up. | Regular [`.ttf`](dist/DegenSans-Regular.ttf) · [`.woff2`](dist/DegenSans-Regular.woff2) (43 KB), Bold [`.ttf`](dist/DegenSans-Bold.ttf) · [`.woff2`](dist/DegenSans-Bold.woff2) (44 KB) |

## What lights up

| | Examples | Stays plain |
| --- | --- | --- |
| Tickers | `$SOL` `$HYPE` `$AI16Z` | `$Apple` `foo$BAR` |
| Dollar amounts | `$182` `$1,250.50` `$3.4T` | `US$420` |
| Gains | `+$14,200` `+42.5%` `+12x` | `A+1` |
| Losses, with a hyphen or a real minus sign | `-$19,400` `(-98%)` `−12.5%` | `ERC-20` `real-time` `2026-12-23` |
| Addresses and hashes: `0x` and the first and last four bright, the middle dimmed | `0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045` | `0xdead` |
| 26 bad decisions, with a red squiggle | `100x` `leverage` `all in` `rug pull` `liquidated` `trust me bro` | `unleveraged` `2100x` |
| Greetings | `gm` `gn` `wagmi` `lfg` | `gmail` `sign` |

### Cope Mode (`ss01`)

Off until you ask for it. It draws what the phrase means, so lines get shorter or longer, and leaves the text alone: "building in silence" reads as **abandoned repo**, "in it for the tech" as **bagholder**, "healthy pullback" as **slow rug**, "community first" as **exit liquidity**, "strategic pivot" as **soft rug**, "taking profits" as **panic selling**, "soon" as **never**.

### Four palettes

`0` Terminal Dark · `1` Paper Tape (for light backgrounds) · `2` Bloomberg Amber · `3` Solana Neon

## Use it

### On a web page

```css
@font-face {
  font-family: "Degen Mono";
  src: url("DegenMono-Regular.woff2") format("woff2");
}

@font-palette-values --degen-light {
  font-family: "Degen Mono";
  base-palette: 1;
}

.degen {
  font-family: "Degen Mono", monospace;
  font-feature-settings: "calt" 1;        /* letter-spacing switches the colors off without this. Add "ss01" 1 for Cope Mode */
  font-palette: --degen-light;            /* leave out for the dark palette */
}
```

`override-colors` repaints single slots: 0 ticker, 1 gain, 2 loss, 3 address ends, 4 address middle, 5 squiggle, 6 greeting, 7 dollar amount, 8 cope. On a `<textarea>`, add `spellcheck="false"` so the browser's own squiggles stay out of the way.

### In an app

Install the `.ttf`, pick the font, and switch on ligatures. We checked the colors in browsers, not in these apps, and some draw them only in part:

- **Ghostty:** `font-family = Degen Mono`, `font-feature = +calt`. Plain letters on macOS, which doesn't read this kind of color font.
- **WezTerm:** `config.font = wezterm.font("Degen Mono")`, `config.harfbuzz_features = { "calt=1" }`. Squiggled words turn black, so they vanish on a dark background.
- **Windows Terminal:** `"font": { "face": "Degen Mono", "features": { "calt": 1 } }`. Squiggled words are always white, so use a dark color scheme.
- **iTerm2:** Settings, Profiles, Text: choose the font and turn on ligatures. We don't know yet if it draws the colors.
- **VS Code, Cursor:** `"editor.fontFamily": "'Degen Mono'"`, `"editor.fontLigatures": "'calt' 1"`

Apps without color fonts draw plain Geist letters.

## Where it falls short

- **Bright ends aren't proof.** Someone can grind out an address that matches yours at both ends. Check the whole thing before you send.
- **Line wraps.** Chrome and Safari shape each line on its own, so an address split across two lines loses its marks on the second.
- **Only `0x` addresses.** Solana's have no prefix to match on, so they stay plain.
- **Palettes need CSS.** Desktop apps get palette 0.

## How it works

About 40 OpenType `calt` rules run in order: addresses, gains and losses, tickers, dollar amounts, bad decisions, greetings. Each one swaps letters for colored twins, so a later rule can't touch what an earlier one matched. In Degen Sans every twin copies its letter's width and kerning. The [website](https://edeyow.github.io/degen-mono/) steps through it under "Under the Hood".

## Build

You need [uv](https://docs.astral.sh/uv/). `build.py` downloads Geist if it isn't there.

```bash
uv run --with fonttools --with brotli --with uharfbuzz python build.py
uv run --with fonttools --with brotli --with uharfbuzz python test_font.py
```

Words and phrases are plain lists at the top of [`build.py`](build.py).

## License

[SIL Open Font License 1.1](OFL.txt). Based on [Geist and Geist Mono](https://github.com/vercel/geist-font) by Vercel and basement.studio.
