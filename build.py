#!/usr/bin/env python3
"""
Build script for Degen Mono — an OpenType color monospace font (GSUB calt/ss01 + COLRv0 + CPAL)
that automatically syntax-highlights crypto tickers, PnL figures, EVM 0x addresses (with
anti-poisoning head/tail highlighting and dimmed middle), red squiggle warnings on degen
danger words, golden CT greetings, and optional CT Cope Mode translations (ss01).

Usage:
    uv run --with fonttools --with brotli --with uharfbuzz python build.py
"""

from __future__ import annotations

import math
import shutil
import urllib.request
from pathlib import Path

from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent, GlyphCoordinates
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent
BASE_FONT_LOCAL = ROOT.parent / "_base-fonts" / "GeistMono-Variable.ttf"
BASE_OFL_LOCAL = ROOT.parent / "_base-fonts" / "GeistMono-OFL.txt"
BASE_FONT_CACHE = ROOT / ".cache" / "GeistMono-Variable.ttf"
BASE_OFL_CACHE = ROOT / ".cache" / "GeistMono-OFL.txt"

BASE_FONT_URL = (
    "https://raw.githubusercontent.com/google/fonts/main/ofl/geistmono/"
    "GeistMono%5Bwght%5D.ttf"
)
BASE_OFL_URL = (
    "https://raw.githubusercontent.com/google/fonts/main/ofl/geistmono/OFL.txt"
)

DIST_DIR = ROOT / "dist"
DOCS_DIR = ROOT / "docs"
ADVANCE_WIDTH = 600  # Exact Geist Mono advance width (UPM=1000)

# ---------------------------------------------------------------------------
# CPAL Palette Color Slots (indices 0..8; 0xFFFF = CSS foreground color)
# ---------------------------------------------------------------------------
COLOR_TICKER = 0       # $SOL, $ETH, $HYPE, $BTC, ...
COLOR_GREEN = 1        # +$14,200, +42.5%, +12x
COLOR_RED = 2          # -$19,400, -98%, -87%
COLOR_ADDR_EDGE = 3    # 0xd8dA ... 6045 (first 4 & last 4 hex chars)
COLOR_ADDR_MID = 4     # dimmed middle hex chars of EVM addresses
COLOR_WARN_SQUIGGLE = 5  # red wavy squiggle under degen danger words
COLOR_GOLD = 6         # gm, gn, wagmi, lfg
COLOR_USD = 7          # unsigned $182, $420, $1,250.50, $2.4M
COLOR_COPE = 8         # ss01 CT Cope Mode translations
COLOR_FOREGROUND = 0xFFFF


def hex_rgba(hex_color: str) -> tuple[float, float, float, float]:
    h = hex_color.lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    a = int(h[6:8], 16) / 255.0 if len(h) == 8 else 1.0
    return (r, g, b, a)


