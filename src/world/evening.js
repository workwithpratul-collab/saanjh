// Draws the lawn. Pictures of light come in, one lit evening comes out.
import { blurF, glowF, lastF, mixF, quadV } from "./shaders.js";
import plates from "../data/plates.json";

export const GROUPS = /** @type {const} */ (["nat", "strings", "diya", "stage", "house"]);
/** @typedef {{max: Record<string, number>, board: number[][]}} Meta */
/** @typedef {{id: string, tex: WebGLTexture[], depth: WebGLTexture, meta: Meta}} Plate */
const META = /** @type {Record<string, Meta>} */ (/** @type {unknown} */ (plates));
/** Where the eye rests when a picture is wider or taller than the screen. */
const REST = { d: 0.5, p: 0.56 };

export class Evening {
  /** @param {HTMLCanvasElement} canvas @param {{base: string}} o */
  constructor(canvas, { base }) {
    const gl = canvas.getContext("webgl2", { alpha: false, antialias: false, depth: false, powerPreference: "high-performance" });
    if (!gl) throw new Error("no WebGL2");
    this.gl = gl;
    this.canvas = canvas;
    this.base = base;
    this.kind = /** @type {"d"|"p"} */ ("d");
    /** @type {Map<string, Promise<Plate>>} */
    this.asked = new Map();
    /** @type {Plate|null} */
    this.a = null;
    /** @type {Plate|null} */
    this.b = null;
    this.cross = 0;
    /** How strong each light is, and how far it has spread. */
    this.w = [0, 0, 0, 0, 0];
    this.r = [1, 0, 0, 1, 0];
    this.ev = 1;
    this.dim = 1;
    this.rain = 0;
    this.stars = 0;
    this.beat = -1;
    this.stageA = [1, 0.3, 0.45];
    this.stageB = [1, 0.62, 0.2];
    /** The colour of the sky's own light, and how much lamps glow around themselves. */
    this.sky = [1, 1, 1];
    this.shine = 1;
    this.par = [0, 0];
    this.passing = 0;
    /** @type {WebGLTexture[]} */
    this.film = [];
    this.at = 0;
    /** @type {Record<string, Promise<WebGLTexture[]>>} */
    this.reels = {};
    this.W = this.H = 1;
    this.mix = this.make(mixF);
    this.glow = this.make(glowF);
    this.blur = this.make(blurF);
    this.last = this.make(lastF);
    this.vao = gl.createVertexArray();
    gl.bindVertexArray(this.vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    /** @type {{t: WebGLTexture, f: WebGLFramebuffer, w: number, h: number}[]} */
    this.rooms = [];
    this.none = this.texture();
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB8, 1, 1, 0, gl.RGB, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0]));
  }
  /** @param {string} frag */
  make(frag) {
    const { gl } = this;
    const p = gl.createProgram();
    for (const [kind, src] of /** @type {const} */ ([[gl.VERTEX_SHADER, quadV], [gl.FRAGMENT_SHADER, frag]])) {
      const s = /** @type {WebGLShader} */ (gl.createShader(kind));
      gl.shaderSource(s, src);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) ?? "shader");
      gl.attachShader(p, s);
    }
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p) ?? "link");
    /** @type {Record<string, WebGLUniformLocation|null>} */
    const at = {};
    for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) {
      const n = /** @type {WebGLActiveInfo} */ (gl.getActiveUniform(p, i)).name;
      at[n.replace("[0]", "")] = gl.getUniformLocation(p, n);
    }
    return { p, at };
  }
  texture() {
    const { gl } = this;
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.LINEAR);
    for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE);
    return t;
  }
  /** @param {string} url */
  async picture(url) {
    const { gl } = this;
    const r = await fetch(url);
    if (!r.ok) throw new Error(url);
    const pic = await createImageBitmap(await r.blob(), { imageOrientation: "flipY", colorSpaceConversion: "none", premultiplyAlpha: "none" });
    gl.activeTexture(gl.TEXTURE0);
    const t = this.texture();
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB8, gl.RGB, gl.UNSIGNED_BYTE, pic);
    pic.close();
    return t;
  }
  /** Fetches a setting once. @param {string} id such as "sangeet-300" @returns {Promise<Plate>} */
  load(id) {
    const key = `${id}-${this.kind}`;
    let p = this.asked.get(key);
    if (!p) {
      const meta = META[key];
      const url = (/** @type {string} */ g) => `${this.base}lawn/${key}-${g}.webp`;
      p = Promise.all([...GROUPS.map((g) => (meta.max[g] > 0 ? this.picture(url(g)) : this.none)), this.picture(url("depth"))]).then((t) => ({ id, tex: t.slice(0, 5), depth: t[5], meta }));
      p.catch(() => this.asked.delete(key));
      this.asked.set(key, p);
    }
    return p;
  }
  /** Lets go of settings that are far from what is shown. @param {string[]} keep */
  forget(keep) {
    for (const [key, p] of this.asked) {
      const id = key.slice(0, -2);
      if (key.endsWith(this.kind) && (keep.includes(id) || this.a?.id === id || this.b?.id === id)) continue;
      this.asked.delete(key);
      p.then((q) => [...q.tex, q.depth].forEach((t) => t !== this.none && this.gl.deleteTexture(t))).catch(() => {});
    }
  }
  /** The sun crossing the lawn, as small pictures. @param {number} n */
  async reel(n) {
    this.reels[this.kind] ??= Promise.all(Array.from({ length: n }, (_, i) => this.picture(`${this.base}lawn/pass-${this.kind}-${String(i).padStart(3, "0")}.webp`)));
    this.film = await this.reels[this.kind];
    return this.film;
  }
  /** @param {number} w @param {number} h real pixels */
  size(w, h) {
    if (w === this.W && h === this.H) return;
    const { gl } = this;
    this.W = this.canvas.width = w;
    this.H = this.canvas.height = h;
    for (const r of this.rooms) {
      gl.deleteTexture(r.t);
      gl.deleteFramebuffer(r.f);
    }
    gl.activeTexture(gl.TEXTURE0);
    const fine = gl.getExtension("EXT_color_buffer_float") ?? gl.getExtension("EXT_color_buffer_half_float");
    this.rooms = [1, 4, 4, 16, 16].map((k) => {
      const [a, b] = [Math.max(2, Math.ceil(w / k)), Math.max(2, Math.ceil(h / k))];
      const t = this.texture();
      if (fine) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, a, b, 0, gl.RGBA, gl.HALF_FLOAT, null); // night skies stay smooth
      else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, a, b, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
      const f = gl.createFramebuffer();
      gl.bindFramebuffer(gl.FRAMEBUFFER, f);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
      return { t, f, w: a, h: b };
    });
  }
  /** How the picture covers the screen: scale and offset, from screen to picture. @returns {[number, number, number, number]} */
  fit() {
    const pic = this.kind === "d" ? 16 / 9 : 0.5;
    const scr = this.W / this.H;
    const z = 0.985; // a little spare for the sway
    if (scr > pic) {
      const k = (pic / scr) * z;
      return [z, k, (1 - z) / 2, (1 - k) * (1 - REST[this.kind])];
    }
    const k = (scr / pic) * z;
    return [k, z, (1 - k) / 2, (1 - z) / 2];
  }
  /** Where a point of the picture is on a screen of w by h. @param {number[]} p @param {number} w @param {number} h @returns {[number, number]} */
  onto(p, w, h) {
    const [a, b, c, d] = this.fit();
    const near = 0.27;
    return [((p[0] + this.par[0] * (near - 0.1) - c) / a) * w, (1 - (p[1] + this.par[1] * (near - 0.1) - d) / b) * h];
  }
  /** @param {{p: WebGLProgram, at: Record<string, WebGLUniformLocation|null>}} s @param {Record<string, any>} v @param {[string, WebGLTexture|null][]} pics @param {{f: WebGLFramebuffer, w: number, h: number}|null} to */
  pass(s, v, pics, to) {
    const { gl } = this;
    gl.bindFramebuffer(gl.FRAMEBUFFER, to?.f ?? null);
    gl.viewport(0, 0, to?.w ?? this.W, to?.h ?? this.H);
    gl.useProgram(s.p);
    pics.forEach(([n, t], i) => {
      gl.activeTexture(gl.TEXTURE0 + i);
      gl.bindTexture(gl.TEXTURE_2D, t ?? this.none);
      gl.uniform1i(s.at[n], i);
    });
    for (const [k, x] of Object.entries(v)) {
      const at = s.at[k];
      if (!at) continue;
      if (typeof x === "number") gl.uniform1f(at, x);
      else if (x.length === 2) gl.uniform2fv(at, x);
      else if (x.length === 3) gl.uniform3fv(at, x);
      else if (x.length === 4) gl.uniform4fv(at, x);
      else gl.uniform1fv(at, x);
    }
    gl.bindVertexArray(this.vao);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  /** @param {number} time seconds */
  draw(time) {
    const { a, b, rooms } = this;
    if (!a || !rooms.length) return;
    const fit = this.fit();
    const asp = this.W / this.H;
    const max = (/** @type {Plate} */ p) => GROUPS.map((g) => p.meta.max[g] ?? 0);
    const q = b ?? a;
    const [full, n1, n2, w1, w2] = rooms;
    this.pass(
      this.mix,
      { ma: max(a), mb: max(q), w: this.w, r: this.r, fit, par: this.par, cross_: this.cross, time, ev: this.ev, beat: this.beat, two: b ? 1 : 0, stageA: this.stageA, stageB: this.stageB, sky: this.sky, asp },
      [...a.tex.map((t, i) => /** @type {[string, WebGLTexture]} */ ([`A${i}`, t])), ["AD", a.depth], ...q.tex.map((t, i) => /** @type {[string, WebGLTexture]} */ ([`B${i}`, t])), ["BD", q.depth]],
      full,
    );
    this.pass(this.glow, { px: [1 / this.W, 1 / this.H] }, [["pic", full.t]], n1);
    for (let i = 0; i < 2; i++) {
      this.pass(this.blur, { dir: [(1 + i) / n1.w, 0] }, [["pic", n1.t]], n2);
      this.pass(this.blur, { dir: [0, (1 + i) / n1.h] }, [["pic", n2.t]], n1);
    }
    this.pass(this.blur, { dir: [0.5 / w1.w, 0] }, [["pic", n1.t]], w1);
    for (let i = 0; i < 2; i++) {
      this.pass(this.blur, { dir: [(1 + i) / w1.w, 0] }, [["pic", w1.t]], w2);
      this.pass(this.blur, { dir: [0, (1 + i) / w1.h] }, [["pic", w2.t]], w1);
    }
    const f = Math.min(this.film.length - 1.001, Math.max(0, this.at * (this.film.length - 1)));
    const i = Math.max(0, Math.floor(f));
    this.pass(
      this.last,
      { fit, fitP: fit, time, asp, rain: this.rain, inside: a.id.startsWith("hall") ? 1 : 0, stars: this.stars, passing: this.film.length ? this.passing : 0, pmix: f - i, dim: this.dim, shine: this.shine, tan_: this.kind === "d" ? Math.tan((31 * Math.PI) / 180) : 0.5 * Math.tan((33 * Math.PI) / 180), par: this.par },
      [["pic", full.t], ["near_", n1.t], ["wide", w1.t], ["AD", a.depth], ["P0", this.film[i] ?? this.none], ["P1", this.film[i + 1] ?? this.none]],
      null,
    );
  }
}
