import "./styles/base.css";
import "./styles/evening.css";
import { IS_DEMO, LANG, PHONE, ROOT, WHATSAPP, still } from "./config.js";
import { blank, read, write } from "./data/card.js";
import { iso, phone, send } from "./data/ledger.js";
import { HALL, POWER_SECONDS, ROOM_COUNT, SETS, SIZES, cost, lakh, seats, size } from "./data/resort.js";
import { $, $$, el, get, put, sheets } from "./ui/dom.js";
import { startScene } from "./ui/scene.js";
import * as sound from "./ui/sound.js";
import { t } from "./words.js";

const root = document.documentElement;
const body = document.body;
const say = /** @type {HTMLElement} */ ($("[data-say]"));
const words = { h: /** @type {HTMLElement} */ ($("[data-h]")), hour: /** @type {HTMLElement} */ ($("[data-hour]")), t: /** @type {HTMLElement} */ ($("[data-t]")), sit: /** @type {HTMLElement} */ ($("[data-sit]")) };
const nf = new Intl.NumberFormat("en-IN");

// ---- the card
const shared = read(location.hash);
let card = shared ?? read(get("saanjh-card") ?? "") ?? blank();
const keep = () => put("saanjh-card", write(card));
if (shared) {
  keep();
  history.replaceState(null, "", location.pathname);
}
/** @type {ReturnType<typeof startScene>|null} */
let scene = null;
try {
  scene = startScene(/** @type {HTMLCanvasElement} */ ($("#lawn")));
} catch (e) {
  // Without 3D drawing the same evening is a set of photographs.
  root.dataset.why = String(e).slice(0, 200);
  root.classList.add("flat");
}
const S = { set: /** @type {string} */ ("dusk"), guests: 300, step: "card" };
/** @param {string} s */
const step = (s) => {
  S.step = s;
  body.dataset.step = s;
};
/** @param {string} h @param {string} hour @param {string} text @param {string} [sit] */
function tell(h, hour, text, sit = "") {
  body.classList.add("turning");
  setTimeout(
    () => {
      words.h.textContent = h;
      words.hour.textContent = hour;
      words.t.textContent = text;
      words.sit.textContent = sit;
      body.classList.remove("turning");
    },
    still ? 0 : 320,
  );
  say.textContent = [h, hour, text, sit].filter(Boolean).join(". ");
}
const flat = (/** @type {string} */ id) => root.classList.contains("flat") && root.style.setProperty("--pic", `url("${ROOT}lawn/still-${id}-${innerWidth / innerHeight < 0.85 ? "p" : "d"}.webp")`);
const names = () => (card.names[0] && card.names[1] ? `${card.names[0]} ${t("o.and")} ${card.names[1]}` : card.names[0] || card.names[1]);

// ---- opening the card
const gate = /** @type {HTMLElement} */ ($(".gate"));
const fromFamily = $("[data-from]");
if (shared && names() && fromFamily) {
  fromFamily.textContent = t("c.from", { names: names() });
  fromFamily.hidden = false;
}
let opened = false;
async function open() {
  if (opened) return;
  opened = true;
  gate.classList.add("open");
  root.classList.remove("wait");
  flat("dusk");
  const first = SETS.find((s) => card.functions[s]);
  if (first) {
    // someone sent this evening, or came back to it
    S.guests = card.functions[first] ?? 300;
    step("evening");
    if (scene) scene.ev.r = [1, 0, 0, 0, 0];
    setTimeout(() => void show(first, S.guests), still ? 0 : 1100);
  } else if (get("saanjh-lit") || !scene) {
    step("evening");
    for (const i of [1, 2, 4]) void scene?.spread(i, 1, 1800);
    tell(t("g.pick"), t("t.dusk"), t("c.place"));
  } else {
    step("dusk");
    tell(t("d.h"), t("t.dusk"), t("d.t"));
  }
  setTimeout(() => (gate.hidden = true), still ? 0 : 2600);
  sound.scene("dusk");
}
$("[data-open]")?.addEventListener("click", open);

