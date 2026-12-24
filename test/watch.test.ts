// Nothing that happens in a workspace may go unnoticed, however it is written.
import assert from "node:assert/strict";
import { appendFileSync, mkdirSync, mkdtempSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, test } from "node:test";
import { watchTree } from "../server/watch.ts";

const root = mkdtempSync(join(tmpdir(), "ocsr-watch-"));
const heard = new Set<string>();
mkdirSync(join(root, "a/b"), { recursive: true });
mkdirSync(join(root, "node_modules/x"), { recursive: true });
writeFileSync(join(root, "a/one.c"), "1");
const w = watchTree(root, (p) => heard.add(p), { skip: (p) => p.split("/").includes("node_modules") });
after(() => {
  w.close();
  rmSync(root, { recursive: true, force: true });
});
const wait = (ms = 60) => new Promise((r) => setTimeout(r, ms));
const saw = async (path: string, what: string) => {
  for (let i = 0; i < 40 && !heard.has(path); i++) await wait(25);
  assert.ok(heard.has(path), what);
  await wait();
  heard.clear();
};
const swap = (path: string, text: string) => {
  writeFileSync(join(root, ".part"), text);
  renameSync(join(root, ".part"), join(root, path));
};

test("a file is heard every time, also after it was replaced", async () => {
  appendFileSync(join(root, "a/one.c"), "2");
  await saw("a/one.c", "written into");
  for (let i = 0; i < 5; i++) {
    swap("a/one.c", String(i));
    await saw("a/one.c", `replaced ${i + 1} times`);
  }
  appendFileSync(join(root, "a/one.c"), "3");
  await saw("a/one.c", "written into after it was replaced");
  rmSync(join(root, "a/one.c"));
  await saw("a/one.c", "removed");
  writeFileSync(join(root, "a/one.c"), "4");
  await saw("a/one.c", "back again");
});
test("folders that come later are watched, with what was already in them", async () => {
  mkdirSync(join(root, "new/deep"), { recursive: true });
  writeFileSync(join(root, "new/deep/x.py"), "x");
  await saw("new/deep/x.py", "a file in a new folder");
  swap("new/deep/x.py", "y");
  await saw("new/deep/x.py", "and its change");
  renameSync(join(root, "new"), join(root, "other"));
  await saw("other", "a folder with another name");
  writeFileSync(join(root, "other/deep/z.py"), "z");
  await saw("other/deep/z.py", "what happens in it");
  rmSync(join(root, "other"), { recursive: true });
  await wait(200);
  mkdirSync(join(root, "other"));
  await wait();
  heard.clear();
  writeFileSync(join(root, "other/k"), "k");
  await saw("other/k", "a folder that was removed and made again");
});
test("what nobody wants to hear about stays quiet", async () => {
  heard.clear();
  writeFileSync(join(root, "node_modules/x/y.js"), "y");
  mkdirSync(join(root, "a/node_modules"));
  writeFileSync(join(root, "a/node_modules/z.js"), "z");
  await wait(150);
  assert.deepEqual([...heard], []);
});
