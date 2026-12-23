#!/usr/bin/env python3
"""
HarfBuzz + fontTools verification suite for Degen Mono.

Verifies:
1. Tickers ($SOL, $ETH, $HYPE, $AI16Z) get .ticker; $420 / $182 get .usd (NOT .ticker);
   $Apple does NOT misfire as ticker.
2. Signed PnL (+$12,450, +84.2%, +12x -> .green; -$3,200, -94%, (-98%) -> .red);
   "real-time", "ERC-20", "2026-12-23" do NOT misfire as .red; trailing punctuation stays uncolored.
3. EVM 0x... addresses (12+ hex chars, including 42-char addresses & 66-char tx hashes):
   0x + first 4 hex chars -> .addr_edge, middle -> .addr_mid, last 4 hex chars -> .addr_edge!
   Short 0xdead / 0x1234abcd do NOT misfire.
4. Degen danger words (case-insensitive, word-bounded) get .warn red squiggles:
   100x, 50x, 20x, leverage, perps, all in, rugged, rugpull, liquidated, rekt, aping, aped,
   fomo, generational bottom, trust me bro, safu, nfa, ngmi; non-boundary substrings do NOT misfire.
5. Gold CT greetings (gm, gn, wagmi, lfg) get .gold; "gmail", "sign", "bgm", "png" do NOT misfire.
6. CT Cope Mode (ss01=1) translates iconic CT phrases into colored .cope glyphs while
   respecting word boundaries ("sooner", "monsoon" do NOT misfire) and staying OFF when ss01=0.
7. calt=0 disables all syntax highlighting cleanly.
8. Zero layout shift: every shaped glyph in calt=1 has advance width 600.
9. Both dist/DegenMono-Regular.ttf and dist/DegenMono-Regular.woff2 load cleanly in fontTools
   with valid COLRv0 + 4 CPAL palettes.
"""

from __future__ import annotations

import io
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent
TTF_PATH = ROOT / "dist" / "DegenMono-Regular.ttf"
WOFF2_PATH = ROOT / "dist" / "DegenMono-Regular.woff2"
DOCS_TTF_PATH = ROOT / "docs" / "DegenMono-Regular.ttf"
DOCS_WOFF2_PATH = ROOT / "docs" / "DegenMono-Regular.woff2"


def load_hb_font(path: Path) -> hb.Font:
    blob = hb.Blob.from_file_path(str(path))
    face = hb.Face(blob)
    return hb.Font(face)


def shape(font: hb.Font, text: str, features: dict[str, bool] | None = None) -> list[tuple[str, int]]:
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, features or {"calt": True})
    return [
        (font.glyph_to_string(info.codepoint), pos.x_advance)
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions)
    ]


def roles(shaped: list[tuple[str, int]]) -> list[str]:
    out = []
    for gname, _ in shaped:
        if "." in gname:
            out.append(gname.split(".", 1)[1])
        else:
            out.append("plain")
    return out


def names(shaped: list[tuple[str, int]]) -> list[str]:
    return [g for g, _ in shaped]


def check_roles(font: hb.Font, text: str, expected: list[str], features: dict[str, bool] | None = None) -> None:
    res = shape(font, text, features)
    got = roles(res)
    assert got == expected, (
        f"Role mismatch for {text!r} (features={features}):\n"
        f"  expected: {expected}\n"
        f"  got:      {got}\n"
        f"  glyphs:   {names(res)}"
    )
    # Verify fixed monospace width 600 on every glyph
    widths = {w for _, w in res}
    assert widths == {600}, f"Non-600 advance width for {text!r}: {res}"


