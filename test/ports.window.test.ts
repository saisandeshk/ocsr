import assert from "node:assert/strict";
import http from "node:http";
import type { AddressInfo } from "node:net";
import { after, before, test } from "node:test";
import { WebSocketServer } from "ws";
import { openApp, patience, startDesk, type Desk } from "./lib/desk.ts";
import { openHelped, website } from "./lib/helper.ts";

// A web server that the reader writes, open beside its code: in the desk's own window, and in an ordinary one.
let d: Desk;
let front: http.Server;
let back: http.Server;
let stranger: Awaited<ReturnType<typeof website>>;
const told: http.IncomingHttpHeaders[] = [];
let port = 0;
let other = 0;
const page =
  () => `<!doctype html><title>My server</title><h1>It works</h1><a id="abs" href="http://localhost:${port}/next">on</a><ul></ul><script>
  const say = (t) => document.querySelector("ul").append(Object.assign(document.createElement("li"), { textContent: t }));
  document.cookie = "seen=1";
  fetch("/away").catch(() => {});
  fetch("/data").then((r) => r.text()).then((t) => say("data " + t), (e) => say("data failed " + e));
  fetch("http://localhost:${other}/api").then((r) => r.text()).then((t) => say("other " + t), (e) => say("other failed " + e));
  fetch("http://localhost:${other}/api", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" })
    .then((r) => r.text()).then((t) => say("sent, " + t), (e) => say("sent failed " + e));
  const ws = new WebSocket("ws://" + location.host + "/live");
  ws.onopen = () => ws.send("hi");
  ws.onmessage = (m) => say("socket " + m.data);
  ws.onerror = () => say("socket failed");
</script>`;
const listen = (s: http.Server, at = 0) =>
  new Promise<number>((done) => s.listen(at, "127.0.0.1", () => done((s.address() as AddressInfo).port)));
function begin() {
  front = http.createServer((req, res) => {
    if (req.url === "/away") return void res.writeHead(302, { Location: stranger.url + "/" }).end();
    if (req.url === "/data") return void res.end(req.headers.cookie ?? "no cookie");
    res.setHeader("Content-Type", "text/html").end(req.url === "/next" ? "<title>Next</title><h1>Next</h1>" : page());
  });
  new WebSocketServer({ server: front }).on("connection", (ws) => ws.on("message", (m) => ws.send(`${m} there`)));
}
before(async () => {
  d = await startDesk();
  stranger = await website((req, res) => {
    told.push(req.headers);
    res.end();
  });
  // It lets one page in, by the name the reader knows it under.
  back = http.createServer((req, res) =>
    res
      .writeHead(200, {
        "Access-Control-Allow-Origin": `http://localhost:${port}`,
        "Access-Control-Allow-Headers": "content-type",
      })
      .end(`${req.method} asked by ${req.headers.origin}`),
  );
  other = await listen(back);
  begin();
  port = await listen(front);
});
after(async () => {
  stranger.close();
  front.closeAllConnections();
  front.close();
  back.closeAllConnections();
  back.close();
  await d.stop();
});

test("in the desk's window: the page, its data, its socket, another program of theirs, and a server that comes back", async () => {
  const ws = (await d.api("POST", "/workspaces", { name: "Server" })).data.id;
  const h = await openHelped(d, { hash: "#/w/" + ws });
  try {
    await h.ready();
    const app = () => h.app();
    await app().locator("body").press("Control+k");
    await h.page.keyboard.type(`localhost:${port}`);
    await app().locator("[role=option]").first().waitFor();
    await h.page.keyboard.press("Enter");
    const frame = () =>
      h.until(
        () =>
          h.page.frames().find((f) => f.url().startsWith(`http://p${port}.localhost:`) && !f.url().includes("/.ocsr/")),
        "the page of the program",
      );
    const has = (what: string) =>
      h
        .until(async () => (await (await frame()).locator("li").allInnerTexts()).includes(what), what)
        .catch(async (e) => {
          throw new Error(
            `${e.message}. The page says: ${JSON.stringify(await (await frame()).locator("body").innerText())}`,
          );
        });
    await h.until(async () => (await (await frame()).locator("h1").innerText()) === "It works", "the page");
    await has("data seen=1");
    await has("socket hi there");
    await has(`other GET asked by http://localhost:${port}`);
    await has(`sent, POST asked by http://localhost:${port}`);
    await h.until(() => told.length, "the site their page sends on to");
    const said = JSON.stringify(told);
    assert.ok(!said.includes(d.key) && !/x-ocsr|ocsr-port/.test(said), "it learns nothing of the desk's keys");
    const address = () => app().locator('.on input[aria-label="Address"]').inputValue();
    await h.until(async () => (await address()).includes(`localhost:${port}`), "the address people know");
    assert.doesNotMatch(await address(), /p\d+\.localhost/);
    await h.until(
      async () => (await app().locator(".pane [role=tab][draggable]").first().innerText()).trim() === "My server",
      "its title",
    );

    await (await frame()).locator("#abs").click();
    await h.until(async () => (await (await frame()).locator("h1").innerText()) === "Next", "an absolute link");
    await h.until(async () => (await address()).endsWith("/next"), "the address follows");

    // The program is stopped, changed, and started again.
    front.closeAllConnections();
    await new Promise((done) => front.close(done));
    await app().locator('.on [aria-label="Load again"]').click();
    await h.until(
      async () => /Nothing answers at/.test(await (await frame()).locator("h1").innerText()),
      "that it says so",
    );
    begin();
    await listen(front, port);
    await h.until(async () => (await (await frame()).locator("h1").innerText()) === "Next", "that it opens by itself");
    const source = (await d.api("GET", "/workspaces/" + ws)).data.sources[0];
    assert.equal(source.url, `http://localhost:${port}/next`);
  } finally {
    await h.close();
  }
});

test("in an ordinary browser window as well", async () => {
  const ws = (
    await d.api("POST", "/workspaces", {
      name: "Plain",
      sources: [{ id: "s", kind: "site", title: "x", url: `http://localhost:${port}/` }],
    })
  ).data.id;
  const a = await openApp(d);
  try {
    await a.go("/w/" + ws);
    const inside = a.page.frameLocator("iframe").first();
    await inside.locator("h1", { hasText: "It works" }).waitFor({ timeout: 8000 * patience });
    await inside.locator("li", { hasText: "data" }).waitFor({ timeout: 8000 * patience });
  } finally {
    await a.browser.close();
  }
});
