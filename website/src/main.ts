import "./base.css";
import "./site.css";
import { loadData, type StudyData } from "./data";
import { readPrefs, writePrefs } from "./prefs";
import { Playback, reducedMotion } from "./playback";
import { downloadJson } from "./export";

type Encoder = "standard" | "left_to_right" | "character_level";
type Compared = "character_level" | "left_to_right";
interface EncoderRow { n_tokens: number; per_token_ppl: number; bits_per_byte: number; mean_nll_word_initial?: number; mean_nll_word_internal?: number }
interface Case {
  arxiv_id: string;
  category: string;
  prompt: string;
  n_bytes: number;
  sizes: Record<string, Record<Encoder, EncoderRow>>;
  gap: Record<Compared, Record<string, number>>;
  delta: Record<Compared, number>;
  mechanism: number;
}
interface Claim { id: string; text: string; label: string; evidence: string[]; display_values: string[] }
interface Data extends StudyData { sizes: string[]; cases: Case[]; claims: Claim[] }

const PREFS_KEY = "bpe-merge-study-prefs";
const EXPORT_CLAIMS = ["C1", "C5", "C6", "C13"];
const ENCODERS: [Encoder, string][] = [["standard", "Standard"], ["left_to_right", "Left to right"], ["character_level", "Character level"]];
const COMPARED_NAME: Record<Compared, string> = { character_level: "character level", left_to_right: "left to right" };
const MODEL: Record<string, string> = { "0.5B": "Qwen2-0.5B-Instruct", "1.5B": "Qwen2-1.5B-Instruct" };

const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;
const $ = <T extends HTMLElement>(sel: string) => document.querySelector<T>(sel)!;

let data: Data;
let current = 0;
let compare: Compared = "character_level";
let order: number[] = [];
let wired = false;
let playback: Playback | undefined;

