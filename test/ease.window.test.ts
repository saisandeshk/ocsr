// What makes the desk fit whoever reads: a voice, other letters, more contrast, less motion, and all of it without a mouse.
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { openApp, shown, startDesk, type Desk } from "./lib/desk.ts";

const LESSON = "computer-systems/linked-structures";
let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
let here = false;
before(async () => {
  d = await startDesk();
  here = (await d.api("GET", "/content")).data.sources.every((x: any) => x.here);
  if (!here) return;
  a = await openApp(d);
  // A voice that says nothing: it takes a moment for each sentence, and remembers what it was given.
  await a.page.addInitScript(() => {
    const w = window as any;
    w.said = [];
    w.SpeechSynthesisUtterance = class {
      text: string;
      constructor(text: string) {
        this.text = text;
      }
    };
    let now = 0;
    const voice = { name: "Test", lang: "en-GB", default: true };
    Object.defineProperty(window, "speechSynthesis", {
      value: Object.assign(new EventTarget(), {
        getVoices: () => [voice],
        cancel: () => clearTimeout(now),
        speak: (u: any) => {
          w.said.push(u.text);
          now = window.setTimeout(() => u.onend?.(), 150);
        },
      }),
    });
  });
  await a.page.reload();
});
after(async () => {
  await a?.browser.close();
  await d.stop();
});
async function open(ref: string, kind: string, view = "both") {
  const { title } = (await d.api("GET", "/doc/" + ref)).data;
  const { id } = (await d.api("POST", "/workspaces", { name: "Ease" })).data;
  await d.api("PATCH", "/workspaces/" + id, { active: "s1", view, sources: [{ id: "s1", kind, ref, title }] });
  await a.go("/w/" + id);
  await shown(a.page, a.page.getByRole("heading", { level: 1, name: title }));
  return id as string;
}
const root = (name: string) => a.page.evaluate((n) => document.documentElement.getAttribute(n), name);

test("a page is read aloud sentence by sentence, marked where it is, and stops with the page", async (t) => {
  if (!here) return t.skip("the material is not on this machine");
  const { page } = a;
  await open(LESSON, "lesson");
  const said = () => page.evaluate(() => (window as any).said as string[]);
  await page.getByRole("button", { name: "Read aloud from here" }).click();
  await page.waitForFunction(() => (window as any).said.length > 3);
  assert.ok(await page.evaluate(() => CSS.highlights.has("lesson-said")));
  const text = await page.locator(".lesson").evaluate((e) => e.textContent!);
  const flat = (s: string) => s.replace(/\s+/g, " ");
  for (const s of (await said()).slice(0, 3)) assert.ok(flat(text).includes(s) || /^A \w+\.$/.test(s), s);
  await page.keyboard.press("Alt+Shift+L");
  await shown(page, page.getByRole("button", { name: "Go on reading aloud" }));
  const n = (await said()).length;
  await page.waitForTimeout(400);
  assert.equal((await said()).length, n, "paused, it is silent");
  await page.getByRole("button", { name: "Stop reading aloud" }).click();
  assert.equal(await page.evaluate(() => CSS.highlights.has("lesson-said")), false);
  await page.getByRole("button", { name: "Read aloud from here" }).click();
  await a.go("/");
  const end = (await said()).length;
  await page.waitForTimeout(400);
  assert.equal((await said()).length, end, "and it does not talk on behind another page");
});

test("letters, room, contrast and motion are chosen in the settings and hold after a reload", async (t) => {
  if (!here) return t.skip("the material is not on this machine");
  const { page } = a;
  await open(LESSON, "lesson");
  const p = page.locator(".lesson .sec > p").first();
  const look = () => p.evaluate((e) => [getComputedStyle(e).fontFamily, parseFloat(getComputedStyle(e).lineHeight)]);
  const [font, height] = await look();
  await page.keyboard.press("Control+,");
  const box = page.locator("dialog[open]");
  await box.getByRole("button", { name: "With serifs" }).click();
  for (const name of ["More room in the text", "More contrast", "Less motion"])
    await box.locator("label", { hasText: name }).locator("input").check();
  await page.keyboard.press("Escape");
  const [serif, high] = await look();
  assert.notEqual(serif, font);
  assert.ok((high as number) > (height as number) * 1.1, `${height} and ${high}`);
  await page.waitForTimeout(500);
  await page.reload();
  await p.waitFor();
  assert.deepEqual(
    [await root("data-letters"), await root("data-airy"), await root("data-sharp"), await root("data-calm")],
    ["serif", "", "", ""],
  );
  // Every color of text reaches 7 to 1 on every ground of a page, in both themes.
  for (const theme of ["dark", "light"]) {
    await d.api("PATCH", "/prefs", { theme });
    await page.waitForFunction((t) => document.documentElement.dataset.theme === t, theme);
    const low = await page.evaluate(() => {
      const c = document.createElement("canvas").getContext("2d", { willReadFrequently: true })!;
      const s = getComputedStyle(document.documentElement);
      const light = (name: string) => {
        c.fillStyle = s.getPropertyValue(name);
        c.fillRect(0, 0, 1, 1);
        const [r, g, b] = [...c.getImageData(0, 0, 1, 1).data].map((x) => {
          const v = x / 255;
          return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
        });
        return 0.2126 * r + 0.7152 * g + 0.0722 * b;
      };
      return ["--ink", "--ink-2", "--ink-3", "--ink-4", "--s-comment", "--s-punct"].flatMap((t) =>
        ["--bg", "--surface", "--raised"].flatMap((g) => {
          const [x, y] = [light(t), light(g)].sort((a, b) => b - a);
          const n = (x + 0.05) / (y + 0.05);
          return n < 7 ? [`${t} on ${g}: ${n.toFixed(1)}`] : [];
        }),
      );
    });
    assert.deepEqual(low, [], theme);
  }
  await d.api("PATCH", "/prefs", { theme: "dark", letters: "sans", airy: false, contrast: false, calm: false });
  await page.waitForFunction(() => !document.documentElement.hasAttribute("data-sharp"));
});

