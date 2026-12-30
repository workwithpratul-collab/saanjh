// What happens on the lawn: lamps spread, hours pass, chairs arrive, the light goes, it rains.
import { ROOT, still } from "../config.js";
import { size } from "../data/resort.js";
import { clamp, lay, mix, smooth } from "../world/maths.js";
import { Evening } from "../world/evening.js";
import * as sound from "./sound.js";

/** How bright each kind of light is meant to be, in the order nat, strings, diya, stage, house. */
/** @type {Record<string, {w: number[], ev: number, hour: number, stars?: number, sky?: number[], shine?: number}>} */
const LOOK = {
  dusk: { w: [1, 0.8, 1, 0, 1], ev: 0.95, hour: 0.7 },
  haldi: { w: [1, 0.15, 0.6, 1, 0.5], ev: 1.2, hour: 0.04, shine: 0.25 },
  sangeet: { w: [1, 0.85, 1, 1.15, 0.9], ev: 1.4, hour: 1, stars: 0.35, shine: 0.7 },
  pheras: { w: [1, 0.8, 1, 1.1, 0.9], ev: 1.15, hour: 0.82, sky: [1, 1.24, 0.84], shine: 0.8 },
  reception: { w: [1, 0.95, 1.1, 1, 0.9], ev: 1.5, hour: 1, stars: 0.35, shine: 0.7 },
  hall: { w: [1, 1, 1, 1, 1], ev: 1, hour: 1, shine: 0.35 },
};
const FRAMES = 48;
const wait = (/** @type {number} */ ms) => new Promise((r) => setTimeout(r, still ? 0 : ms));

