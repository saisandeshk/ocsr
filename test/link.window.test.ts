// The first screen of the app, where a machine is added, and what the window says while the desk is not here. First with a stand-in
// for the app, then the app itself, from the line that one pastes to the desk.
import assert from "node:assert/strict";
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { chromium, type Browser } from "playwright-core";
import type { Ask, Status } from "../shared/link.ts";
import { noApp, openInApp } from "./lib/app.ts";
import { findBrowser, patience, startDesk } from "./lib/desk.ts";
import { machine, ssh2 } from "./lib/machine.ts";
import { scratch } from "./lib/scratch.ts";
import { free, until, wait } from "./lib/setup.ts";
import { adding, firstScreen } from "./lib/window.ts";

const password = (wrong = ""): Ask => ({
  ...{ kind: "password", title: "Your password on atlas", text: "You need it only this once.", wrong },
  fields: [{ label: "Password", secret: true }],
});
const host: Ask = { kind: "host", title: "Is atlas your machine?", text: "New here.", code: "SHA256:abc", fields: [] };
const at = (a: Parameters<typeof adding>[0], ask?: Ask): Status => ({
  ...{ state: ask ? "asking" : "connecting", name: "atlas", ask },
  add: adding(a),
});

describe("the first screen", { timeout: 60_000 * patience, concurrency: 4 }, () => {
  let b: Browser;
  before(async () => (b = await chromium.launch({ executablePath: findBrowser(), args: ["--no-sandbox"] })));
  after(() => b?.close());

  test("from an address to the desk with nothing but the keyboard", async () => {
    const { page, say, asked, errors } = await firstScreen(b);
    const focus = () => page.evaluate(() => document.activeElement!.id || document.activeElement!.textContent);
    const steps = () => page.locator("ol li").evaluateAll((l) => l.map((x: any) => [x.dataset.is, x.textContent]));
    await page.locator("#to").waitFor();
    assert.equal(await focus(), "to");
    await page.keyboard.type("atlas");
    await page.keyboard.press("Enter");
    assert.deepEqual(await asked(), [["add", "atlas"]]);
    // What is wrong is said beside the field, and what was typed can be typed over.
    const wrong = { code: "address", text: "Put your name in front of it: you@atlas" };
    await say({ state: "none", add: adding({ to: "atlas", called: "", failed: wrong }) });
    assert.equal(await page.locator("#to-note").textContent(), wrong.text);
    assert.equal(await page.locator("#to").getAttribute("aria-invalid"), "true");
    await page.keyboard.type("ada@atlas");
    assert.equal(await page.locator("#to").inputValue(), "ada@atlas");
    await page.keyboard.press("Enter");
    assert.deepEqual(await asked(), [["add", "ada@atlas"]]);

    await say(at({}));
    assert.deepEqual(await steps(), [
      ["now", "Looking for the machine"],
      ["", "Sign in"],
      ["", "Give this laptop a key of its own"],
      ["", "Start the desk"],
    ]);
    const top = await page.locator("ol").boundingBox();
    await say(at({ done: ["found"] }, host));
    assert.equal(await focus(), "Yes, go on");
    assert.match(await page.locator(".pane").innerText(), /SHA256:abc/);
    // An Enter that is held answers one question, not the next as well.
    await page.keyboard.down("Enter");
    await page.keyboard.down("Enter");
    await page.keyboard.up("Enter");
    assert.deepEqual(await asked(), [["answer", []]]);

    await say(at({ done: ["found"] }));
    await say(at({ done: ["found"] }, password()));
    const field = await page.locator("#answer0").boundingBox();
    await page.keyboard.type("one word");
    await page.keyboard.press("Enter");
    await page.keyboard.press("Enter");
    assert.deepEqual(await asked(), [["answer", ["one word"]]], "however often it is pressed");
    await say(at({ done: ["found"] }));
    assert.equal(await page.locator(".pane .go").textContent(), "Signing in");
    assert.deepEqual((await steps())[1], ["now", "Signing in"]);
    await say(at({ done: ["found"] }, password("That password was not accepted.")));
    assert.equal(await page.locator("#note").textContent(), "That password was not accepted.");
    assert.equal(await page.locator("#answer0").inputValue(), "");
    assert.equal(await focus(), "answer0");
    assert.deepEqual(await page.locator("#answer0").boundingBox(), field, "nothing has moved");
    // The same answer twice in a row is a new question all the same.
    await page.keyboard.type("two");
    await page.keyboard.press("Enter");
    await say(at({ done: ["found"] }));
    await say(at({ done: ["found"] }, password("That password was not accepted.")));
    assert.equal(await page.locator(".pane .go").textContent(), "Sign in");
    await page.keyboard.type("three");
    await page.keyboard.press("Enter");
    assert.deepEqual(await asked(), [
      ["answer", ["two"]],
      ["answer", ["three"]],
    ]);

    await say(at({ done: ["found", "in"] }));
    assert.equal(await page.locator(".pane").innerText(), "");
    await say(at({ done: ["found", "in", "key"] }));
    await say(at({ done: ["found", "in", "key", "up"] }));
    assert.deepEqual((await steps()).at(-1), ["done", "The desk is running"]);
    assert.deepEqual(await page.locator("ol").boundingBox(), top);
    // The desk is on its way, and until it is here nothing is taken away.
    await say({ state: "connecting", name: "atlas", to: "ada@atlas" });
    await say({ state: "up", name: "atlas", to: "ada@atlas" });
    assert.ok(await page.locator("ol").isVisible());
    assert.deepEqual(errors, []);
    await page.close();
  });

  test("Esc goes one step back, and the address is still there", async () => {
    const { page, say, asked } = await firstScreen(b, { status: at({ done: ["found"] }, password()) });
    await page.locator("#answer0").waitFor();
    await page.keyboard.press("Escape");
    assert.deepEqual(await asked(), [["answer", null]]);
    await say({ state: "none" });
    assert.equal(await page.locator("#to").inputValue(), "ada@atlas.cs.example.edu");
    await page.keyboard.type("x");
    assert.equal(await page.locator("#to").inputValue(), "x");
    await page.keyboard.press("Escape");
    await page.keyboard.press("Escape");
    assert.ok(await page.locator("#to").isVisible(), "without a machine there is nothing behind it");
    await page.close();
  });

  test("a machine that shows another key needs more than an Enter", async () => {
    const failed = { code: "changed", text: "atlas is not the machine that this laptop knows." };
    const { page, asked } = await firstScreen(b, {
      status: { state: "none", add: adding({ done: ["found"], failed }) },
    });
    await page.locator(".pane .go").waitFor();
    assert.equal(await page.evaluate(() => document.activeElement!.textContent), "Another address");
    await page.locator(".pane .go").click();
    assert.deepEqual(await asked(), [["anew", "ada@atlas.cs.example.edu"]]);
    await page.close();
  });

  test("ocsr is set up there, and one sees what the machine does", async () => {
    const { page, say, asked } = await firstScreen(b, {
      status: at(
        { done: ["found", "in"] },
        { kind: "setup", title: "Set up ocsr on atlas?", text: "It takes a while.", fields: [] },
      ),
    });
    await page.locator(".pane .go").click();
    assert.deepEqual(await asked(), [["answer", []]]);
    await say(at({ done: ["found", "in"], sets: true, said: ["Packages   installed 12 s", "<b>Editor</b>"] }));
    assert.equal(await page.locator("pre").textContent(), "Packages   installed 12 s\n<b>Editor</b>");
    assert.equal(await page.locator("ol [aria-current]").textContent(), "Setting up ocsr there");
    await say(at({ done: ["found", "in", "set"], sets: true }));
    assert.equal(await page.locator("ol li").count(), 5);
    assert.ok(await page.locator("pre").isHidden());
    await page.close();
  });

  test("with a machine that is known, nothing is said for a second, and then why", async () => {
    const to = "ada@atlas.cs.example.edu";
    const { page, say, asked } = await firstScreen(b, {
      status: { state: "connecting", name: "atlas", to },
      machines: [
        { name: "atlas", to, used: true },
        { name: "borealis", to: "ada@borealis", used: false },
      ],
    });
    await wait(400);
    assert.ok(await page.locator("#away").isHidden());
    assert.equal(await page.locator("#connect").count(), 0, "the first screen is not even loaded");
    await page.locator("#away").waitFor();
    assert.match(await page.locator("#away").innerText(), /Opening your desk/);
    const title = await page.locator("#away h1").boundingBox();
    await say({ state: "down", name: "atlas", to, text: "atlas does not answer." });
    assert.match(
      await page.locator("#away").innerText(),
      /not answering\n+atlas does not answer\. Your desk opens by itself/,
    );
    assert.equal((await page.locator("#away h1").boundingBox())!.y, title!.y, "nothing jumps");
    await page.getByRole("button", { name: "Try now" }).click();
    await say({ state: "down", name: "atlas", to, text: "Your desk is not running on atlas.", offer: "start" });
    await page.getByRole("button", { name: "Start it" }).click();
    await say({ state: "down", name: "atlas", to, text: "atlas no longer lets this laptop in.", offer: "again" });
    await page.getByRole("button", { name: "Connect" }).click();
    assert.deepEqual(await asked(), [
      ["retry", true],
      ["retry", true],
      ["retry", true],
    ]);
    // Another one: from before, or new.
    await page.getByRole("button", { name: "Another machine" }).click();
    await page.getByRole("button", { name: /^borealis/ }).waitFor();
    assert.equal(await page.locator("#connect ul li").count(), 1, "not the one that is meant already");
    await page.keyboard.press("Escape");
    assert.ok(await page.locator("#connect").isHidden());
    await page.getByRole("button", { name: "Another machine" }).click();
    await page.getByRole("button", { name: /^borealis/ }).click();
    assert.deepEqual(await asked(), [["use", "borealis"]]);
    await page.close();
  });

  test("an address from a link needs a yes when there is a desk already", async () => {
    const up: Status = { state: "up", name: "atlas", to: "ada@atlas" };
    const { page, say, asked } = await firstScreen(b, {
      status: { ...up, add: adding({ to: "eve@mars", called: "mars", waits: true }) },
    });
    await page.locator(".pane .go").click();
    assert.deepEqual(await asked(), [["add", "eve@mars"]]);
    await page.getByRole("button", { name: "No", exact: true }).click();
    assert.deepEqual(await asked(), [["answer", null]]);
    await say(up);
    assert.ok(await page.locator("#connect").isHidden());
    await page.close();
  });

  test("long names, long reasons and a narrow window", async () => {
    const to = "ada.lovelace@node-0123.gpu.cluster.department.university.example.edu:2222",
      failed = { code: "setup", text: ("ocsr could not be set up on " + "n".repeat(90) + ". ").repeat(4) },
      said = Array.from({ length: 6 }, () => "/a/path/".repeat(30));
    for (const light of [false, true])
      for (const [width, height] of [
        [360, 480],
        [1280, 800],
      ]) {
        const status: Status = {
          state: "none",
          add: adding({ to, called: "n".repeat(63), done: ["found", "in"], sets: true, failed, said }),
        };
        const { page, say } = await firstScreen(b, { status, light, width, height });
        await page.locator(".pane .go").waitFor();
        const wide = () => page.evaluate(() => document.querySelector("#connect")!.scrollWidth - innerWidth);
        assert.ok((await wide()) <= 0);
        await page.locator("pre").scrollIntoViewIfNeeded();
        await say(
          at(
            { to, done: ["found"] },
            { ...password("wrong ".repeat(40)), title: "Your password on " + "n".repeat(63) },
          ),
        );
        assert.ok((await wide()) <= 0);
        await page.close();
      }
  });
});