# Four switchable CPAL palettes (select via CSS @font-palette-values base-palette: 0..3)
PALETTES_HEX: list[tuple[str, list[str]]] = [
    (
        "dark",  # Palette 0: Dark Terminal (default)
        [
            "#38BDF8",  # 0: TICKER (electric cyan)
            "#22E584",  # 1: GREEN (profit green)
            "#FF4D6A",  # 2: RED (loss crimson)
            "#C084FC",  # 3: ADDR_EDGE (electric violet)
            "#475569",  # 4: ADDR_MID (dimmed slate)
            "#FF3B30",  # 5: WARN_SQUIGGLE (spellcheck danger red)
            "#FBBF24",  # 6: GOLD (warm golden amber)
            "#6EE7B7",  # 7: USD (soft mint cash)
            "#F472B6",  # 8: COPE (sarcastic hot pink)
        ],
    ),
    (
        "light",  # Palette 1: Crisp Paper
        [
            "#0284C7",  # 0: TICKER (deep cerulean)
            "#059669",  # 1: GREEN (emerald)
            "#DC2626",  # 2: RED (crimson)
            "#7C3AED",  # 3: ADDR_EDGE (deep violet)
            "#B8C0CC",  # 4: ADDR_MID (dimmed silver)
            "#EF4444",  # 5: WARN_SQUIGGLE (spellcheck red)
            "#D97706",  # 6: GOLD (burnished amber)
            "#0F766E",  # 7: USD (deep teal)
            "#DB2777",  # 8: COPE (deep magenta)
        ],
    ),
    (
        "bloomberg",  # Palette 2: Bloomberg Terminal
        [
            "#FF9900",  # 0: TICKER (Bloomberg amber-orange)
            "#00D26A",  # 1: GREEN (phosphor green)
            "#FF3333",  # 2: RED (terminal alert red)
            "#FFD166",  # 3: ADDR_EDGE (bright amber-yellow)
            "#5C4A2A",  # 4: ADDR_MID (dimmed bronze)
            "#FF2A2A",  # 5: WARN_SQUIGGLE (high-alert red)
            "#FFE066",  # 6: GOLD (bright gold)
            "#4CC9F0",  # 7: USD (Bloomberg data cyan)
            "#FF66B2",  # 8: COPE (terminal magenta)
        ],
    ),
    (
        "solana",  # Palette 3: Solana Neon
        [
            "#14F195",  # 0: TICKER (Solana neon mint)
            "#00FFA3",  # 1: GREEN (hyper-mint)
            "#FF3366",  # 2: RED (cyberpunk rose-red)
            "#B87AFF",  # 3: ADDR_EDGE (Solana neon purple)
            "#433659",  # 4: ADDR_MID (dimmed plum)
            "#FF2E5B",  # 5: WARN_SQUIGGLE (neon crimson)
            "#FFD60A",  # 6: GOLD (electric gold)
            "#00E5FF",  # 7: USD (cyber cyan)
            "#FF4FD8",  # 8: COPE (vaporwave pink)
        ],
    ),
]

# ---------------------------------------------------------------------------
# Trigger Word & Phrase Dictionaries
# ---------------------------------------------------------------------------
# Sorted longest-first so multi-word and longer inflected forms match cleanly.
DANGER_WORDS: list[str] = [
    "generational bottom",
    "trust me bro",
    "liquidation",
    "liquidated",
    "leveraged",
    "leverage",
    "rug pull",
    "rugpull",
    "fomoing",
    "rugged",
    "fomoed",
    "all in",
    "all-in",
    "aping",
    "perps",
    "1000x",
    "125x",
    "100x",
    "aped",
    "fomo",
    "rekt",
    "safu",
    "ngmi",
    "50x",
    "20x",
    "nfa",
]

GOLD_WORDS: list[str] = [
    "wagmi",
    "lfg",
    "gm",
    "gn",
]

# ss01 CT Cope Mode: (id, source phrase case-insensitive, replacement phrase)
COPE_PHRASES: list[tuple[str, str, str]] = [
    ("building", "building in silence", "abandoned repo"),
    ("tech", "in it for the tech", "bagholder"),
    ("pullback", "healthy pullback", "slow rug"),
    ("comm", "community first", "exit liquidity"),
    ("pivot", "strategic pivot", "soft rug"),
    ("profits", "taking profits", "panic selling"),
    ("soon", "soon", "never"),
]


def ensure_base_assets() -> tuple[Path, Path]:
    """Locate local _base-fonts assets or download from Google Fonts GitHub raw."""
    if BASE_FONT_LOCAL.exists():
        font_path = BASE_FONT_LOCAL
    else:
        BASE_FONT_CACHE.parent.mkdir(parents=True, exist_ok=True)
        if not BASE_FONT_CACHE.exists():
            print(f"Downloading base font from {BASE_FONT_URL} ...")
            urllib.request.urlretrieve(BASE_FONT_URL, BASE_FONT_CACHE)
        font_path = BASE_FONT_CACHE

    if BASE_OFL_LOCAL.exists():
        ofl_path = BASE_OFL_LOCAL
    else:
        BASE_OFL_CACHE.parent.mkdir(parents=True, exist_ok=True)
        if not BASE_OFL_CACHE.exists():
            print(f"Downloading OFL license from {BASE_OFL_URL} ...")
            urllib.request.urlretrieve(BASE_OFL_URL, BASE_OFL_CACHE)
        ofl_path = BASE_OFL_CACHE

    return font_path, ofl_path