def run_tests() -> None:
    assert TTF_PATH.exists(), f"Missing {TTF_PATH}"
    assert WOFF2_PATH.exists(), f"Missing {WOFF2_PATH}"
    assert DOCS_TTF_PATH.exists(), f"Missing {DOCS_TTF_PATH}"
    assert DOCS_WOFF2_PATH.exists(), f"Missing {DOCS_WOFF2_PATH}"

    # Verify fontTools loads both TTF and WOFF2 cleanly
    for path in (TTF_PATH, WOFF2_PATH):
        tt = TTFont(str(path))
        assert "COLR" in tt and "CPAL" in tt and "GSUB" in tt, f"Missing tables in {path}"
        assert tt["COLR"].version == 0
        assert len(tt["CPAL"].palettes) == 4, f"Expected 4 CPAL palettes in {path}"
        assert tt["name"].getDebugName(1) == "Degen Mono"
        assert tt["post"].isFixedPitch == 1
        # Verify every COLR layer glyph actually exists in the font
        glyph_set = set(tt.getGlyphOrder())
        for base_g, layers in tt["COLR"].ColorLayers.items():
            assert base_g in glyph_set, f"Missing COLR glyph {base_g}"
            for layer in layers:
                assert layer.name in glyph_set, f"Missing COLR layer glyph {layer.name}"
                assert layer.colorID == 0xFFFF or 0 <= layer.colorID < len(tt["CPAL"].palettes[0])

    # Load TTF into HarfBuzz (also verify WOFF2 round-trips via fontTools to TTF bytes)
    hb_font = load_hb_font(TTF_PATH)
    woff2_tt = TTFont(str(WOFF2_PATH))
    woff2_tt.flavor = None
    buf_io = io.BytesIO()
    woff2_tt.save(buf_io)
    hb_woff2_font = hb.Font(hb.Face(hb.Blob(buf_io.getvalue())))

    # ------------------------------------------------------------------
    # 1. Tickers vs USD amounts
    # ------------------------------------------------------------------
    for ticker in ("$SOL", "$ETH", "$HYPE", "$BTC", "$BONK", "$PEPE", "$USDC", "$WIF", "$AI16Z"):
        check_roles(hb_font, ticker, ["ticker"] * len(ticker))

    # $420 / $182 / $1,250.50 / $2.4M must NOT be ticker (must be .usd)
    for usd in ("$420", "$182", "$1,250.50", "$2.4M", "$69k"):
        check_roles(hb_font, usd, ["usd"] * len(usd))

    # Negative controls for tickers
    check_roles(hb_font, "$Apple", ["plain"] * 6)
    check_roles(hb_font, "foo$BAR", ["plain"] * 7)
    check_roles(hb_font, "$SOL.", ["ticker"] * 4 + ["plain"])
    check_roles(hb_font, "$182,", ["usd"] * 4 + ["plain"])

    # ------------------------------------------------------------------
    # 2. Positive & Negative PnL
    # ------------------------------------------------------------------
    for g in ("+$12,450", "+84.2%", "+12x", "+$1,250", "+2.5M"):
        check_roles(hb_font, g, ["green"] * len(g))

    for r in ("-$3,200", "-94%", "-$400", "-99.9%", "-87%"):
        check_roles(hb_font, r, ["red"] * len(r))

    # Inside parens and with trailing punctuation
    check_roles(hb_font, "(-98%)", ["plain"] + ["red"] * 4 + ["plain"])
    check_roles(hb_font, "+$14,200,", ["green"] * 8 + ["plain"])
    check_roles(hb_font, "-99.9%.", ["red"] * 6 + ["plain"])

    # Negative controls: hyphenated words, standards, dates must NOT turn red
    for ctrl in ("real-time", "e-mail", "ERC-20", "2026-12-23", "layer-2"):
        check_roles(hb_font, ctrl, ["plain"] * len(ctrl))

    # ------------------------------------------------------------------
    # 3. EVM 0x... Addresses (Anti-Poisoning)
    # ------------------------------------------------------------------
    vitalik = "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045"
    assert len(vitalik) == 42
    check_roles(
        hb_font,
        vitalik,
        ["addr_edge"] * 6 + ["addr_mid"] * 32 + ["addr_edge"] * 4,
    )

    # Embedded in a sentence with punctuation
    sent = f"send to {vitalik}."
    check_roles(
        hb_font,
        sent,
        ["plain"] * 8 + ["addr_edge"] * 6 + ["addr_mid"] * 32 + ["addr_edge"] * 4 + ["plain"],
    )

    # Minimum trigger: 0x + 12 hex chars (4 edge + 4 mid + 4 edge)
    min_addr = "0x1234567890ab"
    check_roles(hb_font, min_addr, ["addr_edge"] * 6 + ["addr_mid"] * 4 + ["addr_edge"] * 4)

    # 66-char tx hash (0x + 64 hex chars -> 6 edge + 56 mid + 4 edge)
    tx_hash = "0x" + "abcdef0123456789" * 4
    check_roles(hb_font, tx_hash, ["addr_edge"] * 6 + ["addr_mid"] * 56 + ["addr_edge"] * 4)

    # Negative controls: short hex literals must NOT misfire
    for short_hex in ("0xdead", "0x1234abcd", "0x1234567890", "foo0x1234567890ab"):
        check_roles(hb_font, short_hex, ["plain"] * len(short_hex))

    # ------------------------------------------------------------------
    # 4. Degen Danger Words (Red Wavy Squiggle)
    # ------------------------------------------------------------------
    check_roles(
        hb_font,
        "100x leverage got me liquidated",
        ["warn"] * 4
        + ["plain"]
        + ["warn"] * 8
        + ["plain"] * 8
        + ["warn"] * 10,
    )

    for word in (
        "100x",
        "50x",
        "20x",
        "LEVERAGE",
        "perps",
        "all in",
        "all-in",
        "rugged",
        "rugpull",
        "rug pull",
        "liquidated",
        "REKT",
        "aping",
        "aped",
        "FOMO",
        "generational bottom",
        "trust me bro",
        "SAFU",
        "NFA",
        "ngmi",
    ):
        check_roles(hb_font, word, ["warn"] * len(word))

    # Verify space inside multi-word warn becomes space.warn (seamless squiggle!)
    all_in_names = names(shape(hb_font, "all in"))
    assert all_in_names == ["a.warn", "l.warn", "l.warn", "space.warn", "i.warn", "n.warn"], all_in_names

    # Negative controls for danger words
    for ctrl in ("unleveraged", "2100x", "nfant", "perps2", "fomoco", "reckless"):
        check_roles(hb_font, ctrl, ["plain"] * len(ctrl))

    # ------------------------------------------------------------------
    # 5. Gold CT Greetings
    # ------------------------------------------------------------------
    for gw in ("gm", "GM", "Gm", "gn", "wagmi", "WAGMI", "lfg", "LFG"):
        check_roles(hb_font, gw, ["gold"] * len(gw))

    for ctrl in ("gmail", "gmt", "bgm", "sign", "png", "gnu"):
        check_roles(hb_font, ctrl, ["plain"] * len(ctrl))

    # ------------------------------------------------------------------
    # 6. Full Hero Specimen Stress Test
    # ------------------------------------------------------------------
    hero = (
        "gm — aped $SOL at $182, 50x leverage, "
        "PnL +$14,200 -> -$19,400 (-98%) liquidated, "
        "sending to 0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045"
    )
    hero_res = shape(hb_font, hero, {"calt": True})
    hero_roles = roles(hero_res)
    assert hero_roles[0:2] == ["gold", "gold"], "gm should be gold"
    assert "ticker" in hero_roles and "usd" in hero_roles
    assert "green" in hero_roles and "red" in hero_roles
    assert "warn" in hero_roles
    assert hero_roles.count("addr_edge") == 10 and hero_roles.count("addr_mid") == 32
    assert {w for _, w in hero_res} == {600}

    # Same hero on WOFF2 round-trip
    assert names(shape(hb_woff2_font, hero, {"calt": True})) == names(hero_res)

    # ------------------------------------------------------------------
    # 7. CT Cope Mode (ss01)
    # ------------------------------------------------------------------
    cope_cases = [
        ("in it for the tech", "bagholder"),
        ("In It For The Tech", "bagholder"),
        ("community first", "exit liquidity"),
        ("strategic pivot", "soft rug"),
        ("soon", "never"),
        ("SOON!", "never!"),
        ("healthy pullback", "slow rug"),
        ("taking profits", "panic selling"),
        ("building in silence", "abandoned repo"),
    ]
    for src, expected_text in cope_cases:
        # OFF by default (calt=1, ss01=0)
        default_res = shape(hb_font, src, {"calt": True, "ss01": False})
        assert all(r == "plain" for r in roles(default_res)), f"ss01 leaked into default for {src!r}"

        # ON when ss01=1
        cope_res = shape(hb_font, src, {"calt": True, "ss01": True})
        rendered = "".join(
            " " if g == "space" else ("!" if g == "exclam" else g.split(".")[0])
            for g in names(cope_res)
        )
        assert rendered == expected_text, f"ss01 mismatch for {src!r}: got {rendered!r}, expected {expected_text!r}"
        # Verify all letters in the translation carry .cope role
        for g in names(cope_res):
            if g not in ("space", "exclam"):
                assert g.endswith(".cope"), f"Expected .cope glyph in {cope_res}"

    # Word boundary controls for ss01
    for ctrl in ("sooner", "monsoon", "soonish"):
        res = shape(hb_font, ctrl, {"calt": True, "ss01": True})
        assert roles(res) == ["plain"] * len(ctrl), f"ss01 misfired on {ctrl!r}: {names(res)}"

    # ------------------------------------------------------------------
    # 8. calt=0 disables all calt highlighting cleanly
    # ------------------------------------------------------------------
    calt_off = shape(hb_font, hero, {"calt": False, "ss01": False})
    assert all(r == "plain" for r in roles(calt_off)), f"calt=0 leaked roles: {names(calt_off)}"

    print("ALL TESTS PASSED! Degen Mono TTF & WOFF2 verified with uharfbuzz.")


if __name__ == "__main__":
    run_tests()
