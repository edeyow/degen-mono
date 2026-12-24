"use strict";

// Nothing here reads your text to color it. The font does that part.

const $ = (selector, scope = document) => scope.querySelector(selector);
const $$ = (selector, scope = document) => [...scope.querySelectorAll(selector)];
const root = document.documentElement;
const calm = matchMedia("(prefers-reduced-motion: reduce)");

const PALETTES = {
  dark: { index: 0, name: "Terminal Dark" },
  light: { index: 1, name: "Paper Tape" },
  bloomberg: { index: 2, name: "Bloomberg Amber" },
  solana: { index: 3, name: "Solana Neon" },
};
const FONTS = { geist: "Plain Geist", degen: "Degen" };

// Read from the inputs, because browsers restore them on reload.
const state = {
  palette: $('input[name="palette"]:checked').value,
  font: $('input[name="font"]:checked').value,
  cope: $("#cope").checked,
  wallet: "geist",
};

const themed = (name) => getComputedStyle(root).getPropertyValue(name).trim();
const count = (n, word) => `${n.toLocaleString("en-US")} ${word}${n === 1 ? "" : "s"}`;
const length = (text) => [...text].length;

function announce(message) {
  $("#announce").textContent = message;
}

/* Font, palette and Cope Mode */

function render() {
  root.dataset.theme = state.palette;
  root.dataset.font = state.font;
  root.dataset.cope = state.cope ? "on" : "off";
  $(".wallet-body").dataset.font = state.wallet;

  for (const input of $$('[data-bind="palette"]')) input.checked = input.value === state.palette;
  for (const input of $$('[data-bind="font"]')) input.checked = input.value === state.font;
  for (const input of $$('[data-bind="cope"]')) input.checked = state.cope;

  const { index, name } = PALETTES[state.palette];
  const sync = { index, palette: `--degen-${state.palette}`, cope: Number(state.cope) };
  for (const slot of $$("[data-sync]")) slot.textContent = sync[slot.dataset.sync];
  for (const slot of $$("[data-slot]")) slot.textContent = themed(`--slot-${slot.dataset.slot}`).toUpperCase();
  $("#sync-note").textContent = `${name} with Cope Mode ${state.cope ? "on" : "off"}`;

  const calt = Number(state.font === "degen");
  $("#live-css").textContent = `font-feature-settings: "calt" ${calt}, "ss01" ${calt && Number(state.cope)}; font-palette: ${sync.palette};`;
  $('meta[name="theme-color"]').content = themed("--bar");
  if (!inked) ink.value = themed("--ink");

  const translated = state.cope && state.font === "degen";
  $("#note-text").textContent = translated
    ? "That's what it meant. The text underneath hasn't changed, so copying it gives you the original."
    : "Seven phrases in this post mean something else.";
  $("#note-button").textContent = translated ? "Show the original" : "Translate with Cope Mode";

  $("#flip").textContent = state.wallet === "degen" ? "Back to Geist Mono" : "Switch to Degen Mono (Zero JS)";
  renderVerdict();
  fitAll();
}

// render() always paints the latest state, so a flip that lands mid-sweep can't leave a stale one behind.
let sweep;
function repaint(kind) {
  if (!document.startViewTransition || calm.matches || document.hidden) return render();
  root.dataset.sweep = kind;
  const run = document.startViewTransition(render);
  sweep = run;
  const settle = () => {
    if (sweep !== run) return;
    sweep = undefined;
    delete root.dataset.sweep;
  };
  run.ready.catch(() => {});
  run.finished.then(settle, settle);
}

// A sweep covers the page, so clicks during one hit <html>. Cut it short and pass the click on.
addEventListener("click", (event) => {
  if (!sweep || event.target !== root) return;
  sweep.skipTransition();
  const target = document.elementFromPoint(event.clientX, event.clientY);
  target?.focus({ preventScroll: true });
  target?.click();
});

