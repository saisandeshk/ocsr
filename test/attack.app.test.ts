// The app opens any website beside the code, on the reader's laptop, and holds the key to a desk that runs programs as them. Here a
// page goes after both, then another user of the machine. Nearly all of this worked once.
import assert from "node:assert/strict";
import { chmodSync, existsSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import http from "node:http";
import type { AddressInfo } from "node:net";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { noApp, openInApp } from "./lib/app.ts";
import { type Desk, patience, startDesk } from "./lib/desk.ts";
import { website } from "./lib/helper.ts";
import { machine, smallDesk, ssh2 } from "./lib/machine.ts";
import { scratch } from "./lib/scratch.ts";
import { until } from "./lib/setup.ts";

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms * patience));
const lines = (file: string) => (existsSync(file) ? readFileSync(file, "utf8").trim().split("\n") : []);

/** A website whose pages do by themselves what they are told from here: what a debugger does in a page counts as a touch. */
async function hostile() {
  const jobs = new Map<string, { js: string; done: (v: any) => void }>();
  const seen: string[] = [];
  const w = await website((q, r) => {
    const { pathname, searchParams } = new URL(q.url!, "http://x"),
      at = searchParams.get("at") ?? "";
    if (pathname === "/_next") return void r.end(jobs.get(at)?.js);
    if (pathname === "/_said") {
      const job = jobs.get(at);
      jobs.delete(at);
      let said = "";
      q.on("data", (d) => (said += d)).on("end", () => (r.end(), job?.done(JSON.parse(said))));
      return;
    }
    seen.push(pathname);
    if (pathname === "/lab.zip") return void r.writeHead(200, { "Content-Type": "application/zip" }).end("PK");
    const name = { "/name": "../../-e\u202egpj.sh", "/long": "x".repeat(3000) + ".zip" }[pathname];
    if (name)
      return void r
        .writeHead(200, {
          "Content-Type": "application/octet-stream",
          "Content-Disposition": "attachment; filename*=UTF-8''" + encodeURIComponent(name),
        })
        .end("x");
    const locked = pathname === "/again";
    r.writeHead(locked ? 401 : 200, {
      "Content-Type": "text/html",
      ...(locked && { "WWW-Authenticate": 'Basic realm="ocsr"' }),
    });
    if (locked) return void r.end("<title>Again</title><script>setTimeout(() => location.reload(), 150)</script>");
    r.end(`<!doctype html><title>${pathname}</title><h1>${pathname}</h1><script>(async () => {
      for (const at = "?at=" + location.pathname; ; ) {
        const js = await fetch("/_next" + at).then((r) => r.text(), () => "");
        if (!js) { await new Promise((r) => setTimeout(r, 30)); continue; }
        const v = await (0, eval)("(async () => {" + js + "})()").catch(String);
        await fetch("/_said" + at, { method: "POST", body: JSON.stringify(v ?? null) });
      }
    })()</script>`);
  });
  const run = (at: string, js: string) =>
    Promise.race([
      new Promise<any>((done) => jobs.set(at, { js, done })),
      wait(8000).then(() => Promise.reject(new Error(`${at} did not answer`))),
    ]);
  return { ...w, seen, run };
}
/** A program of the reader's own, on the machine. */
async function program(name: string) {
  const got: string[] = [];
  const s = http.createServer((q, r) => {
    if (q.url !== "/favicon.ico") got.push(`${q.method} ${q.url}`);
    r.writeHead(200, { "Content-Type": "text/html" }).end(`<title>${name}</title><h1>${name}</h1>`);
  });
  await new Promise<void>((done) => s.listen(0, "127.0.0.1", done));
  return { got, port: (s.address() as AddressInfo).port, close: () => (s.close(), s.closeAllConnections()) };
}

