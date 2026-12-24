// A machine by itself: updating, backing up, and saying what is wrong.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { after, before, describe, test } from "node:test";
import { clone, free, patience, place, run } from "./lib/setup.ts";

const read = (f: string) => readFileSync(f, "utf8");
const answers = (port: number) =>
  fetch(`http://127.0.0.1:${port}/health`).then(
    (r) => r.ok,
    () => false,
  );

describe("a machine by itself", { concurrency: false, timeout: 60_000 * patience }, () => {
  let dir: string;
  let code: ReturnType<typeof clone>;
  let m: ReturnType<typeof place>;
  let port: number;
  const ocsr = (...a: string[]) => run(m.env, join(code.here, "ocsr"), a);
  before(async () => {
    dir = mkdtempSync(join(tmpdir(), "ocsr-machine-"));
    code = clone(dir);
    m = place(join(dir, "m"), "git node npm");
    port = await free();
    m.env.OCSR_PORT = String(port);
  });
  after(async () => {
    await ocsr("down");
    rmSync(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
  });
  const version = () => code.git(code.here, "log", "-1", "--format=%s");
  const outcome = () => read(join(m.home, ".cache/ocsr/update.outcome"));

  test("an update is built and tried beside the running desk, then takes its place", async () => {
    assert.equal((await ocsr()).code, 0);
    assert.match((await ocsr("update")).out, /newest version/);
    code.publish("A better desk", { "server/better.ts": "export {};\n" });
    const r = await ocsr("update");
    assert.equal(r.code, 0, r.all);
    assert.match(r.out, /A better desk/);
    assert.equal(version(), "A better desk");
    assert.match(outcome(), /^updated /);
    assert.ok(await answers(port));
  });
  test("a version that does not start is never switched to", async () => {
    const main = read(join(code.origin, "server/main.ts"));
    code.publish("A broken desk", { "server/main.ts": "throw new Error('broken');\n" });
    const r = await ocsr("update");
    assert.equal(r.code, 1);
    assert.match(r.err, /Nothing was changed/);
    assert.equal(version(), "A better desk");
    assert.ok(await answers(port));
    code.publish("Repaired", { "server/main.ts": main });
  });
  test("a version that fails only on this desk goes back by itself, with the work as it was", async () => {
    // It starts on an empty desk, damages the databases of a real one, and gives up.
    mkdirSync(join(m.home, "ocsr/workspaces/mine"), { recursive: true });
    const main = read(join(code.origin, "server/main.ts"));
    const before = read(join(m.home, "ocsr/config.json"));
    new DatabaseSync(join(m.home, "ocsr/history.db")).exec("create table t (x)");
    code.publish("Fails here", {
      "server/main.ts": `const fs = process.getBuiltinModule("node:fs");\nif (fs.existsSync(process.env.OCSR_HOME + "/workspaces/mine")) { for (const f of ["desk", "history"]) fs.writeFileSync(process.env.OCSR_HOME + "/" + f + ".db", "damaged"); process.exit(1); }\n${main}`,
    });
    const r = await ocsr("update");
    assert.equal(r.code, 1, r.all);
    assert.match(r.err, /the one you had is back/);
    assert.equal(version(), "A better desk");
    assert.ok(await answers(port));
    assert.match(outcome(), /^failed The new version did not start/);
    assert.equal(read(join(m.home, "ocsr/config.json")), before);
    for (const f of ["desk.db", "history.db"]) assert.match(read(join(m.home, "ocsr", f)), /^SQLite format 3/);
  });
  test("changes of your own are not overwritten", async () => {
    writeFileSync(join(code.here, "LICENSE"), "mine\n");
    const r = await ocsr("update");
    assert.equal(r.code, 1);
    assert.match(r.err, /LICENSE/);
    assert.equal(read(join(code.here, "LICENSE")), "mine\n");
  });

  test("a backup made while the desk is in use brings everything back", async () => {
    const auth = { Authorization: "Bearer " + JSON.parse(read(join(m.home, "ocsr/config.json"))).key };
    const api = (method: string, path: string, body?: object) =>
      fetch(`http://127.0.0.1:${port}/api${path}`, { method, headers: auth, body: body && JSON.stringify(body) }).then(
        (r) => r.json(),
      );
    await api("PATCH", "/prefs", { fontSize: 17 });
    const ws = await api("POST", "/workspaces", { name: "Kept" });
    await api("PUT", `/workspaces/${ws.id}/file/a%20b/é.c`, { text: "int x;\n" });
    // Another database of the desk's, with what was written last still beside it, and one of the reader's own.
    const open = new DatabaseSync(join(m.home, "ocsr/history.db"));
    open.exec("pragma journal_mode=wal; create table if not exists t (x); insert into t values (42)");
    writeFileSync(join(m.home, "ocsr/workspaces", ws.id, "mine.db"), "my own");
    const file = join(dir, "desk.tar.gz");
    const made = await ocsr("backup", file);
    assert.equal(made.code, 0, made.all);
    assert.deepEqual(
      execFileSync("tar", ["-tzf", file], { encoding: "utf8" })
        .split("\n")
        .filter((f) => /^ocsr\/[^/]*\.db/.test(f))
        .sort(),
      ["ocsr/desk.db", "ocsr/history.db"],
    );
    await api("PATCH", "/prefs", { fontSize: 11 });
    await api("DELETE", `/workspaces/${ws.id}`);
    const r = await ocsr("restore", file);
    assert.equal(r.code, 0, r.all);
    assert.equal((await api("GET", "/prefs")).fontSize, 17);
    assert.equal((await api("GET", `/workspaces/${ws.id}/file/a%20b/é.c`)).text, "int x;\n");
    open.close();
    assert.equal(new DatabaseSync(join(m.home, "ocsr/history.db")).prepare("select x from t").get()!.x, 42);
    assert.equal(read(join(m.home, "ocsr/workspaces", ws.id, "mine.db")), "my own");
    assert.match(r.out, /before is in ~\/ocsr\.before-/);
    assert.equal((await ocsr("backup", join(m.home, "ocsr/x.tar.gz"))).code, 1, "not into itself");
  });
  test("a backup is all a new machine needs", async () => {
    const file = join(dir, "move.tar.gz");
    const other = place(join(dir, "new"), "git node npm");
    const at = await free();
    other.env.OCSR_PORT = String(at);
    assert.equal((await ocsr("backup", file)).code, 0);
    const r = await run(other.env, join(code.here, "ocsr"), ["restore", file]);
    assert.equal(r.code, 0, r.all);
    assert.match(r.out, /Restored +\d+ workspaces[^]*On your laptop, paste this once/);
    assert.doesNotMatch(r.out, /before is in/);
    const key = JSON.parse(read(join(m.home, "ocsr/config.json"))).key;
    assert.equal(
      (await (await fetch(`http://127.0.0.1:${at}/api/prefs`, { headers: { Authorization: "Bearer " + key } })).json())
        .fontSize,
      17,
    );
    assert.equal((await run(other.env, join(code.here, "ocsr"), ["uninstall"])).code, 0);
    assert.equal(await answers(at), false);
    assert.ok(read(join(other.home, "ocsr/config.json")), "the work stays");
  });
  test("the desk tells its window and its laptops about itself", async () => {
    const key = JSON.parse(read(join(m.home, "ocsr/config.json"))).key;
    const get = (path: string, how: RequestInit = {}) =>
      fetch(`http://127.0.0.1:${port}/api/system${path}`, { headers: { Authorization: "Bearer " + key }, ...how });
    for (const path of ["", "/disk", "/tools", "/laptop", "/backup", "/update"])
      assert.equal((await get(path, { headers: {} })).status, 401, path);
    const s = await (await get("")).json();
    assert.equal(s.commit, code.git(code.here, "log", "-1", "--format=%h"));
    assert.equal(s.runs, "background");
    assert.match(s.lines.windows, /ocsr\.ps1 \| iex$/);
    assert.ok((await (await get("/disk")).json()).free > 0);
    const file = join(dir, "bundle.tgz");
    const sent = await get("/laptop?have=older");
    assert.equal(sent.status, 200);
    writeFileSync(file, Buffer.from(await sent.arrayBuffer()));
    const version = execFileSync("tar", ["-xzOf", file, "./version"], { encoding: "utf8" }).trim();
    assert.equal((await get("/laptop?have=" + version)).status, 204, "nothing is sent twice");
    writeFileSync(file, Buffer.from(await (await get("/backup")).arrayBuffer()));
    assert.match(execFileSync("tar", ["-tzf", file], { encoding: "utf8" }), /^ocsr\/desk\.db$/m);
    const t = (await (await get("/tools")).json()).tools as { name: string; version: string; get: string }[];
    assert.match(t.find((x) => x.name === "C")!.get, /gcc/);
    assert.deepEqual(
      t.find((x) => x.name === "Rust"),
      { name: "Rust", sign: "Rs", version: "", get: "" },
      "ocsr brings it itself",
    );
  });
  test("only a backup can be restored", async () => {
    const bad = join(dir, "bad.tar.gz");
    for (const args of [
      ["-czf", bad, "-C", code.here, "docs"],
      ["-czf", bad, "-C", code.here, "--transform=s,docs,ocsr/../..,", "docs"],
    ]) {
      execFileSync("tar", args, { stdio: "ignore" });
      const r = await ocsr("restore", bad);
      assert.equal(r.code, 1);
      assert.match(r.err, /not a backup/);
    }
    writeFileSync(bad, "nonsense");
    assert.equal((await ocsr("restore", bad)).code, 1);
    assert.ok(await answers(port));
  });
  test("its code and your work are never in one folder", async () => {
    for (const home of [code.here, join(code.here, "work"), dir]) {
      const r = await run({ ...m.env, OCSR_HOME: home }, join(code.here, "ocsr"), []);
      assert.equal(r.code, 1, home);
      assert.match(r.err, /where your work goes[^]*mv .* ~\/ocsr-code && ~\/ocsr-code\/ocsr/);
    }
    assert.doesNotMatch(code.git(code.here, "status", "--porcelain"), /^\?\?/m, "and it left nothing there");
  });
  test("it says what is wrong, in words", async () => {
    assert.equal((await ocsr("doctor")).code, 0);
    await ocsr("down");
    assert.equal((await ocsr("status")).code, 3);
    const f = join(m.home, "ocsr/config.json");
    const good = read(f);
    writeFileSync(f, good.replace("{", "{,"));
    const r = await ocsr();
    assert.equal(r.code, 1);
    assert.match(r.all, /config\.json is not valid JSON/);
    assert.match((await ocsr("doctor")).out, /Settings +damaged/);
    writeFileSync(f, good);
    assert.equal((await ocsr()).code, 0);
    assert.equal((await ocsr("nonsense")).code, 1);
  });
});
