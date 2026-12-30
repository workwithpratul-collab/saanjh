// The checks a linter can't do: the kit is complete, the demo is labelled,
// media fits a phone on mobile data, and no key was pasted into a file.
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";

const problems = [];
const required = ["README.md", "DECISIONS.md", "docs/DESIGN.md", "docs/HANDOVER.md"];
for (const f of required) if (!existsSync(f)) problems.push(`Missing ${f}`);

/** @param {string} dir @returns {string[]} */
const walk = (dir) =>
  readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
    [
      "node_modules",
      ".git",
      "dist",
      "open",
      "media-raw",
      "test-results",
      "playwright-report",
    ].includes(e.name)
      ? []
      : e.isDirectory()
        ? walk(join(dir, e.name))
        : [join(dir, e.name)],
  );
const files = walk(".");

const secret =
  /(sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}|AIza[0-9A-Za-z_-]{35}|-----BEGIN [A-Z ]*PRIVATE KEY)/;
for (const f of files)
  if (
    /\.(js|mjs|json|html|css|md|yml|txt)$/.test(f) &&
    statSync(f).size < 1e6 &&
    secret.test(readFileSync(f, "utf8"))
  )
    problems.push(`Possible key or password in ${f}`);

const MB = 1024 * 1024;
const budgets = [
  // what a phone needs before the card can open
  ["public/card/card-p-l.webp", 0.2 * MB],
  ["public/card/card-p-r.webp", 0.2 * MB],
  ["src/fonts", 0.16 * MB],
  ["public/lawn", 20 * MB],
  ["public", 22 * MB],
];
for (const [dir, max] of budgets) {
  if (!existsSync(dir)) continue;
  const all = statSync(dir).isDirectory() ? walk(dir) : [dir];
  const total = all.reduce((sum, f) => sum + statSync(f).size, 0);
  if (total > max) problems.push(`${dir} is ${(total / MB).toFixed(1)} MB, limit ${max / MB} MB`);
}

const words = JSON.parse(readFileSync("src/data/words.json", "utf8"));
const home = readFileSync("pages/home.html", "utf8");
if (/IS_DEMO = true/.test(readFileSync("src/config.js", "utf8")) && !(home.includes("{{concept.s}}") && readFileSync("pages/parts/end.html", "utf8").includes("{{concept}}")))
  problems.push("Demo mode is on but a page has no concept label");
const plates = JSON.parse(readFileSync("src/data/plates.json", "utf8"));
for (const kind of ["d", "p"]) {
  let first = 0;
  for (const set of ["dusk-0", "hall-300", ...["haldi", "sangeet", "pheras", "reception"].flatMap((x) => [150, 300, 600, 1000].map((n) => `${x}-${n}`))]) {
    const id = `${set}-${kind}`;
    if (!plates[id]) problems.push(`No picture data for ${id}`);
    let sum = 0;
    for (const layer of [...Object.keys(plates[id]?.max ?? {}).filter((k) => plates[id].max[k]), "depth"]) {
      const f = `public/lawn/${id}-${layer}.webp`;
      if (!existsSync(f)) problems.push(`Missing ${f}`);
      else sum += statSync(f).size;
    }
    if (set === "dusk-0") first = sum;
    if (sum > (kind === "p" ? 0.45 : 0.75) * MB) problems.push(`${id} weighs ${(sum / MB).toFixed(2)} MB`);
  }
  if (first > 0.5 * MB) problems.push("The first lawn is too heavy");
}
for (const [k, v] of Object.entries(words)) if (!v.en !== !v.hi) problems.push(`${k} is missing a language`);

if (problems.length) {
  console.error(problems.map((p) => `✗ ${p}`).join("\n"));
  process.exit(1);
}
console.log(
  `✓ Project complete: ${required.length} required files, no keys found, media within limits`,
);