def make_squiggle_glyph(
    width: int = ADVANCE_WIDTH,
    cycles: int = 2,
    y_center: float = -200.0,
    amplitude: float = 36.0,
    half_thickness: float = 22.0,
    samples: int = 48,
    overlap: float = 2.0,
) -> Glyph:
    """
    Create a TrueType contour glyph containing an exact integer-cycle sine wave
    ribbon spanning [-overlap, width + overlap] for completely seamless tiling
    across consecutive characters with zero subpixel hairline gaps.
    """
    omega = 2.0 * math.pi * cycles / float(width)
    top_pts: list[tuple[int, int]] = []
    bot_pts: list[tuple[int, int]] = []

    x_start = -overlap
    x_end = float(width) + overlap

    for i in range(samples + 1):
        t = i / samples
        x = x_start + t * (x_end - x_start)
        y = y_center + amplitude * math.sin(omega * x)
        dy_dx = amplitude * omega * math.cos(omega * x)
        # Unit normal pointing "upward" (perpendicular to tangent (1, dy_dx))
        inv_len = 1.0 / math.hypot(1.0, dy_dx)
        nx = -dy_dx * inv_len
        ny = 1.0 * inv_len

        top_pts.append((round(x + nx * half_thickness), round(y + ny * half_thickness)))
        bot_pts.append((round(x - nx * half_thickness), round(y - ny * half_thickness)))

    # TrueType outer contours use clockwise winding: top left->right, bottom right->left
    pts = top_pts + list(reversed(bot_pts))

    g = Glyph()
    g.numberOfContours = 1
    g.coordinates = GlyphCoordinates(pts)
    g.flags = bytearray([1] * len(pts))  # all on-curve points
    g.endPtsOfContours = [len(pts) - 1]
    g.program = newTable("prep").program if False else __import__(
        "fontTools.ttLib.tables.ttProgram", fromlist=["Program"]
    ).Program()
    g.program.fromBytecode(b"")
    g.recalcBounds(None)
    return g


def make_component_glyph(base_name: str, glyf_table) -> Glyph:
    """
    Create a lightweight monochrome-fallback composite glyph referencing base_name
    at (0, 0), or an empty glyph if base_name is empty (e.g. space).
    """
    base_g = glyf_table[base_name]
    g = Glyph()
    if base_g.numberOfContours == 0:
        g.numberOfContours = 0
        return g

    comp = GlyphComponent()
    comp.glyphName = base_name
    comp.x = 0
    comp.y = 0
    comp.flags = 0x0002 | 0x0004  # ARGS_ARE_XY_VALUES | ROUND_XY_TO_GRID
    g.numberOfContours = -1
    g.components = [comp]
    g.recalcBounds(glyf_table)
    return g


def make_empty_glyph() -> Glyph:
    g = Glyph()
    g.numberOfContours = 0
    return g


def update_name_table(font: TTFont) -> None:
    """Set clean Degen Mono identity metadata while preserving SIL OFL attribution."""
    name_table = font["name"]
    # Remove stale Geist Mono stylistic/axis names (IDs 16, 17, 25, >= 256)
    name_table.names = [
        rec
        for rec in name_table.names
        if rec.nameID < 256 and rec.nameID not in (16, 17, 25)
    ]

    entries = {
        0: (
            "Copyright 2024 The Geist Project Authors; "
            "Degen Mono modifications Copyright 2026 edeyow (SIL OFL 1.1)"
        ),
        1: "Degen Mono",
        2: "Regular",
        3: "1.000;DEGN;DegenMono-Regular",
        4: "Degen Mono Regular",
        5: "Version 1.000",
        6: "DegenMono-Regular",
        8: "edeyow (based on Geist Mono by Vercel / Basement.studio)",
        9: "edeyow",
        11: "https://github.com/edeyow/degen-mono",
        12: "https://github.com/edeyow/degen-mono",
        13: (
            "This Font Software is licensed under the SIL Open Font License, "
            "Version 1.1. This license is available with a FAQ at: "
            "https://openfontlicense.org"
        ),
        14: "https://openfontlicense.org",
    }
    for name_id, value in entries.items():
        name_table.setName(value, name_id, 3, 1, 0x409)
        name_table.setName(value, name_id, 1, 0, 0)


def char_to_glyph(cmap: dict[int, str], ch: str) -> str:
    return cmap[ord(ch)]