const fixed = (digits: number) => new Intl.NumberFormat("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
const f2 = fixed(2);
const f3 = fixed(3);
const int = new Intl.NumberFormat("en-US");
const signed = (v: number) => (v >= 0 ? "+" : "-") + f3.format(Math.abs(v));

function el(tag: string, cls?: string, text?: string): HTMLElement {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}

function firstSentence(text: string): string {
  const m = text.match(/^(.+?[.?!])\s/);
  return m ? m[1] : text;
}

function fillClaims(): void {
  const byId = new Map(data.claims.map((c) => [c.id, c]));
  document.querySelectorAll<HTMLElement>("[data-claim]").forEach((p) => {
    const c = byId.get(p.dataset.claim!);
    if (!c) throw new Error(`claim ${p.dataset.claim} missing`);
    p.replaceChildren(document.createTextNode(c.text), el("span", "label", `${c.id}, ${c.label}`));
  });
  const list = $("#evidence-list");
  list.replaceChildren(...data.claims.map((c) => {
    const li = el("li");
    li.append(el("p", "ev-text", `${c.id}. ${c.text}`), el("p", "ev-label", c.label), el("p", "ev-files mono", c.evidence.join(", ")));
    return li;
  }));
}

function fillSlip(): void {
  const c = data.cases[0];
  const s = c.sizes["0.5B"];
  $("#slip-id").textContent = `arXiv ${c.arxiv_id}, ${c.category}`;
  $("#slip-text").textContent = firstSentence(c.prompt);
  const rows: [string, number][] = [["Bytes", c.n_bytes], ["Standard tokens", s.standard.n_tokens], ["Left to right tokens", s.left_to_right.n_tokens], ["Character-level tokens", s.character_level.n_tokens]];
  $("#slip-counts").replaceChildren(...rows.flatMap(([k, v]) => [el("dt", "", k), el("dd", "mono", int.format(v))]));
}

function fillSelect(): void {
  const select = $<HTMLSelectElement>("#case");
  const groups = new Map<string, HTMLOptGroupElement>();
  select.replaceChildren();
  data.cases.forEach((c, i) => {
    let g = groups.get(c.category);
    if (!g) {
      g = document.createElement("optgroup");
      g.label = c.category;
      groups.set(c.category, g);
      select.append(g);
    }
    const o = document.createElement("option");
    o.value = String(i);
    o.textContent = `${c.arxiv_id}: ${firstSentence(c.prompt).slice(0, 48)}`;
    g.append(o);
  });
}

function sortOrder(): void {
  order = data.cases.map((_, i) => i).sort((a, b) => data.cases[b].delta[compare] - data.cases[a].delta[compare]);
}

function renderTable(c: Case): void {
  const table = $<HTMLTableElement>("#case-table");
  const models = data.sizes.map((z) => `${MODEL[z]} (${z})`).join(" and ");
  const cap = el("caption", "", `Saved numbers for arXiv ${c.arxiv_id}, ${int.format(c.n_bytes)} bytes, with ${models}`);
  const head = el("thead");
  const top = el("tr");
  const corner = el("td");
  corner.setAttribute("colspan", "2");
  top.append(corner);
  ["Perplexity per token", "Bits per byte"].forEach((t) => {
    const th = el("th", "", t);
    th.setAttribute("scope", "colgroup");
    th.setAttribute("colspan", String(data.sizes.length));
    top.append(th);
  });
  const hr = el("tr");
  ["Encoder", "Tokens", ...data.sizes, ...data.sizes].forEach((t, i) => {
    const th = el("th", i === 0 ? "left" : "", t);
    th.setAttribute("scope", "col");
    hr.append(th);
  });
  head.append(top, hr);
  const body = el("tbody");
  ENCODERS.forEach(([enc, name]) => {
    const tr = el("tr", enc === compare ? "is-compared" : "");
    const th = el("th", "left", name);
    th.setAttribute("scope", "row");
    tr.append(th, el("td", "mono", int.format(c.sizes["0.5B"][enc].n_tokens)));
    data.sizes.forEach((z) => tr.append(el("td", "mono", f2.format(c.sizes[z][enc].per_token_ppl))));
    data.sizes.forEach((z) => tr.append(el("td", "mono", f3.format(c.sizes[z][enc].bits_per_byte))));
    body.append(tr);
  });
  table.replaceChildren(cap, head, body);
}

function renderGap(c: Case): void {
  const g = c.gap[compare];
  const small = c.sizes["0.5B"].character_level;
  const big = c.sizes["1.5B"].character_level;
  const rows: [string, string][] = [
    [`Gap with ${MODEL["0.5B"]}`, `${f3.format(g["0.5B"])} nats per token`],
    [`Gap with ${MODEL["1.5B"]}`, `${f3.format(g["1.5B"])} nats per token`],
    [`Change in the ${COMPARED_NAME[compare]} gap`, `${signed(c.delta[compare])} nats per token`],
    ["Word-initial mean NLL, character level", `${f3.format(small.mean_nll_word_initial!)} to ${f3.format(big.mean_nll_word_initial!)} nats`],
    ["Word-internal mean NLL, character level", `${f3.format(small.mean_nll_word_internal!)} to ${f3.format(big.mean_nll_word_internal!)} nats`],
    ["Internal drop minus initial drop", `${signed(c.mechanism)} nats`],
  ];
  $("#case-gap").replaceChildren(...rows.map(([k, v]) => {
    const row = el("div");
    row.append(el("dt", "", k), el("dd", "mono", v));
    return row;
  }));
}

function renderSorts(c: Case): void {
  const cols = 60, size = 5, pitch = 6;
  const blocks = ENCODERS.map(([enc, name]) => {
    const n = c.sizes["0.5B"][enc].n_tokens;
    const rows = Math.ceil(n / cols);
    let rects = "";
    for (let i = 0; i < n; i++) rects += `<rect x="${(i % cols) * pitch}" y="${Math.floor(i / cols) * pitch}" width="${size}" height="${size}" rx="1"/>`;
    const wrap = el("div", "sort-block");
    wrap.append(el("p", "sort-cap", `${name}: ${int.format(n)} tokens for ${int.format(c.n_bytes)} bytes`));
    const holder = el("div", enc === compare ? "sort-art is-compared" : enc === "standard" ? "sort-art is-standard" : "sort-art");
    holder.innerHTML = `<svg viewBox="0 0 ${cols * pitch} ${rows * pitch}" width="${cols * pitch}" height="${rows * pitch}" aria-hidden="true" focusable="false">${rects}</svg>`;
    wrap.append(holder);
    return wrap;
  });
  $("#sorts").replaceChildren(...blocks);
}

function niceStep(range: number): number {
  const raw = range / 5;
  const p = Math.pow(10, Math.floor(Math.log10(raw)));
  const m = raw / p;
  return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 5 ? 5 : 10) * p;
}

