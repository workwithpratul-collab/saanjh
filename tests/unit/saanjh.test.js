import { describe, expect, it } from "vitest";
import { blank, read, write } from "../../src/data/card.js";
import { clashes, late, phone, samples } from "../../src/data/ledger.js";
import { HALL, ROOM_COUNT, SETS, SIZES, cost, lakh, roomCost, seats, size } from "../../src/data/resort.js";
import words from "../../src/data/words.json";

describe("the lawn", () => {
  it("picks the picture that holds everyone", () => {
    expect([1, 150, 151, 300, 500, 601, 1000].map(size)).toEqual([150, 150, 300, 300, 600, 1000, 1000]);
  });
  it("never seats more people than are coming", () => {
    for (const s of SETS) for (const n of [...SIZES, 40, 350, 800]) expect(seats(s, n)).toBeLessThanOrEqual(n);
    expect(HALL).toBeGreaterThan(300);
  });
});
describe("the cost guide", () => {
  it("adds up and keeps the total inside the range", () => {
    const c = cost({ functions: { haldi: 150, reception: 600 }, rooms: 20, nights: 2 });
    expect(c.rows.reduce((s, r) => s + r.sum, 0)).toBe(c.total);
    expect(c.low).toBeLessThan(c.total);
    expect(c.high).toBeGreaterThan(c.total);
  });
  it("charges for non-veg only where it is served", () => {
    const f = { functions: { haldi: 300 }, rooms: 0, nights: 2 };
    expect(cost({ ...f, nonveg: true }).total).toBe(cost(f).total);
    expect(cost({ functions: { sangeet: 300 }, rooms: 0, nights: 2, nonveg: true }).total - cost({ functions: { sangeet: 300 }, rooms: 0, nights: 2 }).total).toBe(75000);
  });
  it("cannot sell more rooms than there are", () => {
    expect(cost({ functions: {}, rooms: 500, nights: 1 }).total).toBe(roomCost(ROOM_COUNT));
  });
  it("says money the way families do", () => {
    expect(lakh(1975000, "en")).toBe("₹19.75 lakh");
    expect(lakh(12000000, "hi")).toBe("₹1.2 करोड़");
    expect(lakh(85000, "en")).toBe("₹85,000");
  });
});
describe("the card", () => {
  it("survives the trip through a link", () => {
    const c = { ...blank(), names: /** @type {[string,string]} */ (["आशा", "Ravi K"]), date: "2027-02-20", rooms: 12, nights: 3, nonveg: true, functions: { haldi: 150, reception: 850 } };
    expect(read(`#${write(c)}`)).toEqual(c);
  });
  it("leaves out anything odd", () => {
    const c = read("#n=<img src=x>~B&d=2027-99-99&r=9999&k=99&f=party.300_sangeet.99999_haldi.-4");
    expect(c?.names[0]).not.toMatch(/[<>=]/);
    expect(c?.date).toBe("");
    expect(c?.rooms).toBe(ROOM_COUNT);
    expect(c?.nights).toBe(5);
    expect(c?.functions).toEqual({ sangeet: 1000 });
    expect(read("")).toBeNull();
  });
});
describe("the ledger", () => {
  const now = Date.parse("2026-12-30T10:00:00Z");
  it("accepts Indian mobile numbers however they are written", () => {
    for (const v of ["98765 43210", "+91 98765-43210", "09876543210", "919876543210"]) expect(phone(v)).toBe("9876543210");
    for (const v of ["12345", "1234567890", "98765432101", "", "abc"]) expect(phone(v)).toBeNull();
    expect(phone("9191919191")).toBe("9191919191");
  });
  it("warns when two families want one date, and when nobody has called", () => {
    const l = samples(now);
    expect(clashes(l).size).toBe(1);
    expect(clashes(l.map((e) => ({ ...e, stage: "later" }))).size).toBe(0);
    expect(l.filter((e) => late(e, now)).length).toBe(1);
  });
});
describe("words", () => {
  it("exist in both languages with the same gaps", () => {
    const gaps = (/** @type {string} */ s) => (s.match(/\{\w+\}/g) ?? []).sort().join();
    for (const [k, v] of Object.entries(words)) {
      expect(v.hi, k).toBeTruthy();
      expect(gaps(v.hi), k).toBe(gaps(v.en));
      expect(v.en + v.hi, k).not.toMatch(/[—–]/);
    }
  });
});
