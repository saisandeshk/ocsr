import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { openApp, startDesk, type Desk } from "./lib/desk.ts";
let d: Desk;
before(async () => {
  d = await startDesk();
});
after(() => d.stop());

test("the desk is locked to its key, its machine and its own pages", async () => {
  const at = d.base + "/api/workspaces";
  const auth = { Authorization: "Bearer " + d.key };
  assert.equal((await fetch(at)).status, 401);
  assert.equal((await fetch(at, { headers: { Authorization: "Bearer nope" } })).status, 401);
  assert.equal(
    (await fetch(at, { method: "POST", headers: { ...auth, Origin: "https://evil.example" }, body: "{}" })).status,
    403,
  );
  const opened = await fetch(`${d.base}/?key=${d.key}`, { redirect: "manual" });
  assert.equal(opened.status, 303);
  assert.match(opened.headers.get("set-cookie")!, /HttpOnly; SameSite=Strict/);
  assert.equal(opened.headers.get("location"), "/");
});
test("what others wrote cannot run in the app, nor put it into a frame", async () => {
  const page = await fetch(d.base + "/", { headers: { Authorization: "Bearer " + d.key } });
  const policy = page.headers.get("content-security-policy")!;
  assert.match(policy, /frame-ancestors 'self' chrome-extension:\/\/\*/);
  assert.doesNotMatch(/script-src ([^;]*)/.exec(policy)![1], /'unsafe-inline'|'unsafe-eval'|\*|https?:/);
  const a = await openApp(d);
  try {
    const ran = await a.page.evaluate(async () => {
      document.body.insertAdjacentHTML("beforeend", `<img src="data:," onerror="window.ran = 'image'">`);
      const s = document.createElement("script");
      s.textContent = "window.ran = 'script'";
      document.body.append(s);
      await new Promise((r) => setTimeout(r, 200));
      return (window as any).ran;
    });
    assert.equal(ran, undefined);
  } finally {
    await a.browser.close();
  }
});
test("a workspace is a folder, and deleting it can be undone", async () => {
  const w = (await d.api("POST", "/workspaces", { name: "Linked lists!" })).data;
  assert.equal(w.id, "linked-lists");
  assert.equal((await d.api("POST", "/workspaces", { name: "Linked lists" })).data.id, "linked-lists-2");
  await d.api("PUT", `/workspaces/${w.id}/file/src/main.c`, { text: "int x;\n" });
  const { trash } = (await d.api("DELETE", `/workspaces/${w.id}`)).data;
  assert.equal((await d.api("GET", `/workspaces/${w.id}`)).status, 404);
  assert.equal((await d.api("POST", `/trash/${trash}/restore`)).data.id, "linked-lists");
  assert.equal((await d.api("GET", `/workspaces/${w.id}/file/src/main.c`)).data.text, "int x;\n");
});
test("files stay inside their workspace, and a change on disk is not overwritten", async () => {
  const w = (await d.api("POST", "/workspaces", { name: "files" })).data.id;
  assert.equal((await d.api("GET", `/workspaces/${w}/file/${encodeURIComponent("../../config.json")}`)).status, 400);
  const one = (await d.api("PUT", `/workspaces/${w}/file/a.txt`, { text: "one" })).data;
  await new Promise((r) => setTimeout(r, 20));
  await d.api("PUT", `/workspaces/${w}/file/a.txt`, { text: "two" });
  assert.equal((await d.api("PUT", `/workspaces/${w}/file/a.txt`, { text: "mine", at: one.at })).status, 409);
  assert.equal(
    (await d.api("PUT", `/workspaces/${w}/file/a.txt`, { text: "mine", at: one.at, force: true })).status,
    200,
  );
});
