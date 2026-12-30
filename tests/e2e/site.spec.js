import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

/** @typedef {import("@playwright/test").Page} Page */
const isPhone = (/** @type {Page} */ p) => (p.viewportSize()?.width ?? 0) < 700;
test.setTimeout(120_000);
/** Opens the card and lights everything. @param {Page} page */
async function evening(page, url = "/") {
  await page.goto(url);
  await expect(page.locator("html")).toHaveClass(/ready/, { timeout: 40_000 });
  await page.locator("[data-open]").click();
  // without 3D there are no lamps to light, only photographs
  if (!(await page.locator("html.flat").count())) await page.locator("[data-all]").click();
  await expect(page.locator("body")).toHaveAttribute("data-step", "evening", { timeout: 40_000 });
}
/** @param {Page} page @param {string} s */
async function fn(page, s) {
  await page.locator(`[data-set="${s}"]`).click();
  await expect(page.locator("[data-h]")).toHaveText(new RegExp(s, "i"));
}

test("the card is whole, says what this is, and opens like a gate", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("[data-open]")).toBeInViewport();
  await expect(page.locator(".cc")).toContainText("not a real resort");
  await expect(page.locator(".cc")).toBeInViewport({ ratio: 1 });
  await page.locator("[data-open]").click();
  await expect(page.locator(".gate")).toBeHidden({ timeout: 20_000 });
  await expect(page.locator("[data-h]")).toHaveText(/Light the lawn|Choose a function/);
});

test("this browser can draw the lawn", async ({ page, browserName }) => {
  test.skip(browserName === "firefox", "the test machine gives Firefox no WebGL2");
  await page.goto("/");
  await expect(page.locator("html")).toHaveClass(/ready/, { timeout: 40_000 });
  expect(await page.evaluate(() => document.documentElement.dataset.why ?? "")).toBe("");
});

test("three lamps light the lawn one by one, and it stays lit next time", async ({ page, browserName }) => {
  test.skip(browserName === "firefox", "the test machine gives Firefox no WebGL2");
  await page.goto("/");
  await expect(page.locator("html")).toHaveClass(/ready/, { timeout: 40_000 });
  await page.locator("[data-open]").click();
  for (const k of ["strings", "house", "diya"]) await page.locator(`[data-lamp="${k}"]`).click({ force: true });
  await expect(page.locator("body")).toHaveAttribute("data-step", "evening", { timeout: 40_000 });
  await page.reload();
  await page.locator("[data-open]").click();
  await expect(page.locator("body")).toHaveAttribute("data-step", "evening");
});

test("functions and guests change the evening, and the card writes itself", async ({ page }) => {
  await evening(page);
  await fn(page, "sangeet");
  await page.locator('[data-size="1000"]').click();
  await expect(page.locator("[data-sit]")).toContainText("520 sit at once");
  await fn(page, "haldi");
  await page.locator("[data-card]").click();
  await expect(page.locator("[data-list] li")).toHaveCount(2);
  await expect(page.locator("[data-about]")).toContainText("lakh");
  await page.locator("[data-list] .off").first().click();
  await expect(page.locator("[data-list] li")).toHaveCount(1);
});

test("the light goes and comes back, and it is honest about 1,200", async ({ page }) => {
  await evening(page);
  await fn(page, "reception");
  await page.locator("[data-ifs]").click();
  await page.locator('[data-if="power"]').click();
  await expect(page.locator("[data-h]")).toHaveText("The light has gone");
  await expect(page.locator("[data-h]")).toHaveText("Back in 8 seconds", { timeout: 60_000 });
  await page.locator("[data-back]").click();
  await expect(page.locator("[data-h]")).toHaveText("Reception");
  await page.locator('[data-size="1000"]').click();
  await page.locator("[data-ifs]").click();
  await page.locator('[data-if="more"]').click();
  await expect(page.locator("[data-h]")).toHaveText("They do not fit");
});

test("rain moves everyone indoors, or says the hall is too small", async ({ page }) => {
  await evening(page);
  await fn(page, "pheras");
  await page.locator('[data-size="600"]').click();
  await page.locator("[data-ifs]").click();
  await page.locator('[data-if="rain"]').click();
  await expect(page.locator("[data-t]")).toContainText("too small", { timeout: 60_000 });
  await page.locator("[data-back]").click();
  await expect(page.locator("[data-h]")).toHaveText("Pheras");
});

test("after ten the speakers stop", async ({ page }) => {
  await evening(page);
  await page.locator("[data-ifs]").click();
  await page.locator('[data-if="late"]').click();
  await expect(page.locator("[data-h]")).toHaveText("The speakers stop at ten", { timeout: 40_000 });
});

test("names go on the board and travel in the link", async ({ page, context }) => {
  await evening(page);
  await fn(page, "reception");
  await page.locator("[data-card]").click();
  await page.getByLabel("First name").fill("Asha");
  await page.getByLabel("Second name").fill("Ravi");
  await expect(page.locator("[data-board] b")).toHaveText("Asha and Ravi");
  const link = await page.evaluate(() => `#${localStorage.getItem("saanjh-card")}`);
  const other = await context.newPage();
  await other.goto(`/hi/${link}`);
  await expect(other.locator("[data-from]")).toContainText("Asha");
  await other.locator("[data-open]").click();
  await expect(other.locator("[data-h]")).toHaveText("रिसेप्शन", { timeout: 40_000 });
});