// ---- lighting the lawn
const LAMPS = { strings: 1, diya: 2, house: 4 };
/** Points on the picture, from its bottom left. */
const WHERE = { strings: { d: [0.79, 0.77], p: [0.5, 0.63] }, diya: { d: [0.602, 0.31], p: [0.765, 0.385] }, house: { d: [0.5, 0.46], p: [0.5, 0.5] } };
/** @type {Set<string>} */
const lit = new Set();
for (const b of $$("[data-lamp]")) {
  const k = /** @type {keyof typeof LAMPS} */ (b.dataset.lamp);
  scene?.pin(b, WHERE[k]);
  b.addEventListener("click", () => light(k));
}
/** @param {keyof typeof LAMPS} k */
function light(k) {
  if (lit.has(k)) return;
  lit.add(k);
  const b = $(`[data-lamp="${k}"]`);
  if (b) b.hidden = true;
  void scene?.spread(LAMPS[k], 1, k === "strings" ? 2400 : 1900);
  const left = 3 - lit.size;
  if (left) {
    words.sit.textContent = t("d.left", { n: left });
    $$("[data-lamp]").find((x) => !x.hidden)?.focus({ preventScroll: true });
  } else {
    put("saanjh-lit", "1");
    setTimeout(
      () => {
        step("evening");
        tell(t("g.pick"), t("t.dusk"), t("c.place"));
        $("[data-set]")?.focus({ preventScroll: true });
      },
      still ? 0 : 1500,
    );
  }
}
$("[data-all]")?.addEventListener("click", () => {
  Object.keys(LAMPS).forEach((k, i) => setTimeout(() => light(/** @type {"diya"} */ (k)), still ? 0 : i * 420));
});

// ---- the four functions and how many are coming
let what = "";
/** @param {string} s @param {number} g @param {boolean} [write_] whether it goes on the card */
async function show(s, g, write_ = true) {
  what = "";
  body.classList.remove("trouble", "past", "dark");
  S.set = s;
  S.guests = g;
  if (write_) {
    card.functions[/** @type {"haldi"} */ (s)] = g;
    keep();
    paint();
  }
  for (const b of $$("[data-set]")) b.setAttribute("aria-pressed", String(b.dataset.set === s));
  for (const b of $$("[data-size]")) b.setAttribute("aria-pressed", String(Number(b.dataset.size) === size(g)));
  const sit = seats(/** @type {"haldi"} */ (s), g);
  tell(t(`f.${s}`), t(`t.${s}`), t(`x.${s}`), `${t("g.n", { n: nf.format(g) })}${t("stop")} ${sit >= g ? t("g.all") : t("g.sit", { sit: nf.format(sit) })}`);
  body.dataset.now = s;
  flat(s);
  sound.scene(s);
  const z = SIZES.indexOf(size(g));
  await scene?.go(s, g);
  scene?.ev.forget(SETS.flatMap((x) => (x === s ? SIZES : [size(card.functions[x] ?? g)]).map((n) => `${x}-${n}`)).concat("hall-300", "dusk-0"));
  if (S.set === s && !what) scene?.soon([[s, SIZES[z + 1] ?? SIZES[z - 1]], [SETS[(SETS.indexOf(/** @type {"haldi"} */ (s)) + 1) % 4], g]]);
}
for (const b of $$("[data-set]")) b.addEventListener("click", () => void show(String(b.dataset.set), card.functions[/** @type {"haldi"} */ (b.dataset.set)] ?? S.guests));
for (const b of $$("[data-size]")) b.addEventListener("click", () => void show(S.set === "dusk" ? "sangeet" : S.set, Number(b.dataset.size)));

