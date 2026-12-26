// What docs/DESIGN.md asks for, as far as it can be measured: readable colors, one source for them, lines that meet, nothing
// that jumps or says "empty" before it knows, and a layout that survives whatever the connection does.
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import http from "node:http";
import type { AddressInfo } from "node:net";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { openApp, patience, root, shown, startDesk, type Desk } from "./lib/desk.ts";
import { look } from "./lib/look.ts";

const src = join(root, "client/src");
const tokens = readFileSync(join(src, "styles/tokens.css"), "utf8");
const looks = ["dark", "light"].map((name) => {
  const block = tokens.split(`[data-theme="${name}"] {`)[1].split("\n}")[0];
  const all = [...block.matchAll(/--([\w-]+): #([0-9a-f]{6});/g)];
  return {
    name,
    colors: Object.fromEntries(all.map((m) => [m[1], [0, 2, 4].map((i) => parseInt(m[2].slice(i, i + 2), 16))])),
  };
});
const light = (c: number[]) =>
  [0.2126, 0.7152, 0.0722].reduce((sum, k, i) => {
    const x = c[i] / 255;
    return sum + k * (x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4);
  }, 0);
const contrast = (a: number[], b: number[]) => {
  const [x, y] = [light(a), light(b)].sort((p, q) => q - p);
  return (x + 0.05) / (y + 0.05);
};

test("every ink, state, line and syntax color can be read on every ground it stands on", () => {
  for (const { name, colors } of looks) {
    const inks = Object.keys(colors).filter((k) => /^(ink|ok$|warn$|bad$|info$|s-|p-)/.test(k));
    assert.ok(inks.length > 25, `${inks.length} colors were found in the ${name} theme`);
    for (const ink of inks)
      for (const ground of ["bg", "surface", "raised"]) {
        const r = contrast(colors[ink], colors[ground]);
        assert.ok(r >= 4.5, `${name}: --${ink} on --${ground} is only ${r.toFixed(2)}`);
      }
    for (const line of inks.filter((k) => k.startsWith("p-")))
      assert.ok(contrast(colors[line], colors["on-path"]) >= 4.5, `${name}: --on-path on --${line}`);
  }
});

test("colors come from the tokens, and sentences do not shout", () => {
  // Pages that are paper on every theme, and masks, whose black only means "show this".
  const paper = /pdf[\\/](Page|Cut)\.svelte$|print\.css$|Video\.svelte$/;
  const files = readdirSync(src, { recursive: true, encoding: "utf8" }).filter((f) => /\.(svelte|css)$/.test(f));
  for (const f of files) {
    const text = readFileSync(join(src, f), "utf8");
    const css = f.endsWith(".css") ? text : (text.match(/<style>[^]*/)?.[0] ?? "");
    if (!/tokens\.css$/.test(f) && !paper.test(f))
      for (const line of css.split("\n"))
        assert.doesNotMatch(
          line.replace(/(mask|background: #fff).*/, ""),
          /#[0-9a-f]{3,8}\b|\brgba?\(/i,
          `${f} has a color`,
        );
    const markup = text.split("</script>").at(-1)!.split("<style>")[0];
    if (f.endsWith(".svelte"))
      assert.doesNotMatch(markup, />[^<>{}]*(\b(simply|please|oops|sorry)\b|\w! )[^<>{}]*</i, f);
  }
});

let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
let id: string;
const tabs = ["main.c", "a rather long name for a file.c", "lib/list.c", "tree.py"];
const notes = { id: "n", kind: "notes", title: "Notes" };
const keep = () =>
  d.api("PATCH", "/workspaces/" + id, {
    view: "both",
    sources: [notes],
    active: "n",
    ide: {
      groups: [{ tabs, active: "main.c", pinned: [], places: {} }],
      tabs,
      active: "main.c",
      panel: "output",
      files: true,
    },
  });
const kept = async () => (await d.api("GET", "/workspaces/" + id)).data.ide.groups[0].tabs;
const open = () => a.page.locator('.ide [role="tab"][draggable="true"]');
const all = (n: number) =>
  a.page.waitForFunction((n) => document.querySelectorAll('.ide [role="tab"][draggable="true"]').length === n, n);

before(async () => {
  d = await startDesk();
  id = (await d.api("POST", "/workspaces", { name: "Typography" })).data.id;
  const files = Object.fromEntries(tabs.map((t) => [t, t.endsWith(".py") ? "x = 1\n" : "int x;\n"]));
  await d.api("POST", `/workspaces/${id}/files`, { do: "write", path: "", files });
  await keep();
  a = await openApp(d);
  a.page.setDefaultTimeout(8000 * patience);
});
after(async () => {
  await a?.browser.close();
  await d?.stop();
});

test("in both themes everything on the screens can be read, and every control has a name", async () => {
  for (const theme of ["dark", "light"]) {
    await d.api("PATCH", "/prefs", { theme });
    for (const to of ["/", "/map", "/library", "/notes", "/review", "/w/" + id]) {
      await a.go(to);
      await a.page
        .locator(to.startsWith("/w/") ? ".ide .view-line" : "main.screen")
        .first()
        .waitFor();
      await a.page.waitForFunction((t) => document.documentElement.dataset.theme === t, theme);
      await a.page.waitForTimeout(250); // what fades in is there by then
      assert.deepEqual(await a.page.evaluate(look), [], `${to}, ${theme}`);
    }
    for (const panel of ["Terminal", "Problems", "Search", "Time machine", "Debug"]) {
      await a.page.getByRole("tab", { name: panel }).click();
      await a.page.waitForTimeout(250);
      assert.deepEqual(await a.page.evaluate(look), [], `${panel}, ${theme}`);
    }
    await a.page.keyboard.press("Control+,");
    await a.page.locator("dialog[open]").waitFor();
    await a.page.waitForTimeout(200);
    assert.deepEqual(await a.page.evaluate(look), [], `settings, ${theme}`);
    await a.page.keyboard.press("Escape");
  }
});

test("lines run through both sides, and nothing is wider than its pane", async () => {
  await a.go("/w/" + id);
  await all(4);
  const under = (s: string) =>
    a.page
      .locator(s)
      .first()
      .evaluate((e) => Math.round(e.getBoundingClientRect().bottom));
  assert.equal(await under(".pane .bar"), await under(".ide .bar"), "the tabs of both sides end on one line");
  for (const width of [1536, 1000, 740]) {
    await a.page.setViewportSize({ width, height: 800 });
    await a.page.waitForTimeout(150);
    const wide = await a.page.evaluate(() =>
      [document.documentElement, ...document.querySelectorAll("main, header, .pane, .ide, .panel")]
        .filter((e) => e.scrollWidth > e.clientWidth + 1)
        .map((e) => `${e.tagName}.${e.className} ${e.scrollWidth} > ${e.clientWidth}`),
    );
    assert.deepEqual(wide, [], `at ${width}`);
  }
  await a.page.setViewportSize({ width: 1536, height: 864 });
});

test("a desk that is left while it loads keeps its tabs", async () => {
  /** The browser itself refuses while one page is taking the place of the other. A hand presses the key again. */
  const reload = async (until: "commit" | "load") => {
    for (let left = 5; ; left--)
      try {
        return await a.page.reload({ waitUntil: until });
      } catch (e) {
        if (!left || !/Not attached to an active page/.test(String(e))) throw e;
        await a.page.waitForTimeout(100);
      }
  };
  for (const wait of [0, 40, 120]) {
    await reload("commit");
    await a.page.waitForTimeout(wait);
  }
  await reload("load");
  await all(4);
  assert.deepEqual(await kept(), tabs);
});

test("files that do not arrive are not called missing", async () => {
  const tree = "**/api/workspaces/*/tree*";
  await a.page.route(tree, (r) => r.fulfill({ status: 500, json: { error: "No." } }));
  // Nor do they come along with the workspace.
  const along = "**/api/workspaces/*?along=*";
  await a.page.route(along, async (r) => {
    const w = await (await r.fetch()).json();
    for (const path of Object.keys(w.along)) if (path.includes("/tree")) delete w.along[path];
    await r.fulfill({ json: w });
  });
  await a.page.reload();
  await shown(a.page, a.page.getByText("The files of this workspace did not arrive."));
  assert.equal(await a.page.getByText("Start writing in").count(), 0);
  assert.equal(await a.page.getByText("Nothing yet. Drop files").count(), 0);
  await a.page.unroute(tree);
  await a.page.unroute(along);
  await a.page.getByRole("button", { name: "Try again" }).click();
  await all(4);
  assert.deepEqual(await kept(), tabs);
});

test("the page before stays until the next one is there", async () => {
  await a.go("/");
  await a.page.locator("main.screen").waitFor();
  const slow = `**/api/workspaces/${id}?*`;
  let let_go = () => {};
  const held = new Promise<void>((r) => (let_go = r));
  await a.page.route(slow, async (r) => {
    await held;
    await r.continue();
  });
  await a.page.reload();
  const front = a.page.locator("main.screen", { hasText: "Typography" });
  await front.waitFor();
  await a.page.evaluate((h) => void (location.hash = h), "/w/" + id);
  await a.page.locator("header .coming").waitFor(); // a line says that it is on its way
  assert.ok(await front.isVisible(), "and nothing empty takes the place of what was there");
  let_go();
  await all(4);
  await a.page.unroute(slow);
});

test("a site is dark like the desk until it answers, and then has the white it was made for", async () => {
  let answer = () => {};
  const site = http.createServer((req, res) => {
    const page = () => res.setHeader("Content-Type", "text/html").end("<title>Plain</title><p>Black on white");
    if (req.headers["sec-fetch-dest"] === "iframe") answer = page;
    else page();
  });
  await new Promise<void>((r) => site.listen(0, "127.0.0.1", r));
  try {
    await d.api("PATCH", "/prefs", { theme: "dark" });
    const url = `http://localhost:${(site.address() as AddressInfo).port}/`;
    const sources = [{ id: "s", kind: "site", title: "Plain", url }];
    await a.go("/w/" + (await d.api("POST", "/workspaces", { name: "Site", sources })).data.id);
    const frame = a.page.locator("iframe");
    await frame.waitFor();
    await a.page.waitForTimeout(250); // the turn of the page is over by then
    // How light the middle of it is, from 0 to 255, as the reader sees it. A picture rounds colors.
    const shade = async () => {
      const png = (await frame.screenshot()).toString("base64");
      return a.page.evaluate(async (png) => {
        const image = await createImageBitmap(await (await fetch("data:image/png;base64," + png)).blob());
        const c = new OffscreenCanvas(image.width, image.height).getContext("2d")!;
        c.drawImage(image, 0, 0);
        return c.getImageData(image.width / 2, image.height / 2, 1, 1).data[1];
      }, png);
    };
    assert.ok((await shade()) < 20, "dark while it waits");
    answer();
    await a.page.frameLocator("iframe").getByText("Black on white").waitFor();
    assert.ok((await shade()) > 250, "white under a page without a color");
  } finally {
    site.closeAllConnections();
    site.close();
  }
});

test("keys pressed faster than a page turns end where the last one points", async () => {
  await a.go("/");
  for (const key of ["m", "r", "h", "m", "r", "h"]) await a.page.keyboard.press("Alt+" + key);
  await a.page.waitForTimeout(600);
  assert.equal(await a.page.evaluate(() => location.hash), "#/");
  assert.equal(await a.page.locator("header .coming").count(), 0);
  await a.page.locator(".start input").waitFor();
});

test("a screen that nobody touches is quiet", async () => {
  const asked: string[] = [];
  // The files of other screens are fetched ahead one by one (client/src/core/later.ts), and that ends.
  a.page.on("request", (r) => r.url().includes("/assets/") || asked.push(new URL(r.url()).pathname));
  for (const to of ["/", "/map", "/library", "/notes", "/review", "/w/" + id]) {
    await a.go(to);
    await a.page.waitForTimeout(to.startsWith("/w/") ? 2000 : 500); // what lies in the other tabs is fetched a moment later
    asked.length = 0;
    await a.page.waitForTimeout(500);
    assert.ok(asked.length < 3, `${to} asked for ${asked}`);
  }
});

test("the focus comes back from wherever it was sent", async () => {
  await a.go("/w/" + id);
  const at = () => a.page.evaluate(() => document.activeElement?.getAttribute("aria-label") ?? "");
  const gear = a.page.getByRole("button", { name: "Settings" });
  for (const [keys, inside] of [
    ["Enter", "dialog[open]"],
    ["Control+k", "dialog[open] input"],
  ]) {
    await gear.focus();
    await a.page.keyboard.press(keys);
    await a.page.locator(inside).first().waitFor();
    assert.notEqual(await at(), "Settings");
    await a.page.keyboard.press("Escape");
    await a.page.waitForFunction(() => document.activeElement?.getAttribute("aria-label") === "Settings");
  }
  // A row of tabs is one stop; the arrows move in it.
  await a.page.getByRole("tab", { name: "Problems" }).focus();
  await a.page.keyboard.press("ArrowRight");
  await a.page.waitForFunction(() => /^Search/.test(document.activeElement?.textContent?.trim() ?? ""));
});

test("with less motion nothing moves", async () => {
  await a.page.emulateMedia({ reducedMotion: "reduce" });
  await a.go("/");
  await a.page.locator("main.screen").waitFor();
  await a.go("/w/" + id);
  await open().first().waitFor();
  await a.page.keyboard.press("Control+k");
  const slow = await a.page.evaluate(() =>
    document
      .getAnimations()
      .filter((m) => Number(m.effect?.getComputedTiming().endTime) > 50)
      .map((m) => (m as CSSAnimation).animationName ?? "a transition"),
  );
  assert.deepEqual(slow, []);
  await a.page.keyboard.press("Escape");
  // What a script animates does not listen to the style sheet.
  await a.go("/w/" + (await d.api("POST", "/workspaces", { name: "Still" })).data.id);
  await a.page.keyboard.press("Control+Enter");
  const toast = await a.page.waitForFunction(() => {
    const e = document.querySelector(".toast");
    return e && { moves: e.getAnimations().map((m) => m.effect!.getComputedTiming().endTime) };
  });
  assert.deepEqual((await toast.jsonValue())!.moves.filter(Boolean), []);
});

test("nothing went wrong in the window", () =>
  assert.deepEqual(
    a.errors.filter((e) => !/status of 500|WebSocket|ERR_ABORTED|Failed to fetch/.test(e)),
    [],
  ));
