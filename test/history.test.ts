import assert from "node:assert/strict";
import { chmodSync, existsSync, linkSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { execFileSync } from "node:child_process";
import { startDesk, type Desk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";
let d: Desk;
before(async () => {
  d = await startDesk();
});
after(() => d.stop());
const make = async (name: string) => (await d.api("POST", "/workspaces", { name })).data.id as string;
const put = (w: string, path: string, text: string, o = {}) =>
  d.api("PUT", `/workspaces/${w}/file/${path}`, { text, ...o });
const get = async (w: string, path: string) => (await d.api("GET", `/workspaces/${w}/file/${path}`)).data;
const past = async (w: string, path: string) =>
  (await d.api("GET", `/history/${w}?path=${encodeURIComponent(path)}`)).data.versions as any[];
const text = async (w: string, id: number) => (await d.api("GET", `/history/${w}/version/${id}`)).data.text;

test("every save is kept once, with what it changed, and can be named and brought back", async () => {
  const w = await make("versions");
  await put(w, "a.c", "one\n");
  await put(w, "a.c", "one\ntwo\n");
  await put(w, "a.c", "one\ntwo\n");
  await put(w, "a.c", "one\n2\n");
  let v = await past(w, "a.c");
  assert.deepEqual(
    v.map((x) => [x.added, x.removed]),
    [
      [1, 1],
      [1, 0],
      [1, 0],
    ],
  );
  await d.api("PATCH", `/history/${w}/version/${v[1].id}`, { name: "works" });
  assert.equal((await d.api("POST", `/history/${w}/restore`, { id: v[1].id })).data.path, "a.c");
  assert.equal((await get(w, "a.c")).text, "one\ntwo\n");
  v = await past(w, "a.c");
  assert.equal(v.length, 4);
  assert.equal(v[1].why, "Before going back");
  assert.equal(v[2].name, "works");
  assert.equal(await text(w, v[1].id), "one\n2\n");
});
test("what was on disk before the first save is kept too, and so is what another program writes", async () => {
  const w = await make("foreign");
  const dir = join(d.home, "workspaces", w);
  writeFileSync(join(dir, "old.py"), "theirs\n");
  await put(w, "old.py", "mine\n");
  const v = await past(w, "old.py");
  assert.equal(v.length, 2);
  assert.equal(await text(w, v[1].id), "theirs\n");
  await d.api("GET", `/workspaces/${w}/tree`);
  await new Promise((r) => setTimeout(r, 100));
  writeFileSync(join(dir, "old.py"), "vim\n");
  for (let i = 0; i < 40 && (await past(w, "old.py")).length < 3; i++) await new Promise((r) => setTimeout(r, 100));
  assert.equal(await text(w, (await past(w, "old.py"))[0].id), "vim\n");
});
test("deleted files and folders come back, whatever they held", async () => {
  const w = await make("deleted");
  const dir = join(d.home, "workspaces", w);
  const png = Buffer.from([137, 80, 78, 71, 0, 1, 2, 255]);
  mkdirSync(join(dir, "src/deep"), { recursive: true });
  writeFileSync(join(dir, "src/deep/x.png"), png);
  await put(w, "src/a.c", "int a;\n");
  await d.api("POST", `/workspaces/${w}/files`, { do: "delete", path: "src" });
  assert.ok(!existsSync(join(dir, "src")));
  const gone = (await d.api("GET", `/history/${w}/deleted`)).data;
  assert.deepEqual(gone.map((g: any) => g.path).sort(), ["src/a.c", "src/deep/x.png"]);
  for (const g of gone) await d.api("POST", `/history/${w}/restore`, { id: g.id });
  assert.deepEqual(readFileSync(join(dir, "src/deep/x.png")), png);
  assert.equal((await get(w, "src/a.c")).text, "int a;\n");
  assert.deepEqual((await d.api("GET", `/history/${w}/deleted`)).data, []);
});
test("history follows a renamed file, and a new workspace of the same name starts without a past", async () => {
  const w = await make("names");
  await put(w, "lib/a.c", "1");
  await put(w, "lib/a.c", "2");
  await d.api("POST", `/workspaces/${w}/files`, { do: "move", path: "lib", to: "src" });
  assert.equal((await past(w, "src/a.c")).length, 2);
  assert.equal((await past(w, "lib/a.c")).length, 0);
  assert.equal((await d.api("POST", `/workspaces/${w}/files`, { do: "move", path: "src", to: "src/in" })).status, 400);
  await put(w, "b.c", "");
  assert.equal((await d.api("POST", `/workspaces/${w}/files`, { do: "move", path: "b.c", to: "src/a.c" })).status, 409);
  const { trash } = (await d.api("DELETE", `/workspaces/${w}`)).data;
  // The one in the trash keeps its folder's name, for all that is kept under it.
  const again = await make("names");
  assert.notEqual(again, w);
  assert.equal((await past(again, "src/a.c")).length, 0);
  const back = (await d.api("POST", `/trash/${trash}/restore`)).data.id;
  assert.equal(back, w);
  assert.equal((await past(back, "src/a.c")).length, 2);
});
test("a file keeps its mode, its other names, its encoding and its line ends", async () => {
  const w = await make("careful");
  const dir = join(d.home, "workspaces", w);
  const at = (p: string) => join(dir, p);
  writeFileSync(at("run.sh"), "a");
  chmodSync(at("run.sh"), 0o755);
  writeFileSync(at("one"), "a");
  linkSync(at("one"), at("two"));
  await put(w, "run.sh", "b");
  await put(w, "one", "b");
  assert.equal(statSync(at("run.sh")).mode & 0o777, 0o755);
  assert.equal(readFileSync(at("two"), "utf8"), "b");
  for (const [name, bytes, encoding] of [
    ["l1.txt", Buffer.from("caf\xe9\r\n", "latin1"), "latin1"],
    ["bom.txt", Buffer.from("\ufeffhi"), "utf-8-bom"],
    ["u16.txt", Buffer.from("\ufeffhé", "utf16le"), "utf-16le"],
    ["be.txt", Buffer.from("\ufeffhé", "utf16le").swap16(), "utf-16be"],
  ] as const) {
    writeFileSync(at(name), bytes);
    const f = await get(w, name);
    assert.equal(f.encoding, encoding);
    await put(w, name, f.text + "x", { at: f.at, encoding });
    await put(w, name, f.text, { encoding });
    assert.deepEqual(readFileSync(at(name)), Buffer.from(bytes));
  }
  chmodSync(at("run.sh"), 0o444);
  if (process.getuid?.() !== 0) {
    const r = await put(w, "run.sh", "c");
    assert.equal(r.status, 403);
    assert.match(r.data.error, /read-only/);
    assert.equal(readFileSync(at("run.sh"), "utf8"), "b");
  }
});
test("killing the server in the middle of saving never damages a file or its history", async () => {
  const home = scratch("ocsr-crash");
  let w = "";
  let confirmed = 0;
  try {
    for (let round = 0; round < 4; round++) {
      const s = await startDesk({ home });
      if (!w) w = (await s.api("POST", "/workspaces", { name: "crash" })).data.id;
      const before = confirmed;
      const body = (n: number) => `${n}\n`.repeat(60_000);
      const go = (async () => {
        for (let n = before + 1; ; n++) {
          const r = await s.api("PUT", `/workspaces/${w}/file/big.txt`, { text: body(n) });
          if (r.status === 200) confirmed = n;
        }
      })().catch(() => {});
      while (confirmed === before) await new Promise((r) => setTimeout(r, 5));
      await new Promise((r) => setTimeout(r, 120 + round * 45));
      execFileSync("kill", ["-9", String(s.pid)]);
      await go;
      await s.stop();
      const now = readFileSync(join(home, "workspaces", w, "big.txt"), "utf8");
      const n = Number(now.split("\n")[0]);
      assert.equal(now, body(n));
      assert.ok(n >= confirmed, `save ${confirmed} was confirmed, and the file has ${n}`);
    }
    const s = await startDesk({ home });
    const v = (await s.api("GET", `/history/${w}?path=big.txt`)).data.versions;
    assert.ok(v.length >= 4);
    for (const x of v) assert.equal((await s.api("GET", `/history/${w}/version/${x.id}`)).status, 200);
    await s.stop();
  } finally {
    rmSync(home, { recursive: true, force: true });
  }
});
test("old versions are thinned, named ones and the newest stay", async () => {
  const { History } = await import("../server/modules/history.ts");
  const dir = scratch("ocsr-thin");
  const h = new History({ dir: () => dir, get: () => ({ created: 5 }) } as any, ":memory:");
  const now = Date.now();
  const at = (ago: number) => ({ at: now - ago });
  const min = 60_000;
  const day = 1440 * min;
  h.keep("w", "a", { data: Buffer.from("first"), ...at(200 * day), name: "start" });
  for (let i = 0; i < 40; i++) h.keep("w", "a", { data: Buffer.from("old" + i), ...at(90 * day - i * min) });
  for (let i = 0; i < 60; i++) h.keep("w", "a", { data: Buffer.from("today" + i), ...at(300 * min - i * 10_000) });
  for (let i = 0; i < 30; i++) h.keep("w", "a", { data: Buffer.from("now" + i), ...at(30 * min - i * min) });
  h.thin(now);
  const v = h.list("w", "a");
  assert.equal(v.at(-1)!.name, "start");
  assert.equal(v[0].at, now - min);
  assert.ok(v.length >= 34 && v.length <= 40, String(v.length));
  assert.equal(h.get("w", v[0].id).data.toString(), "now29");
  h.close();
  rmSync(dir, { recursive: true });
});
test("git tells which files changed, which it ignores and what the last commit had", async () => {
  const w = await make("repo");
  const dir = join(d.home, "workspaces", w);
  const git = (...a: string[]) =>
    execFileSync("git", ["-c", "user.name=t", "-c", "user.email=t@t", ...a], { cwd: dir, stdio: "ignore" });
  assert.deepEqual((await d.api("GET", `/workspaces/${w}/git`)).data.repos, []);
  git("init", "-b", "main");
  writeFileSync(join(dir, "a.c"), "one\n");
  writeFileSync(join(dir, ".gitignore"), "*.o\n.ocsr\n");
  git("add", ".");
  git("commit", "-m", "x");
  writeFileSync(join(dir, "a.c"), "two\n");
  writeFileSync(join(dir, "ü b.c"), "");
  writeFileSync(join(dir, "a.o"), "");
  const g = (await d.api("GET", `/workspaces/${w}/git`)).data;
  assert.equal(g.repos[0].branch, "main");
  assert.deepEqual(g.changes, { "a.c": "M", "ü b.c": "U" });
  assert.ok(g.ignored.includes("a.o"));
  assert.equal((await d.api("GET", `/workspaces/${w}/git/head/a.c`)).data.text, "one\n");
  assert.equal((await d.api("GET", `/workspaces/${w}/git/head/${encodeURIComponent("ü b.c")}`)).data.text, null);
});

test("what was typed a moment ago is in the history, even when a program writes over it at once", async () => {
  const w = await make("quick");
  await put(w, "a.c", "one\n");
  for (const t of ["one\nt", "one\ntw", "one\ntwo\n"]) await put(w, "a.c", t, { typing: true });
  assert.equal((await get(w, "a.c")).text, "one\ntwo\n");
  writeFileSync(join(d.home, "workspaces", w, "a.c"), "other\n");
  const v = await past(w, "a.c");
  assert.equal(v.length, 2, "one version for all that was typed");
  assert.equal(await text(w, v[0].id), "one\ntwo\n");
});
