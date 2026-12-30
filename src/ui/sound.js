// The evening's sounds, made here with a few oscillators. Silent until someone asks.
/** @type {AudioContext|null} */
let ctx = null;
/** @type {GainNode|null} */
let out = null;
/** @type {AudioBuffer|null} */
let hiss = null;
/** @type {Record<string, GainNode>} */
const beds = {};
let mood = "dusk";
let dholAt = 0;
let timer = 0;
export let on = false;

const T = () => ctx?.currentTime ?? 0;
/** @param {number} f @param {number} q @param {BiquadFilterType} type @param {number} rate */
function noise(f, q, type, rate = 1) {
  if (!ctx || !out) throw new Error("no sound");
  const s = ctx.createBufferSource();
  s.buffer = hiss;
  s.loop = true;
  s.playbackRate.value = rate;
  const b = ctx.createBiquadFilter();
  b.type = type;
  b.frequency.value = f;
  b.Q.value = q;
  const g = ctx.createGain();
  g.gain.value = 0;
  s.connect(b).connect(g).connect(out);
  s.start();
  return g;
}
function start() {
  ctx = new AudioContext();
  out = ctx.createGain();
  out.gain.value = 0;
  out.connect(ctx.destination);
  hiss = ctx.createBuffer(1, ctx.sampleRate * 3, ctx.sampleRate);
  const d = hiss.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  beds.rain = noise(1400, 0.4, "bandpass");
  beds.fire = noise(700, 0.8, "bandpass", 0.35);
  beds.air = noise(260, 0.3, "lowpass", 0.5);
  // a generator, far behind the kitchen
  beds.power = ctx.createGain();
  beds.power.gain.value = 0;
  const low = ctx.createBiquadFilter();
  low.type = "lowpass";
  low.frequency.value = 210;
  for (const f of [48, 72.6, 97]) {
    const o = ctx.createOscillator();
    o.type = "sawtooth";
    o.frequency.value = f;
    o.connect(low);
    o.start();
  }
  low.connect(beds.power).connect(out);
}
/** @param {string} k @param {number} v @param {number} [t] */
function bed(k, v, t = 0.8) {
  const g = beds[k]?.gain;
  if (!g) return;
  g.cancelScheduledValues(T());
  g.setTargetAtTime(v, T(), t / 3);
}
/** One stroke of the dhol. @param {number} t @param {boolean} deep @param {number} v */
function stroke(t, deep, v) {
  if (!ctx || !out) return;
  const o = ctx.createOscillator();
  const g = ctx.createGain();
  o.frequency.setValueAtTime(deep ? 118 : 330, t);
  o.frequency.exponentialRampToValueAtTime(deep ? 62 : 240, t + 0.12);
  g.gain.setValueAtTime(v, t);
  g.gain.exponentialRampToValueAtTime(0.001, t + (deep ? 0.34 : 0.1));
  o.connect(g).connect(out);
  o.start(t);
  o.stop(t + 0.4);
}
function cricket(/** @type {number} */ t) {
  if (!ctx || !out) return;
  const f = 4100 + Math.random() * 500;
  for (let i = 0; i < 3; i++) {
    const o = ctx.createOscillator();
    const g = ctx.createGain();
    o.frequency.value = f;
    g.gain.setValueAtTime(0, t + i * 0.055);
    g.gain.linearRampToValueAtTime(0.012, t + i * 0.055 + 0.012);
    g.gain.linearRampToValueAtTime(0, t + i * 0.055 + 0.038);
    o.connect(g).connect(out);
    o.start(t + i * 0.055);
    o.stop(t + i * 0.055 + 0.05);
  }
}
const STEP = 0.21; // a slow bhangra swing, far off
const BEAT = [1, 0, 0.45, 0.8, 0, 0.5, 0.9, 0.4];
function ahead() {
  if (!ctx) return;
  if (mood === "sangeet") {
    if (dholAt < T()) dholAt = T() + 0.05;
    while (dholAt < T() + 0.5) {
      const i = Math.round(dholAt / STEP) % 8;
      if (BEAT[i]) stroke(dholAt, i % 3 === 0, BEAT[i] * 0.2);
      dholAt += STEP;
    }
  }
  if (["dusk", "pheras", "reception", "late", "power"].includes(mood) && Math.random() < 0.55) cricket(T() + Math.random() * 0.3);
}
/** The strength of the beat now, for the stage lights. @param {number} now seconds */
export function pulse(now) {
  const x = (now / STEP) % 8;
  const i = Math.floor(x);
  return BEAT[i] * Math.exp(-(x - i) * 1.8);
}
/** @param {string} m */
export function scene(m) {
  mood = m;
  if (!ctx) return;
  bed("rain", m === "rain" ? 0.16 : 0, 1.4);
  bed("fire", m === "pheras" ? 0.07 : 0);
  bed("air", 0.05);
  bed("power", m === "running" ? 0.03 : 0, 2);
}
/** @returns {boolean} whether sound is on now */
export function toggle() {
  on = !on;
  if (on && !ctx) start();
  if (on) {
    void ctx?.resume();
    scene(mood);
    timer = window.setInterval(ahead, 240);
  } else clearInterval(timer);
  out?.gain.setTargetAtTime(on ? 0.9 : 0, T(), 0.15);
  if (!on) setTimeout(() => on || void ctx?.suspend(), 700);
  return on;
}
document.addEventListener("visibilitychange", () => {
  if (on) void (document.hidden ? ctx?.suspend() : ctx?.resume());
});
