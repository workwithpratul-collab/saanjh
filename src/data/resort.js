// Every number the site shows. All of them are samples: this resort is not real.
export const SETS = /** @type {const} */ (["haldi", "sangeet", "pheras", "reception"]);
export const SIZES = [150, 300, 600, 1000];
/** The hour each function is shown at. */
export const HOUR = { dusk: "6:10", haldi: "4:00", sangeet: "8:00", pheras: "5:20", reception: "9:00", hall: "8:00" };
/** How many can sit at once, by the size of the gathering. */
export const SEATS = {
  haldi: { 150: 150, 300: 300, 600: 530, 1000: 750 },
  sangeet: { 150: 150, 300: 260, 600: 380, 1000: 520 },
  pheras: { 150: 150, 300: 300, 600: 440, 1000: 560 },
  reception: { 150: 150, 300: 300, 600: 480, 1000: 660 },
};
export const HALL = 340;
export const POWER_SECONDS = 8;

/** The picture that fits a number of guests: the nearest size that holds them all. @param {number} n */
export const size = (n) => SIZES.find((s) => s >= n) ?? 1000;
/** @param {keyof typeof SEATS} set @param {number} n */
export const seats = (set, n) => Math.min(n, SEATS[set][/** @type {150} */ (size(n))]);

export const PLACES = [
  { id: "lawn", sit: 660, stand: 1000, size: "160 × 190 ft", under: false },
  { id: "hall", sit: 340, stand: 600, size: "63 × 130 ft", under: true },
  { id: "court", sit: 90, stand: 160, size: "50 × 60 ft", under: false },
  { id: "bougain", sit: 60, stand: 120, size: "40 × 55 ft", under: false },
];
export const ROOMS = [
  { id: "garden", n: 28, rate: 5200, beds: 2 },
  { id: "arch", n: 14, rate: 7400, beds: 3 },
  { id: "family", n: 6, rate: 11800, beds: 5 },
];
export const ROOM_COUNT = ROOMS.reduce((s, r) => s + r.n, 0);
const PLATE = { haldi: 850, sangeet: 1450, pheras: 650, reception: 1750 };
export const NONVEG = 250;
/** @param {keyof typeof PLATE} s */
export const plate = (s) => PLATE[s];
const PLACE = { haldi: 90000, sangeet: 210000, pheras: 140000, reception: 240000 };

/** A rough range, not a quote. Food for everyone, the lawn for each function, rooms for the nights.
 * @param {{functions: Partial<Record<keyof typeof PLATE, number>>, rooms: number, nights: number, nonveg?: boolean}} o */
export function cost({ functions, rooms, nights, nonveg = false }) {
  /** @type {{id:string, sum:number, guests?:number}[]} */
  const rows = [];
  for (const s of SETS) {
    const g = functions[s];
    if (!g) continue;
    const meat = nonveg && (s === "sangeet" || s === "reception") ? NONVEG : 0;
    rows.push({ id: s, guests: g, sum: PLACE[s] + g * (PLATE[s] + meat) });
  }
  const r = Math.min(Math.max(0, rooms), ROOM_COUNT);
  if (r && nights) rows.push({ id: "rooms", sum: roomCost(r) * nights });
  const total = rows.reduce((s, x) => s + x.sum, 0);
  const step = (/** @type {number} */ n) => Math.round(n / 25000) * 25000;
  return { rows, total, low: step(total * 0.92), high: step(total * 1.15) };
}
/** Fills the simplest rooms first. @param {number} n */
export function roomCost(n) {
  let left = n;
  let sum = 0;
  for (const r of ROOMS) {
    const k = Math.min(left, r.n);
    sum += k * r.rate;
    left -= k;
  }
  return sum;
}
/** ₹12.5 lakh, the way a family says it. @param {number} n @param {"en"|"hi"} lang */
export function lakh(n, lang) {
  if (n < 100000) return `₹${new Intl.NumberFormat("en-IN").format(n)}`;
  const [v, u] = n >= 1e7 ? [n / 1e7, lang === "hi" ? "करोड़" : "crore"] : [n / 1e5, lang === "hi" ? "लाख" : "lakh"];
  return `₹${new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 }).format(v)} ${u}`;
}
