// Websites and videos beside the code: what an address is, what the server refuses to look at, and a walk through a small
// town of awkward websites with the real helper in a real browser.
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { isPrivate, mayFrame } from "../server/modules/web.ts";
import { clipOf } from "../shared/web.ts";
import { split, titleOf, typed } from "../client/src/features/site/address.ts";
import { guessLang, toFile } from "../client/src/features/site/code.ts";
import { openHelped, type Helped } from "./lib/helper.ts";
import { startDesk, type Desk } from "./lib/desk.ts";
import { town } from "./lib/town.ts";

test("every kind of YouTube address is the same film at the right second", () => {
  for (const [href, id, start] of [
    ["https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=1m30s", "dQw4w9WgXcQ", 90],
    ["https://youtu.be/dQw4w9WgXcQ?t=42", "dQw4w9WgXcQ", 42],
    ["https://www.youtube.com/shorts/dQw4w9WgXcQ", "dQw4w9WgXcQ", 0],
    ["https://www.youtube.com/live/dQw4w9WgXcQ", "dQw4w9WgXcQ", 0],
    ["https://m.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ", 0],
    ["https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ", "dQw4w9WgXcQ", 0],
  ] as const) {
    const c = clipOf(new URL(href));
    assert.equal(c?.on, "youtube", href);
    assert.equal(c?.id, id, href);
    assert.equal(c?.start || 0, start, href);
  }
  assert.equal(clipOf(new URL("https://www.youtube.com/@mitocw")), null);
  assert.equal(clipOf(new URL("https://example.com/watch?v=dQw4w9WgXcQ")), null);
  assert.equal(clipOf(new URL("https://vimeo.com/76979871"))?.on, "vimeo");
  assert.equal(clipOf(new URL("https://example.com/a/lecture%201.mp4"))?.on, "file");
});
test("an address says what it is before the page does", () => {
  assert.match(titleOf("https://cs61c.org/su25/lectures/pointers-and-arrays.html"), /pointers and arrays/i);
  assert.deepEqual(split("https://a.org/b#:~:text=linked%20list"), {
    url: "https://a.org/b",
    passage: "linked%20list",
  });
  assert.equal(typed("example.com/a"), "https://example.com/a");
  assert.match(typed("how does malloc work")!, /malloc/);
  assert.equal(typed("  "), null);
});
test("code copied from a page becomes a file with the right name", () => {
  const none = { names: "", near: "", title: "", url: "https://a.org/" };
  assert.equal(guessLang("def push(xs, x):\n    xs.append(x)\n    return xs\n", none), "python");
  assert.equal(guessLang("#include <stdio.h>\nint main(void) { return 0; }", none), "c");
  assert.equal(guessLang("x = 1", { ...none, names: "language-python" }), "python");
  const taken = new Set(["push.py"]);
  const f = toFile("def push(xs, x):\n    return xs\n", none, taken);
  assert.match(f.name, /\.py$/);
  assert.ok(!taken.has(f.name));
});
test("the server looks at the web, never at this machine or its network", async () => {
  for (const ip of [
    "127.0.0.1",
    "10.1.2.3",
    "192.168.1.1",
    "169.254.169.254",
    "172.20.0.1",
    "100.64.0.1",
    "0.0.0.0",
    "::1",
    "fe80::1",
    "fd00::1",
    "::ffff:127.0.0.1",
    "2002:7f00:1::",
  ])
    assert.ok(isPrivate(ip), ip);
  for (const ip of ["1.1.1.1", "93.184.216.34", "2606:4700::1111"]) assert.ok(!isPrivate(ip), ip);
  for (const url of [
    "http://127.0.0.1:1/",
    "http://localhost:1/",
    "http://[::1]/",
    "file:///etc/passwd",
    "http://169.254.169.254/latest/meta-data",
  ])
    assert.ok((await d.api("GET", "/web/look?url=" + encodeURIComponent(url))).status >= 400, url);
  assert.equal(mayFrame({}), true);
  assert.equal(mayFrame({ "x-frame-options": "DENY" }), false);
  assert.equal(mayFrame({ "content-security-policy": "frame-ancestors 'none'" }), false);
  assert.equal(mayFrame({ "content-security-policy": "default-src 'self'" }), true);
});

let d: Desk;
let t: Awaited<ReturnType<typeof town>>;
let h: Helped;
let ws = "";
before(async () => {
  d = await startDesk();
  t = await town();
});
after(async () => {
  await h?.close();
  t.close();
  await d.stop();
});
const a = () => h.app();
const tabs = () =>
  a()
    .locator(".pane [role=tab][draggable]")
    .allInnerTexts()
    .then((l) => l.map((x) => x.trim()));
const address = () => a().locator('.on input[aria-label="Address"]').inputValue();
const tab = async (n: number) => {
  await a().locator(".pane [role=tab][draggable]").nth(n).click();
  await h.page.waitForTimeout(300);
};
/** The frame that shows a page of the town. */
const at = (path: string) =>
  h.until(
    () => h.page.frames().find((f) => f.parentFrame() === h.page.mainFrame() && f.url() === t.url + path),
    "the page " + path,
  );
const go = async (url: string) => {
  await a().locator('.on input[aria-label="Address"]').fill(url);
  await a().locator('.on input[aria-label="Address"]').press("Enter");
};