// The top bar and the dock set the whole page, wallet included. The wallet's own button only sets the wallet.
function setFont(font) {
  if (state.font === font && state.wallet === font) return;
  state.font = font;
  state.wallet = font;
  repaint("font");
  announce(`${FONTS[font]} on`);
}

function setCope(on) {
  state.cope = on;
  if (on) state.font = "degen";
  repaint("font");
  announce(`Cope Mode ${on ? "on" : "off"}`);
}

function setPalette(palette) {
  state.palette = palette;
  inked = false;
  $("#layers").style.removeProperty("--ink-pick");
  repaint("palette");
  announce(`Palette: ${PALETTES[palette].name}`);
}

// Clicks as well as changes: picking the font that's already on should still bring the wallet along.
for (const input of $$('[data-bind="font"]')) {
  input.addEventListener("click", () => setFont(input.value));
  input.addEventListener("change", () => setFont(input.value));
}
for (const input of $$('[data-bind="cope"]')) input.addEventListener("change", () => setCope(input.checked));
for (const input of $$('[data-bind="palette"]')) input.addEventListener("change", () => setPalette(input.value));
for (const input of $$('input[name="cut"]')) input.addEventListener("change", fitAll); // the lines break elsewhere now
$("#note-button").addEventListener("click", () => setCope(!(state.cope && state.font === "degen")));

addEventListener("keydown", (event) => {
  if (event.code !== "KeyD" || !event.altKey || !event.shiftKey || event.ctrlKey || event.metaKey) return;
  event.preventDefault();
  setFont(state.font === "degen" ? "geist" : "degen");
});

/* Copying */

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
    focused?.focus({ preventScroll: true });
    return copied;
  }
}

function wireCopy(button, getText, onCopied) {
  const label = button.textContent;
  let timer;
  button.addEventListener("click", async () => {
    const text = getText();
    const copied = await copyText(text);
    const message = copied ? `Copied ${count(length(text), "character")}` : "Copy blocked, select it by hand";
    button.textContent = copied ? "Copied" : "Copy blocked";
    announce(message);
    if (copied) onCopied?.(text);
    clearTimeout(timer);
    timer = setTimeout(() => { button.textContent = label; }, 1800);
  });
}

// Swap a toolbar's running count for what just landed on the clipboard.
function proveCopy(selector, restore) {
  let timer;
  return (text) => {
    $(selector).textContent = `Copied ${count(length(text), "character")} of plain text`;
    clearTimeout(timer);
    timer = setTimeout(restore, 2600);
  };
}

/* Tabs */

function wireTabs(list, onSelect) {
  const tabs = $$('[role="tab"]', list);
  const vertical = list.getAttribute("aria-orientation") === "vertical";

  function select(tab) {
    for (const other of tabs) {
      const on = other === tab;
      other.setAttribute("aria-selected", String(on));
      other.tabIndex = on ? 0 : -1;
      document.getElementById(other.getAttribute("aria-controls")).classList.toggle("is-on", on);
    }
    onSelect?.(tab);
  }

  list.addEventListener("click", (event) => {
    const tab = event.target.closest('[role="tab"]');
    if (tab) select(tab);
  });
  list.addEventListener("keydown", (event) => {
    const at = tabs.indexOf(event.target.closest('[role="tab"]'));
    const last = tabs.length - 1;
    const to = {
      ArrowRight: at === last ? 0 : at + 1,
      ArrowLeft: at === 0 ? last : at - 1,
      ArrowDown: vertical ? (at === last ? 0 : at + 1) : undefined,
      ArrowUp: vertical ? (at === 0 ? last : at - 1) : undefined,
      Home: 0,
      End: last,
    }[event.key];
    if (at < 0 || to === undefined) return;
    event.preventDefault();
    select(tabs[to]);
    tabs[to].focus({ preventScroll: true });
  });
  return select;
}

/* Timeline */

const posts = $("#posts");
const draft = $("#draft");
const selfSizing = CSS.supports("field-sizing", "content");

