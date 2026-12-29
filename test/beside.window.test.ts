// Several links at once become the tabs of one workspace, and two of them can be seen beside each other.
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { after, before, test } from "node:test";
import { addresses } from "../client/src/core/link.ts";
import type { Workspace } from "../shared/types.ts";
import { openApp, shown, startDesk, type Desk } from "./lib/desk.ts";

let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
const pages = createServer((q, r) => {
  r.setHeader("content-type", "text/html");
  r.end(`<title>Page ${q.url!.slice(1)}</title><h1>Page ${q.url!.slice(1)}</h1>`);
});
let web = "";
before(async () => {
  await new Promise<void>((done) => pages.listen(0, "127.0.0.1", done));
  web = `http://127.0.0.1:${(pages.address() as { port: number }).port}`;
  d = await startDesk();
  a = await openApp(d);
});
after(async () => {
  await a?.browser.close();
  await d?.stop();
  pages.close();
});
/** What Ctrl+V does with a text of several lines. */
const paste = (text: string) =>
  a.page.evaluate((t) => {
    const data = new DataTransfer();
    data.setData("text/plain", t);
    const e = new ClipboardEvent("paste", { clipboardData: data, bubbles: true, cancelable: true });
    document.activeElement!.dispatchEvent(e);
  }, text);
const now = async () => {
  const id = /#\/w\/([^?]+)/.exec(a.page.url())![1];
  await a.page.waitForTimeout(500);
  return (await d.api("GET", "/workspaces/" + id)).data as Workspace;
};
const rect = (n: number) =>
  a.page
    .locator(".views > .view.on")
    .nth(n)
    .evaluate((e) => {
      const r = e.getBoundingClientRect();
      return { left: r.left, top: r.top, right: r.right, bottom: r.bottom };
    });

test("addresses are found in whatever was pasted, each once", () => {
  assert.deepEqual(
    addresses("Read:\n- [One](https://a.org/x), then\n* https://b.org/y?z=1.\nhttps://a.org/x\n(https://c.org)"),
    ["https://a.org/x", "https://b.org/y?z=1", "https://c.org/"],
  );
  assert.deepEqual(addresses("a.org b.org"), [], "beside other words only what is written out counts");
});

test("a pasted list becomes one workspace with a tab for each, called like the words before it", async () => {
  const { page } = a;
  await a.go("/");
  await page.getByLabel("Paste a link, or name something new").focus();
  await paste(`Attention, explained:\n${web}/1\n${web}/2\nhttps://www.youtube.com/watch?v=aircAruvnKk\n`);
  await page.getByRole("option", { name: /Open all 3 links/ }).click();
  await shown(page, page.getByRole("tab").nth(2));
  const w = await now();
  assert.equal(w.name, "Attention, explained");
  assert.deepEqual(
    w.sources.map((s) => s.kind),
    ["site", "site", "video"],
  );
  assert.equal(w.active, w.sources[0].id);
});

test("two stand beside each other, whichever is in front, and one above the other where it is narrow", async () => {
  const { page } = a;
  await page.keyboard.press("Alt+1");
  await page.getByRole("button", { name: "Two beside each other" }).click();
  await page.locator(".views > .view.on").nth(1).waitFor();
  const [one, two] = [await rect(0), await rect(1)];
  assert.ok(one.right <= two.left + 1 && Math.abs(one.top - two.top) < 1, "beside each other");
  let w = await now();
  const [first, second, third] = w.sources.map((s) => s.id);
  assert.deepEqual(w.pair, [first, second]);
  // A third one takes the place of the one in front, and the other stays.
  await page.getByRole("tab").nth(2).click();
  w = await now();
  // Where YouTube does not answer, its page has taken the place of the video, and has the same place here.
  assert.equal(w.sources.length, 3, third);
  assert.deepEqual([w.pair, w.active], [[w.sources[2].id, second], w.sources[2].id]);
  // The edge between them is moved with the arrow keys.
  const edge = page.getByRole("separator", { name: "Resize the two" });
  await edge.focus();
  for (let i = 0; i < 4; i++) await page.keyboard.press("ArrowRight");
  assert.ok((await now()).sizes.pair > 0.53);
  await page.keyboard.press("Alt+2");
  await page.waitForFunction(() => document.querySelector(".views.stacked"));
  const [up, down] = [await rect(0), await rect(1)].sort((x, y) => x.top - y.top);
  assert.ok(up.bottom <= down.top + 1 && Math.abs(up.left - down.left) < 1, "one above the other");
  // After a reload both are there again.
  await page.reload();
  await page.locator(".views > .view.on").nth(1).waitFor();
  await page.keyboard.press("Alt+4");
  await page.locator(".views > .view.on").nth(1).waitFor({ state: "detached" });
  assert.equal((await now()).pair, null);
});

test("beside the only thing that is open comes the link that is asked for", async () => {
  const { page } = a;
  const id = (await d.api("POST", "/workspaces", { name: "Alone" })).data.id;
  const source = { id: "s1", kind: "site", title: "Page 7", url: web + "/7" };
  await d.api("PATCH", "/workspaces/" + id, { active: "s1", sources: [source], view: "both" });
  await a.go("/w/" + id);
  await page.getByRole("tab").first().waitFor();
  await page.keyboard.press("Alt+4");
  await page.locator("dialog[open] input").fill(web + "/8");
  await shown(page, page.locator("dialog[open] [role=option]").first());
  await page.keyboard.press("Enter");
  await page.locator(".views > .view.on").nth(1).waitFor();
  const w = await now();
  assert.deepEqual(
    w.pair,
    w.sources.map((s) => s.id),
  );
  // Closed, it leaves the other alone.
  await page.keyboard.press("Alt+Shift+W");
  await page.locator(".views > .view.on").nth(1).waitFor({ state: "detached" });
  assert.equal(await page.getByRole("tab").count(), 1);
  assert.deepEqual(a.errors, []);
});
