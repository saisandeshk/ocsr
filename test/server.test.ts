import assert from "node:assert/strict";
import { chmodSync, existsSync, mkdirSync, renameSync, rmSync, statSync, writeFileSync } from "node:fs";
import { get } from "node:http";
import { join } from "node:path";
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
  assert.equal(opened.status, 200);
  assert.match(opened.headers.get("set-cookie")!, /HttpOnly; SameSite=Strict/);
  const file = await fetch(`${d.base}/favicon.svg?key=${d.key}`, { redirect: "manual" });
  assert.equal(file.status, 303);
  assert.equal(file.headers.get("location"), "/favicon.svg");
  const a = await openApp(d);
  assert.equal(await a.page.evaluate(() => location.href + document.referrer), d.base + "/", "the page takes it out");
  await a.browser.close();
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
test("an unnamed workspace with nothing in it is not listed, and the next new one is that one", async () => {
  const make = async () => (await d.api("POST", "/workspaces", { name: "Untitled" })).data.id;
  const listed = async () => (await d.api("GET", "/workspaces")).data.map((w: any) => w.id);
  const one = await make();
  assert.equal(await make(), one);
  assert.ok(!(await listed()).includes(one));
  await d.api("PUT", `/workspaces/${one}/file/a.py`, { text: "print(1)\n" });
  assert.ok((await listed()).includes(one));
  assert.notEqual(await make(), one);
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
test("a file that is just being replaced is not said to be gone", async () => {
  const w = (await d.api("GET", "/workspaces/" + (await d.api("POST", "/workspaces", { name: "Swap" })).data.id)).data;
  const [f, away] = [join(w.dir, "a.c"), join(w.dir, "away")];
  const read = () => d.api("GET", `/workspaces/${w.id}/file/a.c`);
  await d.api("PUT", `/workspaces/${w.id}/file/a.c`, { text: "int x;\n" });
  for (let i = 0; i < 5; i++) {
    renameSync(f, away);
    const asked = read();
    await new Promise((r) => setTimeout(r, 15));
    renameSync(away, f);
    assert.equal((await asked).data.text, "int x;\n");
  }
  rmSync(f);
  assert.equal((await read()).status, 404);
});
test("a tree is complete however wide it is, and a long text is known by where its lines begin", async () => {
  const w = (await d.api("POST", "/workspaces", { name: "large" })).data.id;
  const { dir } = (await d.api("GET", "/workspaces/" + w)).data;
  for (const f of ["many", "shut"]) mkdirSync(join(dir, f));
  for (let i = 0; i < 4000; i++) writeFileSync(join(dir, "many", `f${i}.txt`), "");
  chmodSync(join(dir, "shut"), 0);
  const tree = (await d.api("GET", `/workspaces/${w}/tree`)).data;
  chmodSync(join(dir, "shut"), 0o755);
  assert.deepEqual(tree.map((e: any) => [e.path, e.children?.length]).slice(0, 2), [
    ["many", 4000],
    ["shut", 0],
  ]);
  assert.equal(tree[0].children[3999].path, "many/f3999.txt");
  const url = `/workspaces/${w}/file/run.log?lines=`;
  const log = (n: number, end = "\n") => writeFileSync(join(dir, "run.log"), "a line\n".repeat(n) + "last" + end);
  log(1200);
  const all = (await d.api("GET", url + 0)).data;
  assert.deepEqual(all, { from: 0, at: [3500, 7000], rest: 201, end: 8405 });
  log(1700, "");
  assert.deepEqual((await d.api("GET", url + 7000)).data, { from: 7000, at: [10500], rest: 201, end: 11904 });
  // Written anew, and shorter: what was counted before counts no longer.
  log(3);
  assert.deepEqual((await d.api("GET", url + 7000)).data, { from: 0, at: [], rest: 4, end: 26 });
});
test("the desk has a door in its owner's own folder too, for nobody else, and leaves none behind", async () => {
  const other = await startDesk();
  const door = join(other.home, "desk.sock");
  assert.equal(statSync(door).mode & 0o777, 0o600);
  const ask = (path: string, headers = {}) =>
    new Promise<[number, string]>((done, fail) =>
      get({ socketPath: door, path, headers: { host: "127.0.0.1:4747", ...headers } }, (r) => {
        let said = "";
        r.setEncoding("utf8")
          .on("data", (d) => (said += d))
          .on("end", () => done([r.statusCode!, said]));
      }).on("error", fail),
    );
  assert.match((await ask("/health?prove=x"))[1], /"proof":"\w{64}"/);
  assert.equal((await ask("/api/about"))[0], 401, "it is locked all the same");
  assert.equal((await ask("/api/about", { authorization: "Bearer " + other.key }))[0], 200);
  assert.equal((await ask("/health", { host: "elsewhere.example" }))[0], 421);
  await other.stop();
  assert.ok(!existsSync(door));
});