function fit(area) {
  if (selfSizing || !area.offsetParent) return;
  area.style.height = "0";
  area.style.height = `${area.scrollHeight}px`;
}
function fitAll() {
  for (const area of $$(".timeline textarea")) fit(area);
}

function feedProof() {
  const areas = $$("textarea", posts);
  const characters = areas.reduce((sum, area) => sum + length(area.value), 0);
  const tags = areas.reduce((sum, area) => sum + area.childElementCount, 0);
  $("#feed-proof").textContent = `${count(areas.length, "textarea")}, ${count(characters, "character")}, ${count(tags, "tag")} inside`;
}

posts.addEventListener("input", (event) => { fit(event.target); feedProof(); });
draft.addEventListener("input", () => fit(draft));
draft.addEventListener("keydown", (event) => {
  if (event.key !== "Enter" || !(event.ctrlKey || event.metaKey)) return;
  event.preventDefault();
  $("#composer").requestSubmit();
});

$("#composer").addEventListener("submit", (event) => {
  event.preventDefault();
  if (!draft.value.trim()) {
    draft.focus();
    announce("Write something first");
    return;
  }
  const post = $("#post-template").content.cloneNode(true).firstElementChild;
  $("textarea", post).value = draft.value;
  posts.prepend(post);
  fit($("textarea", post));
  draft.value = "";
  fit(draft);
  draft.focus({ preventScroll: true });
  $("#feed-scroll").scrollTop = 0;
  feedProof();
  announce("Posted");
});

$("#feed-reset").addEventListener("click", () => {
  for (const post of $$(".is-new", posts)) post.remove();
  for (const area of $$("textarea", posts)) { area.value = area.defaultValue; fit(area); }
  $("#feed-scroll").scrollTop = 0;
  feedProof();
  announce("Feed reset");
});

wireCopy($("#feed-copy"), () => $$(".post", posts)
  .map((post) => `${$(".byline span", post).textContent}\n${$("textarea", post).value}`)
  .join("\n\n"), proveCopy("#feed-proof", feedProof));

/* Bot log. Lines are appended as plain text, and the font colors them on arrival. */

const log = $("#log");
const SCROLLBACK = 300;

const pick = (list) => list[Math.floor(Math.random() * list.length)];
const roll = (low, high) => low + Math.random() * (high - low);
const usd = (low, high) => `$${Math.round(roll(low, high)).toLocaleString("en-US")}`;
const percent = (low, high) => `${roll(low, high).toFixed(1)}%`;
const address = () => `0x${Array.from({ length: 40 }, () => pick("0123456789abcdefABCDEF")).join("")}`;
const TICKERS = ["$SOL", "$ETH", "$BTC", "$HYPE", "$WIF", "$BONK", "$PEPE", "$AI16Z"];
const EVENTS = [
  (ticker) => ["SWAP", ticker, `+${usd(200, 24000)} (+${percent(4, 90)})`, address()],
  (ticker) => ["SWAP", ticker, `-${usd(200, 9000)} (-${percent(4, 90)})`, address()],
  (ticker) => ["PERP", ticker, `${pick(["20x", "50x", "100x", "125x"])} long opened, size ${usd(4, 96)}k`],
  (ticker) => ["PERP", ticker, `${pick(["50x", "100x", "125x"])} leverage -${usd(4000, 40000)} (-${percent(92, 99.9)}) liquidated`],
  (ticker) => ["SNIPE", ticker, `filled at $0.0000${Math.floor(roll(100, 999))}, now +${pick([2, 3, 5, 12])}x`],
  (ticker) => ["WARN", ticker, pick(["dev wallet moved, rug pull likely", "liquidity gone, -99.9% rugged", "margin call ignored, sizing up"])],
  () => ["XFER", "$USDC", `${usd(100, 5000)} out`, address()],
  () => ["CHAT", pick(["gm", "gn", "lfg", "wagmi", "ngmi", "trust me bro, one more trade", "generational bottom, going all in", "aping again, this is not fomo", "funds are safu"])],
];

