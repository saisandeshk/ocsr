// What makes a machine far away feel close: the one line that carries all that a window says, the letters that are shown before the shell
// has drawn them, and the answers that come along with another. The window over a slow line is in line.window.test.ts.
import assert from "node:assert/strict";
import { writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { WebSocket } from "ws";
import { newest } from "../client/src/core/newest.ts";
import { Echo, type Now } from "../client/src/features/terminal/echo.ts";
import { Tty } from "../server/modules/run/tty.ts";
import { nextOf } from "../shared/next.ts";
import { type Control, Voices } from "../shared/voices.ts";
import { type Desk, patience, startDesk } from "./lib/desk.ts";

describe("many voices on one line", () => {
  /** Two ends, and what lies between them. */
  const pair = () => {
    const heard: [number, string | Uint8Array, boolean][] = [];
    const lies: Uint8Array<ArrayBuffer>[] = [];
    const wire = { send: (b: Uint8Array<ArrayBuffer>) => lies.push(b), bufferedAmount: 0, readyState: 1 };
    const one = new Voices(wire, () => {});
    const two = new Voices(wire, (...m) => heard.push(m));
    return { one, two, heard, lies, wire, pass: () => lies.splice(0).forEach((b) => two.take(b)) };
  };
  test("what is said arrives as it was said, long or empty, letters or bytes", () => {
    const { one, heard, pass } = pair();
    const long = "\ufeffé€😀".repeat(9000);
    const bytes = Uint8Array.from({ length: 50_000 }, (_, i) => i * 7);
    one.say(1, long);
    one.say(2, "");
    one.say(3, bytes);
    one.end(1, 4004, "Gone.");
    pass();
    const of = (n: number) => heard.filter(([id]) => id === n).map(([, d, end]) => [d, end]);
    assert.deepEqual(of(1), [
      [long, false],
      ['{"code":4004,"reason":"Gone."}', true],
    ]);
    assert.deepEqual(of(2), [["", false]]);
    assert.deepEqual(of(3), [[bytes, false]]);
  });
  test("a key does not wait behind a megabyte", () => {
    const { one, heard, pass, wire } = pair();
    wire.bufferedAmount = 1e6; // the line is full
    one.say(1, "x".repeat(1e6));
    one.say(2, "a key");
    wire.bufferedAmount = 0;
    one.go();
    pass();
    assert.deepEqual(
      heard.map(([id]) => id),
      [2, 1],
    );
  });
});

describe("letters shown before the shell has drawn them", () => {
  const WAY = 100;
  /** A line as a terminal shows it, a program at the other end, and the way between them. */
  function shell(program: (key: string, line: Line) => void, prompt = () => true) {
    const line: Line = { cells: Array(40).fill(" "), x: 0, y: 0 };
    const echo = new Echo();
    let clock = 0;
    let count = 0;
    const later: { at: number; f: () => void }[] = [];
    const now = (): Now => ({ x: line.x, y: line.y, cols: 40, at: (x) => line.cells[x] ?? " " });
    const pass = (ms: number) => {
      for (const end = clock + ms; clock < end;) {
        clock++;
        for (const x of later.filter((x) => x.at === clock)) x.f();
        echo.seen(now(), clock);
      }
    };
    const press = (key: string) => {
      const n = ++count;
      echo.typed(key, now(), clock);
      echo.sent(n);
      later.push({ at: clock + 2 * WAY, f: () => echo.arrived(n, clock, prompt()) });
      later.push({ at: clock + 2 * WAY + 2, f: () => program(key, line) });
    };
    const seen = () => {
      const cells = [...line.cells];
      const s = echo.shown;
      if (s) cells.splice(s.x, s.text.length, ...s.text);
      return cells.join("").trimEnd();
    };
    return { line, press, pass, seen, echo };
  }
  type Line = { cells: string[]; x: number; y: number };
  const prompt = "$ ";
  const plain = (key: string, l: Line) => {
    if (key === "\r") Object.assign(l, { y: l.y + 1, x: 2, cells: [...prompt.padEnd(40)] });
    else if (key === "\x7f") l.x > 2 && (l.cells[--l.x] = " ");
    else if (key >= " ") l.cells[l.x++] = key;
  };
  const type = (s: ReturnType<typeof shell>, keys: string, ms = 30) =>
    [...keys].forEach((k) => (s.press(k), s.pass(ms)));

  test("the first letter of a line has to come from the program, all others stand there at once", () => {
    const s = shell(plain);
    type(s, "\r");
    s.pass(400);
    s.press("l");
    assert.equal(s.seen(), "$");
    s.pass(250);
    assert.equal(s.seen(), "$ l");
    type(s, "s -la\x7fh");
    assert.equal(s.seen(), "$ ls -lh");
    s.pass(400);
    assert.equal(s.echo.shown, null);
    assert.equal(s.seen(), "$ ls -lh");
  });
  test("what a program keeps to itself is never shown, also when it was typed ahead of its question", () => {
    let secret = false;
    const s = shell((key, l) => (secret && key !== "\r" ? undefined : plain(key, l)));
    type(s, "\rsudo true");
    s.pass(400);
    type(s, "\r");
    secret = true;
    s.pass(400);
    for (const k of "hunter2") {
      type(s, k, 90);
      assert.equal(s.seen(), "$");
    }
  });
  test("nor what is typed to a program, though that draws it: it can stop doing so, and nothing says when", () => {
    let secret = false;
    let running = false;
    const s = shell(
      (key, l) => (secret ? undefined : plain(key, l)),
      () => !running,
    );
    type(s, "\rsleep 1");
    s.pass(400);
    assert.equal(s.seen(), "$ sleep 1");
    type(s, "\r");
    running = true;
    s.pass(400);
    type(s, "abc");
    assert.equal(s.seen(), "$", "typed ahead of its question");
    s.pass(202);
    assert.equal(s.seen(), "$ abc", "the program has drawn it");
    secret = true; // on the same line, at once
    for (const k of "hunter2") {
      type(s, k, 90);
      assert.equal(s.seen(), "$ abc");
    }
  });
  test("whoever thinks for a while before the next word does not wait for its first letter", () => {
    const s = shell(plain);
    type(s, "\r");
    s.pass(400);
    type(s, "ls");
    s.pass(60_000);
    s.press(" ");
    s.press("-");
    assert.equal(s.seen(), "$ ls -");
  });
  test("a program that does something else with the keys is right, and at once", () => {
    const s = shell((key, l) => plain(key === "x" ? "y" : key, l));
    type(s, "\rab");
    s.pass(300);
    type(s, "x");
    s.pass(300);
    assert.equal(s.echo.shown, null);
    assert.equal(s.seen(), "$ aby");
  });
  test("in the end it is always what the program has drawn, whatever was typed and how fast", () => {
    let seed = 5;
    const random = (n: number) => (seed = (seed * 48271) % 2147483647) % n;
    for (let round = 0; round < 60; round++) {
      let want = "";
      const states = [want];
      const s = shell(plain);
      type(s, "\r");
      for (let i = 0; i < 40; i++) {
        const key = ["a", "b", " ", "z", "\x7f", "\x1b[D"][random(6)];
        s.press(key);
        if (key === "\x7f") want = want.slice(0, -1);
        else if (key.length === 1 && want.length < 30) want += key;
        s.pass(random(120));
        states.push(want.trimEnd());
        assert.ok(states.includes(s.seen().slice(2)), `${s.seen()} was never typed`);
        if (want.length >= 30) break;
      }
      s.pass(1000);
      assert.equal(s.echo.shown, null);
      assert.equal(s.seen(), (prompt + want).trimEnd());
    }
  });
});

test("bash is at its prompt when it is, and not while anything else could read a password", async (t) => {
  const s = new Tty({
    file: "/bin/bash",
    args: ["--norc", "-i"],
    cwd: "/tmp",
    env: { ...process.env, PS1: "$ " } as any,
    show: {},
    onExit() {},
  });
  t.after(() => s.kill("SIGKILL"));
  const is = async (want: boolean, how: string) => {
    for (const end = Date.now() + 5000 * patience; s.prompt !== want; await new Promise((r) => setTimeout(r, 20)))
      assert.ok(Date.now() < end, how);
    for (let i = 0; i < 5; i++) {
      await new Promise((r) => setTimeout(r, 40));
      assert.equal(s.prompt, want, how);
    }
  };
  await is(true, "at the beginning");
  for (const line of [
    "sleep 9",
    "read -s x",
    "read x",
    "sleep 9 & wait",
    "while :; do :; done",
    "cat",
    "bash --norc",
  ]) {
    s.write(line + "\r");
    await is(false, line);
    s.write(line.startsWith("bash") ? "exit\r" : "\x03");
    await is(true, "after " + line);
  }
});

test("of answers that overtake each other the newest stays, and only one is on its way", async () => {
  let now = 0;
  let out = 0;
  let shown = -1;
  const waits: (() => void)[] = [];
  const load = newest(async () => {
    const n = now;
    assert.equal(++out, 1);
    await new Promise<void>((done) => waits.push(done));
    out--;
    shown = n;
  });
  const all = [load(), (now++, load()), (now++, load())];
  await new Promise((r) => setTimeout(r));
  assert.equal(waits.length, 1);
  waits[0]();
  await new Promise((r) => setTimeout(r));
  assert.equal(waits.length, 2, "once more, for all that came meanwhile");
  waits[1]();
  await Promise.all(all);
  assert.deepEqual([shown, waits.length], [2, 2]);
});

describe("the desk", () => {
  let d: Desk;
  let id = "";
  const auth = () => ({ headers: { Authorization: "Bearer " + d.key } });
  before(async () => {
    d = await startDesk();
    id = (await d.api("POST", "/workspaces", { name: "Close" })).data.id;
    writeFileSync(join(d.home, "workspaces", id, "a.c"), "int a;\n");
    await d.api("PATCH", "/workspaces/" + id, {
      ide: { tabs: ["a.c", "src/b.c"], active: "a.c", folders: { docs: true } },
    });
  });
  after(() => d.stop());

  test("a workspace brings what is asked next, in the words in which it is asked, and as it would be answered", async () => {
    const { along, ...w } = (await d.api("GET", `/workspaces/${id}?along=1`)).data;
    const asked = nextOf(w);
    assert.ok(asked.includes(`/workspaces/${id}/tree?open=${encodeURIComponent('["docs","src"]')}`));
    assert.equal(along[`/workspaces/${id}/file/a.c`].text, "int a;\n");
    for (const [path, answer] of Object.entries(along)) {
      assert.ok(asked.includes(path), path);
      assert.deepEqual((await d.api("GET", path)).data, answer, path);
    }
    assert.equal((await d.api("GET", "/workspaces/" + id)).data.along, undefined, "nobody else gets it");
  });
  test("the page brings the front page, or the workspace it opens in, and no key", async () => {
    const page = async (at: string) => {
      const html = await (await fetch(`${d.base}/?key=${d.key}&at=${encodeURIComponent(at)}`)).text();
      assert.ok(!html.includes(d.key));
      return {
        html,
        along: JSON.parse(/id="along">([^<]*)</.exec(html)![1]) as Record<string, any>,
      };
    };
    const front = await page("");
    for (const p of ["/prefs", "/workspaces", "/progress", "/atlas/version"]) assert.ok(p in front.along, p);
    const work = await page("/w/" + id);
    assert.equal(work.along[`/workspaces/${id}?along=1`].name, "Close");
    assert.equal(work.along[`/workspaces/${id}/file/a.c`].text, "int a;\n");
    assert.ok((await page("/w/not-there")).along["/prefs"], "one that is gone does no harm");
    // A file in it cannot get out of the place where the answers stand.
    writeFileSync(join(d.home, "workspaces", id, "a.c"), "</script><script>alert(1)</script>");
    const evil = await page("/w/" + id);
    assert.equal(evil.along[`/workspaces/${id}/file/a.c`].text, "</script><script>alert(1)</script>");
    assert.ok(!evil.html.includes("<script>alert"));
  });
  test("the map by its version is kept for good, and by another one is not", async () => {
    const { v } = (await d.api("GET", "/atlas/version")).data;
    const kept = async (q: string) =>
      (await fetch(`${d.base}/api/atlas${q}`, auth())).headers.get("cache-control") ?? "";
    assert.match(await kept("?v=" + v), /immutable/);
    assert.doesNotMatch(await kept("?v=old"), /immutable/);
    assert.doesNotMatch(await kept(""), /immutable/);
  });
  test("one line carries a terminal, the news and what is not there; whoever has no key gets no line", async () => {
    const at = d.base.replace("http", "ws") + "/ws/all";
    const refused = new WebSocket(at);
    assert.equal(
      await new Promise((done) => refused.on("error", (e) => done(e.message))),
      "Unexpected server response: 401",
    );
    const real = new WebSocket(at, auth());
    await new Promise((done) => real.on("open", done));
    const heard = new Map<number, string>();
    const ends = new Map<number, number>();
    const wire = {
      send: (b: Uint8Array) => real.send(b),
      ...{ bufferedAmount: 0, readyState: 1 },
    };
    const all = new Voices(wire, (id, data, end) => {
      if (end) ends.set(id, JSON.parse(String(data)).code);
      else heard.set(id, (heard.get(id) ?? "") + (typeof data === "string" ? data : Buffer.from(data).toString()));
    });
    real.on("message", (b: Buffer) => all.take(new Uint8Array(b)));
    const until = async (f: () => unknown, what: string) => {
      for (const end = Date.now() + 8000 * patience; !f(); await new Promise((r) => setTimeout(r, 20)))
        assert.ok(Date.now() < end, what + ": " + JSON.stringify([...heard]).slice(0, 500));
    };
    const shell = (await d.api("POST", "/terminals/" + id, {})).data.id;
    all.tell({ open: 1, path: "/ws/events" } satisfies Control);
    all.tell({ open: 2, path: `/ws/terminal/${id}/${shell}` });
    all.tell({ open: 3, path: "/ws/nothing" });
    await until(() => ends.get(3) === 1006, "what is not there ends");
    all.say(2, JSON.stringify({ in: "echo $((6 * 7))-there\r" }));
    await until(() => heard.get(2)?.includes("42-there"), "the shell answers");
    await d.api("POST", "/workspaces", { name: "News" });
    await until(() => heard.get(1)?.includes('"name":"workspaces"'), "the news");
    all.end(2);
    all.tell({ ask: 1 });
    await until(() => heard.get(0) === '{"here":1}', "it is there");
    real.close();
  });
});