function renderChart(): void {
  const W = 880, rowH = 18, top = 16, bottom = 52, left = 150, right = 24;
  const H = top + order.length * rowH + bottom;
  // The control's gaps sit near zero, so its axis includes zero; the character-level axis is fitted to the data.
  const vals = data.cases.flatMap((c) => [c.gap[compare]["0.5B"], c.gap[compare]["1.5B"]]).concat(compare === "left_to_right" ? [0] : []);
  const step = niceStep(Math.max(...vals) - Math.min(...vals));
  const t0 = Math.floor(Math.min(...vals) / step) * step;
  const t1 = Math.ceil(Math.max(...vals) / step) * step;
  const x = (v: number) => left + ((v - t0) / (t1 - t0)) * (W - left - right);
  const digits = step < 0.1 ? 2 : step < 1 ? 1 : 0;
  let s = "";
  for (let t = t0; t <= t1 + step / 2; t += step) {
    s += `<line class="c-grid${Math.abs(t) < step / 1000 ? " c-zero" : ""}" x1="${x(t)}" x2="${x(t)}" y1="${top}" y2="${top + order.length * rowH}"/>`;
    s += `<text class="c-tick" x="${x(t)}" y="${top + order.length * rowH + 18}" text-anchor="middle">${t.toFixed(digits)}</text>`;
  }
  s += `<text class="c-axis" x="${left + (W - left - right) / 2}" y="${H - 10}" text-anchor="middle">Gap, nats per token: log perplexity of ${COMPARED_NAME[compare]} minus standard</text>`;
  order.forEach((ci, row) => {
    const c = data.cases[ci];
    const y = top + row * rowH + rowH / 2;
    const a = x(c.gap[compare]["0.5B"]);
    const b = x(c.gap[compare]["1.5B"]);
    const on = ci === current ? " is-on" : "";
    if (on) s += `<rect class="c-band" x="0" y="${y - rowH / 2}" width="${W}" height="${rowH}"/>`;
    s += `<text class="c-label${on}" x="${left - 12}" y="${y + 4}" text-anchor="end">${c.arxiv_id}</text>`;
    s += `<line class="c-link${on}" x1="${a}" x2="${b}" y1="${y}" y2="${y}"/>`;
    s += `<circle class="c-open${on}" cx="${a}" cy="${y}" r="4"/><circle class="c-fill${on}" cx="${b}" cy="${y}" r="4"/>`;
  });
  $("#chart").innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" aria-hidden="true" focusable="false">${s}</svg>`;
  const c = data.cases[current];
  const rank = order.indexOf(current) + 1;
  $("#chart-summary").textContent = `arXiv ${c.arxiv_id}: the ${COMPARED_NAME[compare]} gap is ${f3.format(c.gap[compare]["0.5B"])} nats per token with ${MODEL["0.5B"]} and ${f3.format(c.gap[compare]["1.5B"])} with ${MODEL["1.5B"]}, a change of ${signed(c.delta[compare])}; row ${rank} of ${order.length} when sorted by change, largest first.`;
}

function markOverflow(): void {
  document.querySelectorAll<HTMLElement>(".scroll-region[data-note]").forEach((region) => {
    const note = document.getElementById(region.dataset.note!);
    if (note) note.hidden = region.scrollWidth <= region.clientWidth + 1;
  });
}

