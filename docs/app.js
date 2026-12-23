"use strict";

// Nothing here reads or marks up the specimen's text. The font does the highlighting.

const PRESETS = {
  alpha: `gm — aped $SOL at $182, 50x leverage, PnL +$14,200 -> -$19,400 (-98%) liquidated, sending to 0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045

gn if you sold. wagmi if you didn't.
$HYPE 20x from here, trust me bro (nfa)
Entry $1,250.50, target $2.4M, stop: none`,

  poison: `The address you meant:
0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045

+$0.01 just arrived from this one:
0xd8dA1f73C0b58E2a94D67c3B81eF05a2496C7e19
Same start. Now look at the end.

This one matches both ends:
0xd8dA40E9b17C5aF3826Dd90c4b1E7F58a3C26045
The font can't save you. Read the middle.

Transaction hash:
0x9f3c41d7e8a05b62c1f49d3e7a86b05c2d1e94f7380ab6c5d2e7f10394a8bc51`,

  pnl: `Perps recap, 2026-12-23

$BTC  100x long  +$14,200  +42.5%
$ETH  20x short   -$3,180  -18.2%
$HYPE 50x long    +$9,640  +31.4%
$WIF  125x long  -$19,400  -99.9%  rekt

Net +$1,260 on $69k. Fees -$1,412.
Best exit +12x. Sold it at +2x.
Leverage was a choice. So was the fomo.
ERC-20 approvals still open: 14`,

  mortem: `Protocol post-mortem, day 3

Funds are safu. TVL is down -98%,
which we consider a healthy pullback.

Our holders: community first.
Our investors: in it for the tech.
The treasury: taking profits.
Our next step: a strategic pivot.
The dev team: building in silence.

Refunds soon. Trust me bro.`,

  sniper: `04:20:01 gm, bot is live
04:20:07 aping $BONK with $420
04:20:09 $BONK +$48,900 lfg
04:21:33 $PEPE looks good, 20x leverage
04:21:40 $PEPE -94% rugged
04:22:02 $WIF +12x, selling into the fomo
04:22:15 $AI16Z -$2,310, dev wallet moved
04:22:31 $SOL down to $11, morale up
04:22:58 one more trade, all in
04:23:04 rekt. gn`,
};

const THEME_COLORS = { dark: "#0d131c", light: "#eef1f4", bloomberg: "#000000", solana: "#160b26" };

const $ = (selector) => document.querySelector(selector);
const root = document.documentElement;
const hero = $("#hero");
const specimen = $("#specimen");
const sizeInput = $("#size");
const copeInput = $("#cope");
const cue = $("#cue");
const presetButtons = [...document.querySelectorAll("[data-preset]")];

let sizeTouched = false;

function announce(message) {
  $("#announce").textContent = message;
}

function fitHeight() {
  if (CSS.supports("field-sizing", "content")) return;
  specimen.rows = 1;
  specimen.style.height = "auto";
  specimen.style.height = `${specimen.scrollHeight}px`;
}

function updateProof() {
  const characters = [...specimen.value].length.toLocaleString("en-US");
  $("#proof-count").textContent = `${characters} characters, ${specimen.childElementCount} child elements.`;
}

// Each section with a font switch keeps its own data-font.
function setFont(section, value) {
  section.dataset.font = value;
  section.querySelector(`.switch input[value="${value}"]`).checked = true;
}

// Keep the Web / CSS snippet in step with the specimen's palette and cope mode.
function syncSnippet() {
  const theme = $('input[name="theme"]:checked');
  const cope = copeInput.checked;
  const values = {
    index: Object.keys(THEME_COLORS).indexOf(theme.value),
    palette: `--degen-${theme.value}`,
    cope: cope ? 1 : 0,
  };
  for (const slot of document.querySelectorAll("[data-sync]")) slot.textContent = values[slot.dataset.sync];
  const name = theme.closest("label").querySelector(".swatch-name").textContent;
  $("#sync-note").textContent = `${name}, cope mode ${cope ? "on" : "off"}`;
}

function setTheme(value) {
  root.dataset.theme = value;
  $(`input[name="theme"][value="${value}"]`).checked = true;
  $('meta[name="theme-color"]').content = THEME_COLORS[value];
  syncSnippet();
}

function setCope(on) {
  hero.dataset.cope = on ? "on" : "off";
  copeInput.checked = on;
  $("#cope-state").textContent = on ? "on" : "off";
  $("#cue-text").textContent = on ? "That's what it meant." : "This founder update has seven tells in it.";
  $("#cue-button").textContent = on ? "Turn off cope mode" : "Turn on cope mode";
  syncSnippet();
  fitHeight();
}

function setSize(px) {
  sizeInput.value = px;
  $("#size-out").textContent = `${px}px`;
  specimen.style.setProperty("--specimen-size", `${px}px`);
  fitHeight();
}

// Start at a size where a 66-character hash fits, or a 42-character address on phones.
function autoSize() {
  if (sizeTouched) return;
  const style = getComputedStyle(specimen);
  const width = specimen.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
  const columns = width >= 66 * 0.6 * 15 ? 66 : 42;
  setSize(Math.max(13, Math.min(20, Math.floor(width / (columns * 0.6)))));
}