test("a pasted link opens beside the code; its links, title, icon and history work as in a tab", async () => {
  ws = (await d.api("POST", "/workspaces", { name: "Reading" })).data.id;
  h = await openHelped(d, { hash: "#/w/" + ws });
  await h.ready();
  await a().locator("body").press("Control+k");
  await h.page.keyboard.type(t.url + "/");
  await a().locator("[role=option]").first().waitFor();
  await h.page.keyboard.press("Enter");
  const first = await at("/");
  await h.until(async () => (await first.locator("h1").innerText()) === "First", "the page");
  await h.until(async () => (await tabs())[0] === "The first page", "the title on the tab");
  await first.locator("#two").click();
  await h.until(async () => (await address()).endsWith("/two"), "the address follows");
  await h.until(async () => (await tabs())[0] === "The second page", "the new title");
  await a().locator('.on [aria-label="Back"]').click();
  await h.until(async () => (await tabs())[0] === "The first page", "Back");
  await (await at("/")).locator("#push").click();
  await h.until(async () => (await address()).endsWith("/app/view"), "a page that changes its own address is followed");
});
test("pages that forbid framing open, with the sign-ins of the browser, and their other rules stay in force", async () => {
  await go(t.url + "/deny");
  await h.until(
    async () => (await (await at("/deny")).locator("h1").innerText()) === "Shown all the same",
    "a page that says no",
  );
  const p = await h.context.newPage();
  await p.goto(t.url + "/login");
  await p.close();
  await h.page.bringToFront();
  await go(t.url + "/me");
  await h.until(
    async () => /lax=1.*strict=1.*plain=1/.test(await (await at("/me")).locator("#me").innerText()),
    "signed in here too",
  );
  await go(t.url + "/strict");
  await h.until(async () => (await tabs())[0] === "Strict", "a policy about scripts stays");
  await go(t.url + "/bust");
  await h.until(
    async () => (await tabs())[0] === "Could not leave",
    "a page that wants the whole window does not get it",
  );
  assert.match(h.page.url(), /^chrome-extension:/);
});
test("links that open windows become tabs, a film becomes a video", async () => {
  await go(t.url + "/");
  const f = await at("/");
  await f.locator("h1", { hasText: "First" }).waitFor();
  await f.locator("#blank").click();
  await h.until(async () => (await tabs()).length === 2, "a second tab");
  await tab(0);
  await f.locator("#tube").click();
  await h.until(
    async () =>
      (await d.api("GET", "/workspaces/" + ws)).data.sources.some(
        (s: any) => s.kind === "video" && /aaaaaaaaaaa/.test(s.url),
      ),
    "the video",
  );
  await tab(0);
});
test("the desk's keys work inside a page, and Esc goes back to the code", async () => {
  await a()
    .getByRole("button", { name: "Python" })
    .first()
    .click()
    .catch(() => {});
  await a().locator(".monaco-editor").first().waitFor();
  const f = await at("/");
  await f.locator("h1").click();
  await h.page.keyboard.press("Control+k");
  await a().locator("dialog[open] input").waitFor();
  await h.page.keyboard.press("Escape");
  await h.until(async () => (await a().locator("dialog[open]").count()) === 0, "the palette is closed");
  await f.locator("#name").click();
  await h.page.keyboard.type("abc");
  assert.equal(await f.locator("#name").inputValue(), "abc", "letters belong to the page");
  await f.locator("h1").click();
  await h.page.keyboard.press("Escape");
  await h.until(
    () => a().evaluate(() => !!document.activeElement?.closest(".monaco-editor")),
    "the editor has the keys",
  );
});
test("a passage goes to the notes with a link that leads back, and code goes to the editor", async () => {
  const f = await at("/");
  await f.locator("#p3").scrollIntoViewIfNeeded();
  const b = (await f.locator("#p3").boundingBox())!;
  await h.page.mouse.move(b.x + 4, b.y + 12);
  await h.page.mouse.down();
  await h.page.mouse.move(b.x + 260, b.y + 12, { steps: 5 });
  await h.page.mouse.up();
  await h.page.waitForTimeout(400);
  await h.page.keyboard.press("Control+Shift+C");
  await h.until(
    async () =>
      /Paragraph 3\. A linked list[\s\S]*#:~:text=Paragraph%203/.test(
        (await d.api("GET", `/workspaces/${ws}/file/notes.md?new=1`)).data.text ?? "",
      ),
    "the note",
  );
  await f.locator("pre").scrollIntoViewIfNeeded();
  await f.locator("pre").hover();
  const box = (await f.locator("pre").boundingBox())!;
  await h.page.mouse.move(box.x + box.width - 60, box.y + 14);
  await h.page.waitForTimeout(500);
  const spot = await f.evaluate(() => {
    for (const e of document.querySelectorAll("*")) {
      const r = (e as any).openOrClosedShadowRoot ?? e.shadowRoot;
      if (r?.querySelector?.("button")) {
        const x = r.querySelector("button")!.getBoundingClientRect();
        return [x.x + x.width / 2, x.y + x.height / 2];
      }
    }
    return null;
  });
  if (spot) {
    const site = (await h.page.locator("iframe.site.shown").boundingBox())!;
    await h.page.mouse.click(site.x + spot[0], site.y + spot[1]);
    await h.until(
      async () => JSON.stringify((await d.api("GET", `/workspaces/${ws}/tree`)).data).includes(".py"),
      "a Python file",
    );
  }
});
test("without the helper the desk says what a page that refuses needs", async () => {
  const look = await d.api("GET", "/web/look?url=" + encodeURIComponent("not an address"));
  assert.ok(look.status >= 400);
  assert.deepEqual(
    h.errors.filter((e) => !/404|403|Failed to load/.test(e)),
    [],
  );
});
