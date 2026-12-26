// Setting up and keeping up, for real: a machine from nothing, a laptop that reaches it over SSH, and everything that can go wrong between them.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync, readlinkSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { chromium, type FrameLocator, type Page } from "playwright-core";
import { root } from "./lib/desk.ts";
import { patience, run, until, world } from "./lib/setup.ts";

const read = (f: string) => readFileSync(f, "utf8");
const answers = (port: number) =>
  fetch(`http://127.0.0.1:${port}/health`).then(
    (r) => r.ok,
    () => false,
  );

describe(
  "a machine and a laptop",
  {
    concurrency: false,
    timeout: 60_000 * patience,
    skip: !existsSync(join(root, "helper")) && "the helper is not here",
  },
  () => {
    let w: Awaited<ReturnType<typeof world>>;
    const conf = () => JSON.parse(read(join(w.machine.home, "ocsr/config.json")));
    before(async () => {
      w = await world();
    });
    after(() => w.close());
    const says = async (word: string) =>
      until(`the tunnel to be ${word}, it is: ${w.laptop.state()}`, () => w.laptop.state().startsWith(word));
    /** The app as the person at the laptop has it: inside the helper's page, which may put in a new frame at any time. */
    const inApp = async (f: (app: FrameLocator, page: Page) => Promise<unknown>) => {
      // On a slow machine the window opens before its page is there, and shows it a moment later. Whoever was connected before
      // that still sees the old one, so each look has a connection of its own.
      let b: Awaited<ReturnType<typeof chromium.connectOverCDP>> | null = null;
      try {
        const page = await until("the helper's page", async () => {
          await b?.close();
          b = await chromium.connectOverCDP(`http://127.0.0.1:${w.laptop.debug}`).catch(() => null);
          return b
            ?.contexts()[0]
            ?.pages()
            .find((p) => p.url().startsWith("chrome-extension://"));
        });
        await f(page.frameLocator("iframe#app"), page);
      } finally {
        await b?.close();
      }
    };
    const seen = () =>
      until("the desk in the window", () =>
        inApp((app) => app.locator("header").first().waitFor({ timeout: 4_000 })).then(
          () => true,
          () => false,
        ),
      );
    /** Closes the desk's window, and with it the browser. */
    const quit = async () => {
      const b = await chromium.connectOverCDP(`http://127.0.0.1:${w.laptop.debug}`);
      const s = await b.newBrowserCDPSession();
      await s.send("Browser.close").catch(() => {});
      await until("the browser to end", () => {
        try {
          return !readlinkSync(join(w.laptop.share, "profile/SingletonLock"));
        } catch {
          return true;
        }
      });
    };

    test("one command sets the machine up, and a second one only reports", async () => {
      const first = await w.machine.ocsr();
      assert.equal(first.code, 0, first.all);
      assert.ok(await answers(w.machine.port));
      assert.match(first.out, /irm https:\S+\/laptop\/ocsr\.ps1 \| iex/);
      assert.match(first.out, /curl -fsSL \S+\/laptop\/ocsr\.sh \| bash -s add \S+@/);
      const pid = read(join(w.machine.home, ".cache/ocsr/ocsr.pid"));
      const again = await run(w.machine.env, join(w.machine.home, ".local/bin/ocsr"), [], "/");
      assert.equal(again.code, 0);
      assert.doesNotMatch(again.out, /started|built/);
      assert.equal(read(join(w.machine.home, ".cache/ocsr/ocsr.pid")), pid);
    });
    test("one line sets the laptop up and opens the desk", async () => {
      await w.net.up();
      const r = await w.laptop.first("add", w.laptop.address);
      assert.equal(r.code, 0, r.all);
      assert.match(r.out, /ocsr is ready/);
      await says("up");
      await seen();
      const keys = read(join(w.machine.home, ".ssh/authorized_keys")).trim().split("\n");
      assert.equal(keys.length, 2, "the key that was there stays on its own line");
      assert.match(keys[1], /^restrict,port-forwarding ssh-ed25519 /);
      assert.match(read(join(w.laptop.home, ".local/share/applications/ocsr.desktop")), /ocsr\.sh" open/);
      assert.match((await w.machine.ocsr("status")).out, /Laptops +\S/);
      await w.laptop.first("add", w.laptop.address);
      assert.equal(
        read(join(w.machine.home, ".ssh/authorized_keys")).trim().split("\n").length,
        2,
        "a second time adds nothing",
      );
      await says("up");
    });
    test("opening it again shares the tunnel", async () => {
      const count = () =>
        execFileSync("sh", ["-c", "ps -eo args | grep -c '[s]sh .*" + w.laptop.home + ".* -N -L'"], {
          encoding: "utf8",
        }).trim();
      await Promise.all([w.laptop.ocsr("open"), w.laptop.ocsr("open"), w.laptop.ocsr("open")]);
      assert.equal(count(), "1");
    });
    test("a lost connection says why, and comes back by itself", async () => {
      await w.net.down();
      await until("the reason", () => /^down .*takes no SSH connections/.test(w.laptop.state()));
      assert.equal(JSON.parse(read(join(w.laptop.share, "helper/status.json"))).state, "down");
      assert.match((await w.laptop.ocsr("status")).out, /takes no SSH/);
      await w.net.up();
      await says("up");
      await seen();
    });
    test("a newer helper waits until the window is closed", async () => {
      const mine = join(w.laptop.share, "helper/new.txt");
      writeFileSync(join(w.code.here, "helper/new.txt"), "new");
      const page = join(w.code.here, "helper/desk.js");
      writeFileSync(page, read(page) + '\ndocument.documentElement.dataset.newer = "yes";\n');
      await w.machine.ocsr("restart");
      await until("the newer helper", () => existsSync(join(w.laptop.share, "next/version")), 25_000);
      await w.laptop.ocsr("open");
      assert.ok(!existsSync(mine), "not under an open window");
      await quit();
      await w.laptop.ocsr("open");
      assert.ok(existsSync(mine));
      await seen();
      await inApp(async (_, page) =>
        assert.equal(await page.evaluate(() => document.documentElement.dataset.newer), "yes"),
      );
      w.code.git(w.code.here, "checkout", "-q", "helper/desk.js");
    });
    test("the app updates the desk, and the window comes back by itself", async () => {
      w.code.publish("A better desk", { "server/better.ts": "export {};\n" });
      await inApp(async (app) => {
        const button = (name: string) => app.getByRole("button", { name, exact: true });
        await button("Settings").click();
        await button("This desk").click();
        await app.getByText(/the newest there is|since then/).waitFor();
        if (!(await button("Update").count())) await button("Look again").first().click();
        await app.getByText("A better desk").waitFor();
        await button("Update").last().click();
        await app
          .locator(".toast", { hasText: "Updated" })
          .waitFor({ timeout: 60_000 * patience })
          .catch(async () =>
            assert.fail(
              "The update did not end. " +
                read(join(w.machine.home, ".cache/ocsr/update.log")) +
                (await app.locator("body").innerText()),
            ),
          );
        assert.equal(w.code.git(w.code.here, "log", "-1", "--format=%s"), "A better desk");
        await button("What is new").click();
        await app.getByText("It brought:").waitFor();
        await app.getByText("A better desk").waitFor();
      });
    });
    test("a new key reaches the laptop without anyone doing anything", async () => {
      const old = conf().key;
      const mine = () => JSON.parse(read(join(w.laptop.share, "helper/config.json")));
      assert.equal((await w.machine.ocsr("key", "new")).code, 0);
      assert.notEqual(conf().key, old);
      await until("the new key", () => mine().key === conf().key, 25_000);
      await seen();
    });
    test("both sides leave cleanly, and the work stays", async () => {
      const refused = await w.laptop.ocsr("uninstall");
      assert.equal(refused.code, 1);
      assert.match(refused.err, /Close its window/);
      await quit();
      const r = await w.laptop.ocsr("uninstall");
      assert.equal(r.code, 0, r.all);
      assert.ok(!existsSync(w.laptop.share));
      assert.equal(
        read(join(w.machine.home, ".ssh/authorized_keys")).trim().split("\n").length,
        1,
        "the laptop's key is gone, the other one is not",
      );
      assert.equal((await w.machine.ocsr("uninstall")).code, 0);
      assert.ok(existsSync(join(w.machine.home, "ocsr/config.json")));
      assert.ok(!existsSync(join(w.machine.home, ".cache/ocsr")));
      assert.ok(!existsSync(join(w.machine.home, ".local/bin/ocsr")));
      assert.ok(!(await answers(w.machine.port)));
    });
  },
);