function logClock() {
  const stamps = log.value.match(/\d\d:\d\d:\d\d/g);
  const [h, m, s] = (stamps?.at(-1) ?? "18:42:00").split(":").map(Number);
  const next = (h * 3600 + m * 60 + s + Math.ceil(roll(1, 9))) % 86400;
  return [next / 3600, (next / 60) % 60, next % 60].map((part) => String(Math.floor(part)).padStart(2, "0")).join(":");
}

function logProof() {
  const lines = log.value.split("\n").filter(Boolean).length;
  $("#log-proof").textContent = `${count(lines, "line")}, ${count(log.childElementCount, "tag")}, no ANSI codes`;
}

function appendLine() {
  const [kind, first, detail = "", to = ""] = pick(EVENTS)(pick(TICKERS));
  const body = first.padEnd(8) + detail.padEnd(19) + to;
  const following = log.scrollHeight - log.scrollTop - log.clientHeight < 48;
  const end = log.value.length;
  const lead = end && !log.value.endsWith("\n") ? "\n" : "";
  log.setRangeText(`${lead}[${logClock()}] ${kind.padEnd(5)} ${body.trimEnd()}\n`, end, end, "preserve");

  const extra = log.value.split("\n").length - SCROLLBACK;
  if (extra > 0) log.setRangeText("", 0, log.value.split("\n", extra).join("\n").length + 1, "preserve");
  if (following) log.scrollTop = log.scrollHeight;
  logProof();
}

let streaming;
function stream(on) {
  clearTimeout(streaming);
  streaming = undefined;
  const button = $("#log-stream");
  button.textContent = on ? "Pause" : "Stream";
  button.classList.toggle("is-live", on);
  if (!on) return;
  const tick = () => { appendLine(); streaming = setTimeout(tick, roll(300, 1000)); };
  streaming = setTimeout(tick, 250);
}

$("#log-stream").addEventListener("click", () => stream(!streaming));
$("#log-append").addEventListener("click", appendLine);
$("#log-reset").addEventListener("click", () => {
  stream(false);
  log.value = log.defaultValue;
  log.scrollTop = 0;
  logProof();
  announce("Log reset");
});
log.addEventListener("focus", () => stream(false));
log.addEventListener("input", logProof);
document.addEventListener("visibilitychange", () => { if (document.hidden) stream(false); });
wireCopy($("#log-copy"), () => log.value, proveCopy("#log-proof", logProof));

/* Scratchpad */

const pad = $("#pad");
const size = $("#size");
let sized = false;

function setSize(px) {
  size.value = px;
  $("#size-out").textContent = `${px}px`;
  pad.style.setProperty("--pad-size", `${px / 16}rem`);
}
// Start as large as a 42-character address allows.
function autoSize() {
  if (sized || !pad.offsetParent) return;
  const style = getComputedStyle(pad);
  const width = pad.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
  setSize(Math.max(16, Math.min(28, Math.floor(width / 25.3))));
}
function padProof() {
  $("#pad-proof").textContent = `${count(length(pad.value), "character")}, ${count(pad.childElementCount, "tag")} inside`;
}

size.addEventListener("input", () => { sized = true; setSize(Number(size.value)); });
pad.addEventListener("input", padProof);
$("#pad-reset").addEventListener("click", () => {
  pad.value = pad.defaultValue;
  sized = false;
  autoSize();
  padProof();
  announce("Scratchpad reset");
});
wireCopy($("#pad-copy"), () => pad.value, proveCopy("#pad-proof", padProof));

wireTabs($('[aria-label="Feed surface"]'), (tab) => {
  fitAll();
  autoSize();
  stream(tab.id === "tab-log" && !calm.matches);
});

/* Spot the poisoned address */