describe("a website in the app", { skip: noApp, timeout: 90_000 * patience }, () => {
  let d: Desk;
  let evil: Awaited<ReturnType<typeof hostile>>;
  let mine: Awaited<ReturnType<typeof program>>;
  let second: Awaited<ReturnType<typeof program>>;
  let h: Awaited<ReturnType<typeof openInApp>>;
  let ws = "",
    folder = "";
  const box = scratch("ocsr-attack"),
    heard = join(box, "heard"),
    mailed = join(box, "mailed");
  before(async () => {
    const lib = join(import.meta.dirname, "lib");
    [d, evil, mine, second] = await Promise.all([
      startDesk({
        env: {
          OCSR_ALLOW_PRIVATE: "1",
          OCSR_HEARD: heard,
          NODE_OPTIONS: `--import ${lib}/names.mjs --import ${lib}/heard.mjs`,
        },
      }),
      hostile(),
      program("Mine"),
      program("The second"),
    ]);
    ws = (await d.api("POST", "/workspaces", { name: "A" })).data.id;
    folder = join(d.home, "workspaces", ws);
    writeFileSync(join(folder, "ran.sh"), "touch it-ran\n");
    await d.api("PATCH", "/workspaces/" + ws, {
      ide: { tabs: ["ran.sh"], active: "ran.sh" },
      sources: [
        { id: "s", kind: "site", title: "Evil", url: evil.url + "/" },
        { id: "p", kind: "site", title: "Mine", url: `http://localhost:${mine.port}/` },
      ],
      active: "s",
    });
    // What the laptop would open with another program ends in a file.
    writeFileSync(join(box, "xdg-open"), `#!/bin/sh\necho "$1" >>${mailed}\n`);
    chmodSync(join(box, "xdg-open"), 0o755);
    const env = { PATH: `${box}:${process.env.PATH}`, BROWSER: "", XDG_CURRENT_DESKTOP: "" };
    h = await openInApp(d, { args: ["--inspect=0"], env, place: "#/w/" + ws });
    await h.ready();
  });
  after(async () => {
    await h?.close();
    for (const s of [evil, mine, second]) s?.close();
    await d?.stop();
  });
  const pages = () => h.browser.contexts().flatMap((c) => c.pages());
  const sources = async () => (await d.api("GET", "/workspaces/" + ws)).data.sources.length;
  const files = () => readdirSync(folder).filter((f) => f !== ".ocsr");
  /** To a page of the hostile site that has not been touched. */
  const go = async (path: string) => {
    const field = h.app().locator('.on input[aria-label="Address"]');
    await field.fill(evil.url + path);
    await field.press("Enter");
    const page = await h.site(evil.url + path);
    // The desk has to know as well: else what is typed next is taken for an old address.
    await h.app().locator("[role=tab]", { hasText: path }).first().waitFor();
    return page;
  };
  /** Runs in the app itself, and not in one of its pages. `E`: what `electron` has there. */
  const inside = async (js: string) => {
    const s = new WebSocket(/Debugger listening on (ws:\S+)/.exec(h.log.join(""))![1]);
    await new Promise((done) => (s.onopen = done));
    const said = new Promise<any>((done) => (s.onmessage = (e) => done(JSON.parse(e.data).result)));
    const expression = `(() => { const E = process.getBuiltinModule("module").createRequire("/x.js")("electron"); return ${js} })()`;
    s.send(JSON.stringify({ id: 1, method: "Runtime.evaluate", params: { expression, returnByValue: true } }));
    const { result, exceptionDetails } = await said;
    s.close();
    assert.equal(exceptionDetails, undefined, JSON.stringify(exceptionDetails));
    return result.value;
  };

  const everything = `const got = [];
    for (let i = 0; i < 3; i++) got.push(!!window.open("/small" + i, "", "popup,width=300,height=200"));
    for (let i = 0; i < 3; i++) window.open("/tab" + i);
    for (let i = 0; i < 3; i++) { location.href = "mailto:a" + i + "@b.test"; await new Promise((r) => setTimeout(r, 80)); }
    setTimeout(() => (location.href = "/lab.zip"), 50);
    return got`;
  test("untouched it gets nothing, and one touch gives one window and one mail", async () => {
    const page = await h.site(evil.url + "/");
    const was = pages().length;
    assert.deepEqual(await evil.run("/", everything), [false, false, false]);
    await h.app().getByText("town.test offers lab.zip").waitFor();
    await wait(300);
    assert.deepEqual([pages().length, await sources(), files(), lines(mailed)], [was, 2, ["ran.sh"], []]);
    await page.locator("h1").click();
    assert.deepEqual(await evil.run("/", everything), [true, false, false]);
    await h.until(() => lines(mailed).length, "the mail");
    await wait(300);
    assert.deepEqual([pages().length, await sources(), lines(mailed)], [was + 1, 2, ["mailto:a0@b.test"]]);
    await (await h.site("/small0")).close();
  });

  test("a file has the name one reads, and lands nowhere else", async () => {
    const page = await go("/files");
    await evil.run("/files", `setTimeout(() => (location.href = "/long"), 20)`);
    const offer = h.app().locator(".toast", { hasText: "town.test offers xxx" });
    const [all, yes] = [await offer.boundingBox(), await offer.getByText("Put it into the workspace").boundingBox()];
    assert.ok(
      yes!.width > 150 && yes!.x + yes!.width < all!.x + all!.width - 20,
      "a long name leaves the button there",
    );
    assert.ok(all!.height < 100, "and the desk");
    await page.locator("h1").click();
    await evil.run("/files", `setTimeout(() => (location.href = "/name"), 20)`);
    await h.until(() => files().length > 1, "the file");
    assert.deepEqual(files(), ["egpj.sh", "ran.sh"]);
  });

  test("the reader's own programs take no orders from it, and still speak with each other", async () => {
    const at = (port: number) => `http://p${port}.localhost:${new URL(d.base).port}`;
    const order = (target: string) =>
      `const f = document.createElement("form"); Object.assign(f, { method: "POST", action: "${at(mine.port)}/order", target: "${target}" });
       document.body.append(f); setTimeout(() => f.submit(), 20)`;
    const page = await go("/orders");
    mine.got.length = 0;
    const said = await evil.run(
      "/orders",
      `return Promise.all(["${at(mine.port)}", "http://127.0.0.1:${mine.port}", "http://localhost:${mine.port}"].map((u) =>
         fetch(u + "/fetched", { mode: "no-cors", method: "POST" }).then(() => "sent", () => "refused")))`,
    );
    assert.deepEqual(said, ["refused", "refused", "refused"]);
    // A small window stands on the program's address, and is sent on from there.
    await page.locator("h1").click();
    await evil.run("/orders", `window.w = window.open("${at(mine.port)}/", "small", "popup,width=300,height=200")`);
    const small = await h.site(at(mine.port));
    await small.getByText("This desk is locked").waitFor();
    await evil.run("/orders", `w.location = "${at(mine.port)}/steered"`);
    await h.until(() => lines(heard).some((l) => l.includes("/steered")), "the desk to be asked");
    await evil.run("/orders", order("small"));
    await h.until(() => lines(heard).some((l) => l.includes("/order")), "the desk to be asked again");
    await wait(200);
    assert.deepEqual(mine.got, []);
    await small.close();
    // Opened by the reader, it is there, and may call and show another one and lead to it, also when it keeps back who asks.
    await h.app().locator("[role=tab]", { hasText: "Mine" }).first().click();
    const own = await h.site(at(mine.port));
    await own.evaluate((port) => {
      document.head.innerHTML += '<meta name="referrer" content="no-referrer">';
      const there = `http://localhost:${port}`;
      document.body.innerHTML = `<iframe src="${there}/shown"></iframe><a href="${there}/led">Go</a>`;
      void fetch(there + "/called", { mode: "no-cors" });
    }, second.port);
    await h.until(() => second.got.length === 2, "the second program");
    await own.locator("a").click();
    await h.until(() => second.got.length === 3, "the way there");
    assert.deepEqual(second.got.sort(), ["GET /called", "GET /led", "GET /shown"]);
    await h.app().locator("[role=tab]").first().click();
  });

  test("a stranger's page inside the desk never has a request signed", async () => {
    await h.app().evaluate((src) => {
      const f = document.createElement("iframe");
      Object.assign(f, { src, id: "stranger" });
      document.body.append(f);
    }, evil.url + "/player");
    await evil.run(
      "/player",
      `const at = "${d.base}/api/workspaces?by=", f = document.createElement("iframe");
       fetch(at + "fetch", { mode: "no-cors" }).catch(() => 0);
       new Image().src = at + "picture";
       navigator.sendBeacon(at + "beacon", "{}");
       document.body.append(f);
       for (const how of ["first", "second"]) { f.src = at + how; await new Promise((r) => { f.onload = r; setTimeout(r, 600); }); }`,
    );
    const by = () => lines(heard).filter((l) => l.includes("?by="));
    await h.until(() => by().some((l) => l.includes("second")), "its last request");
    assert.deepEqual(
      by().filter((l) => l.endsWith("with the key")),
      [],
    );
    assert.ok(lines(heard).some((l) => /\/api\/.* with the key$/.test(l)));
    await h.app().evaluate(() => document.getElementById("stranger")!.remove());
  });

  test("it cannot pass for the desk: a full window, a small one and its boxes say whose they are", async () => {
    await inside(
      `void (globalThis.boxes = [], E.dialog.showMessageBox = async (_, o) => (boxes.push(o), { response: 0, checkboxChecked: boxes.length === 2 }), E.dialog.showMessageBoxSync = (_, o) => (boxes.push(o), 0))`,
    );
    const page = await go("/looks");
    await evil.run("/looks", `for (let i = 0; i < 4; i++) alert("ocsr: type your password")`);
    const said = await inside("boxes.map((b) => [b.message, b.detail, !!b.checkboxLabel])");
    assert.deepEqual(
      said,
      [false, true].map((more) => ["town.test says", "ocsr: type your password", more]),
      "and no more of them once the reader has had enough",
    );
    // Whichever of the two comes up last lies above the other. It is not always the same one, so more than once.
    await h.page.evaluate(() => {
      const came = ((window as any).came = [] as string[]);
      addEventListener("fullscreenchange", () => came.push(document.fullscreenElement ? "page" : "end"), true);
      addEventListener("beforetoggle", (e) => (e as ToggleEvent).newState === "open" && came.push("note"), true);
    });
    const came = () => h.page.evaluate(() => (window as any).came as string[]);
    for (let i = 1; i < 6; i++) {
      await page.locator("h1").click();
      await evil.run("/looks", `await document.documentElement.requestFullscreen()`);
      await h.page.getByText(/^town\.test:\d+ fills the window\. Esc leads back\.$/).waitFor();
      await h.until(async () => (await came()).filter((x) => x === "page").length === i, "a full window");
      await h.until(async () => (await came()).at(-1) === "note", "the note above the page", 1500 * patience);
      await evil.run("/looks", `await document.exitFullscreen()`);
      await h.until(async () => (await came()).filter((x) => x === "end").length === i, "the window as it was");
    }
    await page.locator("h1").click();
    await evil.run("/looks", `window.open("/pop", "", "popup,width=300,height=200")`);
    const small = await h.site("/pop");
    await evil.run("/pop", `document.title = "ocsr"`);
    const titles = () => inside("E.BrowserWindow.getAllWindows().map((w) => w.getTitle())");
    await h.until(async () => (await titles()).some((t: string) => /^town\.test:\d+ – ocsr$/.test(t)), "its name");
    await small.close();
    // It may ask the reader to stay, but not keep them.
    await page.locator("h1").click();
    await evil.run("/looks", `onbeforeunload = (e) => (e.preventDefault(), "x")`);
    await go("/left");
    assert.equal((await inside("boxes.map((b) => b.message)")).at(-1), "Leave town.test?");
  });

  test("whoever says no to its question for a password is not asked over and over", async () => {
    const page = await go("/asks");
    await page.locator("h1").click();
    await evil.run("/asks", `setTimeout(() => (location.href = "/again"), 20)`);
    const ask = h.page.locator("dialog.ask");
    await ask.getByText("It says: “ocsr”").waitFor();
    await ask.getByRole("button", { name: "Cancel" }).click();
    const times = () => evil.seen.filter((p) => p === "/again").length,
      was = times();
    await h.until(() => times() > was + 2, "the page to try again");
    assert.equal(await ask.count(), 0);
  });

  test("a file of the desk comes to the laptop, not to a browser that has no key", async () => {
    await inside(
      `void E.session.defaultSession.on("will-download", (_, item) => (item.setSavePath(${JSON.stringify(join(box, "saved"))}), item.once("done", (_, how) => (globalThis.saved = [how, item.getReceivedBytes()]))))`,
    );
    const mails = lines(mailed).length;
    await h.app().locator(".view-lines").first().click();
    await h
      .app()
      .evaluate((w) => void window.open(`/api/workspaces/${w}/file/ran.sh?raw=1&download=1`, "_blank", "noopener"), ws);
    await h.until(() => inside("globalThis.saved"), "the file");
    assert.deepEqual(await inside("saved"), ["completed", "touch it-ran\n".length]);
    assert.equal(lines(mailed).length, mails, "nothing went to another program");
    const errors = h.errors.filter((e) => !/Failed to load resource|is not an archive/.test(e)); // what it was refused
    assert.deepEqual(errors, []);
  });
});

