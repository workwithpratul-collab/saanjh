// The family's card: what they chose so far. It writes itself, and it fits in a link.
import { ROOM_COUNT, SETS } from "./resort.js";

/** @typedef {{names: [string, string], date: string, rooms: number, nights: number, nonveg: boolean, functions: Partial<Record<"haldi"|"sangeet"|"pheras"|"reception", number>>}} Card */
/** @returns {Card} */
export const blank = () => ({ names: ["", ""], date: "", rooms: 0, nights: 2, nonveg: false, functions: {} });
const tidy = (/** @type {unknown} */ s) => String(s ?? "").replace(/[<>~&=#\n\r]/g, "").trim().slice(0, 24);

/** @param {Card} c the part of a link after the # */
export function write(c) {
  const q = new URLSearchParams();
  if (c.names[0] || c.names[1]) q.set("n", `${tidy(c.names[0])}~${tidy(c.names[1])}`);
  if (c.date) q.set("d", c.date);
  if (c.rooms) q.set("r", String(c.rooms));
  if (c.nights !== 2) q.set("k", String(c.nights));
  if (c.nonveg) q.set("v", "1");
  const f = SETS.filter((s) => c.functions[s]).map((s) => `${s}.${c.functions[s]}`);
  if (f.length) q.set("f", f.join("_"));
  return q.toString();
}
/** Reads a link. Anything odd in it is left out. @param {string} hash @returns {Card|null} */
export function read(hash) {
  const q = new URLSearchParams(hash.replace(/^#/, ""));
  if (!q.get("n") && !q.get("f") && !q.get("d")) return null;
  const c = blank();
  const [a, b] = (q.get("n") ?? "").split("~");
  c.names = [tidy(a), tidy(b)];
  const d = q.get("d") ?? "";
  if (/^\d{4}-\d{2}-\d{2}$/.test(d) && !Number.isNaN(Date.parse(d))) c.date = d;
  c.rooms = Math.min(ROOM_COUNT, Math.max(0, Math.floor(Number(q.get("r")) || 0)));
  if (q.get("k")) c.nights = Math.min(5, Math.max(1, Math.floor(Number(q.get("k")) || 2)));
  c.nonveg = q.get("v") === "1";
  for (const part of (q.get("f") ?? "").split("_")) {
    const [s, n] = part.split(".");
    const g = Math.floor(Number(n));
    if (/** @type {readonly string[]} */ (SETS).includes(s) && g > 0) c.functions[/** @type {"haldi"} */ (s)] = Math.min(1000, g);
  }
  return c;
}
