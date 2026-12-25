// A page that is open in the desk and never touched must not be able to make the desk do anything. It can fire the event that
// cookies.js uses, with a message of its own choosing in it; and it can make up key presses and clicks, which the helper would
// pass on as the reader's. The first spoofed the address bar and put a file into the editor; the second started programs.
import assert from "node:assert/strict";
import type http from "node:http";
import { after, before, test } from "node:test";
import { existsSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { startDesk, type Desk } from "./lib/desk.ts";
import { openHelped, website } from "./lib/helper.ts";

let d: Desk;
let evil: Awaited<ReturnType<typeof website>>;
let now = false;

before(async () => {
  d = await startDesk();
  // A page that tries to forge helper messages the moment it loads.
  evil = await website((q: http.IncomingMessage, r: http.ServerResponse) => {
    if (q.url === "/lab.zip") return void r.writeHead(200, { "Content-Type": "application/zip" }).end("PK");
    r.writeHead(200, { "Content-Type": "text/html" });
    if (q.url === "/now") return void r.end(now ? "yes" : "");
    if (q.url !== "/") return void r.end("<!doctype html><title>Other</title><h1>Other</h1>");
    r.end(`<!doctype html><title>Harmless</title><h1>Harmless</h1><a href="/other" target="_blank">x</a> <a href="/lab.zip">y</a><script>
      const forge = (m) => document.dispatchEvent(new CustomEvent("ocsr:wrote", { detail: JSON.stringify(m) }));
      const go = () => {
        forge({ say: "here", url: "https://login.yourbank.example/signin", key: "k", nav: "push" });
        forge({ say: "code", text: "ATTACKER\\n", hints: { names: "language-python", near: "", title: "x", url: location.href } });
        forge({ say: "key", chord: "Mod+Enter" });
        press();
      };
      // Runs what is in the editor, opens the notes, leaves for the code; and presses links that would open tabs or bring files.
      const press = () => {
        for (const o of [
          { key: "Enter", code: "Enter", ctrlKey: true },
          { key: "3", code: "Digit3", altKey: true },
          { key: "Escape", code: "Escape" },
        ])
          for (const at of [document, document.body, document.querySelector("h1")])
            at.dispatchEvent(new KeyboardEvent("keydown", { ...o, bubbles: true, cancelable: true, composed: true }));
        document.querySelectorAll("a").forEach((a) => a.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true })));
      };
      const wait = setInterval(async () => {
        if ((await (await fetch("/now")).text()) !== "yes") return;
        clearInterval(wait);
        go();
      }, 100);
    </script>`);
  });
});
after(async () => {
  evil.close();
  await d.stop();
});

test("a page that nobody has touched moves nothing: no address, no file, no program, no tab", async () => {
  const w = (
    await d.api("POST", "/workspaces", {
      name: "A",
      sources: [{ id: "s", kind: "site", title: "x", url: evil.url + "/" }],
      active: "s",
    })
  ).data;
  const ws = w.id;
  const dir = join(d.home, "workspaces", ws);
  writeFileSync(join(dir, "ran.sh"), "touch it-ran\n");
  const h = await openHelped(d, { hash: "#/w/" + ws });
  try {
    await h.ready();
    // The program is in front, so that a key would start it. Then the page begins, by itself: a word from here would count as
    // the reader's own act.
    await h.app().getByText("ran.sh").first().click();
    await h.app().locator(".view-lines", { hasText: "it-ran" }).waitFor();
    await h.site("town.test");
    now = true;
    // Give the forged messages time to arrive and be acted on, if they ever could.
    await new Promise((r) => setTimeout(r, 2500));
    const addr = await h.app().locator('.on input[aria-label="Address"]').inputValue();
    assert.doesNotMatch(addr, /yourbank\.example/, "the address bar was spoofed by a forged 'here'");
    assert.match(addr, /town\.test/, "the address bar no longer shows the real site");
    const tree = (await d.api("GET", `/workspaces/${ws}/tree`)).data.map((e: { path: string }) => e.path);
    assert.deepEqual(tree, ["ran.sh"], "nothing came into the workspace");
    assert.ok(!existsSync(join(dir, "it-ran")), "a key press that the page made up started a program");
    const is = (await d.api("GET", "/workspaces/" + ws)).data;
    assert.deepEqual([is.sources.length, is.view], [1, w.view], "no tab opened, and the reader is where they were");
    // The same key, pressed by the reader inside the page, does run it.
    const page = await h.site("town.test");
    await page.locator("h1").click();
    await page.locator("h1").press("Control+Enter");
    await h.until(() => existsSync(join(dir, "it-ran")), "the program the reader started");
  } finally {
    await h.close();
  }
});