const REAL = "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045";
const ATTACKS = {
  tail: {
    fake: "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA9604f",
    right: "Right, wagmi. The fake ends 604f and yours ends 6045. One character.",
    wrong: "rekt. That one ends 604f and yours ends 6045. One character, 42.5 ETH.",
  },
  start: {
    fake: "0xd8dA1f73C0b58E2a94D67c3B81eF05a2496C7e19",
    right: "Right, wagmi. The fake copies 0xd8dA, then ends 7e19. The tail gives it away.",
    wrong: "rekt. It copies your 0xd8dA, but it ends 7e19 and yours ends 6045.",
  },
  end: {
    fake: "0x9c4B6BF26964aF9D7eEd9e03E53415D37aA96045",
    right: "Right, wagmi. The fake ends 6045 too, but it starts 0x9c4B.",
    wrong: "rekt. It ends 6045 like yours, but it starts 0x9c4B and yours starts 0xd8dA.",
  },
  both: {
    fake: "0xd8dA40E9b17C5aF3826Dd90c4b1E7F58a3C26045",
    waiting: {
      geist: "This fake matches both ends of the real one. Switching fonts won't save you here, so read the middle.",
      degen: "Both ends are lit and both ends match, so this one gets past the font. Read the dim part in the middle.",
    },
    right: "Right, and no thanks to the font. Both ends match, and Degen Mono dims the 31 characters that differ.",
    wrong: "rekt. Both ends match, and Degen Mono dims the 31 characters that differ. Here it works against you, so read the middle.",
  },
};
const MARKS = {
  true: '<svg viewBox="0 0 14 14"><path d="M1 7.5l4 4 8-9"/></svg>',
  false: '<svg viewBox="0 0 14 14"><path d="M2 2l10 10M12 2L2 12"/></svg>',
};
const picks = $$("[data-pick]");
const round = { attack: "tail", real: 1, picked: null };
const score = { geist: [0, 0], degen: [0, 0] };

function deal(attack, real = Math.floor(Math.random() * 2)) {
  Object.assign(round, { attack, real, picked: null });
  $(`input[name="attack"][value="${attack}"]`).checked = true;
  picks.forEach((button, i) => {
    const hex = i === real ? REAL : ATTACKS[attack].fake;
    $(".hex", button).textContent = hex;
    $(".carets", button).textContent = "";
    $(".mark", button).textContent = "AB"[i];
    button.classList.remove("is-real", "is-fake");
    button.removeAttribute("aria-disabled");
    button.setAttribute("aria-label", `${"AB"[i]}, ${hex}`);
  });
  renderVerdict();
}

function answer(choice) {
  if (round.picked !== null) return;
  round.picked = choice;
  const correct = choice === round.real;
  const tally = score[state.wallet];
  tally[0] += Number(correct);
  tally[1] += 1;
  picks.forEach((button, i) => {
    const real = i === round.real;
    const hex = $(".hex", button).textContent;
    button.classList.add(real ? "is-real" : "is-fake");
    button.setAttribute("aria-disabled", "true");
    button.setAttribute("aria-label", `${"AB"[i]}, ${hex}, ${real ? "the real recipient" : "the lookalike"}`);
    $(".mark", button).innerHTML = MARKS[real];
    if (!real) $(".carets", button).textContent = [...hex].map((char, at) => (char === REAL[at] ? " " : "^")).join("");
  });
  $("#score").textContent = Object.entries(score)
    .filter(([, [, total]]) => total)
    .map(([font, [good, total]]) => `${FONTS[font]} ${good} of ${total}`)
    .join(", ");
  renderVerdict();
}

const WAITING = {
  geist: "Plain Geist Mono. All 42 characters carry the same weight, so your eye has nothing to grab.",
  degen: "Degen Mono. First four and last four lit, the 32 in between dimmed. Compare the bright parts.",
};

function renderVerdict() {
  const { attack, real, picked } = round;
  const { right, wrong, waiting = WAITING } = ATTACKS[attack];
  const lost = picked !== null && picked !== real;
  $("#verdict").textContent = picked === null ? waiting[state.wallet] : lost ? wrong : right;
  // The minus sign is all the font needs to turn this red.
  $("#sum").textContent = `${lost ? "-" : ""}42.5 ETH`;
}