// ---- what if
const tray = /** @type {HTMLElement} */ ($("[data-tray]"));
const ifs = /** @type {HTMLElement} */ ($("[data-ifs]"));
ifs.addEventListener("click", () => {
  const show_ = Boolean(tray.hidden);
  tray.hidden = !show_;
  ifs.setAttribute("aria-expanded", String(show_));
  body.classList.toggle("asking", show_);
  if (show_) $("button", tray)?.focus({ preventScroll: true });
});
function shut() {
  tray.hidden = true;
  ifs.setAttribute("aria-expanded", "false");
  body.classList.remove("asking");
}
/** Whatever goes wrong needs an evening to go wrong in. */
async function evening() {
  if (S.set !== "dusk" && scene?.set !== "hall") return;
  await show(S.set === "dusk" ? "sangeet" : S.set, S.guests, false);
}
const pause = (/** @type {number} */ ms) => new Promise((r) => setTimeout(r, still ? 0 : ms));
/** @type {Record<string, (alive: () => boolean) => Promise<void>>} */
const TROUBLE = {
  async power(alive) {
    const ev = scene?.ev;
    const look = scene?.LOOK[S.set];
    sound.scene("power");
    body.classList.add("dark");
    tell(t("w.power.0"), "0", "");
    if (ev && look) {
      for (const v of [0.2, 0.9, 0.1, 0]) {
        ev.w = [look.w[0], look.w[1] * v, look.w[2], look.w[3] * v * (S.set === "pheras" ? 1 : 1), look.w[4] * v];
        await pause(70);
      }
      void scene?.ease([look.w[0] * 1.2, 0, look.w[2] * 1.35, 0, 0], look.ev * 1.15, 1500);
    }
    await pause(400);
    for (let s = 1; s <= POWER_SECONDS; s++) {
      if (!alive()) return;
      words.hour.textContent = String(s);
      await pause(820);
    }
    if (!alive()) return;
    body.classList.remove("dark");
    sound.scene("running");
    if (ev && look && scene) {
      ev.r = [1, 0, 1, 0, 0];
      ev.w = [look.w[0] * 1.2, look.w[1], look.w[2] * 1.35, look.w[3], look.w[4]];
      void scene.spread(4, 1, 900);
      await pause(350);
      void scene.spread(1, 1, 1300);
      void scene.spread(3, 1, 1300);
      void scene.ease(look.w, look.ev, 1600);
    }
    tell(t("w.power.1", { n: POWER_SECONDS }), t(`t.${S.set}`), t("w.power.t"));
  },
  async rain(alive) {
    const g = S.guests;
    sound.scene("rain");
    tell(t("w.rain.0"), t("t.hall"), "");
    if (scene) {
      const look = scene.LOOK[S.set];
      scene.soon(["hall-300"]);
      void scene.ease([look.w[0] * 0.7, look.w[1], look.w[2] * 0.35, look.w[3], look.w[4]], look.ev, 1600);
      await scene.move(1200, (k) => scene && (scene.ev.rain = k));
      await pause(1700);
      if (!alive()) return;
      flat("hall");
      await scene.go("hall", 300);
      if (!alive()) return;
      void scene.move(500, (k) => scene && (scene.ev.rain = k));
    } else flat("hall");
    sound.scene("rain");
    tell(g <= HALL ? t("w.rain.1") : t("w.rain.2", { sit: HALL }), t("t.hall"), g <= HALL ? t("w.rain.t", { sit: g }) : t("w.rain.no", { n: nf.format(g) }));
  },
  async more(alive) {
    const n = S.guests + 200;
    if (n > 1000) {
      tell(t("w.more.no"), t("g.n", { n: nf.format(n) }), t("w.more.no.t"));
      if (scene) {
        const look = scene.LOOK[S.set];
        await scene.ease(look.w.map((v) => v * 0.72), look.ev, 500);
        await scene.ease(look.w, look.ev, 900);
      }
      return;
    }
    const s = S.set;
    S.guests = n;
    if (scene) await scene.go(s, n);
    if (!alive()) return;
    for (const b of $$("[data-size]")) b.setAttribute("aria-pressed", String(Number(b.dataset.size) === size(n)));
    card.functions[/** @type {"haldi"} */ (s)] = n;
    keep();
    paint();
    tell(t("w.more.1", { n: nf.format(n) }), t(`t.${s}`), t("w.more.t", { sit: nf.format(seats(/** @type {"haldi"} */ (s), n)) }));
  },
  async late() {
    body.classList.add("past");
    sound.scene("late");
    tell(t("w.late.1"), t("t.late"), t("w.late.t"));
    if (scene) {
      const w = scene.LOOK[S.set].w;
      await scene.ease([w[0], w[1] * 0.9, w[2] * 1.2, w[3] * 0.12, w[4]], scene.LOOK[S.set].ev, 1800);
    }
  },
};
for (const b of $$("[data-if]"))
  b.addEventListener("click", async () => {
    const k = String(b.dataset.if);
    shut();
    await evening();
    what = k;
    scene?.stop();
    body.classList.add("trouble");
    await TROUBLE[k](() => what === k);
    if (what === k) $("[data-back]")?.focus({ preventScroll: true });
  });
$("[data-back]")?.addEventListener("click", async () => {
  const s = S.set;
  const look = scene?.LOOK[s];
  const hall = scene?.set === "hall";
  if (scene && look && !hall) {
    void scene.move(700, (k) => scene && (scene.ev.rain = Math.min(scene.ev.rain, 1 - k)));
    void scene.ease(look.w, look.ev, 900);
    for (const i of [1, 2, 3, 4]) void scene.spread(i, 1, 900);
  }
  await show(s, S.guests);
  $(`[data-set="${s}"]`)?.focus({ preventScroll: true });
});