function update(): void {
  const c = data.cases[current];
  $<HTMLSelectElement>("#case").value = String(current);
  $<HTMLInputElement>(compare === "character_level" ? "#cmp-char" : "#cmp-l2r").checked = true;
  $("#case-id").textContent = `arXiv ${c.arxiv_id}`;
  $("#case-meta").textContent = `${c.category}, ${int.format(c.n_bytes)} bytes, first five sentences of the abstract`;
  $("#case-text").textContent = c.prompt;
  renderTable(c);
  renderGap(c);
  renderSorts(c);
  renderChart();
  markOverflow();
  writePrefs(PREFS_KEY, { compare, case: c.arxiv_id });
}

function setPlayState(s: "playing" | "paused" | "done"): void {
  $("#playstate").textContent = s === "playing" ? "Playing through the prompts in chart order" : s === "paused" ? "Playback paused" : "Playback finished at the last row";
}

function applyMotionPreference(): void {
  const reduce = reducedMotion.matches;
  $("#play").hidden = reduce;
  $("#pause").hidden = reduce;
  $("#playstate").hidden = reduce;
  $("#motion-note").hidden = !reduce;
  if (reduce) playback?.pause();
}

function wire(): void {
  if (wired) return;
  wired = true;
  $<HTMLSelectElement>("#case").addEventListener("change", (e) => { current = Number((e.target as HTMLSelectElement).value); update(); });
  $("#prev").addEventListener("click", () => { current = (current + data.cases.length - 1) % data.cases.length; update(); });
  $("#next").addEventListener("click", () => { current = (current + 1) % data.cases.length; update(); });
  document.querySelectorAll<HTMLInputElement>('input[name="compare"]').forEach((r) => r.addEventListener("change", () => {
    compare = r.value as Compared;
    sortOrder();
    update();
  }));
  playback = new Playback(data.cases.length, 1200, (i) => { current = order[i]; update(); }, setPlayState);
  $("#play").addEventListener("click", () => {
    const at = order.indexOf(current);
    playback!.jump(at >= order.length - 1 ? 0 : at);
    playback!.play();
  });
  $("#pause").addEventListener("click", () => playback!.pause());
  $("#export").addEventListener("click", () => {
    const c = data.cases[current];
    downloadJson(`prompt-${c.arxiv_id}.json`, {
      record: "prompt", arxiv_id: c.arxiv_id, category: c.category, compare_encoder: compare, n_bytes: c.n_bytes,
      sizes: c.sizes, gap: c.gap, delta: c.delta, mechanism: c.mechanism,
    }, data, EXPORT_CLAIMS);
  });
  reducedMotion.addEventListener("change", applyMotionPreference);
  if ("ResizeObserver" in window) {
    // Deferred one frame, so a note shown here cannot resize an observed region inside the same observer pass.
    const resized = new ResizeObserver(() => requestAnimationFrame(markOverflow));
    document.querySelectorAll(".scroll-region, #case-table").forEach((node) => resized.observe(node));
  }
}

function render(loaded: StudyData): void {
  const d = loaded as Data;
  if (!Array.isArray(d.cases) || d.cases.length === 0 || !Array.isArray(d.sizes)) throw new Error("unexpected data shape");
  data = d;
  const prefs = readPrefs(PREFS_KEY, { compare: "character_level", case: "" });
  compare = prefs.compare === "left_to_right" ? "left_to_right" : "character_level";
  const saved = data.cases.findIndex((c) => c.arxiv_id === prefs.case);
  current = saved >= 0 ? saved : 0;
  fillClaims();
  fillSlip();
  fillSelect();
  sortOrder();
  wire();
  applyMotionPreference();
  $("#playstate").textContent = "Playback stopped";
  update();
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  status.classList.remove("done");
  errorBox.hidden = true;
  try {
    const loaded = await loadData();
    render(loaded);
    app.hidden = false;
    markOverflow();
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "Data loaded";
    status.classList.add("done");
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
void start();