picks.forEach((button, i) => {
  button.disabled = false;
  button.addEventListener("click", () => answer(i));
});
for (const input of $$('input[name="attack"]')) input.addEventListener("change", () => deal(input.value));
$("#next-attack").addEventListener("click", () => {
  const order = Object.keys(ATTACKS);
  deal(order[(order.indexOf(round.attack) + 1) % order.length]);
});
$("#flip").addEventListener("click", () => {
  state.wallet = state.wallet === "degen" ? "geist" : "degen";
  repaint("hexes");
});

const own = $("#own");
function checkOwn() {
  const text = own.value.trim();
  const cells = length(text);
  const echo = $("#echo");
  echo.hidden = !text;
  echo.style.setProperty("--cells", Math.max(cells, 1));
  $(".hex", echo).textContent = text;
  $("#own-hint").textContent =
    !text ? "It stays in this page. There is nowhere to send it."
    : !/^0x/.test(text) ? "Start with 0x. That's the prefix the font looks for."
    : !/^0x[0-9a-f]*$/i.test(text) ? "Something in there isn't hex. Check for a typo."
    : cells < 14 ? "Too short. The rule needs 12 hex characters, which is why 0xdead stays plain."
    : cells === 42 ? "42 characters, the right length for an address."
    : cells === 66 ? "66 characters, the right length for a transaction hash."
    : `${cells} characters. An address has 42 and a hash has 66.`;
}
own.addEventListener("input", checkOwn);
$("#own-sample").addEventListener("click", () => {
  own.value = "0x9f3c41d7e8a05b62c1f49d3e7a86b05c2d1e94f7380ab6c5d2e7f10394a8bc51";
  checkOwn();
});

/* Matrix */

wireCopy(
  $("#cope-copy"),
  () => $$(".cope", $("#cope-grid")).map((cell) => cell.textContent).join("\n"),
  (text) => { $("#cope-clip").textContent = `Your clipboard now says: ${text.split("\n").join(", ")}.`; },
);

/* Install */

wireTabs($(".setup-tabs"));
for (const snippet of $$(".snippet")) {
  const files = $$(".file", snippet);
  const openers = $$("[data-open]", snippet);
  for (const opener of openers) {
    opener.addEventListener("click", () => {
      for (const other of openers) other.setAttribute("aria-pressed", String(other === opener));
      for (const file of files) file.classList.toggle("is-on", file.dataset.file === opener.dataset.open);
    });
  }
  wireCopy($(".copy", snippet), () => $(".file.is-on pre", snippet).textContent);
}

/* Under the hood. The passes below match a HarfBuzz trace of the shipped font. */

