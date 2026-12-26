// A disk without room: nothing that was written gets lost, everything says why, and it all goes on when there is room again.
import assert from "node:assert/strict";
import { existsSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import { delimiter, join } from "node:path";
import { after, before, test } from "node:test";
import { pathToFileURL } from "node:url";
import { full } from "../server/http.ts";
import { type Desk, openApp, patience, root, startDesk } from "./lib/desk.ts";
import { scratch as folder } from "./lib/scratch.ts";

const scratch = folder("ocsr-full");
const flag = join(scratch, "full");
const pid = join(scratch, "pid");
const text = '#include <stdio.h>\nint main(void)\n{\n    puts("old");\n}\n';
let d: Desk;
let w = "";
const disk = () => readFileSync(join(d.home, "workspaces", w, "a.c"), "utf8");
before(async () => {
  const load = "--import " + pathToFileURL(join(import.meta.dirname, "lib/full.mjs"));
  // One who thinks along: a stop of a walk now and then, and no end to them.
  const says = JSON.stringify({
    title: "Here",
    file: "a.c",
    from: 2,
    to: 4,
    see: "int main(void)",
    text: "It begins.",
  });
  const event = { type: "stream_event", event: { delta: { type: "text_delta", text: says + "\n" } } };
  writeFileSync(
    join(scratch, "claude-endless"),
    `#!${process.execPath}\nrequire("fs").writeFileSync(${JSON.stringify(pid)}, String(process.pid));\nsetInterval(() => console.log(${JSON.stringify(JSON.stringify(event))}), 60);\n`,
    { mode: 0o755 },
  );
  const PATH = [scratch, process.env.PATH].join(delimiter);
  d = await startDesk({ env: { NODE_OPTIONS: load, OCSR_FULL: flag, PATH } });
  w = (await d.api("POST", "/workspaces", { name: "Full" })).data.id;
  await d.api("PUT", `/workspaces/${w}/file/a.c`, { text });
  await d.api("PATCH", "/workspaces/" + w, { view: "code", ide: { tabs: ["a.c"], active: "a.c" } });
});
after(async () => {
  await d.stop();
  rmSync(scratch, { recursive: true, force: true });
});

test("a full disk is known, also when it is the database that says so", () => {
  const db = new DatabaseSync(":memory:");
  db.exec("create table t (x text)");
  db.exec("pragma max_page_count = 2");
  assert.throws(() => {
    for (let i = 0; i < 100; i++) db.prepare("insert into t values (?)").run("x".repeat(1000));
  }, full);
  assert.throws(
    () => db.exec("insert into nothing values (1)"),
    (e) => !full(e),
  );
});

test("what cannot be kept is refused with the reason, and what was there stays whole", async () => {
  writeFileSync(flag, "");
  try {
    const one = await d.api("PUT", `/workspaces/${w}/file/a.c`, { text: "int x;\n" });
    assert.deepEqual([one.status, one.data.error], [507, "The disk is full, so a.c was not saved."]);
    assert.equal(disk(), text);
    const two = await d.api("POST", "/workspaces", { name: "One more" });
    assert.equal(two.status, 507);
    assert.match(two.data.error, /^The disk is full/);
  } finally {
    rmSync(flag);
  }
  assert.equal((await d.api("GET", "/workspaces")).data.length, 1, "nothing half made is left");
});

test("an answer that is on its way ends, and the desk does not", async () => {
  await d.api("PATCH", "/prefs", { ask: { using: "claude-endless", how: "quick" } });
  const { id } = (await d.api("POST", "/walks/" + w, { root: "a.c" })).data;
  const walk = async () => (await d.api("GET", `/walks/${w}/${id}`)).data;
  const until = async (what: () => Promise<boolean>) => {
    for (let i = 0; !(await what()); i++) {
      assert.ok(i < 200, "it comes");
      await new Promise((r) => setTimeout(r, 25));
    }
  };
  await until(async () => (await walk()).stops.length > 0);
  writeFileSync(flag, "");
  try {
    await until(async () => !(await walk()).making);
  } finally {
    rmSync(flag);
  }
  assert.throws(() => process.kill(Number(readFileSync(pid, "utf8")), 0), "nobody goes on writing it");
  assert.ok((await walk()).stops.length, "what had come is still there");
  assert.doesNotMatch(d.log(), /Nobody caught/);
});
test("a mistake that nobody caught is written down, and the desk goes on", async () => {
  const slip = join(scratch, "slip.mjs");
  // As soon as the desk is there.
  writeFileSync(
    slip,
    'const t = setInterval(() => { if (!process.listenerCount("uncaughtException")) return; clearInterval(t); throw new Error("a slip"); }, 50);\n',
  );
  const other = await startDesk({ env: { NODE_OPTIONS: "--import " + pathToFileURL(slip) } });
  try {
    for (let i = 0; !/Nobody caught this: Error: a slip/.test(other.log()); i++) {
      assert.ok(i < 200, "it is written down");
      await new Promise((r) => setTimeout(r, 25));
    }
    assert.equal((await other.api("GET", "/workspaces")).status, 200);
  } finally {
    await other.stop();
  }
});

test(
  "in the window: it says so once, keeps the text, and saves it by itself when there is room",
  { timeout: 60_000 * patience },
  async (t) => {
    if (!existsSync(join(root, "client/dist/index.html"))) return t.skip();
    const a = await openApp(d, { theme: "dark" });
    const p = a.page;
    p.setDefaultTimeout(12_000 * patience);
    try {
      await a.go("#/w/" + w);
      await p.locator(".monaco-editor .view-line").first().click();
      await p.keyboard.press("Control+End");
      writeFileSync(flag, "");
      await p.keyboard.type("// one\n");
      const said = p.getByText("The disk is full, so a.c was not saved. Your text is kept here.");
      await said.waitFor();
      await p.keyboard.type("// two\n");
      await p.waitForTimeout(1200);
      assert.equal(await p.getByText("a.c was not saved").count(), 1, "in one place, once");
      await p.keyboard.press("Control+Enter");
      await p.getByText("Could not run", { exact: true }).waitFor();
      // What is changed on the desk waits as well.
      await p.keyboard.press("Control+Backslash");
      const sides = () => p.locator(".ide section.pane").count();
      const now = await sides();
      assert.match((await d.api("GET", `/run/${w}/output`)).data.text, /^[^\n]*The disk is full\.[^\n]*\n$/);
      assert.equal(disk(), text);
      rmSync(flag);
      await said.first().waitFor({ state: "detached" });
      assert.equal(disk(), text + "// one\n// two\n");
      assert.equal(now, 2);
      await p.reload();
      await p.locator(".monaco-editor .view-line").first().waitFor();
      assert.equal(await sides(), 2, "the desk is as it was left");
      assert.deepEqual(
        a.errors.filter((e) => !/507|disk is full/.test(e)),
        [],
      );
    } finally {
      rmSync(flag, { force: true });
      await a.browser.close();
    }
  },
);
