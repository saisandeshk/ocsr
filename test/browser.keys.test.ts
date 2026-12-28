// The desk in a browser under real hands, with the helper and as a plain tab: who has the keyboard, the code or the page beside it.
import assert from "node:assert/strict";
import { spawn, type ChildProcess } from "node:child_process";
import { cpSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { createServer, type Server, type ServerResponse } from "node:http";
import type { AddressInfo } from "node:net";
import { join } from "node:path";
import { after, before, describe, test, type TestContext } from "node:test";
import { HELPER_ORIGIN } from "../shared/helper.ts";
import { display, noApp } from "./lib/app.ts";
import { type Desk, findBrowser, patience, root, startDesk } from "./lib/desk.ts";
import { hands, noHands, windows } from "./lib/hands.ts";
import { scratch } from "./lib/scratch.ts";

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms * patience));
const [words, link, code]: [number, number][] = [
  [200, 230],
  [200, 430],
  [1100, 300],
];
for (const way of ["with the helper", "as a plain tab"])
  describe("the desk in a browser, " + way, { skip: noHands || noScreen(), timeout: 120_000 * patience }, () => {
    let d: Desk;
    let s: Server;
    let boxes: ChildProcess;
    let browser: ChildProcess;
    let on = "";
    let ws = "";
    let knows = false;
    /** Where the page begins on the screen. Browsers have bars of their own, which move everything down. */
    let top = 0;
    /** Which pages have begun, whose field has the keyboard, what was written into it, and those that wait for a word. */
    const begun: string[] = [];
    const ready: string[] = [];
    const heard: Record<string, string> = {};
    let waiting: ServerResponse[] = [];
    const { x, type, click } = hands(() => on);
    const now = () => readFileSync(join(d.home, "workspaces", ws, "a.txt"), "utf8");
    const until = async (f: () => unknown) => {
      for (let n = 0; n < 60 && !f(); n++) await wait(100);
      return f();
    };
    before(async () => {
      s = createServer((q, r) => {
        const { pathname: path, search } = new URL(q.url!, "http://town.test");
        const [, what, ...at] = path.split("/");
        const said = decodeURIComponent(search.slice(1));
        r.setHeader("content-type", "text/html");
        if (what === "word") return void waiting.push(r);
        if (what === "begun") {
          begun.push("/" + at.join("/"));
          knows ||= said === "true";
        } else if (what === "ready") ready.push("/" + at.join("/"));
        else if (what === "heard") heard["/" + at.join("/")] = said;
        else if (what === "top") top = Number(said);
        else if (!what || what === "next" || what === "search")
          return void r.end(`<!doctype html><title>Page</title>
            <style>body { margin: 0 } p, a { display: block; height: 200px; margin: 0; font-size: 40px }</style>
            <p onclick="tell('top', event.screenY - event.clientY); i.focus()">Words</p><a href="/next">Link</a><input id="i"${what === "search" ? " autofocus" : ""}>
            <script>
              const tell = (what, x) => fetch("/" + what + location.pathname + "?" + encodeURIComponent(x));
              i.oninput = () => tell("heard", i.value);
              const look = setInterval(() => {
                if (!document.hasFocus() || document.activeElement !== i) return;
                clearInterval(look);
                tell("ready", "");
              }, 20);
              if (location.pathname === "/next") setTimeout(() => i.focus(), 300);
              tell("begun", document.featurePolicy.features().includes("focus-without-user-activation"));
              const listen = () => fetch("/word").then((r) => r.text()).then((to) => {
                if (to) return (location.href = to);
                i.focus();
                listen();
              });
              listen();
            </script>`);
        r.end();
      }).listen(0, "127.0.0.1");
      await new Promise((r) => s.once("listening", r));
      const url = `http://town.test:${(s.address() as AddressInfo).port}/`;
      d = await startDesk();
      ws = (await d.api("POST", "/workspaces", { name: "Hands" })).data.id;
      writeFileSync(join(d.home, "workspaces", ws, "a.txt"), "");
      await d.api("PATCH", "/workspaces/" + ws, {
        ide: { tabs: ["a.txt"], active: "a.txt" },
        sources: [{ id: "p", kind: "site", title: "Page", url }],
        active: "p",
      });
      on = await display();
      boxes = windows(on);
      await wait(800);
      const dir = scratch("ocsr-hands");
      const profile = join(dir, "profile");
      mkdirSync(profile);
      // Brave begins with a word about itself, in a bar that moves everything down.
      writeFileSync(join(profile, "Local State"), JSON.stringify({ brave: { p3a: { notice_acknowledged: true } } }));
      const helper = way === "with the helper" && join(dir, "helper");
      if (helper) {
        cpSync(join(root, "helper"), helper, { recursive: true });
        writeFileSync(join(helper, "config.json"), JSON.stringify({ origin: d.base, key: d.key }));
      }
      const args = [
        "--no-sandbox",
        "--no-first-run",
        "--test-type", // else it warns of the others, in such a bar
        "--password-store=basic",
        "--user-data-dir=" + profile,
        "--host-resolver-rules=MAP *.test 127.0.0.1",
        "--window-size=1600,900",
        "--disable-features=DisableLoadExtensionCommandLineSwitch",
        ...(helper ? [`--disable-extensions-except=${helper}`, `--load-extension=${helper}`] : []),
        `--app=${helper ? HELPER_ORIGIN + "/desk.html" : `${d.base}/?key=${d.key}`}#/w/${ws}`,
      ];
      browser = spawn(findBrowser(), args, { env: { ...process.env, DISPLAY: on }, stdio: "ignore" });
      assert.ok(await until(() => begun.length), "the page beside the code");
      await wait(2500);
    });
    after(async () => {
      browser?.kill();
      boxes?.kill();
      waiting.forEach((r) => r.end());
      s?.closeAllConnections();
      s?.close();
      await d?.stop();
    });
    /** The page that is there takes the keyboard, or goes on to another one that does so as soon as it comes. */
    const say = async (to = "") => {
      assert.ok(await until(() => waiting.length), "a page that listens");
      waiting.splice(0).forEach((r) => r.end(to));
    };

    test("whoever writes in the code goes on there, when a page wants the keyboard and when one comes that does", async (t: TestContext) => {
      if (!knows) return t.skip("this browser has no such rule");
      click(code);
      await wait(300);
      type("one ");
      await say();
      await wait(150);
      type("two ");
      await say("/next");
      for (let n = 0, more = 0; more < 10; n++) {
        assert.ok(n < 80, "the next page");
        if (begun.includes("/next")) more++;
        type("x");
        await wait(60);
      }
      await wait(300);
      type(" three");
      assert.ok(await until(() => now().endsWith("three")), "the end of it is in the code: " + now());
      assert.match(now(), /^one two x{10,} three$/);
      assert.deepEqual(heard, {});
    });
    test("a click in the page gives it the keyboard, for its field and for that of the page a link leads to", async () => {
      const had = now();
      click(words);
      await wait(300);
      type("here");
      assert.ok(await until(() => heard["/next"] === "here"), JSON.stringify(heard));
      begun.length = 0;
      click(link);
      assert.ok(await until(() => begun.includes("/next")));
      await wait(700);
      type("there");
      assert.ok(await until(() => heard["/next"] === "there"), JSON.stringify(heard));
      assert.equal(now(), had);
      click(code);
      await wait(300);
      x("key", "ctrl+End");
      type(" back");
      assert.ok(await until(() => now() === had + " back"), now());
    });
    test(
      "an address that is written over the page leads to it, with the keyboard, and into the field it begins with",
      { skip: way === "as a plain tab" && "a page in a plain tab gets it with a click" },
      async () => {
        click(words);
        assert.ok(await until(() => top));
        for (const path of ["/next", "/search"]) {
          begun.length = ready.length = 0;
          click([300, top - 18]);
          await wait(300);
          type(`http://town.test:${(s.address() as AddressInfo).port}${path}`);
          x("key", "Return");
          assert.ok(await until(() => begun.includes(path)));
          assert.ok(await until(() => ready.includes(path)), "the field of " + path);
          await wait(100);
          type("typed");
          assert.ok(await until(() => heard[path] === "typed"), JSON.stringify(heard));
        }
      },
    );
  });
/** What Electron needs for its window, a browser needs as well. */
function noScreen() {
  return noApp && /screen/.test(noApp) ? noApp : false;
}
