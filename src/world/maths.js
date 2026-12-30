// The few sums a paper world needs. Matrices are column by column, as WebGL reads them.

/** @typedef {[number, number, number]} V3 */

/** @param {V3} a @param {V3} b @returns {V3} */
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
/** @param {V3} a @param {V3} b @returns {V3} */
const cross = (a, b) => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0],
];
/** @param {V3} a @param {V3} b */
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
/** @param {V3} a @returns {V3} */
const unit = (a) => {
  const l = Math.hypot(...a) || 1;
  return [a[0] / l, a[1] / l, a[2] / l];
};

export const clamp = (/** @type {number} */ v, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, v));
export const mix = (/** @type {number} */ a, /** @type {number} */ b, /** @type {number} */ t) =>
  a + (b - a) * t;
export const smooth = (/** @type {number} */ t) => {
  const x = clamp(t);
  return x * x * (3 - 2 * x);
};
/** A fold that swings a little past upright before it stands. @param {number} t */
export const fold = (t) => {
  const x = clamp(t) - 1;
  return 1 + 2.2 * x * x * x + 1.2 * x * x;
};

/** What a camera at `eye`, looking at `to`, sees. z is up. @param {V3} eye @param {V3} to @param {number} tan half height @param {number} aspect @param {V3} [up] */
export function look(eye, to, tan, aspect, up = [0, 0, 1], near = 0.5, far = 60) {
  const z = unit(sub(eye, to));
  const x = unit(cross(up, z));
  const y = cross(z, x);
  const v = [x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2]];
  const t = [-dot(x, eye), -dot(y, eye), -dot(z, eye)];
  const a = 1 / (tan * aspect);
  const b = 1 / tan;
  const c = (far + near) / (near - far);
  const d = (2 * far * near) / (near - far);
  // projection times view, written out
  const m = new Float32Array(16);
  for (let i = 0; i < 3; i++) {
    m[i * 4] = v[i * 3] * a;
    m[i * 4 + 1] = v[i * 3 + 1] * b;
    m[i * 4 + 2] = v[i * 3 + 2] * c;
    m[i * 4 + 3] = -v[i * 3 + 2];
  }
  m[12] = t[0] * a;
  m[13] = t[1] * b;
  m[14] = t[2] * c + d;
  m[15] = -t[2];
  return m;
}

/** Where a point of the world lands on a screen of w by h. @param {Float32Array} m @param {number[]} p @param {number} w @param {number} h @returns {[number, number, number]} */
export function onto(m, p, w, h) {
  const q = m[3] * p[0] + m[7] * p[1] + m[11] * p[2] + m[15];
  return [
    ((m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12]) / q / 2 + 0.5) * w,
    (0.5 - (m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13]) / q / 2) * h,
    q,
  ];
}

/** The CSS transform that lays a w by h box on four corners of the screen, clockwise from the top left. @param {number} w @param {number} h @param {number[][]} c */
export function lay(w, h, c) {
  const [[x0, y0], [x1, y1], [x2, y2], [x3, y3]] = c;
  const dx1 = x1 - x2;
  const dx2 = x3 - x2;
  const dx3 = x0 - x1 + x2 - x3;
  const dy1 = y1 - y2;
  const dy2 = y3 - y2;
  const dy3 = y0 - y1 + y2 - y3;
  const den = dx1 * dy2 - dx2 * dy1 || 1e-9;
  const g = (dx3 * dy2 - dx2 * dy3) / den;
  const k = (dx1 * dy3 - dx3 * dy1) / den;
  const n = (/** @type {number} */ v) => +v.toFixed(6);
  return `matrix3d(${[
    (x1 - x0 + g * x1) / w,
    (y1 - y0 + g * y1) / w,
    0,
    g / w,
    (x3 - x0 + k * x3) / h,
    (y3 - y0 + k * y3) / h,
    0,
    k / h,
    0,
    0,
    1,
    0,
    x0,
    y0,
    0,
    1,
  ]
    .map(n)
    .join(",")})`;
}
