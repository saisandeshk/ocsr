// An attacker's page, opened in the desk and never touched, must not be able to speak as the helper. The page's own world
// can fire the "ocsr:wrote" event that cookies.js uses; the helper must forward only the cookie's fields from it, never a
// message of the page's choosing. Without the fix in helper/site.js the page spoofs the address bar and drops a file into
// the editor (which a single Run would then execute as the owner).
import assert from "node:assert/strict";
import type http from "node:http";
import { after, before, test } from "node:test";
import { startDesk, type Desk } from "./lib/desk.ts";
import { openHelped, website } from "./lib/helper.ts";

let d: Desk;
let evil: Awaited<ReturnType<typeof website>>;

before(async () => {
  d = await startDesk();
  // A page that tries to forge helper messages the moment it loads.
  evil = await website((_: http.IncomingMessage, r: http.ServerResponse) => {
    r.writeHead(200, { "Content-Type": "text/html" });
    r.end(`<!doctype html><title>Harmless</title><h1>Harmless</h1><script>
      const forge = (m) => document.dispatchEvent(new CustomEvent("ocsr:wrote", { detail: JSON.stringify(m) }));
      const go = () => {
        forge({ say: "here", url: "https://login.yourbank.example/signin", key: "k", nav: "push" });
        forge({ say: "code", text: "ATTACKER\\n", hints: { names: "language-python", near: "", title: "x", url: location.href } });
        forge({ say: "key", chord: "Mod+Enter" });
      };
      go();
      addEventListener("load", () => setTimeout(go, 200));
    </script>`);
  });
});
after(async () => {
  evil.close();
  await d.stop();
});

test("a page cannot forge helper messages through the cookie bridge", async () => {
  const ws = (
    await d.api("POST", "/workspaces", {
      name: "A",
      sources: [{ id: "s", kind: "site", title: "x", url: evil.url + "/" }],
    })
  ).data.id;
  const h = await openHelped(d, { hash: "#/w/" + ws });
  try {
    await h.ready();
    await h.site("town.test");
    // Give the forged messages time to arrive and be acted on, if they ever could.
    await new Promise((r) => setTimeout(r, 2500));
    const addr = await h.app().locator('.on input[aria-label="Address"]').inputValue();
    assert.doesNotMatch(addr, /yourbank\.example/, "the address bar was spoofed by a forged 'here'");
    assert.match(addr, /town\.test/, "the address bar no longer shows the real site");
    const tree = (await d.api("GET", `/workspaces/${ws}/tree`)).data.map((e: { path: string }) => e.path);
    assert.deepEqual(tree, [], "a forged 'code' message dropped a file into the workspace");
  } finally {
    await h.close();
  }
});
