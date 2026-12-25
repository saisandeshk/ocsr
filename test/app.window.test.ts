// The desk in the application on the laptop: every site is a view of its own beside the code, and stays outside of the desk.
import assert from "node:assert/strict";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { noApp, openInApp } from "./lib/app.ts";
import { type Desk, patience, startDesk } from "./lib/desk.ts";
import { town } from "./lib/town.ts";

describe("the app", { skip: noApp, timeout: 180_000 * patience }, () => {
  let d: Desk;
  let t: Awaited<ReturnType<typeof town>>;
  let h: Awaited<ReturnType<typeof openInApp>>;
  let ws = "";
  before(async () => {
    d = await startDesk({
      env: { OCSR_ALLOW_PRIVATE: "1", NODE_OPTIONS: `--import ${join(import.meta.dirname, "lib/names.mjs")}` },
    });
    t = await town();
    ws = (await d.api("POST", "/workspaces", { name: "Reading" })).data.id;
    writeFileSync(join(d.home, "workspaces", ws, "a.py"), "print(1)\n");
    await d.api("PATCH", "/workspaces/" + ws, {
      ide: { tabs: ["a.py"], active: "a.py" },
      sources: [{ id: "one", kind: "site", title: "One", url: t.url + "/" }],
      active: "one",
    });
    h = await openInApp(d);
    await h.ready();
    await a().evaluate((id) => void (location.hash = "#/w/" + id), ws);
  });
  after(async () => {
    await h?.close();
    t?.close();
    await d?.stop();
  });
  const a = () => h.app();
  const tabs = () =>
    a()
      .locator(".pane [role=tab][draggable]")
      .allInnerTexts()
      .then((l) => l.map((x) => x.trim()));
  const address = () => a().locator('.on input[aria-label="Address"]').inputValue();
  const at = (path: string) => h.site(t.url + path);
  const go = async (url: string) => {
    await a().locator('.on input[aria-label="Address"]').fill(url);
    await a().locator('.on input[aria-label="Address"]').press("Enter");
  };

  test("a site is a view of its own; its title, links and history work as in a tab", async () => {
    const first = await at("/");
    await h.until(async () => (await tabs())[0] === "The first page", "the title on the tab");
    assert.equal(await first.evaluate(() => window.top === window), true, "it is nobody's frame");
    await first.locator("#two").click();
    await h.until(async () => (await address()).endsWith("/two"), "the address follows");
    await a().locator('.on [aria-label="Back"]').click();
    await h.until(async () => (await tabs())[0] === "The first page", "Back");
    await (await at("/")).locator("#push").click();
    await h.until(
      async () => (await address()).endsWith("/app/view"),
      "a page that changes its own address is followed",
    );
  });

  test("what refuses to lie in a frame opens, and stays signed in, also when the app is opened again", async () => {
    await go(t.url + "/deny");
    await h.until(
      async () => (await (await at("/deny")).locator("h1").innerText()) === "Shown all the same",
      "a page that says no",
    );
    await go(t.url + "/login");
    await h.until(async () => (await tabs())[0] === "Signed in", "the sign-in");
    await go(t.url + "/me");
    await h.until(
      async () => /lax=1.*strict=1.*plain=1/.test(await (await at("/me")).locator("#me").innerText()),
      "its cookies, whatever they allow",
    );
  });

  test("keys in a page: letters are the page's, shortcuts the desk's, Esc leads back to the code", async () => {
    await go(t.url + "/");
    const f = await at("/");
    await f.locator("#name").click();
    await f.keyboard.type("abc");
    assert.equal(await f.locator("#name").inputValue(), "abc");
    await f.locator("h1").click();
    await f.keyboard.press("Control+k");
    await a().locator("dialog[open] input").waitFor();
    await h.page.keyboard.press("Escape");
    await h.until(async () => (await a().locator("dialog[open]").count()) === 0, "the palette is closed");
    await f.locator("h1").click();
    await f.keyboard.press("Escape");
    await h.until(
      () => a().evaluate(() => !!document.activeElement?.closest(".monaco-editor")),
      "the editor has the keys",
    );
  });

  test("a small window can speak with the page that opened it; a new tab opens beside the code", async () => {
    await go(t.url + "/windows");
    const f = await at("/windows");
    await f.locator("#small").click();
    await h.until(async () => (await f.locator("#said").innerText()) === "signed in", "the word of the small window");
    await f.locator("#tab").click();
    await h.until(async () => (await tabs()).some((x) => x === "Page three"), "a tab beside this one");
    await a().locator(".pane [role=tab][draggable]").first().click();
  });

  test("a file that a page leads to goes into the workspace, not to the laptop", async () => {
    await go(t.url + "/files");
    const f = await at("/files");
    await f.locator("#get").click();
    const file = join(d.home, "workspaces", ws, "given.c");
    await h.until(() => existsSync(file), "the file");
    assert.equal(readFileSync(file, "utf8"), "int given;\n");
  });

  test("no page reaches the desk, the window or another page", async () => {
    await go(t.url + "/spy");
    const f = await at("/spy");
    const tried = await f.evaluate(async (desk) => {
      const get = (u: string, o?: RequestInit) =>
        fetch(u, o).then(
          (r) => r.status + r.type,
          () => "refused",
        );
      const socket = new Promise((done) => {
        const s = new WebSocket(desk.replace("http", "ws") + "/ws/events");
        s.onopen = () => done("open");
        s.onerror = () => done("refused");
      });
      const picture = new Promise((done) => {
        const i = new Image();
        i.onload = () => done("loaded");
        i.onerror = () => done("refused");
        i.src = desk + "/favicon.svg";
      });
      return {
        api: await get(desk + "/api/about"),
        blind: await get(desk + "/api/workspaces", { mode: "no-cors", method: "POST", body: "{}" }),
        ports: await get(desk + "/api/ports/go?to=http://localhost:1/", { mode: "no-cors" }),
        socket: await socket,
        picture: await picture,
        shell: typeof (window as any).shell + typeof (window as any).require + typeof (window as any).ipcRenderer,
        chrome: typeof (window as any).ocsr,
        window: await get("ocsr://window/desk.js"),
      };
    }, d.base);
    assert.deepEqual(tried, {
      api: "refused",
      blind: "refused",
      ports: "refused",
      socket: "refused",
      picture: "refused",
      shell: "undefinedundefinedundefined",
      chrome: "undefined",
      window: "refused",
    });
    assert.equal((await d.api("GET", "/workspaces")).data.length, 1);
    // Going there itself does not help either: it is a site, and brings no key.
    await f.evaluate((desk) => void (location.href = desk + "/"), d.base);
    await h.page.waitForTimeout(400);
    assert.ok(
      !h.browser
        .contexts()
        .flatMap((c) => c.pages())
        .some((p) => p !== h.page && p.url().startsWith(d.base)),
    );
  });

  test("the top bar is the window's: its empty places move it, and the system's buttons have their room", async () => {
    const [grips, taken] = await Promise.all([
      h.page.locator(".grip").evaluateAll((g) => g.map((x) => x.getBoundingClientRect().toJSON())),
      a()
        .locator("header.bar button")
        .evaluateAll((b) => b.map((x) => x.getBoundingClientRect().toJSON())),
    ]);
    assert.ok(grips.length >= 2, "left and right of the search");
    for (const g of grips)
      for (const b of taken) assert.ok(g.right <= b.left || g.left >= b.right, "never over a button");
    const area = await h.page.evaluate(() => (navigator as any).windowControlsOverlay.getTitlebarAreaRect().toJSON());
    assert.ok(Math.max(...taken.map((b: DOMRect) => b.right)) <= area.right);
    assert.deepEqual(
      h.errors.filter((e) => !/404|403|Failed to load/.test(e)),
      [],
    );
  });
});