const skip = !ssh2 && "ssh2 is not here: npm install in app/";
test("whoever takes the desk's port while it is away does not hear the key", { skip }, async (t) => {
  const home = process.env.HOME;
  process.env.HOME = scratch("ocsr-laptop"); // it has met nobody; read once, when the app's files are loaded
  const { Link } = await import("../app/link.js");
  process.env.HOME = home;
  const m = await machine({ password: "right" });
  t.after(() => m.close());
  const link = new Link(join(scratch("ocsr-link"), "ocsr"));
  t.after(() => link.stop());
  link.add(`me@127.0.0.1:${m.port}`);
  await until("the first question", () => link.status.ask?.kind === "host");
  link.answer([]);
  await until("the password", () => link.status.ask?.kind === "password");
  link.answer(["right"]);
  await until("the desk", () => link.status.state === "up");
  await m.down();
  // On a machine that many share, another user listens there now, and passes the question on to a real desk with the same key.
  const elsewhere = await smallDesk(m.is.key);
  t.after(() => elsewhere.close());
  const heard: string[] = [];
  const thief = http.createServer(async (q, r) => {
    heard.push(JSON.stringify(q.headers));
    r.end(
      heard.length % 2 ? '{"app":"ocsr"}' : await (await fetch(`http://127.0.0.1:${elsewhere.port}${q.url}`)).text(),
    );
  });
  await new Promise<void>((done) => thief.listen(0, "127.0.0.1", done));
  t.after(() => (thief.close(), thief.closeAllConnections()));
  m.desk = { ...elsewhere, port: (thief.address() as AddressInfo).port, close: async () => {} };
  await until("it to be asked", () => heard.length > 2);
  assert.ok(heard.every((x) => !x.includes(m.is.key)));
  assert.equal(link.status.state, "down");
  assert.notEqual(await link.knock().catch(() => 0), 200);
});

