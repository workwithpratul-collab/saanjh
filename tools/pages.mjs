// Writes every page twice, in English and in Hindi, from the templates in pages/.
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";
import { HALL, PLACES, POWER_SECONDS, ROOMS, SETS, SIZES, cost, plate, seats } from "../src/data/resort.js";

const read = (/** @type {string} */ p) => readFileSync(p, "utf8");
export const NAMES = readdirSync("pages")
  .filter((f) => f.endsWith(".html"))
  .map((f) => f.slice(0, -5));
const nf = new Intl.NumberFormat("en-IN");

/** @param {string} name @param {"en"|"hi"} lang */
function page(name, lang) {
  const W = JSON.parse(read("src/data/words.json"));
  const t = (/** @type {string} */ k, /** @type {Record<string,any>} */ g = {}) => {
    if (!W[k]) throw new Error(`No words for ${k}`);
    return W[k][lang].replace(/\{(\w+)\}/g, (/** @type {string} */ m, /** @type {string} */ q) => g[q] ?? m);
  };
  const home = name === "home";
  const up = (home ? "" : "../") + (lang === "hi" ? "../" : "");
  const here = lang === "hi" ? (home ? "./" : "../") : home ? "./" : "../";
  const other = lang === "en" ? `${home ? "" : "../"}hi/${home ? "" : `${name}/`}` : `${home ? "../" : `../../${name}/`}`;
  const rs = (/** @type {number} */ n) => `₹${nf.format(n)}`;
  const diya = read("pages/parts/diya.html").trim();
  const keys = (/** @type {RegExp} */ r) => Object.keys(W).filter((k) => r.test(k));
  const four = [0, 1, 2, 3];
  const dot = t("stop");
  /** Lists that come from the data, so a page can never disagree with the tools. @type {Record<string, () => string>} */
  const lists = {
    sets: () => SETS.map((s) => `<button type="button" data-set="${s}" aria-pressed="false">${diya}<span>${t(`f.${s}`)}</span></button>`).join("\n"),
    sizes: () => SIZES.map((n) => `<button type="button" data-size="${n}" aria-pressed="false">${nf.format(n)}</button>`).join("\n"),
    ifs: () => ["power", "rain", "more", "late"].map((k) => `<button type="button" data-if="${k}">${t(`w.${k}`)}</button>`).join("\n"),
    spots: () => PLACES.map((p, i) => `<button type="button" class="spot ${p.id}" data-place="${i}" aria-pressed="${i === 0}" aria-controls="pl${i}">${t(`p.${p.id}`)}</button>`).join("\n"),
    places: () =>
      PLACES.map(
        (p, i) => `<article id="pl${i}"${i ? " hidden" : ""}>
${i < 2 ? `<img src="${up || "./"}lawn/wide-${i ? "hall" : "reception"}.webp" width="960" height="540" alt="">` : ""}
<h2>${t(`p.${p.id}`)}</h2><p>${t(`p.${p.id}.t`)}</p>
<dl><div><dt>${t("p.sit")}</dt><dd>${nf.format(p.sit)}</dd></div><div><dt>${t("p.stand")}</dt><dd>${nf.format(p.stand)}</dd></div><div><dt>${t("p.size")}</dt><dd>${p.size.replace("ft", t("p.ft"))}</dd></div></dl>
<p class="roof">${t(p.under ? "p.roof" : "p.open")}</p></article>`,
      ).join("\n"),
    asks: () => four.map((i) => `<div><dt>${t(`q.${i}`)}</dt><dd>${t(`q.${i}.a`)}</dd></div>`).join("\n"),
    windows: () =>
      ROOMS.toReversed()
        .map((r) => `<div class="floor ${r.id}">${Array.from({ length: r.n }, () => "<i></i>").join("")}</div>`)
        .join("\n"),
    rooms: () => ROOMS.map((r) => `<li><h2>${t(`m.${r.id}`)}</h2><p>${t(`m.${r.id}.t`)}</p><p class="rate"><b>${rs(r.rate)}</b> ${t("m.night")}${dot} ${t("m.beds", { n: r.beds })}${dot} ${t("m.count", { n: r.n })}${dot}</p></li>`).join("\n"),
    menuTabs: () => SETS.map((s, i) => `<button type="button" data-menu="${i}" aria-pressed="${i === 0}">${t(`f.${s}`)}</button>`).join("\n"),
    menus: () => SETS.map((s, i) => `<article class="menu-card ${s}"${i ? " data-shut" : ""}><h2>${t(`f.${s}`)}</h2><p class="at">${t(`t.${s}`)}</p><ul>${four.map((k) => `<li>${t(`k.${s}.${k}`)}</li>`).join("")}</ul><p class="from">${t("k.plate", { sum: rs(plate(s)) })}</p></article>`).join("\n"),
    costs: () =>
      SETS.map((s) => `<fieldset><legend>${t(`f.${s}`)}</legend>${[0, ...SIZES].map((n) => `<label><input type="radio" name="${s}" value="${n}"${n === 0 ? " checked" : ""}><span>${n ? nf.format(n) : t("u.none")}</span></label>`).join("")}</fieldset>`).join("\n"),
    filters: () => ["all", "new", "called", "visited", "booked", "later"].map((s, i) => `<button type="button" data-show="${s}" aria-pressed="${i === 0}">${t(`l.${s}`)}</button>`).join("\n"),
    zfun: () => SETS.map((s) => `<h3>${t(`f.${s}`)}</h3><p>${t(`t.${s}`)}${dot} ${t(`x.${s}`)}</p><ul>${SIZES.map((n) => `<li>${t("z.seats", { n: nf.format(n), sit: nf.format(seats(s, n)) })}</li>`).join("")}</ul>`).join("\n"),
    zif: () =>
      `<dl><dt>${t("w.h")} ${t("w.power")}?</dt><dd>${t("w.power.1", { n: POWER_SECONDS })}${dot} ${t("w.power.t")}</dd><dt>${t("w.h")} ${t("w.rain")}?</dt><dd>${t("w.rain.1")}${dot} ${t("w.rain.t", { sit: HALL })}</dd><dt>${t("w.h")} ${t("w.more")}?</dt><dd>${t("w.more.no.t")}</dd><dt>${t("w.h")} ${t("w.late")}?</dt><dd>${t("w.late.1")}${dot} ${t("w.late.t")}</dd></dl>`,
    zplaces: () => `<table><thead><tr><th>${t("n.places")}</th><th>${t("p.sit")}</th><th>${t("p.stand")}</th><th>${t("p.size")}</th></tr></thead><tbody>${PLACES.map((p) => `<tr><th scope="row">${t(`p.${p.id}`)}</th><td>${p.sit}</td><td>${nf.format(p.stand)}</td><td>${p.size.replace("ft", t("p.ft"))}</td></tr>`).join("")}</tbody></table>`,
    zfood: () => SETS.map((s) => `<h3>${t(`f.${s}`)}, ${t("k.plate", { sum: rs(plate(s)) })}</h3><p>${keys(new RegExp(`^k\\.${s}\\.\\d$`)).map((k) => t(k)).join(`${dot} `)}${dot}</p>`).join("\n"),
    zcost: () => {
      const c = cost({ functions: { sangeet: 300, reception: 600 }, rooms: 20, nights: 2 });
      return `<p>${t("f.sangeet")} 300, ${t("f.reception")} 600, ${t("o.rooms.n", { n: 20 })}: ${rs(c.low)} ${t("u.to")} ${rs(c.high)}${dot} ${t("u.note")}</p>`;
    },
  };
  let html = read(`pages/${name}.html`);
  for (let i = 0; i < 2; i++) html = html.replace(/<!-- part (\w+) -->/g, (_, n) => read(`pages/parts/${n}.html`));
  html = html.replace(/<!-- list (\w+) -->/g, (_, n) => lists[n]());
  return html
    .replace(/\{\{([\w.-]+)\}\}/g, (_, k) => t(k))
    .replaceAll("%lang%", lang)
    .replaceAll("%otherlang%", lang === "hi" ? "en" : "hi")
    .replaceAll("%up%", up || "./")
    .replaceAll("%home%", here)
    .replaceAll("%other%", other || "./")
    .replaceAll("%page%", name)
    .replace(new RegExp(` data-me="${name}"`, "g"), ' aria-current="page"')
    .replace(/ data-me="\w+"/g, "");
}
/** @returns {string[]} the files written */
export function makePages() {
  return NAMES.flatMap((name) =>
    /** @type {("en"|"hi")[]} */ (["en", "hi"]).map((lang) => {
      const file = `${lang === "hi" ? "hi/" : ""}${name === "home" ? "" : `${name}/`}index.html`;
      if (file.includes("/")) mkdirSync(dirname(file), { recursive: true });
      writeFileSync(file, page(name, lang));
      return file;
    }),
  );
}
if (process.argv[1]?.endsWith("pages.mjs")) console.log(makePages().join("\n"));
