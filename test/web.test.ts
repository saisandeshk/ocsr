// Websites and videos beside the code: what an address is, what the server refuses to look at, and a walk through a small
// town of awkward websites with the real helper in a real browser.
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { isPrivate, mayFrame, readPage } from "../server/modules/web.ts";
import { clipOf, filmOf, filmsIn } from "../shared/web.ts";
import { gate, nameOf, split, titleOf, trouble, typed, unlocked, walled } from "../client/src/features/site/address.ts";
import { address as addressIn } from "../client/src/core/link.ts";
import { guessLang, toFile } from "../client/src/features/site/code.ts";
import { walkable, type Trail } from "../client/src/features/site/trail.ts";
import { allowed, fits, fixFor, parse } from "../helper/fixes.js";
import { openHelped, type Helped } from "./lib/helper.ts";
import { patience, root, startDesk, type Desk } from "./lib/desk.ts";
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
test("the film that a page was made for is found in it, however it is put there", () => {
  const at = "https://uni.edu/c/lecture-1/";
  const yt = "https://www.youtube.com/watch?v=";
  const in_ = (html: string) => filmsIn(html, at);
  assert.deepEqual(
    in_('<iframe class="x" src="https://www.youtube.com/embed/dQw4w9WgXcQ?rel=0&amp;loop=0"></iframe>'),
    [yt + "dQw4w9WgXcQ"],
  );
  // MIT tells its player what to show, and has a frame for those without scripts beside it: one film.
  const mit = `<video-js id="v" class="video-js" data-setup='{ "techOrder": ["youtube"], "sources": [{ "type": "video/youtube", "src": "https://www.youtube.com/watch?v=ZA-tUyM_y7s"}]}'></video-js><iframe src="https://www.youtube.com/embed/ZA-tUyM_y7s"></iframe>`;
  assert.deepEqual(in_(mit), [yt + "ZA-tUyM_y7s"]);
  assert.deepEqual(in_('<lite-youtube videoid="dQw4w9WgXcQ"></lite-youtube>'), [yt + "dQw4w9WgXcQ"]);
  assert.deepEqual(in_('<iframe data-src="//player.vimeo.com/video/76979871?h=8272103f6e"></iframe>'), [
    "https://vimeo.com/76979871/8272103f6e",
  ]);
  assert.deepEqual(in_('<video controls><source src="../rec/1.mp4" type="video/mp4"></video>'), [
    "https://uni.edu/c/rec/1.mp4",
  ]);
  assert.deepEqual(in_('<video autoplay muted loop src="wave.mp4"></video>'), [], "that is decoration");
  assert.deepEqual(in_('<!-- <iframe src="https://www.youtube.com/embed/dQw4w9WgXcQ"> -->'), []);
  assert.deepEqual(in_('<iframe src="https://www.youtube.com/embed/videoseries?list=PLUl4u3cNGP63EdVPNLG3ToM6LaEUuStEY">'), [], "a whole playlist"); // prettier-ignore
  assert.deepEqual(in_('<a href="https://youtu.be/dQw4w9WgXcQ">a link</a><iframe src="/ads"></iframe>'), []);
  const files = ["https://uni.edu/a.mp4", "https://uni.edu/b.mp4"];
  assert.equal(filmOf([yt + "dQw4w9WgXcQ", ...files]), yt + "dQw4w9WgXcQ", "files beside it are small pictures");
  assert.equal(filmOf(files), "");
  assert.equal(filmOf([files[0]]), files[0]);
  assert.equal(filmOf([yt + "dQw4w9WgXcQ", yt + "ZA-tUyM_y7s"]), "");
  assert.equal(filmOf([]), "");
});
test("a page of nothing but beginnings is read in a moment, and what is cut off still counts", () => {
  const t = performance.now();
  for (const s of ["<link ", "<meta ", "<title ", "<!--", "<iframe ", "<link a"]) {
    const html = "<title>It</title>" + s.repeat(300_000 / s.length);
    assert.equal(readPage(html, "https://x.org/").title, "It");
    assert.deepEqual(filmsIn(html, "https://x.org/"), []);
  }
  readPage(`<meta ${"a".repeat(300_000)}>`, "https://x.org/");
  assert.ok(performance.now() - t < 1500);
  assert.equal(readPage("<meta charset=utf-8><title>The slope of", "https://x.org/").title, "The slope of");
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
  for (const [text, href] of [
    ["cs61c.org/fa25", "https://cs61c.org/fa25"],
    ["docs.rs", "https://docs.rs/"],
    ["localhost:3000/a", "http://localhost:3000/a"],
    ["192.168.1.5:8000", "http://192.168.1.5:8000/"],
    ["https://a.org/x y", undefined],
    ["Node.js", undefined],
    ["main.c", undefined],
    ["3.12", undefined],
    ["C++", undefined],
  ])
    assert.equal(addressIn(text!)?.href, href);
});
test("a page's name is what it is about, and a sign-in page names nothing", () => {
  assert.match(titleOf("https://cs61c.org/fa25/"), /cs61c/);
  assert.equal(nameOf("Home | CS 61C Fall 2025", "https://cs61c.org/fa25/"), "CS 61C Fall 2025");
  assert.equal(nameOf("Pointer - Wikipedia", "https://en.wikipedia.org/wiki/Pointer"), "Pointer");
  assert.equal(nameOf("Stacks - and queues", "https://a.org/"), "Stacks - and queues");
  const gh = "https://github.com/karpathy/makemore";
  assert.equal(nameOf("GitHub - karpathy/makemore: An autoregressive language model", gh), "karpathy/makemore");
  assert.equal(nameOf("Issues · karpathy/makemore · GitHub", gh + "/issues"), "Issues · karpathy/makemore");
  assert.ok(gate("https://auth.berkeley.edu/cas/login?service=x"));
  assert.ok(gate("https://accounts.google.com/v3/signin/identifier"));
  assert.ok(!gate("https://cs61c.org/fa25/projects/"));
  const doc = "https://docs.google.com/document/d/1/edit";
  assert.equal(walled("https://accounts.google.com/ServiceLogin?continue=" + encodeURIComponent(doc)), doc);
  assert.equal(walled(doc), "");
});
test("back walks the browser's own history only while it stays on one site", () => {
  const steps = (...urls: string[]) => urls.map((url, seq) => ({ url, key: "k" + seq, seq }));
  const away: Trail = { steps: steps("https://a.org/1", "https://b.org/", "https://a.org/2"), i: 2, want: -1 };
  assert.ok(!walkable(away, 1, []), "a page of another site");
  assert.ok(!walkable(away, 0, []), "the same site, but with another between");
  assert.ok(walkable({ ...away, steps: steps("https://a.org/1", "https://a.org/2", "https://a.org/3") }, 0, []));
});
test("code copied from a page becomes a file with the right name", () => {
  const none = { names: "", near: "", title: "", url: "https://a.org/" };
  assert.equal(guessLang("def push(xs, x):\n    xs.append(x)\n    return xs\n", none), "python");
  assert.equal(guessLang("#include <stdio.h>\nint main(void) { return 0; }", none), "c");
  assert.equal(guessLang("x = 1", { ...none, names: "language-python" }), "python");
  const taken = new Set(["push.py"]);
  assert.equal(
    toFile("/*\n** server.c -- a stream socket server demo\n*/\nint main() {}\n", none, taken).name,
    "server.c",
  );
  assert.equal(toFile("# app.py\nprint(1)\n", none, taken).name, "app.py");
  assert.doesNotMatch(toFile("// stdio.h is needed for printf\nint main() {}\n", none, taken).name, /stdio/);
  const typed = "for n in [1]:\n    print(n)\n\nn\n";
  assert.equal(toFile(">>> for n in [1]:\n...     print(n)\n...\n1\n>>> n\n1\n", none, taken).text, typed);
  const ipython = toFile(
    "In [1]: for n in [1]:\n   ...:     print(n)\n   ...:\n1\n\nIn [2]: n\nOut[2]: 1\n",
    none,
    taken,
  );
  assert.deepEqual([ipython.text, ipython.lang], [typed, "python"]);
  const f = toFile("def push(xs, x):\n    return xs\n", none, taken);
  assert.match(f.name, /\.py$/);
  assert.ok(!taken.has(f.name));
});
test("what single sites need to look right in the dark is found by their address", () => {
  for (const [href, site, does] of [
    ["https://www.deeplearningbook.org/", "deeplearningbook.org", true],
    ["https://numba.readthedocs.io/en/stable/", "*.readthedocs.io", true],
    ["https://readthedocs.io/", "*.readthedocs.io", false],
    ["https://docs.google.com/document/d/1", "docs.google.com/document", true],
    ["https://docs.google.com/spreadsheets/d/1", "docs.google.com/document", false],
    ["https://www.google.co.in/search?q=a", "google.*.*", true],
    ["https://my-arxiv.org/", "arxiv.org", false],
    ["https://sub.arxiv.org/", "arxiv.org", false],
  ] as const)
    assert.equal(fits(href, site), does, `${href} ${site}`);
  const all = parse(readFileSync(join(root, "helper/fixes.txt"), "utf8"));
  assert.ok(all.length > 2500, `${all.length} blocks`);
  const everywhere = fixFor(all, "https://example.com/");
  const here = fixFor(all, "https://en.wikipedia.org/wiki/Linked_list");
  assert.ok(everywhere.css.length > 100 && here.css.length > everywhere.css.length);
  assert.ok(here.invert.length > everywhere.invert.length);
  assert.ok(allowed("http://old.example.edu/style.css", "https://example.edu/"));
  assert.ok(allowed("http://localhost:3000/a.css", "http://localhost:8080/"), "a page of this laptop itself");
  for (const url of [
    "http://192.168.1.1/a.css",
    "http://localhost/a.css",
    "http://nas/a.css",
    "http://a.lvh.me/",
    "http://[::1]/",
    "file:///etc/passwd",
  ])
    // prettier-ignore
    assert.ok(!allowed(url, "https://example.edu/"), url);
});
test("what keeps a page away says what else there is", () => {
  const old = "https://old.example.edu/book/";
  assert.ok(trouble(old, "CERT_COMMON_NAME_INVALID").plain);
  assert.ok(trouble(old, "CONNECTION_REFUSED").plain);
  assert.ok(trouble(old, "NAME_NOT_RESOLVED").old && !trouble(old, "NAME_NOT_RESOLVED").plain);
  assert.match(trouble(old, "SILENT").title, /has not answered yet/);
  // Another Wi-Fi, or a laptop that has just woken up.
  for (const e of ["INTERNET_DISCONNECTED", "NETWORK_CHANGED"]) assert.ok(trouble(old, e).waits, e);
  assert.equal(unlocked(old), "http://old.example.edu/book/");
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
  const field = a().locator('.on input[aria-label="Address"]');
  // Quicker than any hand: the keyboard may still be on its way to the page before this one, and leaves the field again.
  await h.until(async () => {
    await field.fill(url);
    await h.page.waitForTimeout(60 * patience);
    return (await field.inputValue()) === url;
  }, "the address in its field");
  await field.press("Enter");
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
test("chapters that all have the title of their book are told apart by their heading", async () => {
  await go(t.url + "/book/1");
  await h.until(async () => (await tabs())[0] === "The guide", "the title of the book");
  await (await at("/book/1")).locator("#next").click();
  await h.until(async () => (await tabs())[0] === "2 Pointers and arrays", "the chapter");
  await a().locator('.on [aria-label="Back"]').click();
  await h.until(async () => (await tabs())[0] === "The guide", "and the book again");
});
test("a page that is too wide becomes smaller until its text is whole; the reader's own wish comes first", async () => {
  await go(t.url + "/course/1");
  let f = await at("/course/1");
  /** How many of the page's own pixels there is room for, and where its text ends. */
  const now = async (x = f): Promise<{ room: number; ends: number; began: number }> =>
    x.evaluate(() => ({
      room: innerWidth,
      ends: Math.max(
        ...[...document.querySelectorAll("p")].map((p) => {
          const text = document.createRange();
          text.selectNodeContents(p);
          return text.getBoundingClientRect().right;
        }),
      ),
      began: (window as any).began,
    }));
  await h.until(async () => (await now()).ends <= (await now()).room, "its text to be whole");
  const { room } = await now();
  assert.ok(room > 900 && room < 1000, `not smaller than it has to be: ${room}`);
  await f.locator("#next").click();
  f = await at("/course/2");
  const began = await h.until(async () => (await now()).began, "the next page to begin");
  assert.ok(Math.abs(began - room) < 12, `the next page of this site begins that way: ${began}, ${room}`);
  assert.equal(await a().getByRole("button", { name: "back to its own size" }).count(), 0);
  // The desk's window becomes narrower, and the page with it.
  await h.page.setViewportSize({ width: 1400, height: 864 });
  await h.until(async () => Math.abs((await now()).room - room) < 12, "as much of it in a narrower place");
  await h.page.setViewportSize({ width: 1536, height: 864 });

  await f.locator("h1").click();
  await h.page.keyboard.press("Control+Equal");
  await h.until(async () => (await now()).room < room - 40, "larger, as the reader wants it");
  await a().getByRole("button", { name: "back to its own size" }).click();
  await h.until(async () => Math.abs((await now()).room - room) < 12, "whole again");

  for (const path of ["/figure", "/game"]) {
    await go(t.url + path);
    f = await at(path);
    await h.until(async () => (await now()).room < 780, path + " at its own size");
    await h.page.waitForTimeout(500);
    assert.ok((await now()).room < 780, path + ` stays as it is: ${(await now()).room}`);
  }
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
  await h.until(
    () => f.locator("#name").evaluate((e) => document.activeElement === e && document.hasFocus()),
    "the page has the keys",
  );
  await h.page.keyboard.type("abc");
  assert.equal(await f.locator("#name").inputValue(), "abc", "letters belong to the page");
  await f.locator("h1").click();
  await h.page.keyboard.press("Escape");
  await h.until(
    () => a().evaluate(() => !!document.activeElement?.closest(".monaco-editor")),
    "the editor has the keys",
  );
});
test("a touch keyboard never says where a key is, and its shortcuts work all the same", async () => {
  const cdp = await h.page.context().newCDPSession(h.page);
  const press = async (key: string, vk: number) => {
    for (const type of ["rawKeyDown", "keyUp"] as const)
      await cdp.send("Input.dispatchKeyEvent", { type, key, code: "", modifiers: 2, windowsVirtualKeyCode: vk });
  };
  const open = () => a().locator("dialog[open] input").waitFor();
  const closed = async () => {
    await h.page.keyboard.press("Escape");
    await h.until(async () => (await a().locator("dialog[open]").count()) === 0, "the palette is closed");
  };
  await a().locator(".monaco-editor .view-lines").first().click();
  await press("p", 80);
  await open();
  await closed();
  await (await at("/")).locator("h1").click();
  await press("p", 80);
  await open();
  await closed();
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
  await take(f, "def push(xs, x):");
});
/** Scrolls with the pointer resting on the code, moves it a little, and presses the button in the corner of the code. */
async function take(f: Awaited<ReturnType<typeof at>>, text: string, which = "pre") {
  const pre = f.locator(which);
  await pre.scrollIntoViewIfNeeded();
  await pre.hover();
  await h.page.mouse.wheel(0, 20);
  await h.page.waitForTimeout(200);
  const b = (await pre.boundingBox())!;
  await h.page.mouse.move(b.x + 60, b.y + b.height / 2);
  await h.page.mouse.move(b.x + 64, b.y + b.height / 2);
  await h.page.mouse.click(b.x + b.width - 21, b.y + Math.min(20, b.height / 2));
  if (text) await a().locator(".ide .view-line", { hasText: text }).first().waitFor();
}
test("commands on a page go to a prompt and wait there, a script goes to the editor", async () => {
  await go(t.url + "/setup");
  const f = await at("/setup");
  const made = (name: string) => existsSync(join(d.home, "workspaces", ws, "made-here", name));
  /** The reader presses Enter once it is there; before that, an empty line does nothing. */
  const enter = (name: string) =>
    h.until(async () => {
      await h.page.waitForTimeout(250);
      if (!made(name)) await h.page.keyboard.press("Enter");
      return made(name);
    }, name);
  await take(f, "", ".console");
  await a().locator(".shell:not([hidden]) .xterm-screen").waitFor();
  await h.page.waitForTimeout(700);
  assert.ok(!made("one"), "nothing ran by itself");
  await enter("one");
  // The shell has nothing to do now, so the next command comes to the same one.
  await take(f, "", "#then");
  await enter("two");
  assert.equal((await d.api("GET", "/terminals/" + ws)).data.length, 1);
  await take(f, "echo a script", "#script");
});
test("code and words inside a page's own elements are code and words too", async () => {
  await go(t.url + "/own");
  const f = await at("/own");
  await f.locator("h1", { hasText: "Own" }).click();
  await h.page.keyboard.press("Control+f");
  await h.until(
    () =>
      a().evaluate(
        () => document.hasFocus() && document.activeElement?.getAttribute("aria-label") === "Find on this page",
      ),
    "the field has the keys",
  );
  await h.page.keyboard.type("reduce");
  await a().getByText("1 of 2", { exact: true }).waitFor(); // the folded menu does not count, the code does
  await h.page.keyboard.press("Escape");
  await take(f, "list.reduce(add)");
  assert.match(JSON.stringify((await d.api("GET", `/workspaces/${ws}/tree`)).data), /own\.js/);
});
test("a page that is gone says so, and one that writes itself anew is dark and has its keys", async () => {
  await go(t.url + "/no-such-page");
  await a().getByText("The site no longer has this page.").waitFor();
  await a().getByRole("button", { name: "Open the archived copy" }).waitFor();
  await go(t.url + "/late");
  const f = await at("/late");
  await f.locator("h1", { hasText: "Written late" }).click();
  await h.until(
    () => a().evaluate(() => !document.body.innerText.includes("no longer has this page")),
    "the note is gone with its page",
  );
  await h.until(
    () => f.evaluate(() => /^rgb\((\d|[1-4]\d), /.test(getComputedStyle(document.body).backgroundColor)),
    "it is dark",
  );
  await h.page.keyboard.press("Control+k");
  await a().locator("dialog[open] input").waitFor();
  await h.page.keyboard.press("Escape");
});
test("without the helper the desk says what a page that refuses needs", async () => {
  const look = await d.api("GET", "/web/look?url=" + encodeURIComponent("not an address"));
  assert.ok(look.status >= 400);
  assert.deepEqual(
    h.errors.filter((e) => !/404|403|Failed to load/.test(e)),
    [],
  );
});
