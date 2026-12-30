import words from "./data/words.json";
import { LANG } from "./config.js";
/** @type {Record<string, {en:string, hi:string}>} */
const W = words;
/** The words for a key in this page's language, with {gaps} filled. @param {string} key @param {Record<string, string|number>} [gaps] */
export const t = (key, gaps) => {
  const s = W[key]?.[LANG] ?? key;
  return gaps ? s.replace(/\{(\w+)\}/g, (_, k) => String(gaps[k] ?? "")) : s;
};
/** Every word of this language as a plain list. */
export const all = Object.fromEntries(Object.entries(W).map(([k, v]) => [k, v[LANG]]));