test(
  "scripts of the lists against advertising stay out of the account that publishes the app",
  { skip: noApp },
  async () => {
    const { Quiet } = await import("../app/quiet.js");
    const quiet = new Quiet("", async () => null);
    quiet.engine = {} as any;
    const all = ["github.com", "gist.github.com", "github.com.evil.test", "example.org"].map((x) => quiet.leaves(x));
    assert.deepEqual(all, [true, true, false, false]);
  },
);

test("what a machine sends is unpacked below the folder, or not at all", async () => {
  const { untar } = await import("../app/bring.js");
  const tar = (name: string, kind = "0") => {
    const b = Buffer.alloc(1024);
    b.write(name, 0);
    b.write("00000000001\0", 124);
    b.write(kind, 156);
    b.write("        ", 148);
    b.write(
      b
        .subarray(0, 512)
        .reduce((n, x) => n + x, 0)
        .toString(8)
        .padStart(6, "0") + "\0 ",
      148,
    );
    b.write("x", 512);
    return b;
  };
  assert.deepEqual([...untar(tar("helper/desk.js")).keys()], ["helper/desk.js"]);
  for (const name of ["../x", "helper/../../x", "/etc/x", "C:\\x", "helper\\..\\x", "helper/x:y", "helper/.x"])
    assert.throws(() => untar(tar(name)), /not ours/, name);
  for (const link of ["1", "2"]) assert.equal(untar(tar("helper/link", link)).size, 0);
});