// ---- our card
const dlg = /** @type {HTMLDialogElement} */ ($("#card"));
const board = /** @type {HTMLElement} */ ($("[data-board]"));
scene?.nameboard(board);
const inputs = /** @type {HTMLInputElement[]} */ ($$("[data-name]", dlg));
const date = /** @type {HTMLInputElement} */ ($("[data-date]", dlg));
const rooms = /** @type {HTMLInputElement} */ ($("[data-rooms]", dlg));
const day = (/** @type {string} */ d) => new Intl.DateTimeFormat(LANG === "hi" ? "hi-IN" : "en-IN", { day: "numeric", month: "long", year: "numeric" }).format(new Date(`${d}T12:00:00`));
/** Writes the card again: on the board, on its tab and on the sheet. */
function paint() {
  const n = names();
  const [b1, b2] = board.children;
  if (card.names[0] && card.names[1]) b1.replaceChildren(card.names[0], " ", el("small", {}, t("o.and")), " ", card.names[1]);
  else b1.textContent = n || t("o.names");
  b2.textContent = card.date ? day(card.date) : "";
  board.classList.toggle("blank", !n);
  const count = SETS.filter((s) => card.functions[s]).length;
  const lines = /** @type {HTMLElement} */ ($("[data-lines]"));
  lines.replaceChildren(
    ...(n ? [el("b", {}, n)] : []),
    ...SETS.filter((s) => card.functions[s]).map((s) => el("span", {}, t("o.line", { f: t(`f.${s}`), n: nf.format(card.functions[s] ?? 0) }))),
    ...(count || n ? [] : [el("span", { class: "dim" }, t("o.empty"))]),
  );
  $("[data-count]")?.replaceChildren(count ? String(count) : "");
  const list = /** @type {HTMLElement} */ ($("[data-list]", dlg));
  list.replaceChildren(
    ...SETS.filter((s) => card.functions[s]).map((s) => {
      const x = el("button", { type: "button", class: "off", "aria-label": `${t("o.off")}: ${t(`f.${s}`)}` }, "×");
      x.addEventListener("click", () => {
        delete card.functions[s];
        keep();
        paint();
        inputs[0].focus();
      });
      return el("li", {}, el("b", {}, t(`f.${s}`)), el("span", {}, t("g.n", { n: nf.format(card.functions[s] ?? 0) })), x);
    }),
    ...(count ? [] : [el("li", { class: "dim" }, t("o.none"))]),
  );
  const c = cost({ functions: card.functions, rooms: card.rooms, nights: card.nights, nonveg: card.nonveg });
  const about = /** @type {HTMLElement} */ ($("[data-about]", dlg));
  about.textContent = count ? t("o.cost", { low: lakh(c.low, LANG), high: lakh(c.high, LANG) }) : "";
  /** @type {HTMLElement} */ ($("[data-roomsn]", dlg)).textContent = String(card.rooms);
}
inputs.forEach((i, k) => {
  i.value = card.names[k];
  i.addEventListener("input", () => {
    card.names[k] = i.value.trim().slice(0, 24);
    keep();
    paint();
  });
});
date.min = iso(new Date(Date.now() + 864e5));
date.value = card.date;
date.addEventListener("change", () => {
  card.date = date.value >= date.min ? date.value : "";
  keep();
  paint();
});
rooms.max = String(ROOM_COUNT);
rooms.value = String(card.rooms);
rooms.addEventListener("input", () => {
  card.rooms = Number(rooms.value);
  keep();
  paint();
});
const face = /** @type {HTMLElement} */ ($("[data-face]", dlg));
const last = /** @type {HTMLFormElement} */ ($("[data-last]", dlg));
const done = /** @type {HTMLElement} */ ($("[data-done]", dlg));
/** @param {"face"|"last"|"done"} k */
function leaf(k) {
  face.hidden = k !== "face";
  last.hidden = k !== "last";
  done.hidden = k !== "done";
  dlg.scrollTop = 0;
}
for (const b of $$("[data-card]"))
  b.addEventListener("click", () => {
    leaf("face");
    paint();
    dlg.showModal();
  });