test("asking takes two things, gives a number and reaches the ledger", async ({ page }) => {
  await evening(page);
  await fn(page, "sangeet");
  await page.locator("[data-card]").click();
  await page.locator("[data-ask]").click();
  await page.getByRole("textbox", { name: "Your name" }).fill("Meena Sahu");
  await page.getByLabel("Mobile number").fill("12345");
  await page.getByRole("button", { name: "Send the card" }).click();
  await expect(page.locator("[data-last] [role=alert]")).toHaveText("Write a 10-digit mobile number.");
  await page.getByLabel("Mobile number").fill("+91 98765 43210");
  await page.getByRole("button", { name: "Send the card" }).click();
  await expect(page.locator("[data-ref]")).toHaveText("SJ-0065");
  await page.getByRole("link", { name: /ledger/ }).click();
  const row = page.locator("[data-ledger] li", { hasText: "Meena Sahu" });
  await expect(row).toContainText("Sangeet 300");
  await row.locator("select").selectOption("called");
  await page.reload();
  await expect(row).toHaveClass(/called/);
  await page.locator("[data-clear]").click();
  await expect(row).toHaveCount(0);
});

test("the cost guide and the rooms write on the card", async ({ page }) => {
  await page.goto("/cost/");
  const low = await page.locator("[data-low]").textContent();
  await page.locator("fieldset", { hasText: "Haldi" }).getByRole("radio", { name: "300", exact: true }).check();
  await expect(page.locator("[data-low]")).not.toHaveText(low ?? "");
  await page.locator("[data-put]").click();
  await page.locator("[data-open]").click();
  await expect(page.locator("[data-h]")).toHaveText("Haldi", { timeout: 40_000 });
  await page.goto("/rooms/");
  await page.locator("[data-stay]").fill("140");
  await expect(page.locator("[data-need]")).toContainText("hold 128 people");
});

test("without 3D the evening is a set of photographs", async ({ page }) => {
  await page.addInitScript(() => {
    const get = HTMLCanvasElement.prototype.getContext;
    // @ts-ignore a browser with no WebGL
    HTMLCanvasElement.prototype.getContext = function (k, ...a) {
      return k === "webgl2" ? null : get.call(this, k, ...a);
    };
  });
  await page.goto("/");
  await expect(page.locator("html")).toHaveClass(/flat/);
  await page.locator("[data-open]").click();
  await fn(page, "pheras");
  expect(await page.evaluate(() => getComputedStyle(document.body).backgroundImage)).toContain("still-pheras");
  await page.locator("[data-ifs]").click();
  await page.locator('[data-if="rain"]').click();
  await expect(page.locator("[data-h]")).toHaveText("Everyone is inside in 20 minutes", { timeout: 30_000 });
});

test("nothing is cut off, overlapping or wider than the screen", async ({ page }) => {
  await evening(page);
  const sizes = isPhone(page) ? [[320, 568], [360, 640], [390, 844], [430, 932], [844, 390]] : [[1024, 768], [1180, 820], [1280, 720], [1920, 1080]];
  for (const lang of ["", "hi/"]) {
    if (lang) {
      await page.goto("/hi/");
      await page.locator("[data-open]").click();
    }
    for (const s of ["pheras", "haldi"]) {
      await page.locator(`[data-set="${s}"]`).click();
      await page.waitForTimeout(700);
      for (const [width, height] of sizes) {
        await page.setViewportSize({ width, height });
        await page.waitForTimeout(150);
        const bad = await page.evaluate(() => {
          const out = [];
          const box = (/** @type {string} */ q) => document.querySelector(q)?.getBoundingClientRect();
          for (const e of document.querySelectorAll(".words > *, .toran button, .sizes, .sizes button, .row button, .foot > *, .top > :not(.skip)")) {
            const r = e.getBoundingClientRect();
            if (r.width && (r.left < -1 || r.right > innerWidth + 1 || r.top < -1 || r.bottom > innerHeight + 1)) out.push(e.className || e.tagName);
          }
          const [w, h] = [box(".words"), box(".hand")];
          if (w && h && w.bottom > h.top && w.right > h.left && h.right > w.left) out.push(`words over controls by ${Math.round(w.bottom - h.top)}`);
          const tab = box(".tab");
          for (const e of document.querySelectorAll(".toran button, .sizes button, .ifs")) {
            const r = e.getBoundingClientRect();
            if (tab && r.right > tab.left + 1 && r.left < tab.right - 1 && r.bottom > tab.top + 1 && r.top < tab.bottom - 1) out.push(`the card covers ${e.textContent}`);
          }
          return out;
        });
        expect(bad, `${lang} ${s} ${width}x${height}`).toEqual([]);
      }
    }
  }
});

for (const path of ["places", "rooms", "food", "cost", "plain", "ledger", "hi/places", "hi/rooms", "hi/food", "hi/cost", "hi/plain", "hi/ledger"])
  test(`${path} reads well and fits`, async ({ page }) => {
    /** @type {string[]} */
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto(`/${path}/`);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
    const { violations } = await new AxeBuilder({ page }).analyze();
    expect(violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(", ")}`)).toEqual([]);
    expect(errors).toEqual([]);
  });

test("the evening and the card have no accessibility faults", async ({ page }) => {
  await evening(page);
  await fn(page, "reception");
  await page.waitForTimeout(800);
  const faults = async () => (await new AxeBuilder({ page }).analyze()).violations.map((v) => `${v.id}: ${v.nodes.map((k) => k.target).join(", ")}`);
  expect(await faults()).toEqual([]);
  await page.locator("[data-card]").click();
  expect(await faults()).toEqual([]);
  await page.keyboard.press("Escape");
  await page.locator("[data-more]").click();
  expect(await faults()).toEqual([]);
});