test(
  "the app, from the line that was pasted to the desk, and the next day",
  { skip: noApp || (!ssh2 && "ssh2 is not here: npm install in app/"), timeout: 90_000 * patience },
  async (t) => {
    const d = await startDesk();
    t.after(() => d.stop());
    const m = await machine({ password: "right" });
    t.after(() => m.close());
    await m.down();
    m.desk = { port: Number(new URL(d.base).port), key: d.key, asked: [], close: async () => {} };
    Object.assign(m.is, { key: d.key, port: m.desk.port });
    m.note();
    const home = scratch("ocsr-laptop"),
      dir = join(home, "ocsr"),
      env = { HOME: home, SSH_AUTH_SOCK: "" };
    mkdirSync(join(home, ".ssh"));
    // The laptop and the machine are one here, so the desk's own port is taken.
    mkdirSync(join(dir, "machines"), { recursive: true });
    writeFileSync(join(dir, "machines/atlas"), `key=${d.key}\nlocal=${await free()}\n`);
    const to = `ada@127.0.0.1:${m.port}`;
    const a = await openInApp(null, { dir, env, words: ["ocsr://add?to=" + to] });
    t.after(() => a.close());
    // With what another program can find in it: a button to go on, and a field for the password.
    await a.page.locator("button.go:visible").click();
    await a.page.locator("input[type=password]:visible").fill("wrong");
    await a.page.keyboard.press("Enter");
    await a.page.getByText("That password was not accepted.").waitFor();
    await a.page.locator("input[type=password]:visible").fill("right");
    await a.page.keyboard.press("Enter");
    await a.ready();
    await a.page.locator("#connect").waitFor({ state: "hidden" });
    assert.deepEqual(
      m.tried.filter((x) => x !== "key"),
      ["password wrong", "password right"],
    );
    assert.match(readFileSync(join(dir, "state"), "utf8"), /^up /);
    assert.equal(
      await a.page.evaluate(() => fetch("fonts/inter.woff2").then((r) => r.headers.get("content-type"))),
      "font/woff2; charset=utf-8",
    );
    // The same line once more changes nothing.
    await a.again("ocsr://add?to=" + to);
    await wait(500);
    assert.ok(await a.page.locator("#connect").isHidden());
    assert.deepEqual(readdirSync(join(dir, "machines")), ["atlas"]);
    // The helper of the machine has come, for the next start.
    await until("the machine's helper", () => existsSync(join(dir, "next/version")));
    await a.again();
    assert.ok(!existsSync(join(dir, "helper")), "and not under the open window");
    assert.deepEqual(a.errors, []);
    await a.close();
    assert.match(readFileSync(join(dir, "state"), "utf8"), /^off/);

    m.tried.length = 0;
    const b = await openInApp(null, { dir, env });
    t.after(() => b.close());
    await b.ready();
    assert.deepEqual(m.tried, ["key"]);
    assert.equal(await b.page.locator("#connect").count(), 0);
    assert.ok(existsSync(join(dir, "helper/connect.js")), "the helper of the machine is in its place");
    // It lost the way while it was open, and finds it again.
    await m.off();
    await wait(1500);
    await m.on();
    await until("the desk", () =>
      b
        .app()
        .evaluate(() => fetch("/health").then((r) => r.ok))
        .catch(() => false),
    );
    // Its desk is stopped meanwhile: what is open stays, and has the reason and a button.
    const { desk } = m;
    m.desk = null;
    m.up = async () => void (m.desk = desk);
    m.live.forEach((s) => s.destroy());
    const start = b.page.frameLocator("#app").getByRole("button", { name: "Start your desk" });
    await start.waitFor();
    assert.ok(await b.page.locator("#away").isHidden());
    await start.click();
    await start.waitFor({ state: "detached" });
    await b.page.frameLocator("#app").getByText("Reconnecting").waitFor({ state: "detached" });
    assert.ok(m.desk, "it was started");
    // The machine forgets the key of this laptop: one signs in again, and what is open is still there.
    await b.app().evaluate(() => ((window as any).mark = 1));
    rmSync(join(m.home, ".ssh/authorized_keys"));
    m.live.forEach((s) => s.destroy());
    await b.page.frameLocator("#app").getByRole("button", { name: "Sign in again" }).click();
    await b.page.locator("input[type=password]:visible").fill("right");
    await b.page.keyboard.press("Enter");
    await b.page.locator("#connect").waitFor({ state: "hidden" });
    assert.equal(await b.app().evaluate(() => (window as any).mark), 1);
    await b.close();
  },
);
