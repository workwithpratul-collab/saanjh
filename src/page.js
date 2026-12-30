import "./styles/base.css";
import "./styles/pages.css";
import { IS_DEMO, LANG, PHONE, WHATSAPP } from "./config.js";
import { blank, read, write } from "./data/card.js";
import { STAGES, clashes, late, samples, saved, store } from "./data/ledger.js";
import { ROOMS, ROOM_COUNT, SETS, cost, lakh, roomCost } from "./data/resort.js";
import { $, $$, el, get, put, sheets } from "./ui/dom.js";
import { t } from "./words.js";

const nf = new Intl.NumberFormat("en-IN");
const card = read(get("saanjh-card") ?? "") ?? blank();
const keep = () => put("saanjh-card", write(card));
/** One of a group is chosen. @param {HTMLElement[]} all @param {HTMLElement} one */
const press = (all, one) => all.forEach((b) => b.setAttribute("aria-pressed", String(b === one)));

// ---- every page: the menu and talking to someone
const more = /** @type {HTMLDialogElement} */ ($("#more"));
$("[data-more]")?.addEventListener("click", () => more.showModal());
for (const b of $$("[data-way]"))
  b.addEventListener("click", () => {
    if (IS_DEMO) for (const d of $$("[data-demo]")) d.textContent = t("s.demo");
    else location.href = b.dataset.way === "wa" ? `https://wa.me/${WHATSAPP}` : `tel:${PHONE}`;
  });
sheets();

// ---- lawns and halls
const spots = $$("[data-place]");
for (const b of spots)
  b.addEventListener("click", () => {
    press(spots, b);
    $$(".told article").forEach((a, i) => (a.hidden = i !== Number(b.dataset.place)));
    const a = $(".told article:not([hidden])");
    if (a && a.getBoundingClientRect().top > innerHeight * 0.75) a.scrollIntoView({ block: "center", behavior: "smooth" });
  });

// ---- rooms: the house lights up as people arrive
const stay = /** @type {HTMLInputElement|null} */ ($("[data-stay]"));
if (stay) {
  const all = ROOMS.reduce((s, r) => s + r.n * r.beds, 0);
  /** Simple rooms first. @param {number} people */
  const need = (people) => {
    let left = people;
    let n = 0;
    for (const r of ROOMS) {
      const k = Math.min(r.n, Math.ceil(left / r.beds));
      n += k;
      left -= Math.min(left, k * r.beds);
    }
    return n;
  };
  stay.max = String(all + 20);
  const lamps = ROOMS.flatMap((r) => $$(`.floor.${r.id} i`));
  const draw = () => {
    const p = Number(stay.value);
    const n = need(p);
    lamps.forEach((w, i) => w.classList.toggle("on", i < n));
    /** @type {HTMLElement} */ ($("[data-stayn]")).textContent = String(p);
    /** @type {HTMLElement} */ ($("[data-need]")).textContent = p > all ? t("m.full", { n: all }) : t("m.need", { rooms: n, sum: `₹${nf.format(roomCost(n))}` });
    card.rooms = Math.min(ROOM_COUNT, n);
  };
  stay.addEventListener("input", draw);
  draw();
}

// ---- food: one menu at a time on a phone, all four on a desk
const menus = $$("[data-menu]");
for (const b of menus)
  b.addEventListener("click", () => {
    press(menus, b);
    $$(".menu-card").forEach((m, i) => m.toggleAttribute("data-shut", i !== Number(b.dataset.menu)));
  });

// ---- the cost guide
const guide = /** @type {HTMLFormElement|null} */ ($("[data-cost]"));
if (guide) {
  const f = /** @type {any} */ (guide.elements);
  // An empty card starts from an example, so the first range means something.
  if (!SETS.some((x) => card.functions[x])) Object.assign(card, { functions: { sangeet: 300, reception: 600 }, rooms: card.rooms || 20 });
  for (const s of SETS) f[s].value = String(card.functions[s] ? [150, 300, 600, 1000].find((x) => x >= (card.functions[s] ?? 0)) : 0);
  f.rooms.value = String(card.rooms);
  f.nights.value = String(card.nights);
  f.nonveg.checked = card.nonveg;
  const draw = () => {
    for (const s of SETS) {
      const n = Number(f[s].value);
      if (n) card.functions[s] = n;
      else delete card.functions[s];
    }
    card.rooms = Number(f.rooms.value);
    card.nights = Number(f.nights.value);
    card.nonveg = f.nonveg.checked;
    const c = cost(card);
    const any = c.rows.some((r) => r.id !== "rooms");
    /** @type {HTMLElement} */ ($("[data-urn]")).textContent = String(card.rooms);
    /** @type {HTMLElement} */ ($("[data-unn]")).textContent = String(card.nights);
    /** @type {HTMLElement} */ ($("[data-low]")).textContent = any ? lakh(c.low, LANG) : "…";
    /** @type {HTMLElement} */ ($("[data-high]")).textContent = any ? lakh(c.high, LANG) : "…";
    $("[data-rows]")?.replaceChildren(...(any ? c.rows.map((r) => el("li", {}, el("span", {}, r.id === "rooms" ? t("o.rooms") : t(`f.${r.id}`)), el("b", {}, lakh(r.sum, LANG)))) : [el("li", {}, t("u.zero"))]));
  };
  guide.addEventListener("input", draw);
  guide.addEventListener("submit", (e) => e.preventDefault());
  draw();
}
for (const a of $$("[data-put]")) a.addEventListener("click", keep);