test("a program that is wider than the page is reached with Tab, and one that fits is not", async (t) => {
  if (!here) return t.skip("the material is not on this machine");
  const { page } = a;
  await open(LESSON, "lesson", "read");
  const all = () =>
    page.evaluate(() =>
      [...document.querySelectorAll<HTMLElement>(".lesson .code-text")].map((e) => [
        e.scrollWidth > e.clientWidth + 1,
        e.tabIndex === 0 && !!e.getAttribute("aria-label"),
      ]),
    );
  await page.setViewportSize({ width: 420, height: 800 });
  await page.waitForFunction(() => document.querySelector(".lesson .code-text[tabindex]"));
  const narrow = await all();
  assert.ok(narrow.some(([over]) => over));
  for (const [over, reached] of narrow) assert.equal(reached, over);
  await page.setViewportSize({ width: 1536, height: 864 });
  await page.waitForTimeout(300);
  for (const [over, reached] of await all()) assert.equal(reached, over);
});

test("a problem is started over: the starter is back, and one press brings the old text", async (t) => {
  if (!here) return t.skip("the material is not on this machine");
  const { page } = a;
  const id = await open("trentorch/sheet-number-of-islands", "problem");
  const at = "practice/sheet-number-of-islands/solution.py";
  const text = async () => (await d.api("GET", `/workspaces/${id}/file/${at}`)).data.text as string;
  const is = async (what: string, f: (s: string) => boolean) => {
    for (let i = 0; i < 80; i++) {
      if (f(await text())) return;
      await page.waitForTimeout(80);
    }
    assert.fail(what);
  };
  await page.getByRole("button", { name: "Start", exact: true }).click();
  await page.locator(".view-line span span").first().waitFor();
  const starter = await text();
  await page.keyboard.type("return 42");
  await is("what was typed", (s) => s.includes("return 42"));
  await page.getByRole("button", { name: "Start over from the empty file" }).click();
  await is("the starter", (s) => s === starter);
  await page.getByRole("button", { name: "Undo" }).click();
  await is("the old text", (s) => s.includes("return 42"));
});

test("practice shows only what is still open, if one wants that", async (t) => {
  if (!here) return t.skip("the material is not on this machine");
  const { page } = a;
  const name = "Number of Islands";
  await d.api("PATCH", "/progress", { "trentorch/sheet-number-of-islands": { done: true } });
  await a.go("/practice");
  await page.getByLabel("Find something to practice").fill("islands");
  const row = page.getByRole("region", { name: "Problems" }).getByText(name, { exact: true });
  await shown(page, row);
  await page.getByRole("button", { name: "Only open ones" }).click();
  await row.waitFor({ state: "detached" });
  await page.getByRole("button", { name: "Only open ones" }).click();
  await shown(page, row);
  // However somebody writes it: with a hyphen, a colon, or in quotation marks.
  for (const q of ["number-of-islands", "Islands: number", "“Number of Islands”"]) {
    await page.getByLabel("Find something to practice").fill(q);
    await shown(page, row);
    await page.getByLabel("Find something to practice").fill("nothing like it");
    await row.waitFor({ state: "detached" });
  }
  assert.deepEqual(a.errors, []);
});

test("a station says what it has and leads there, and an address that leads nowhere says so", async (t) => {
  if (!here) return t.skip("the material is not on this machine");
  const { page } = a;
  await a.go("/topic/data-structures");
  const parts = page.getByRole("navigation", { name: "On this page" });
  await parts.getByRole("button", { name: /^Practice/ }).click();
  await page.waitForFunction(() => {
    const top = document.querySelector('section[aria-label="Practice"]')!.getBoundingClientRect().top;
    return top < innerHeight / 2;
  });
  assert.ok(await page.evaluate(() => !!document.activeElement?.closest('section[aria-label="Practice"]')));
  await shown(page, parts);
  await a.go("/no-such-place");
  await shown(page, page.getByText("There is nothing at this address"));
  await page.getByRole("main").getByRole("button", { name: "Go to the desk" }).click();
  await shown(page, page.getByLabel("Paste a link, or name something new"));
});
