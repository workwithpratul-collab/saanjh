// Cards that reached the resort. On the concept site they stay in this browser.
export const STAGES = ["new", "called", "visited", "booked", "later"];
const KEY = "saanjh-ledger";
const H = 36e5;
/** Ten digits, starting 6 to 9, with or without +91, 0, spaces or dashes. @param {string} v */
export function phone(v) {
  const d = v.replace(/[\s()-]/g, "").replace(/^(\+91|91(?=\d{10}$)|0)/, "");
  return /^[6-9]\d{9}$/.test(d) ? d : null;
}
/** @typedef {import("./card.js").Card & {ref: string, at: number, who: string, phone: string, stage: string, lang: string, sample?: boolean}} Entry */
/** @param {Date} d */
export const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

/** @param {number} now @returns {Entry[]} */
export function samples(now) {
  const day = (/** @type {number} */ n) => iso(new Date(now + n * 24 * H));
  /** @type {[number, string, string, string, number, Entry["functions"], string][]} */
  const rows = [
    [3, "Sample family A", "9000000011", day(52), 24, { haldi: 150, sangeet: 300, reception: 600 }, "new"],
    [29, "Sample family B", "9000000012", day(52), 40, { sangeet: 300, pheras: 300, reception: 1000 }, "new"],
    [50, "Sample family C", "9000000013", day(71), 12, { pheras: 150, reception: 300 }, "called"],
    [98, "Sample family D", "9000000014", day(64), 30, { haldi: 150, sangeet: 300, pheras: 300, reception: 600 }, "visited"],
    [190, "Sample family E", "9000000015", day(38), 48, { sangeet: 600, pheras: 300, reception: 1000 }, "booked"],
    [260, "Sample family F", "9000000016", "", 0, { reception: 300 }, "later"],
  ];
  return rows.map(([h, who, ph, date, rooms, functions, stage], i) => ({ ref: `SJ-${String(64 - i).padStart(4, "0")}`, at: now - h * H, who, phone: ph, date, rooms, nights: 2, nonveg: false, functions, stage, names: ["", ""], lang: i % 2 ? "hi" : "en", sample: true }));
}
/** @param {Entry} e @param {number} now */
export const late = (e, now) => e.stage === "new" && now - e.at > 24 * H;
/** Dates that more than one family still wants. @param {Entry[]} l */
export function clashes(l) {
  /** @type {Record<string, number>} */
  const n = {};
  for (const e of l) if (e.date && e.stage !== "later") n[e.date] = (n[e.date] ?? 0) + 1;
  return new Set(Object.keys(n).filter((d) => n[d] > 1));
}
/** @returns {Entry[]} */
export function saved() {
  try {
    const v = JSON.parse(localStorage.getItem(KEY) || "[]");
    return Array.isArray(v) ? v : [];
  } catch {
    return [];
  }
}
/** @param {Entry[]} l */
export function store(l) {
  try {
    localStorage.setItem(KEY, JSON.stringify(l));
  } catch {
    // The number on screen is still theirs.
  }
}
/** @param {import("./card.js").Card & {who: string, phone: string, lang: string}} c @param {number} [now] @returns {Entry} */
export function send(c, now = Date.now()) {
  const all = saved();
  const mine = all.reduce((m, e) => Math.max(m, Number(e.ref.slice(3)) - 64), 0);
  const e = { ...structuredClone(c), ref: `SJ-${String(65 + mine).padStart(4, "0")}`, at: now, stage: "new" };
  store([e, ...all]);
  return e;
}
