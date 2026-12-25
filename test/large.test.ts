import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { WebSocket } from "ws";
import type { Entry } from "../shared/types.ts";
import { openApp, patience, startDesk, type Desk } from "./lib/desk.ts";

// A workspace the size of a kernel: nothing of it is missing, and nothing waits for it.
let d: Desk;
let id = "";
let dir = "";
const last = "linux/net/sub9/part3/file19.c";
before(async () => {
  d = await startDesk();
  id = (await d.api("POST", "/workspaces", { name: "Kernel" })).data.id;
  dir = join(d.home, "workspaces", id);
  // 7 x 10 x 8 x 20 = 11,200 files
  for (const top of ["arch", "drivers", "fs", "include", "kernel", "mm", "net"])
    for (let a = 0; a < 10; a++)
      for (let b = 0; b < 8; b++) {
        const at = join(dir, "linux", top, "sub" + a, "part" + b);
        mkdirSync(at, { recursive: true });
        for (let c = 0; c < 20; c++) writeFileSync(join(at, `file${c}.c`), `int ${top}_${a}_${b}_${c};\n`);
      }
});
after(() => d.stop());
const flat = (l: Entry[]): Entry[] => l.flatMap((e) => [e, ...flat(e.children ?? [])]);
const until = async (what: string, f: () => unknown) => {
  for (const end = Date.now() + 10_000 * patience; !(await f()); await new Promise((r) => setTimeout(r, 50)))
    if (Date.now() > end) assert.fail("Waited in vain: " + what);
};

test("its tree shows every folder near the top, and those below when they are asked for", async () => {
  const all = flat((await d.api("GET", `/workspaces/${id}/tree`)).data);
  assert.ok(all.length < 12_000, `${all.length} entries`);
  const at = (p: string) => all.find((e) => e.path === p);
  for (const top of ["arch", "kernel", "net"]) assert.ok(at(`linux/${top}/sub9`), top);
  assert.equal(at("linux/net/sub9/part3")?.rest, true);
  assert.equal(at(last), undefined);
  const more = flat((await d.api("POST", `/workspaces/${id}/tree`, { open: ["linux/net/sub9/part3"] })).data);
  assert.ok(more.some((e) => e.path === last));
  assert.equal(more.find((e) => e.path === "linux/net/sub9/part4")?.rest, true, "its neighbours can wait");
  const names = (await d.api("GET", `/workspaces/${id}/names`)).data as string[];
  assert.equal(names.length, 11_200);
  assert.ok(names.includes(last));
});

test("in the window: a tab far below comes back, Ctrl+P knows every file, and a folder opens", async () => {
  await d.api("PATCH", "/workspaces/" + id, { view: "code", ide: { files: true, tabs: [last], active: last } });
  const a = await openApp(d);
  a.page.setDefaultTimeout(8000 * patience);
  try {
    await a.go("/w/" + id);
    await a.page.locator(".view-line", { hasText: "net_9_3_19" }).waitFor();
    await a.page.locator(".files .row.active, .files .row", { hasText: "file19.c" }).first().waitFor();
    await a.page.keyboard.press("Control+p");
    await a.page.keyboard.type("mmsub3part7file11");
    await a.page.locator("#found [aria-selected=true]", { hasText: "linux/mm/sub3/part7" }).waitFor();
    await a.page.keyboard.press("Enter");
    await a.page.locator(".view-line", { hasText: "mm_3_7_11" }).waitFor();
    await a.page.locator(".files .row", { hasText: "file11.c" }).first().waitFor();
    assert.deepEqual(a.errors, []);
  } finally {
    await a.browser.close();
  }
});

test("a clone is one piece of news, and is not copied into the history", async () => {
  const heard: any[] = [];
  const ws = new WebSocket(`ws://127.0.0.1:${d.port}/ws/events`, { headers: { Authorization: "Bearer " + d.key } });
  ws.on("message", (m) => {
    const e = JSON.parse(String(m));
    if (e.name === "files") heard.push(e.data);
  });
  await new Promise((done) => ws.on("open", done));
  await d.api("GET", `/workspaces/${id}/tree`); // somebody is looking
  for (let a = 0; a < 40; a++) {
    mkdirSync(join(dir, "clone/part" + a), { recursive: true });
    for (let b = 0; b < 50; b++) writeFileSync(join(dir, `clone/part${a}/x${b}.c`), `int x${a}_${b};\n`);
  }
  await until("the news", () => heard.some((e) => e.many));
  await new Promise((r) => setTimeout(r, 3500));
  const told = heard.reduce((n, e) => n + e.paths.length, 0);
  assert.ok(told < 900, `${told} of 2000 names were sent, in ${heard.length} messages`);
  const kept = async (p: string) =>
    (await d.api("GET", `/history/${id}?path=${encodeURIComponent(p)}`)).data.versions.length;
  assert.equal((await kept("clone/part39/x49.c")) + (await kept("clone/part20/x7.c")), 0);
  // What somebody writes afterwards is kept as ever.
  writeFileSync(join(dir, "clone/part1/x1.c"), "int mine;\n");
  await until("one file in the history", async () => (await kept("clone/part1/x1.c")) > 0);
  ws.close();
});

test("what cannot be brought back is deleted only when one is sure", async () => {
  const gone = (path: string, o = {}) => d.api("POST", `/workspaces/${id}/files`, { do: "delete", path, ...o });
  const no = await gone("linux");
  assert.equal(no.status, 413);
  assert.match(no.data.error, /linux holds thousands of files/);
  mkdirSync(join(dir, "own"));
  execFileSync("git", ["init", "-q", join(dir, "own")]);
  assert.match((await gone("own")).data.error, /own is a repository, and its history cannot be kept/);
  assert.ok(existsSync(join(dir, "linux/net")) && existsSync(join(dir, "own/.git")));
  assert.equal((await gone("own", { sure: true })).status, 200);
  assert.equal((await gone("linux", { sure: true })).status, 200);
  assert.ok(!existsSync(join(dir, "linux")) && !existsSync(join(dir, "own")));
  assert.equal((await gone("clone/part1")).status, 200, "a small folder goes at once, and can come back");
  assert.ok((await d.api("GET", `/history/${id}/deleted`)).data.some((x: any) => x.path === "clone/part1/x1.c"));
});
