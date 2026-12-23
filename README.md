# Degen Mono

**An OpenType color monospace font that syntax-highlights Crypto Twitter, trading/bot logs, terminals, and Web3 addresses in plain text — with zero JavaScript and zero ANSI escape codes.**

Built on [Geist Mono](https://vercel.com/font) (SIL OFL 1.1) using pure OpenType `GSUB` chaining contextual substitutions (`calt` + `ss01`), `COLRv0` layered color glyphs, and 4 switchable `CPAL` palettes. Every colored variant preserves the exact `600 / 1000 UPM` monospace advance width — zero layout shift, zero caret drift, works inside a plain `<textarea>`, `tail -f bot.log`, VS Code, Obsidian, or browser userstyles.

- **Live Crypto Terminal Playground:** [edeyow.github.io/degen-mono](https://edeyow.github.io/degen-mono/)
- **Chrome Extension (`Alt+Shift+D`):** [edeyow/degen-mono-extension](https://github.com/edeyow/degen-mono-extension) (X, Discord, Etherscan, Solscan)
- **Direct Downloads:** [DegenMono-Regular.woff2](dist/DegenMono-Regular.woff2) (`37 KB`) · [DegenMono-Regular.ttf](dist/DegenMono-Regular.ttf) (`111 KB`)

---

## Why It's Actually Useful

Most experimental smart fonts are pure gags. **Degen Mono** is designed so you can genuinely run it in a trading terminal, bot log tail, or block-explorer userstyle:

- **Catch `0x` address-poisoning attacks at a glance:** Any `0x` + 12+ hex string (`42`-char EVM addresses and `66`-char tx hashes) automatically highlights `0x` + the **first 4** and **last 4** hex chars while dimming the noisy middle — making lookalike spoofing pop immediately in plain text.
- **Colorize raw bot & perp logs with zero ANSI codes:** `+$14,200`, `+42.5%`, `-$19,400`, `(-98%)`, `$SOL`, `$HYPE`, `$182` light up natively during `tail -f bot.log`.
- **Instant red-squiggle risk radar:** Case-insensitive, word-bounded wavy red underlines appear under `100x`, `50x`, `20x`, `leverage`, `perps`, `all in`, `rugged`, `rugpull`, `liquidated`, `rekt`, `aping`, `aped`, `fomo`, `generational bottom`, `trust me bro`, `safu`, `nfa`, `ngmi`.
- **Zero false positives on normal dev text:** `ERC-20`, `real-time`, `2026-12-23`, `0xdead`, `gmail`, `sign`, `$Apple`, `sooner`, and trailing punctuation all stay clean and untouched.

---

## Complete Syntax & Token Reference

| Semantic Role | Examples | Negative Controls (Stay Plain) |
| --- | --- | --- |
| **Tickers (`.ticker`)** | `$SOL`, `$ETH`, `$BTC`, `$HYPE`, `$BONK`, `$PEPE`, `$USDC`, `$WIF`, `$AI16Z` | `$420`, `$Apple`, `foo$BAR` |
| **Unsigned USD (`.usd`)** | `$182`, `$420`, `$1,250.50`, `$2.4M`, `$69k` | `$SOL`, `+$14,200`, `-$19,400` |
| **Positive PnL (`.green`)** | `+$14,200`, `+42.5%`, `+12x`, `+2.5M` | `A+1`, trailing `,` / `.` |
| **Negative PnL (`.red`)** | `-$19,400`, `-98%`, `(-98%)`, `-99.9%` | `real-time`, `e-mail`, `ERC-20`, `2026-12-23`, `layer-2` |
| **Anti-Poisoning `0x` (`.addr_edge` / `.addr_mid`)** | `0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045` (`0xd8dA` bright, middle 32 dimmed, `6045` bright) | `0xdead`, `0x1234abcd`, `0x1234567890` |
| **Danger Squiggles (`.warn`)** | `1000x`, `125x`, `100x`, `50x`, `20x`, `leverage`, `leveraged`, `perps`, `all in`, `all-in`, `rugged`, `rugpull`, `rug pull`, `liquidated`, `liquidation`, `rekt`, `aping`, `aped`, `fomo`, `fomoed`, `fomoing`, `generational bottom`, `trust me bro`, `safu`, `nfa`, `ngmi` | `unleveraged`, `2100x`, `nfant`, `perps2`, `reckless` |
| **CT Greetings (`.gold`)** | `gm`, `gn`, `wagmi`, `lfg` | `gmail`, `gmt`, `bgm`, `sign`, `png`, `gnu` |
| **CT Cope Mode (`ss01`, `.cope`)** | Opt-in inline OpenType translations (see below) | `sooner`, `monsoon`, `soonish` |

### Opt-In CT Cope Mode (`ss01=1`)

Disabled by default so Degen Mono stays clean for daily dev/trading use. Enable `font-feature-settings: "calt" 1, "ss01" 1` to activate inline CT cope translations (case-insensitive, word-bounded):

- `"in it for the tech"` → **`bagholder`**
- `"community first"` → **`exit liquidity`**
- `"strategic pivot"` → **`soft rug`**
- `"soon"` → **`never`**
- `"healthy pullback"` → **`slow rug`**
- `"taking profits"` → **`panic selling`**
- `"building in silence"` → **`abandoned repo`**

---

## Real-World Installation & Setup Guides

### 1. Web & CSS (with Custom Palette Overrides)

```css
@font-face {
  font-family: "Degen Mono";
  src: url("./DegenMono-Regular.woff2") format("woff2"),
       url("./DegenMono-Regular.ttf") format("truetype");
  font-weight: 400;
  font-style: normal;
  font-display: swap;
}

/* 4 built-in CPAL palettes: 0=dark, 1=light, 2=bloomberg, 3=solana */
@font-palette-values --degen-dark      { font-family: "Degen Mono"; base-palette: 0; }
@font-palette-values --degen-light     { font-family: "Degen Mono"; base-palette: 1; }
@font-palette-values --degen-bloomberg { font-family: "Degen Mono"; base-palette: 2; }
@font-palette-values --degen-solana    { font-family: "Degen Mono"; base-palette: 3; }

/* Or override individual CPAL color slots directly in CSS (0=ticker, 1=green, 2=red,
   3=addr_edge, 4=addr_mid, 5=warn_squiggle, 6=gold, 7=usd, 8=cope) */
@font-palette-values --degen-custom {
  font-family: "Degen Mono";
  base-palette: 0;
  override-colors: 0 #f59e0b, 3 #38bdf8, 4 #334155;
}

.terminal {
  font-family: "Degen Mono", monospace;
  font-palette: --degen-dark;
  font-variant-ligatures: contextual;
  font-feature-settings: "calt" 1, "ss01" 0; /* set ss01 to 1 for CT Cope Mode */
}
```

> **Tip for `<textarea>`:** add `spellcheck="false"` so browser native spellcheck underlines don't collide with Degen Mono's OpenType red wavy squiggles.

### 2. Terminals & Bot Logs (`tail -f bot.log`)

Install `dist/DegenMono-Regular.ttf` on your OS, then point any HarfBuzz/CoreText/DirectWrite terminal with `COLRv0` support at `"Degen Mono"`:

- **Ghostty** (`~/.config/ghostty/config`):
  ```ini
  font-family = Degen Mono
  font-feature = calt
  # Optional: font-feature = ss01
  ```
- **WezTerm** (`~/.wezterm.lua`):
  ```lua
  config.font = wezterm.font("Degen Mono")
  config.harfbuzz_features = { "calt=1", "ss01=0" }
  ```
- **Windows Terminal** (`settings.json` profile):
  ```json
  {
    "font": {
      "face": "Degen Mono",
      "features": { "calt": 1, "ss01": 0 }
    }
  }
  ```
- **iTerm2 (macOS):** Profiles → Text → Font → select `Degen Mono` and enable **Use ligatures**.

### 3. VS Code, Cursor & Obsidian

- **VS Code / Cursor** (`settings.json`):
  ```json
  {
    "editor.fontFamily": "'Degen Mono', 'Geist Mono', monospace",
    "editor.fontLigatures": "'calt' 1, 'ss01' 0",
    "terminal.integrated.fontFamily": "'Degen Mono'"
  }
  ```
- **Obsidian:** Settings → Appearance → Monospace font → `Degen Mono` (or add a CSS snippet enabling `font-feature-settings: "calt" 1` inside code blocks and inline code).

### 4. Browser Userstyle (Stylus / Arc Boost) for X, Discord & Block Explorers

```css
/* Apply to x.com, discord.com, etherscan.io, solscan.io via Stylus or Arc Boost */
@font-palette-values --degen-web {
  font-family: "Degen Mono";
  base-palette: 0;
}

code, pre, [data-testid="tweetText"], [class*="messageContent"], .hash-tag {
  font-family: "Degen Mono", monospace !important;
  font-palette: --degen-web !important;
  font-variant-ligatures: contextual !important;
  font-feature-settings: "calt" 1, "ss01" 0 !important;
}
```

---

## How It Works Under the Hood

1. **Multi-Pass `GSUB calt` State Machine:**
   - Lookups run in strict priority order: `ss01` (when enabled) → `0x` addresses → signed `+`/`-` PnL → `$TICKERS` → unsigned `$USD` → danger words → gold greetings.
   - Each phase swaps plain base glyphs into role-suffixed variants (`.ticker`, `.green`, `.red`, `.addr_edge`, `.addr_mid`, `.warn`, `.gold`, `.usd`, `.cope`), so downstream rules never collide with earlier matches.
   - Forward propagation works left-to-right in a single contextual lookup (`Backtrack: [@ROLE_TICKER], Input: [@UPPER @DIGIT]' -> to_ticker`), updating the HarfBuzz glyph buffer in-place across arbitrarily long tokens.
2. **The 3-Lookup Anti-Poisoning `0x` Trick:**
   - `addr_start`: matches word-bounded `0x` + 4 hex chars with an **8-hex lookahead** (requiring 12+ hex chars total so `0xdead` stays plain), swapping `0x` + first 4 hex chars to `.addr_edge`.
   - `addr_mid_propagate`: propagates left-to-right across every remaining `[0-9a-fA-F]` character, turning the entire tail into dimmed `.addr_mid` glyphs (works for both 42-char addresses and 66-char tx hashes).
   - `addr_tail_edge`: uses a negative 4-glyph lookahead (`ignore sub @ROLE_ADDR_MID' @ROLE_ADDR_MID @ROLE_ADDR_MID @ROLE_ADDR_MID @ROLE_ADDR_MID;`) to match **only the final 4** `.addr_mid` glyphs and flip them back to bright `.addr_edge`.
3. **Seamless Sine-Wave `COLRv0` Squiggles (`_squiggle`):**
   - A procedurally generated TrueType contour containing **2 exact sine-wave cycles** across the `600`-unit advance width (`[-2, 602]` overlap eliminates subpixel gaps between adjacent characters).
   - Each `.warn` glyph layers `(_squiggle, COLOR_WARN_SQUIGGLE)` beneath `(base_glyph, 0xFFFF)` — `0xFFFF` inherits the active CSS foreground `color` on any light or dark surface, while `space.warn` draws `_squiggle` continuously across multi-word phrases (`all in`, `trust me bro`, `generational bottom`).
4. **4-Palette `CPAL` Table:**
   - Ships with 4 curated palettes (`0`: Dark Terminal, `1`: Crisp Paper, `2`: Bloomberg Terminal, `3`: Solana Neon) selectable natively via CSS `@font-palette-values` with zero runtime overhead.

### Honest Real-World Caveats

- **Visual-only (zero DOM/clipboard mutation):** Copying text from a `<textarea>` or terminal always copies the exact underlying plain text — including when `ss01` CT Cope Mode is active (`"soon"` renders as `never`, copies as `soon`, and Cope Mode does change line length even though `calt` alone has zero layout shift).
- **Hard line wraps break contextual runs:** OpenType shaping operates per visual line. If an EVM `0x...` address or multi-word danger phrase wraps mid-string, each line shapes independently.
- **Monochrome fallback:** Apps without `COLRv0` support (older PDF viewers, legacy terminals) fall back cleanly to monochrome Geist Mono composite outlines — readable, with zero broken boxes, just without colors or squiggles.
- **Terminal & `font-palette` support varies by renderer:** Every rule and all 4 CPAL palettes are verified in Chrome and Firefox; Safari/older engines and desktop apps fall back to Palette 0 (`dark`), and FreeType-based renderers that don't pass a foreground color for `0xFFFF` may draw `.warn` letters in fixed black/white.
- **Only `0x` EVM addresses (not Solana base58):** Base58 addresses lack an unambiguous prefix like `0x`, so they remain plain.
- **Address dimming is a visual aid, not verification:** Prefix-only or suffix-only spoofs jump out immediately, but vanity-ground fakes matching both ends still require checking the middle or verifying on a hardware wallet.

---

## Build & Verify From Source

`build.py` is fully self-contained (reads `../_base-fonts/GeistMono-Variable.ttf` if present, otherwise auto-downloads `GeistMono[wght].ttf` and `OFL.txt` from Google Fonts):

```bash
# Build dist/DegenMono-Regular.ttf, dist/DegenMono-Regular.woff2, and docs/ copies
uv run --with fonttools --with brotli --with uharfbuzz python build.py

# Run HarfBuzz (uharfbuzz) shaping & negative-control test suite
uv run --with fonttools --with brotli --with uharfbuzz python test_font.py
```

---

## License

Degen Mono is licensed under the **SIL Open Font License, Version 1.1** ([OFL.txt](OFL.txt)).
Based on [Geist Mono](https://github.com/vercel/geist-font) by Vercel / Basement.studio.
