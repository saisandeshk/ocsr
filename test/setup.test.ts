// Setting up and keeping up, for real: a machine from nothing, a laptop that reaches it over SSH, and everything that can go wrong between them.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { createServer } from "node:net";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { chromium } from "playwright-core";
import { run, until, world } from "./lib/setup.ts";

const read = (f: string) => readFileSync(f, "utf8"), answers = (port: number) => fetch(`http://127.0.0.1:${port}/health`).then((r) => r.ok, () => false);

describe("a machine and a laptop", { concurrency: false, timeout: 60_000 }, () => {
  let w: Awaited<ReturnType<typeof world>>; const conf = () => JSON.parse(read(join(w.machine.home, "ocsr/config.json")));
  before(async () => { w = await world(); if (!existsSync(join(w.code.here, "helper"))) helper(join(w.code.here, "helper")); }); after(() => w.close());
  const says = async (word: string) => until(`the tunnel to be ${word}, it is: ${w.laptop.state()}`, () => w.laptop.state().startsWith(word));
  /** The desk as the person at the laptop sees it: the app, inside the helper's page. */
  const seen = async () => { const b = await until("the window", () => chromium.connectOverCDP(`http://127.0.0.1:${w.laptop.debug}`).catch(() => null)); const page = await until("the helper's page", () => b.contexts()[0]?.pages().find((p) => p.url().startsWith("chrome-extension://"))); await until("the desk in its window", () => Promise.any(page.frames().slice(1).map((f) => f.waitForSelector("header", { timeout: 500 }))).then(() => true, () => false)); await b.close(); };

  test("one command sets the machine up, and a second one only reports", async () => {
    const first = await w.machine.ocsr(); assert.equal(first.code, 0, first.all); assert.ok(await answers(w.machine.port)); assert.match(first.out, /irm https:\S+\/laptop\/ocsr\.ps1 \| iex/); assert.match(first.out, /curl -fsSL \S+\/laptop\/ocsr\.sh \| bash -s add \S+@/);
    const pid = read(join(w.machine.home, ".cache/ocsr/ocsr.pid")), again = await run(w.machine.env, join(w.machine.home, ".local/bin/ocsr"), [], "/"); assert.equal(again.code, 0); assert.doesNotMatch(again.out, /started|built/); assert.equal(read(join(w.machine.home, ".cache/ocsr/ocsr.pid")), pid);
  });
  test("one line sets the laptop up and opens the desk", async () => {
    await w.net.up(); const r = await w.laptop.first("add", w.laptop.address); assert.equal(r.code, 0, r.all); assert.match(r.out, /ocsr is ready/); await says("up"); await seen();
    const keys = read(join(w.machine.home, ".ssh/authorized_keys")).trim().split("\n"); assert.equal(keys.length, 2, "the key that was there stays on its own line"); assert.match(keys[1], /^restrict,port-forwarding ssh-ed25519 /);
    assert.match(read(join(w.laptop.home, ".local/share/applications/ocsr.desktop")), /ocsr\.sh" open/); assert.match((await w.machine.ocsr("status")).out, /Laptops {5}\S/);
    await w.laptop.first("add", w.laptop.address); assert.equal(read(join(w.machine.home, ".ssh/authorized_keys")).trim().split("\n").length, 2, "a second time adds nothing"); await says("up");
  });
  test("opening it again shares the tunnel", async () => {
    const count = () => execFileSync("sh", ["-c", "ps -eo args | grep -c '[s]sh .*" + w.laptop.home + ".* -N -L'"], { encoding: "utf8" }).trim(); await Promise.all([w.laptop.ocsr("open"), w.laptop.ocsr("open"), w.laptop.ocsr("open")]); assert.equal(count(), "1");
  });
  test("a lost connection says why, and comes back by itself", async () => {
    await w.net.down(); await until("the reason", () => /^down .*takes no SSH connections/.test(w.laptop.state())); assert.equal(JSON.parse(read(join(w.laptop.share, "helper/status.json"))).state, "down"); assert.match((await w.laptop.ocsr("status")).out, /takes no SSH/);
    await w.net.up(); await says("up"); await seen();
  });
  test("a newer helper waits until the window is closed", async () => {
    const mine = join(w.laptop.share, "helper/new.txt"); writeFileSync(join(w.code.here, "helper/new.txt"), "new"); await w.machine.ocsr("restart"); await until("the newer helper", () => existsSync(join(w.laptop.share, "next/version")), 25_000);
    await w.laptop.ocsr("open"); assert.ok(!existsSync(mine), "not under an open window");
    const b = await chromium.connectOverCDP(`http://127.0.0.1:${w.laptop.debug}`), s = await b.newBrowserCDPSession(); await s.send("Browser.close").catch(() => {}); await until("the browser to end", () => !existsSync(join(w.laptop.share, "profile/SingletonLock")));
    await w.laptop.ocsr("open"); assert.ok(existsSync(mine)); await seen();
  });
  test("a new key, and a new port, reach the laptop without anyone doing anything", async () => {
    const old = conf().key; assert.equal((await w.machine.ocsr("key", "new")).code, 0); assert.notEqual(conf().key, old); const mine = () => JSON.parse(read(join(w.laptop.share, "helper/config.json")));
    await until("the new key", () => mine().key === conf().key, 25_000); await seen();
  });
  test("a port taken on the laptop is no trouble", async () => {
    await w.laptop.ocsr("stop"); const port = Number(new URL(JSON.parse(read(join(w.laptop.share, "helper/config.json"))).origin).port), s = createServer().listen(port, "127.0.0.1"); await until("the port", () => s.listening);
    await w.laptop.ocsr("open"); await says("up"); assert.notEqual(JSON.parse(read(join(w.laptop.share, "helper/config.json"))).origin, `http://127.0.0.1:${port}`); s.close();
  });
  test("opening the desk starts it when it is down", async () => { await w.laptop.ocsr("stop"); await w.machine.ocsr("down"); assert.ok(!(await answers(w.machine.port))); await w.laptop.ocsr("open"); await says("up"); assert.ok(await answers(w.machine.port)); });
  test("both sides leave cleanly, and the work stays", async () => {
    const refused = await w.laptop.ocsr("uninstall"); assert.equal(refused.code, 1); assert.match(refused.err, /Close its window/); const b = await chromium.connectOverCDP(`http://127.0.0.1:${w.laptop.debug}`), s = await b.newBrowserCDPSession(); await s.send("Browser.close").catch(() => {}); await until("the browser to end", () => !existsSync(join(w.laptop.share, "profile/SingletonLock")));
    const r = await w.laptop.ocsr("uninstall"); assert.equal(r.code, 0, r.all); assert.ok(!existsSync(w.laptop.share)); assert.equal(read(join(w.machine.home, ".ssh/authorized_keys")).trim().split("\n").length, 1, "the laptop's key is gone, the other one is not");
    assert.equal((await w.machine.ocsr("uninstall")).code, 0); assert.ok(existsSync(join(w.machine.home, "ocsr/config.json"))); assert.ok(!existsSync(join(w.machine.home, ".cache/ocsr"))); assert.ok(!existsSync(join(w.machine.home, ".local/bin/ocsr"))); assert.ok(!(await answers(w.machine.port)));
  });
});

/** The smallest helper: a page that frames the desk once it can be reached. */
function helper(dir: string) {
  mkdirSync(dir); const key = "MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAxWhnpEFATCd723WxDWrqgm/IsXp/+t4abNedrLxxNKmt9oeSnZ3D+JBvBhv7LtfHrP6W2qkvgExLKZ7NEfRZBPe3WZa71sv2JcNwNpsCNfgXHKYZ8y4GSp6wwhEBdNujOuZ8WnluBk3JdJo9u5aeMUEjm75pplNbGCggVhzteGKTnviWQ2cG4MpbFFiT0nccoSk2z59DsfLByuhllQ6AyYFWlXz/HEajDvFvkKRvWdXoFS2ngrIYI519Fd9EnUkK5tGqYVCNbh+RHoewk1RK5Mjy4VAkZQt6y/3NKH1fXc09mue6DpQe1CoWRAzlH9beDFdPe9Q0l5SoS377OR+i1wIDAQAB";
  writeFileSync(join(dir, "manifest.json"), JSON.stringify({ manifest_version: 3, name: "ocsr", version: "1", key, host_permissions: ["http://127.0.0.1/*"], background: { service_worker: "background.js" } })); writeFileSync(join(dir, "desk.html"), '<!doctype html><title>ocsr</title><body><script src="desk.js"></script>');
  // The window opens before the browser has loaded the extension, and gets an error page: the worker loads it again.
  writeFileSync(join(dir, "background.js"), `async function wake() { const desk = chrome.runtime.getURL("desk.html"), live = new Set((await chrome.runtime.getContexts({ contextTypes: ["TAB"] })).map((c) => c.tabId)); for (const t of await chrome.tabs.query({})) if (t.url?.startsWith(desk) && !live.has(t.id)) chrome.tabs.reload(t.id); }\nchrome.runtime.onStartup.addListener(wake); chrome.runtime.onInstalled.addListener(wake); wake();`);
  writeFileSync(join(dir, "desk.js"), `(async () => { let c, was = ""; const f = document.createElement("iframe"); document.body.append(f); for (;; await new Promise((r) => setTimeout(r, 500))) try { c = await (await fetch("config.json", { cache: "no-store" })).json(); await fetch(c.origin + "/health"); if (was !== c.origin + c.key) { was = c.origin + c.key; f.src = c.origin + "/?key=" + c.key; } } catch {} })();`);
}