/** @param {HTMLCanvasElement} canvas */
export function startScene(canvas) {
  const ev = new Evening(canvas, { base: ROOT });
  const weak = (/** @type {any} */ (navigator).deviceMemory ?? 8) <= 3;
  let quality = weak ? 0.75 : 1;
  let W = 1;
  let H = 1;
  let set = "dusk";
  let guests = 0;
  let turn = 0;
  let aimX = 0;
  let aimY = 0;
  /** @type {Set<(now: number) => boolean>} */
  const moves = new Set();
  /** @type {{el: HTMLElement, at: number[]}[]} */
  const spots = [];
  /** @type {HTMLElement|null} */
  let board = null;
  /** @type {(() => void)[]} */
  const heard = [];

  const id = (/** @type {string} */ s, /** @type {number} */ g) => (s === "dusk" ? "dusk-0" : s === "hall" ? "hall-300" : `${s}-${size(g)}`);
  /** @param {number} ms @param {(k: number) => void} f @returns {Promise<void>} */
  const move = (ms, f) =>
    new Promise((done) => {
      const s = performance.now();
      const step = (/** @type {number} */ now) => {
        const k = still || document.hidden ? 1 : clamp((now - s) / ms);
        f(k);
        if (k >= 1) done();
        return k >= 1;
      };
      moves.add(step);
    });
  /** Lets one kind of light spread, or die away. @param {number} i @param {number} to @param {number} ms */
  const spread = (i, to, ms = 1700) => {
    const from = ev.r[i];
    return move(ms, (k) => (ev.r[i] = mix(from, to, to > from ? k : smooth(k))));
  };
  const ease = (/** @type {number[]} */ to, /** @type {number} */ e, ms = 900) => {
    const from = [...ev.w];
    const e0 = ev.ev;
    return move(ms, (k) => {
      const s = smooth(k);
      ev.w = from.map((v, i) => mix(v, to[i], s));
      ev.ev = mix(e0, e, s);
    });
  };

  function resize() {
    W = innerWidth;
    H = innerHeight;
    const kind = W / H < 0.85 ? "p" : "d";
    const turned = kind !== ev.kind;
    ev.kind = kind;
    const r = Math.min(devicePixelRatio || 1, 2) * quality;
    ev.size(Math.round(W * r), Math.round(H * r));
    if (turned && ev.a) {
      const now = ev.a.id;
      ev.film = [];
      ev.b = null;
      ev.load(now).then((p) => {
        ev.a = p;
        for (const f of heard) f();
      });
    }
  }
  /** @type {number[]} */
  const times = [];
  let then = 0;
  /** @param {number} now */
  function frame(now) {
    requestAnimationFrame(frame);
    const real = now - then;
    if (document.hidden || (still && !moves.size && real < 400)) return;
    if (!moves.size && real < 30) return; // a flame needs no more
    then = now;
    for (const m of moves) if (m(now)) moves.delete(m);
    ev.par = [ev.par[0] + (aimX * 0.02 - ev.par[0]) * 0.06, ev.par[1] + (aimY * 0.01 - ev.par[1]) * 0.06];
    ev.beat = set === "sangeet" && !still ? sound.pulse(now / 1000) : -1;
    ev.draw(still ? 1 : now / 1000);
    for (const s of spots) {
      const [x, y] = ev.onto(s.at, W, H);
      s.el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
    }
    if (board && ev.a) {
      const q = ev.a.meta.board.map((p) => ev.onto(p, W, H));
      const w = 240;
      const h = 300;
      board.style.transform = lay(w, h, q);
    }
    if (real < 2000 && real > 0) {
      times.push(real);
      if (times.length > 20) times.shift();
      if (times.length === 20 && [...times].sort((a, b) => a - b)[10] > 60 && quality > 0.5) {
        quality -= 0.2;
        times.length = 0;
        resize();
      }
    }
  }
  addEventListener("resize", resize);
  addEventListener("pointermove", (e) => {
    if (e.pointerType === "mouse" && !still) {
      aimX = e.clientX / W - 0.5;
      aimY = 0.5 - e.clientY / H;
    }
  });
  if (!still)
    addEventListener("deviceorientation", (e) => {
      if (e.gamma === null || e.beta === null) return;
      aimX = clamp(e.gamma / 30, -0.5, 0.5);
      aimY = clamp((45 - e.beta) / 40, -0.5, 0.5);
    });
  canvas.addEventListener("webglcontextlost", (e) => {
    e.preventDefault();
    location.reload();
  });
  resize();
  requestAnimationFrame(frame);

  /** Brings a setting's lamps up, one kind after another. @param {string} s */
  async function lights(s) {
    const look = LOOK[s];
    ev.w = [...look.w];
    ev.ev = look.ev;
    ev.stars = look.stars ?? 0;
    ev.r = [1, 0, 0, 0, 0];
    void spread(2, 1, 1300);
    await wait(350);
    void spread(4, 1, 1100);
    void spread(1, 1, 1700);
    await wait(450);
    await spread(3, 1, 1000);
  }
  /** Changes the function. The sun crosses the lawn on the way. @param {string} s @param {number} g */
  async function go(s, g) {
    const mine = ++turn;
    const same = s === set && s !== "hall";
    const next = ev.load(id(s, g));
    if (same) {
      const plate = await next;
      if (mine !== turn || plate === ev.a) return;
      guests = g;
      ev.b = plate;
      ev.cross = 0;
      await move(1500, (k) => (ev.cross = k));
      if (mine !== turn) return;
      ev.a = plate;
      ev.b = null;
      for (const f of heard) f();
      return;
    }
    const from = LOOK[set].hour;
    const far = Math.abs(LOOK[s].hour - from) > 0.1 && !still && set !== "hall" && s !== "hall";
    const reel = far ? ev.reel(FRAMES).catch(() => []) : null;
    void Promise.all([1, 2, 3, 4].map((i) => spread(i, 0, 420)));
    await wait(430);
    if (mine !== turn) return;
    let film = false;
    if (reel) film = (await Promise.race([reel, wait(900).then(() => [])])).length > 0;
    if (mine !== turn) return;
    if (film) {
      ev.at = from;
      await move(320, (k) => (ev.passing = k));
      await move(1900, (k) => (ev.at = mix(from, LOOK[s].hour, smooth(k))));
    } else await move(300, (k) => (ev.dim = 1 - 0.94 * k));
    const plate = await next;
    if (mine !== turn) {
      ev.passing = 0;
      ev.dim = 1;
      return;
    }
    ev.a = plate;
    ev.b = null;
    set = s;
    guests = g;
    ev.rain = 0;
    ev.w = [LOOK[s].w[0], 0, 0, 0, 0];
    ev.ev = LOOK[s].ev;
    ev.sky = LOOK[s].sky ?? [1, 1, 1];
    ev.shine = LOOK[s].shine ?? 1;
    for (const f of heard) f();
    if (film) void move(500, (k) => (ev.passing = 1 - k));
    else void move(400, (k) => (ev.dim = 0.06 + 0.94 * k));
    await lights(s);
  }
  return {
    ev,
    go,
    spread,
    ease,
    move,
    LOOK,
    get set() {
      return set;
    },
    get guests() {
      return guests;
    },
    /** The first picture: dusk, nothing lit. */
    async open() {
      const p = await ev.load("dusk-0");
      ev.a = p;
      ev.w = [...LOOK.dusk.w];
      ev.ev = LOOK.dusk.ev;
      ev.r = [1, 0, 0, 0, 0];
      for (const f of heard) f();
    },
    /** @param {(string|[string, number])[]} l */
    soon(l) {
      for (const x of l) void ev.load(typeof x === "string" ? x : id(...x)).catch(() => {});
    },
    /** @param {HTMLElement} el @param {Record<"d"|"p", number[]>} at a point of the picture, measured from its bottom left */
    pin(el, at) {
      const s = { el, at: at[ev.kind] };
      spots.push(s);
      heard.push(() => (s.at = at[ev.kind]));
    },
    /** @param {HTMLElement} el */
    nameboard(el) {
      board = el;
    },
    /** @param {() => void} f */
    on(f) {
      heard.push(f);
    },
    stop: () => ++turn,
  };
}