// Bring a tab into view inside its own scrolling row, without moving the page.
function reveal(button) {
  const row = button.parentElement;
  const box = row.getBoundingClientRect();
  const tab = button.getBoundingClientRect();
  if (tab.left < box.left) row.scrollLeft += tab.left - box.left;
  else if (tab.right > box.right) row.scrollLeft += tab.right - box.right;
}

function loadPreset(name) {
  specimen.value = PRESETS[name];
  specimen.scrollTo(0, 0);
  for (const button of presetButtons) {
    const active = button.dataset.preset === name;
    button.setAttribute("aria-pressed", String(active));
    if (active) reveal(button);
  }
  cue.hidden = name !== "mortem";
  updateProof();
  fitHeight();
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const helper = document.createElement("textarea");
    const focused = document.activeElement;
    helper.value = text;
    helper.className = "sr-only";
    document.body.append(helper);
    helper.select();
    const copied = document.execCommand("copy");
    helper.remove();
    focused?.focus();
    return copied;
  }
}

function wireCopy(button, done, getText, getMessage) {
  const label = button.textContent;
  let timer;
  button.addEventListener("click", async () => {
    const text = getText();
    const copied = await copyText(text);
    button.textContent = copied ? done : "Copy blocked";
    announce(copied ? getMessage(text) : "Copy was blocked. Select the text by hand.");
    clearTimeout(timer);
    timer = setTimeout(() => { button.textContent = label; }, 2200);
  });
}

// Open in plain Geist Mono, then let the switch flip itself once.
let introTimer;
function cancelIntro() {
  clearTimeout(introTimer);
  introTimer = null;
}
async function playIntro() {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  setFont(hero, "geist");
  introTimer = -1;
  try {
    await document.fonts.load('20px "Degen Mono"');
  } finally {
    if (introTimer === -1) introTimer = setTimeout(() => setFont(hero, "degen"), 900);
  }
}

document.querySelectorAll(".switch input").forEach((input) => {
  input.addEventListener("change", () => {
    const section = input.closest("[data-font]");
    if (section === hero) cancelIntro();
    setFont(section, input.value);
  });
});
$("#diff").addEventListener("change", (event) => {
  $("#poisoning").dataset.diff = event.target.checked ? "on" : "off";
});
document.querySelectorAll('input[name="theme"]').forEach((input) => {
  input.addEventListener("change", () => setTheme(input.value));
});
presetButtons.forEach((button) => {
  button.addEventListener("click", () => loadPreset(button.dataset.preset));
});

function chooseCope(on) {
  cancelIntro();
  if (on) setFont(hero, "degen");
  setCope(on);
}
copeInput.addEventListener("change", () => chooseCope(copeInput.checked));
$("#cue-button").addEventListener("click", () => chooseCope(!copeInput.checked));

sizeInput.addEventListener("input", () => { sizeTouched = true; setSize(Number(sizeInput.value)); });
specimen.addEventListener("input", () => { updateProof(); fitHeight(); });
addEventListener("resize", () => { autoSize(); fitHeight(); });

wireCopy($("#copy-text"), "Copied, 0 tags", () => specimen.value, (text) => `Copied ${[...text].length} characters, 0 tags`);

// Setup guides
const tabs = [...document.querySelectorAll('[role="tab"]')];

function selectTab(tab) {
  for (const other of tabs) {
    const active = other === tab;
    other.setAttribute("aria-selected", String(active));
    other.tabIndex = active ? 0 : -1;
    document.getElementById(other.getAttribute("aria-controls")).hidden = !active;
  }
  reveal(tab);
}

tabs.forEach((tab, index) => {
  tab.addEventListener("click", () => selectTab(tab));
  tab.addEventListener("keydown", (event) => {
    const last = tabs.length - 1;
    const next = {
      ArrowRight: index === last ? 0 : index + 1,
      ArrowLeft: index === 0 ? last : index - 1,
      Home: 0,
      End: last,
    }[event.key];
    if (next === undefined) return;
    event.preventDefault();
    selectTab(tabs[next]);
    tabs[next].focus({ preventScroll: true });
  });
});

document.querySelectorAll(".snippet").forEach((snippet) => {
  const files = [...snippet.querySelectorAll(".file")];
  const openers = [...snippet.querySelectorAll("[data-open]")];
  openers.forEach((opener) => {
    opener.addEventListener("click", () => {
      for (const other of openers) other.setAttribute("aria-pressed", String(other === opener));
      for (const file of files) file.hidden = file.dataset.file !== opener.dataset.open;
    });
  });
  wireCopy(
    snippet.querySelector(".copy"),
    "Copied",
    () => files.find((file) => !file.hidden).querySelector("code").textContent,
    () => "Copied the snippet",
  );
});

// iOS zooms the page when a field under 16px takes focus. Pinch zoom still works with this set.
if (/iP(hone|ad|od)/.test(navigator.userAgent)) {
  $('meta[name="viewport"]').content += ", maximum-scale=1";
}

setTheme("dark");
setCope(false);
loadPreset("alpha");
autoSize();
playIntro();