board.addEventListener("click", () => {
  leaf("face");
  dlg.showModal();
  inputs[0].focus();
});
$("[data-share]", dlg)?.addEventListener("click", async () => {
  const url = `${location.origin}${location.pathname}#${write(card)}`;
  const note = /** @type {HTMLElement} */ ($("[data-shared]", dlg));
  try {
    if (navigator.share && matchMedia("(pointer: coarse)").matches) {
      await navigator.share({ title: t("name"), text: names() ? t("c.from", { names: names() }) : t("o.share.wa"), url });
      return;
    }
    await navigator.clipboard.writeText(url);
    note.textContent = t("o.shared");
  } catch (e) {
    if (/** @type {Error} */ (e).name !== "AbortError") note.replaceChildren(el("a", { href: url }, url));
  }
});
$("[data-ask]", dlg)?.addEventListener("click", () => {
  leaf("last");
  $("h2", last)?.focus();
});
$("[data-tocard]", dlg)?.addEventListener("click", () => leaf("face"));
last.addEventListener("submit", (e) => {
  e.preventDefault();
  const who = /** @type {HTMLInputElement} */ ($("[data-who]", last));
  const ph = /** @type {HTMLInputElement} */ ($("[data-phone]", last));
  const err = /** @type {HTMLElement} */ ($("[role=alert]", last));
  const num = phone(ph.value);
  const bad = who.value.trim().length < 2 ? who : num ? null : ph;
  who.removeAttribute("aria-invalid");
  ph.removeAttribute("aria-invalid");
  if (bad || !num) {
    err.textContent = t(bad === who ? "e.name" : "e.phone");
    bad?.setAttribute("aria-invalid", "true");
    bad?.focus();
    return;
  }
  err.textContent = "";
  const sent = send({ ...card, who: who.value.trim(), phone: num, lang: LANG });
  /** @type {HTMLElement} */ ($("[data-ref]", done)).textContent = sent.ref;
  /** @type {HTMLElement} */ ($("[data-when]", done)).textContent = t("s.t", { phone: num });
  const text = [t("name"), `${t("s.ref")}: ${sent.ref}`, names(), card.date && day(card.date), ...SETS.filter((s) => card.functions[s]).map((s) => t("o.line", { f: t(`f.${s}`), n: card.functions[s] ?? 0 })), card.rooms ? t("o.rooms.n", { n: card.rooms }) : "", `${sent.who}, ${num}`, t("concept")].filter(Boolean).join("\n");
  const a = /** @type {HTMLAnchorElement} */ ($("[data-save]", done));
  a.href = URL.createObjectURL(new Blob([text], { type: "text/plain;charset=utf-8" }));
  a.download = `${sent.ref}.txt`;
  leaf("done");
  $("h2", done)?.focus();
});

// ---- more, sound, talking to someone
const more = /** @type {HTMLDialogElement} */ ($("#more"));
for (const b of $$("[data-more]")) b.addEventListener("click", () => more.showModal());
const snd = /** @type {HTMLElement} */ ($("[data-sound]"));
snd.addEventListener("click", () => {
  const is = sound.toggle();
  snd.setAttribute("aria-pressed", String(is));
  snd.setAttribute("aria-label", t(is ? "sound.off" : "sound.on"));
});
for (const b of $$("[data-way]"))
  b.addEventListener("click", () => {
    const wa = b.dataset.way === "wa";
    const text = [t("o.share.wa"), names(), card.date && day(card.date), ...SETS.filter((s) => card.functions[s]).map((s) => t("o.line", { f: t(`f.${s}`), n: card.functions[s] ?? 0 }))].filter(Boolean).join(", ");
    if (IS_DEMO) {
      for (const d of $$("[data-demo]")) d.textContent = `${wa ? `“${text}” ` : ""}${t("s.demo")}`;
    } else location.href = wa ? `https://wa.me/${WHATSAPP}?text=${encodeURIComponent(text)}` : `tel:${PHONE}`;
  });
const lang = /** @type {HTMLAnchorElement} */ ($("[data-lang]"));
lang.addEventListener("click", () => (lang.hash = write(card)));

sheets();
paint();
step("card");
if (scene) {
  scene
    .open()
    .then(() => root.classList.add("ready"))
    .catch(() => root.classList.add("flat", "ready"));
  scene.soon(["dusk-0"]);
} else root.classList.add("ready");
flat("dusk");