// ---- the resort's ledger
const book = $("[data-ledger]");
if (book) {
  const mine = saved();
  let list = mine.some((e) => e.sample) ? mine : [...mine, ...samples(Date.now())];
  let only = "all";
  const day = (/** @type {string} */ d) => new Intl.DateTimeFormat(LANG === "hi" ? "hi-IN" : "en-IN", { day: "numeric", month: "short", year: "numeric" }).format(new Date(`${d}T12:00:00`));
  const ago = (/** @type {number} */ at) => {
    const h = Math.max(0, Math.round((Date.now() - at) / 36e5));
    return h < 48 ? t("l.when", { h }) : t("l.days", { d: Math.round(h / 24) });
  };
  const draw = () => {
    const now = Date.now();
    const two = clashes(list);
    const show = list.filter((e) => only === "all" || e.stage === only).sort((a, b) => b.at - a.at);
    /** @type {HTMLElement} */ ($("[data-tally]")).textContent = `${t("l.wait", { n: list.filter((e) => e.stage === "new").length })}${t("stop")} ${two.size ? `${t("l.clash")}: ${[...two].map(day).join(", ")}${t("stop")}` : ""}`;
    book.replaceChildren(
      ...(show.length ? [] : [el("li", { class: "none" }, t("l.empty"))]),
      ...show.map((e) => {
        const pick = el("select", { "aria-label": `${t("l.next")}: ${e.who}` }, ...STAGES.map((s) => el("option", { value: s, selected: s === e.stage }, t(`l.${s}`))));
        pick.addEventListener("change", () => {
          e.stage = pick.value;
          store(list);
          draw();
          $$("select", book)[show.indexOf(e)]?.focus();
        });
        const who = e.sample ? `${LANG === "hi" ? "नमूना परिवार" : "Sample family"} ${e.who.slice(-1)}` : e.who;
        return el(
          "li",
          { class: [e.stage, late(e, now) ? "late" : "", e.date && two.has(e.date) ? "two" : ""].join(" ") },
          el("p", { class: "dt" }, el("b", {}, e.date ? day(e.date) : t("l.nodate")), ...(e.date && two.has(e.date) ? [el("em", {}, t("l.clash"))] : [])),
          el("p", { class: "wh" }, el("b", {}, who), el("span", {}, `${e.ref}, ${ago(e.at)}`), e.sample ? el("span", {}, t("l.sample")) : el("a", { href: `tel:+91${e.phone}` }, e.phone), ...(late(e, now) ? [el("em", {}, t("l.late"))] : [])),
          el("p", { class: "wt" }, [...(e.names ?? []).filter(Boolean).slice(0, 2).join(` ${t("o.and")} `) ? [`${e.names.filter(Boolean).join(` ${t("o.and")} `)}${t("stop")} `] : [], SETS.filter((s) => e.functions?.[s]).map((s) => `${t(`f.${s}`)} ${nf.format(e.functions[s] ?? 0)}`).join(", ") || "…", e.rooms ? `, ${t("o.rooms.n", { n: e.rooms })}` : ""].join("")),
          el("p", { class: "nx" }, pick),
        );
      }),
    );
  };
  const filters = $$("[data-show]");
  for (const b of filters)
    b.addEventListener("click", () => {
      only = String(b.dataset.show);
      press(filters, b);
      draw();
    });
  $("[data-reset]")?.addEventListener("click", () => {
    list = [...list.filter((e) => !e.sample), ...samples(Date.now())];
    store(list);
    draw();
  });
  $("[data-clear]")?.addEventListener("click", () => {
    list = list.filter((e) => e.sample);
    store(list);
    draw();
  });
  draw();
}