const TRACES = {
  address: {
    text: REAL,
    passes: [
      { lookup: 19, role: "addr_edge", from: 0, to: 5, together: true },
      { lookup: 20, role: "addr_mid", from: 6, to: 41 },
      { lookup: 21, role: "addr_edge", from: 38, to: 41, together: true },
    ],
  },
  ticker: {
    text: "$AI16Z",
    passes: [
      { lookup: 26, role: "ticker", from: 0, to: 1, together: true },
      { lookup: 27, role: "ticker", from: 2, to: 5 },
    ],
  },
  loss: {
    text: "-$19,400",
    passes: [
      { lookup: 24, role: "red", from: 0, to: 1, together: true },
      { lookup: 25, role: "red", from: 2, to: 7 },
    ],
  },
};
const GLYPHS = { $: "dollar", "-": "hyphen", ",": "comma", 0: "zero", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine" };
const buffer = $("#buffer");
const step = $("#step");
let steps = [];
let running;

function loadTrace(name) {
  clearTimeout(running);
  const { text, passes } = TRACES[name];
  steps = passes.flatMap((pass, at) => {
    const cells = Array.from({ length: pass.to - pass.from + 1 }, (_, i) => pass.from + i);
    return (pass.together ? [cells] : cells.map((cell) => [cell])).map((group) => ({ ...pass, at, cells: group }));
  });
  buffer.style.setProperty("--cells", text.length);
  buffer.replaceChildren(...[...text].map((char) => {
    const cell = document.createElement("span");
    cell.textContent = char;
    return cell;
  }));
  for (const list of $$(".passes ol")) list.classList.toggle("is-on", list.dataset.sample === name);
  step.max = steps.length;
  drawStep(steps.length);
}

function drawStep(n) {
  step.value = n;
  const cells = [...buffer.children];
  for (const cell of cells) cell.className = "";
  for (const { role, cells: hit } of steps.slice(0, n)) for (const i of hit) cells[i].className = role;

  const now = steps[n - 1];
  const items = $$(".passes ol.is-on li");
  items.forEach((item, i) => item.classList.toggle("is-now", i === now?.at));
  if (!now) {
    $("#readout").textContent = "Plain glyphs, straight from the character map.";
    return;
  }
  for (const i of now.cells) cells[i].classList.add("now");
  const [first, last] = [now.cells[0], now.cells.at(-1)];
  const glyph = GLYPHS[cells[first].textContent] ?? cells[first].textContent;
  $("#readout").textContent = now.together
    ? `Lookup ${now.lookup}: glyphs ${first} to ${last} become .${now.role} in one go.`
    : `Lookup ${now.lookup}: glyph ${first}, ${glyph} becomes ${glyph}.${now.role}.`;
  step.setAttribute("aria-valuetext", $("#readout").textContent);
}

function run() {
  clearTimeout(running);
  drawStep(0);
  const pace = Math.max(36, 1100 / steps.length);
  const tick = () => {
    const n = Number(step.value) + 1;
    drawStep(n);
    if (n < steps.length) running = setTimeout(tick, steps[n - 1].together ? 420 : pace);
  };
  running = setTimeout(tick, 420);
}

step.addEventListener("input", () => { clearTimeout(running); drawStep(Number(step.value)); });
$("#run").addEventListener("click", run);
for (const input of $$('input[name="sample"]')) input.addEventListener("change", () => { loadTrace(input.value); run(); });

function measure() {
  if (!$("#width-off").offsetParent) return;
  const [off, on] = ["#width-off", "#width-on"].map((id) => $(id).getBoundingClientRect().width);
  $("#measure-off").textContent = `${off.toFixed(2)} px`;
  $("#measure-on").textContent = `${on.toFixed(2)} px`;
  $("#measure-shift").textContent = `${Math.abs(on - off).toFixed(2)} px`;
}

const ink = $("#ink");
let inked = false;
ink.addEventListener("input", () => {
  inked = true;
  $("#layers").style.setProperty("--ink-pick", ink.value);
});

/* Dock */

let ran = false;
const selectDock = wireTabs($(".dock-tabs"), (tab) => {
  const panel = tab.getAttribute("aria-controls");
  history.replaceState(null, "", `#${panel}`);
  if (panel === "hood") {
    document.fonts.ready.then(measure);
    if (!ran && !calm.matches) run();
    ran = true;
  }
  $("#dock").scrollIntoView({ block: "start", behavior: calm.matches ? "auto" : "smooth" });
});

/* Start */

// With motion off the tape stands still and scrolls by hand, so it needs a tab stop.
if (calm.matches) $(".tape-view").tabIndex = 0;

new IntersectionObserver(([entry]) => $(".dock-strip").classList.toggle("is-docked", !entry.isIntersecting)).observe($(".controls"));
addEventListener("resize", () => { fitAll(); autoSize(); measure(); });

loadTrace($('input[name="sample"]:checked').value);
deal($('input[name="attack"]:checked').value, round.real);
render();
feedProof();
logProof();
padProof();
checkOwn();
document.fonts.ready.then(fitAll);

const linked = $(`.dock-tabs [aria-controls="${CSS.escape(location.hash.slice(1))}"]`);
if (linked) selectDock(linked);