def build_feature_code(cmap: dict[int, str], role_glyphs: dict[str, list[str]]) -> str:
    """Generate the complete OpenType GSUB feature code (ss01 + calt)."""
    lines: list[str] = []
    lines.append("languagesystem DFLT dflt;")
    lines.append("languagesystem latn dflt;")
    lines.append("")

    # Base glyph lists
    upper = [char_to_glyph(cmap, c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"]
    lower = [char_to_glyph(cmap, c) for c in "abcdefghijklmnopqrstuvwxyz"]
    digits = [char_to_glyph(cmap, c) for c in "0123456789"]
    hex_chars = [char_to_glyph(cmap, c) for c in "0123456789ABCDEFabcdef"]

    lines.append(f"@UPPER = [{' '.join(upper)}];")
    lines.append(f"@LOWER = [{' '.join(lower)}];")
    lines.append("@ALPHA = [@UPPER @LOWER];")
    lines.append(f"@DIGIT = [{' '.join(digits)}];")
    lines.append(f"@HEX = [{' '.join(hex_chars)}];")
    lines.append("@WORD = [@ALPHA @DIGIT underscore];")
    lines.append("")

    # Case-insensitive single-letter classes @c_a .. @c_z
    for ch in "abcdefghijklmnopqrstuvwxyz":
        lines.append(f"@c_{ch} = [{ch} {ch.upper()}];")
    lines.append("")

    # Role classes
    for role, base_list in role_glyphs.items():
        if not base_list:
            continue
        suffixed = [f"{g}.{role}" for g in base_list]
        lines.append(f"@BASE_{role.upper()} = [{' '.join(base_list)}];")
        lines.append(f"@ROLE_{role.upper()} = [{' '.join(suffixed)}];")
    lines.append("")

    # Convenience combined classes for propagation
    lines.append("@ADDR_ANY = [@ROLE_ADDR_EDGE @ROLE_ADDR_MID];")
    lines.append("@PNL_UNIT = [percent x X k K m M b B];")
    lines.append("@PNL_PROP_PLAIN = [@DIGIT @PNL_UNIT];")
    lines.append("@USD_UNIT = [k K m M b B];")
    lines.append("@USD_PROP_PLAIN = [@DIGIT @USD_UNIT];")
    lines.append("@TICKER_PROP_PLAIN = [@UPPER @DIGIT];")
    lines.append("")

    # ------------------------------------------------------------------
    # Helper single-substitution lookups (referenced by contextual rules)
    # ------------------------------------------------------------------
    def emit_single_sub(name: str, pairs: list[tuple[str, str]]) -> None:
        lines.append(f"lookup {name} {{")
        for src, dst in pairs:
            lines.append(f"  sub {src} by {dst};")
        lines.append(f"}} {name};")
        lines.append("")

    for role, base_list in role_glyphs.items():
        if role in ("cope", "cope_lc"):
            continue
        emit_single_sub(f"to_{role}", [(g, f"{g}.{role}") for g in base_list])

    # Mid -> Edge transition for last 4 hex chars of 0x addresses
    emit_single_sub(
        "mid_to_edge",
        [(f"{g}.addr_mid", f"{g}.addr_edge") for g in role_glyphs["addr_mid"]],
    )

    # Case-folding helper for ss01 CT Cope Mode (maps both a and A -> a.cope_lc, space -> space.cope_lc)
    cope_lc_pairs: list[tuple[str, str]] = []
    for ch in "abcdefghijklmnopqrstuvwxyz":
        cope_lc_pairs.append((ch, f"{ch}.cope_lc"))
        cope_lc_pairs.append((ch.upper(), f"{ch}.cope_lc"))
    cope_lc_pairs.append(("space", "space.cope_lc"))
    emit_single_sub("to_cope_lc", cope_lc_pairs)

    # ------------------------------------------------------------------
    # Helper to format a case-insensitive token sequence for word matching
    # ------------------------------------------------------------------
    def token_expr(ch: str) -> str:
        if "a" <= ch.lower() <= "z":
            return f"@c_{ch.lower()}"
        return char_to_glyph(cmap, ch)

    # ------------------------------------------------------------------
    # ss01 Lookups — CT Cope Mode (opt-in phrase translator)
    # ------------------------------------------------------------------
    cope_tag_lookups: list[str] = []
    for cid, src_phrase, _ in COPE_PHRASES:
        lk = f"cope_tag_{cid}"
        cope_tag_lookups.append(lk)
        toks = [token_expr(ch) for ch in src_phrase]
        marked_first = f"{toks[0]}' " + " ".join(toks[1:]) if len(toks) > 1 else f"{toks[0]}'"
        sub_body = " ".join(f"{t}' lookup to_cope_lc" for t in toks)
        lines.append(f"lookup {lk} {{")
        lines.append(f"  ignore sub @WORD {marked_first};")
        lines.append(f"  ignore sub {marked_first} @WORD;")
        lines.append(f"  sub {sub_body};")
        lines.append(f"}} {lk};")
        lines.append("")

    # Ligature collapse: normalized .cope_lc sequence -> _cope_<cid>
    lines.append("lookup cope_lig {")
    for cid, src_phrase, _ in COPE_PHRASES:
        seq = " ".join(
            "space.cope_lc" if ch == " " else f"{ch.lower()}.cope_lc"
            for ch in src_phrase
        )
        lines.append(f"  sub {seq} by _cope_{cid};")
    lines.append("} cope_lig;")
    lines.append("")

    # Multiple substitution: _cope_<cid> -> colored .cope monospace letters
    lines.append("lookup cope_expand {")
    for cid, _, dst_phrase in COPE_PHRASES:
        out_seq = " ".join(
            "space" if ch == " " else f"{ch.lower()}.cope"
            for ch in dst_phrase
        )
        lines.append(f"  sub _cope_{cid} by {out_seq};")
    lines.append("} cope_expand;")
    lines.append("")

    # ------------------------------------------------------------------
    # calt Lookups — Priority Order
    # 1. EVM 0x... addresses (12+ hex chars: head 0x+4 bright, mid dim, tail 4 bright)
    # 2. Signed PnL (+$14,200, +42.5%, +12x -> green; -$19,400, -98% -> red)
    # 3. Tickers ($SOL, $ETH, $HYPE, ... -> ticker)
    # 4. Unsigned USD amounts ($182, $420, $1,250.50 -> usd)
    # 5. Danger words (100x, leverage, liquidated, ... -> warn red squiggle)
    # 6. Gold CT greetings (gm, gn, wagmi, lfg -> gold)
    # ------------------------------------------------------------------

    # 1. EVM Addresses
    lines.append("lookup addr_start {")
    lines.append("  ignore sub @WORD zero' x;")
    lines.append(
        "  sub zero' lookup to_addr_edge "
        "x' lookup to_addr_edge "
        "@HEX' lookup to_addr_edge "
        "@HEX' lookup to_addr_edge "
        "@HEX' lookup to_addr_edge "
        "@HEX' lookup to_addr_edge "
        "@HEX @HEX @HEX @HEX @HEX @HEX @HEX @HEX;"
    )
    lines.append("} addr_start;")
    lines.append("")

    lines.append("lookup addr_mid_propagate {")
    lines.append("  sub @ADDR_ANY @HEX' lookup to_addr_mid;")
    lines.append("} addr_mid_propagate;")
    lines.append("")

    lines.append("lookup addr_tail_edge {")
    lines.append("  ignore sub @ROLE_ADDR_MID' @ROLE_ADDR_MID @ROLE_ADDR_MID @ROLE_ADDR_MID @ROLE_ADDR_MID;")
    lines.append(
        "  sub @ROLE_ADDR_MID' lookup mid_to_edge "
        "@ROLE_ADDR_MID' lookup mid_to_edge "
        "@ROLE_ADDR_MID' lookup mid_to_edge "
        "@ROLE_ADDR_MID' lookup mid_to_edge;"
    )
    lines.append("} addr_tail_edge;")
    lines.append("")

    # 2. Signed PnL (Green & Red)
    lines.append("lookup pnl_green_start {")
    lines.append("  ignore sub @WORD plus';")
    lines.append("  sub plus' lookup to_green dollar' lookup to_green @DIGIT;")
    lines.append("  sub plus' lookup to_green @DIGIT;")
    lines.append("} pnl_green_start;")
    lines.append("")

    lines.append("lookup pnl_green_propagate {")
    lines.append("  ignore sub @ROLE_GREEN [x X k K m M b B]' @ALPHA;")
    lines.append("  sub @ROLE_GREEN @PNL_PROP_PLAIN' lookup to_green;")
    lines.append("  sub @ROLE_GREEN [period comma]' lookup to_green @DIGIT;")
    lines.append("} pnl_green_propagate;")
    lines.append("")

    lines.append("lookup pnl_red_start {")
    lines.append("  ignore sub @WORD hyphen';")
    lines.append("  sub hyphen' lookup to_red dollar' lookup to_red @DIGIT;")
    lines.append("  sub hyphen' lookup to_red @DIGIT;")
    lines.append("} pnl_red_start;")
    lines.append("")

    lines.append("lookup pnl_red_propagate {")
    lines.append("  ignore sub @ROLE_RED [x X k K m M b B]' @ALPHA;")
    lines.append("  sub @ROLE_RED @PNL_PROP_PLAIN' lookup to_red;")
    lines.append("  sub @ROLE_RED [period comma]' lookup to_red @DIGIT;")
    lines.append("} pnl_red_propagate;")
    lines.append("")

    # 3. Crypto Tickers ($SOL, $ETH, $HYPE, $AI16Z, etc.)
    lines.append("lookup ticker_start {")
    lines.append("  ignore sub @WORD dollar' @UPPER;")
    lines.append("  ignore sub dollar' @UPPER @LOWER;")
    lines.append("  sub dollar' lookup to_ticker @UPPER' lookup to_ticker;")
    lines.append("} ticker_start;")
    lines.append("")

    lines.append("lookup ticker_propagate {")
    lines.append("  sub @ROLE_TICKER @TICKER_PROP_PLAIN' lookup to_ticker;")
    lines.append("} ticker_propagate;")
    lines.append("")

    # 4. Unsigned USD Amounts ($182, $420, $1,250.50, $2.4M)
    lines.append("lookup usd_start {")
    lines.append("  ignore sub @WORD dollar' @DIGIT;")
    lines.append("  sub dollar' lookup to_usd @DIGIT' lookup to_usd;")
    lines.append("} usd_start;")
    lines.append("")

    lines.append("lookup usd_propagate {")
    lines.append("  ignore sub @ROLE_USD @USD_UNIT' @ALPHA;")
    lines.append("  sub @ROLE_USD @USD_PROP_PLAIN' lookup to_usd;")
    lines.append("  sub @ROLE_USD [period comma]' lookup to_usd @DIGIT;")
    lines.append("} usd_propagate;")
    lines.append("")

    # 5. Degen Danger Words (Red Wavy Squiggle)
    warn_lookups: list[str] = []
    for idx, phrase in enumerate(DANGER_WORDS):
        slug = "".join(c if c.isalnum() else "_" for c in phrase.lower())
        lk = f"warn_{idx:02d}_{slug}"
        warn_lookups.append(lk)
        toks = [token_expr(ch) for ch in phrase]
        marked_first = f"{toks[0]}' " + " ".join(toks[1:]) if len(toks) > 1 else f"{toks[0]}'"
        sub_body = " ".join(f"{t}' lookup to_warn" for t in toks)
        lines.append(f"lookup {lk} {{")
        lines.append(f"  ignore sub @WORD {marked_first};")
        lines.append(f"  ignore sub {marked_first} @WORD;")
        lines.append(f"  sub {sub_body};")
        lines.append(f"}} {lk};")
        lines.append("")

    # 6. Gold CT Greetings (gm, gn, wagmi, lfg)
    gold_lookups: list[str] = []
    for idx, word in enumerate(GOLD_WORDS):
        lk = f"gold_{idx:02d}_{word.lower()}"
        gold_lookups.append(lk)
        toks = [token_expr(ch) for ch in word]
        marked_first = f"{toks[0]}' " + " ".join(toks[1:]) if len(toks) > 1 else f"{toks[0]}'"
        sub_body = " ".join(f"{t}' lookup to_gold" for t in toks)
        lines.append(f"lookup {lk} {{")
        lines.append(f"  ignore sub @WORD {marked_first};")
        lines.append(f"  ignore sub {marked_first} @WORD;")
        lines.append(f"  sub {sub_body};")
        lines.append(f"}} {lk};")
        lines.append("")

    # ------------------------------------------------------------------
    # Feature Definitions
    # ------------------------------------------------------------------
    lines.append("feature ss01 {")
    lines.append("  featureNames {")
    lines.append('    name "CT Cope Mode";')
    lines.append("  };")
    for lk in cope_tag_lookups:
        lines.append(f"  lookup {lk};")
    lines.append("  lookup cope_lig;")
    lines.append("  lookup cope_expand;")
    lines.append("} ss01;")
    lines.append("")

    lines.append("feature calt {")
    lines.append("  lookup addr_start;")
    lines.append("  lookup addr_mid_propagate;")
    lines.append("  lookup addr_tail_edge;")
    lines.append("  lookup pnl_green_start;")
    lines.append("  lookup pnl_green_propagate;")
    lines.append("  lookup pnl_red_start;")
    lines.append("  lookup pnl_red_propagate;")
    lines.append("  lookup ticker_start;")
    lines.append("  lookup ticker_propagate;")
    lines.append("  lookup usd_start;")
    lines.append("  lookup usd_propagate;")
    for lk in warn_lookups:
        lines.append(f"  lookup {lk};")
    for lk in gold_lookups:
        lines.append(f"  lookup {lk};")
    lines.append("} calt;")
    lines.append("")

    return "\n".join(lines)


def build() -> None:
    base_font_path, base_ofl_path = ensure_base_assets()
    print(f"Loading base font: {base_font_path}")
    font = TTFont(str(base_font_path))

    # 1. Instantiate static Regular (wght=400)
    print("Instantiating static Regular (wght=400) ...")
    font = instantiateVariableFont(font, {"wght": 400})

    # Clean out STAT table if present (single static weight font)
    if "STAT" in font:
        del font["STAT"]

    cmap = font.getBestCmap()
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    glyph_order = list(font.getGlyphOrder())

    # Verify monospace width
    assert hmtx["A"][0] == ADVANCE_WIDTH, f"Expected width {ADVANCE_WIDTH}, got {hmtx['A'][0]}"

    # 2. Define which base glyphs receive each semantic role
    upper = [char_to_glyph(cmap, c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"]
    lower = [char_to_glyph(cmap, c) for c in "abcdefghijklmnopqrstuvwxyz"]
    digits = [char_to_glyph(cmap, c) for c in "0123456789"]
    hex_chars = [char_to_glyph(cmap, c) for c in "0123456789ABCDEFabcdef"]

    pnl_common = (
        ["dollar"]
        + digits
        + [char_to_glyph(cmap, c) for c in ".,%xXkKmMbB"]
    )
    usd_chars = (
        ["dollar"]
        + digits
        + [char_to_glyph(cmap, c) for c in ".,kKmMbB"]
    )

    role_glyphs: dict[str, list[str]] = {
        "ticker": ["dollar"] + upper + digits,
        "green": ["plus"] + pnl_common,
        "red": ["hyphen"] + pnl_common,
        "addr_edge": ["x"] + hex_chars,
        "addr_mid": list(hex_chars),
        "warn": upper + lower + digits + ["space", "hyphen"],
        "gold": upper + lower,
        "usd": usd_chars,
        "cope": list(lower),
        "cope_lc": list(lower) + ["space"],
    }

    role_color_index: dict[str, int] = {
        "ticker": COLOR_TICKER,
        "green": COLOR_GREEN,
        "red": COLOR_RED,
        "addr_edge": COLOR_ADDR_EDGE,
        "addr_mid": COLOR_ADDR_MID,
        "gold": COLOR_GOLD,
        "usd": COLOR_USD,
        "cope": COLOR_COPE,
    }

    # 3. Add the seamless sine-wave red squiggle glyph
    squiggle_name = "_squiggle"
    glyf[squiggle_name] = make_squiggle_glyph()
    hmtx[squiggle_name] = (ADVANCE_WIDTH, 0)
    glyph_order.append(squiggle_name)

    # 4. Add colored variant glyphs & build COLRv0 layer map
    color_layers: dict[str, list[tuple[str, int]]] = {}
    new_base_glyphs: list[str] = [squiggle_name]
    new_lig_glyphs: list[str] = []

    for role, base_list in role_glyphs.items():
        for base_g in base_list:
            vname = f"{base_g}.{role}"
            if vname in glyf:
                continue

            if role == "warn":
                if base_g == "space":
                    glyf[vname] = make_empty_glyph()
                    hmtx[vname] = (ADVANCE_WIDTH, 0)
                    color_layers[vname] = [(squiggle_name, COLOR_WARN_SQUIGGLE)]
                else:
                    glyf[vname] = make_component_glyph(base_g, glyf)
                    hmtx[vname] = hmtx[base_g]
                    color_layers[vname] = [
                        (squiggle_name, COLOR_WARN_SQUIGGLE),
                        (base_g, COLOR_FOREGROUND),
                    ]
            elif role == "cope_lc":
                # Intermediate normalization glyph (never rendered directly)
                glyf[vname] = make_component_glyph(base_g, glyf)
                hmtx[vname] = hmtx[base_g]
            else:
                glyf[vname] = make_component_glyph(base_g, glyf)
                hmtx[vname] = hmtx[base_g]
                color_layers[vname] = [(base_g, role_color_index[role])]

            glyph_order.append(vname)
            new_base_glyphs.append(vname)

    # 5. Add intermediate ligature glyphs for ss01 CT Cope Mode
    for cid, _, _ in COPE_PHRASES:
        lig_name = f"_cope_{cid}"
        glyf[lig_name] = make_empty_glyph()
        hmtx[lig_name] = (ADVANCE_WIDTH, 0)
        glyph_order.append(lig_name)
        new_lig_glyphs.append(lig_name)

    font.setGlyphOrder(glyph_order)

    # Keep GDEF GlyphClassDef in sync with newly added glyphs
    if "GDEF" in font and font["GDEF"].table.GlyphClassDef is not None:
        class_defs = font["GDEF"].table.GlyphClassDef.classDefs
        for gname in new_base_glyphs:
            class_defs[gname] = 1  # Base glyph
        for gname in new_lig_glyphs:
            class_defs[gname] = 2  # Ligature glyph

    # 6. Update name / OS/2 metadata BEFORE compiling FEA (so ss01 featureNames stays clean)
    update_name_table(font)
    font["OS/2"].achVendID = "DEGN"
    font["post"].isFixedPitch = 1

    # 7. Compile and attach GSUB features (replaces Geist Mono's GSUB cleanly; preserves GPOS)
    fea_code = build_feature_code(cmap, role_glyphs)
    print(f"Compiling OpenType GSUB features ({len(fea_code.splitlines())} lines) ...")
    addOpenTypeFeaturesFromString(font, fea_code, tables=["GSUB"])

    # 8. Build COLRv0 and CPAL multi-palette tables
    palettes = [[hex_rgba(c) for c in colors] for _, colors in PALETTES_HEX]
    font["CPAL"] = buildCPAL(palettes)
    font["COLR"] = buildCOLR(color_layers, version=0)

    # 9. Save TTF and WOFF2 into dist/ and docs/, and copy OFL.txt
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    ttf_path = DIST_DIR / "DegenMono-Regular.ttf"
    woff2_path = DIST_DIR / "DegenMono-Regular.woff2"

    font.flavor = None
    font.save(str(ttf_path))
    print(f"Saved {ttf_path} ({ttf_path.stat().st_size:,} bytes)")

    font.flavor = "woff2"
    font.save(str(woff2_path))
    print(f"Saved {woff2_path} ({woff2_path.stat().st_size:,} bytes)")

    shutil.copy2(ttf_path, DOCS_DIR / "DegenMono-Regular.ttf")
    shutil.copy2(woff2_path, DOCS_DIR / "DegenMono-Regular.woff2")
    shutil.copy2(base_ofl_path, ROOT / "OFL.txt")
    shutil.copy2(base_ofl_path, DOCS_DIR / "OFL.txt")

    print(
        f"Done! Glyphs: {len(font.getGlyphOrder())}, "
        f"COLRv0 colored glyphs: {len(color_layers)}, "
        f"CPAL palettes: {len(palettes)} ({', '.join(name for name, _ in PALETTES_HEX)})."
    )


if __name__ == "__main__":
    build()
