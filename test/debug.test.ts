// The debugger against real programs (test/debug/): what a window is told, over the socket a window uses.
import assert from "node:assert/strict";
import { setTimeout as sleep } from "node:timers/promises";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import WebSocket from "ws";
import type { Point, Shot, Value } from "../shared/debug.ts";
import { patience, root, startDesk, type Desk } from "./lib/desk.ts";

let d: Desk;
let ws = "";
const source = (name: string) => readFileSync(join(root, "test/debug", name), "utf8");
before(async () => {
  d = await startDesk();
  ws = (await d.api("POST", "/workspaces", { name: "debug" })).data.id;
  await d.api("POST", `/workspaces/${ws}/files`, {
    do: "write",
    path: "",
    files: Object.fromEntries(readdirSync(join(root, "test/debug")).map((f) => [f, source(f)])),
  });
});
after(() => d.stop());

/** The line of a sample that contains `text`. */
const at = (file: string, text: string) =>
  source(file)
    .split("\n")
    .findIndex((l) => l.includes(text)) + 1;
const point = (file: string, text: string, more: Partial<Point> = {}): Point => ({
  id: `${file}:${text}`,
  kind: "line",
  path: file,
  line: at(file, text),
  ...more,
});
const has = (tool: string) =>
  [...(process.env.PATH || "").split(":"), join(homedir(), ".cargo/bin")].some((p) => existsSync(join(p, tool)));

/** A window: sends, and waits for what it is told. */
async function open(window = Math.random().toString(36)) {
  const s = new WebSocket(`ws://127.0.0.1:${d.port}/ws/debug/${ws}?window=${window}`, {
    headers: { Authorization: "Bearer " + d.key },
  });
  const heard: any[] = [];
  const waits = new Set<() => void>();
  let n = 1;
  let read = 0;
  s.on("message", (m) => {
    heard.push(JSON.parse(String(m)));
    for (const w of [...waits]) w();
  });
  await new Promise((r, f) => {
    s.once("open", r);
    s.once("error", f);
  });
  const until = <T = any>(what: string, f: (m: any) => T | undefined | false | null, ms = 8_000 * patience) =>
    new Promise<T>((done, fail) => {
      const look = () => {
        while (read < heard.length) {
          const r = f(heard[read++]);
          if (r) {
            end();
            return done(r);
          }
        }
      };
      const end = () => {
        clearTimeout(t);
        waits.delete(look);
      };
      const t = setTimeout(() => {
        end();
        fail(new Error(`Waited for ${what}. Last heard: ${JSON.stringify(heard.slice(-3)).slice(0, 1500)}`));
      }, ms);
      waits.add(look);
      look();
    });
  const ask = (m: object) => {
    const id = n++;
    s.send(JSON.stringify({ ...m, n: id }));
    return new Promise<any>((done, fail) => {
      const look = () => {
        const r = heard.find((x) => x.re === id);
        if (!r) return;
        waits.delete(look);
        if (r.error) fail(new Error(r.error));
        else done(r.ok);
      };
      waits.add(look);
      look();
    });
  };
  return {
    s,
    heard,
    until,
    ask,
    /** The newest stop: after an answer, it is about that answer. */ now: () => {
      read = heard.length;
      return heard.findLast((m) => m.say === "shot").shot as Shot;
    },
    shot: () =>
      until<Shot>("a stop", (m) =>
        m.say === "shot"
          ? m.shot
          : m.say === "state" && m.state.phase === "ended"
            ? Promise.reject(new Error("It ended: " + JSON.stringify(m.state)))
            : null,
      ),
    ended: () => until("the end", (m) => m.say === "state" && m.state.phase === "ended" && m.state),
    out: () =>
      heard
        .filter((m) => m.say === "out")
        .map((m) => m.data)
        .join(""),
    /** The last words of a program may arrive after the news of its end. */
    says: async (what: RegExp) => {
      const said = () => heard.flatMap((m) => (m.say === "out" ? [m.data] : [])).join("");
      for (const end = Date.now() + 3000 * patience; !what.test(said()) && Date.now() < end;) await sleep(20);
      assert.match(said(), what);
    },
    launch: (path: string, points: Point[] = [], more: object = {}, o: object = {}) =>
      ask({ do: "launch", request: { path, ...more }, points, ...o }),
    go: (how: string) => void ask({ do: "go", how }).catch(() => {}),
    close: () => s.close(),
  };
}
const row = (rows: Value[], name: string): Value =>
  rows.find((r) => r.name === name) ?? assert.fail(`no ${name} in ${rows.map((r) => r.name)}`);
const texts = (rows: Value[]) => Object.fromEntries(rows.map((r) => [r.name, r.text]));

test("C: values read like the source, and say what changed", async () => {
  const w = await open();
  await w.ask({
    do: "want",
    views: { "*": { "locals/head": { open: true } } },
    watches: ["value * 10"],
    globals: true,
  });
  void w.launch("list.c", [point("list.c", "n->next = head")]);
  let s = await w.shot();
  assert.equal(s.title, "Stopped at a breakpoint");
  assert.deepEqual(
    s.frames.map((f) => f.name),
    ["push", "main"],
  );
  assert.deepEqual(s.frames[0].args, [
    ["head", "NULL"],
    ["value", "1"],
    ["name", '"one"'],
  ]);
  assert.equal(row(s.locals, "head").text, "NULL");
  assert.equal(row(s.watches, "value * 10").text, "10");
  assert.equal(row(s.globals as Value[], "limits").text, "{1, 2, 3}");
  assert.ok(!row(s.locals, "value").changed);
  w.go("continue");
  s = await w.shot();
  const head = row(s.locals, "head");
  assert.match(head.peek!, /^\{value = 1, name = "one", next = NULL\}$/);
  assert.deepEqual(texts(head.inside!), { value: "1", name: '"one"', next: "NULL" });
  assert.equal(row(s.globals as Value[], "made").changed, true);
  w.go("out");
  s = await w.shot();
  assert.equal(s.title, "Returned from push");
  assert.equal(s.returned!.peek, '{value = 2, name = "two", next = 0x' + s.returned!.peek!.split("0x")[1]);
  assert.equal(row(s.locals, "total").text, "not set yet");
  await w.ask({ do: "stop" });
  w.close();
});

test("C: a variable is set by hand, a line is skipped, and the program feels it", async () => {
  const w = await open();
  void w.launch("list.c", [point("list.c", "double half")]);
  let s = await w.shot();
  assert.equal(row(s.locals, "c").text, "GREEN");
  assert.equal(row(s.locals, "grid").text, "{{1, 2, 3}, {4, 5, 6}}");
  await w.ask({ do: "set", id: "locals/total", value: "40 + 2" });
  s = w.now();
  assert.equal(row(s.locals, "total").text, "42");
  await assert.rejects(w.ask({ do: "set", id: "locals/total", value: "nonsense" }), /No symbol/);
  assert.equal((await w.ask({ do: "console", text: "total * 2" })).value.text, "84");
  assert.match((await w.ask({ do: "console", text: "info line" })).text, /Line 41/);
  await assert.rejects(w.ask({ do: "console", text: "whatever" }), /No symbol "whatever"/);
  const m = await w.ask({ do: "memory", at: "total", offset: 0, count: 8 });
  assert.equal(m.size, 4);
  assert.ok(m.bytes.startsWith("2a000000"));
  await w.ask({ do: "jump", path: "list.c", line: at("list.c", "return argc") });
  s = w.now();
  assert.equal(s.frames[0].line, at("list.c", "return argc"));
  w.go("continue");
  assert.equal((await w.ended()).title, "Ended normally");
  assert.ok(!w.out().includes("total 42"));
  w.close();
});

test("breakpoints: conditions, counts, messages, functions, changes, and ones that cannot be", async () => {
  const w = await open();
  const line = "n->next = head";
  void w.launch("list.c", [
    point("list.c", line, { id: "cond", if: "value == 2" }),
    point("list.c", "made++", { id: "log", log: "made {name}: {value}" }),
    { id: "nowhere", kind: "line", path: "list.c", line: 900 },
    { id: "sum", kind: "function", name: "sum" },
    point("list.c", "total += p", { id: "third", hits: "3" }),
  ]);
  const list = await w.until("breakpoint states", (m) => m.say === "points" && m.list);
  assert.equal(list.find((p: any) => p.id === "nowhere").ok, false);
  assert.equal(list.find((p: any) => p.id === "cond").ok, true);
  let s = await w.shot();
  assert.equal(s.detail, "value == 2 is true.");
  assert.equal(row(s.locals, "value").text, "2");
  w.go("continue");
  s = await w.shot();
  assert.equal(s.title, "sum was called");
  assert.deepEqual(
    w.heard.filter((m) => m.say === "log").map((m) => m.text),
    ["made one: 1", "made two: 2", "made three: 3"],
  );
  w.go("continue");
  s = await w.shot();
  assert.equal(row(s.locals, "total").text, "5");
  await w.ask({ do: "points", list: [{ id: "watch", kind: "data", expr: "total" }] });
  w.go("continue");
  s = await w.shot();
  assert.equal(s.title, "total changed");
  assert.equal(s.detail, "From 5 to 6.");
  w.go("continue");
  s = await w.shot();
  assert.equal(s.title, "total is gone");
  await w.ask({ do: "stop" });
  w.close();
});

test("a program that runs past its breakpoints says so at its end", async () => {
  const w = await open();
  const never = point("list.c", "total += p", { if: "value == 9" });
  void w.launch("list.c", [never, point("list.c", "made++", { log: "made" })]);
  const end = await w.ended();
  assert.deepEqual([end.title, end.detail], ["Ended normally", `It never stopped at line ${never.line}.`]);
  void w.launch("list.c", [never, { id: "f", kind: "function", name: "printf_nobody_calls" }]);
  assert.equal((await w.ended()).detail, "It stopped at none of its 2 breakpoints.");
  void w.launch("list.c", [point("list.c", "double half")]);
  await w.shot();
  w.go("continue");
  assert.equal((await w.ended()).detail, undefined);
  w.close();
});

test("a crash inside the library shows the reader's own line", async () => {
  const w = await open();
  void w.launch("crash.c", [point("crash.c", "puts never", { line: 1 })], {}, {});
  const s = await w.shot();
  assert.equal(s.title, "Segmentation fault");
  assert.match(s.detail!, /null pointer.*called from length/);
  assert.equal(s.frames[s.frame].path, "crash.c");
  assert.equal(s.frames[s.frame].line, at("crash.c", "strlen(p"));
  assert.ok(s.bad);
  w.go("continue");
  const e = await w.ended();
  assert.equal(e.title, "Ended by a segmentation fault");
  await w.says(/measuring/);
  w.close();
});

test("a deadlock names the locks and the threads", async () => {
  const w = await open();
  void w.launch("deadlock.c", [point("deadlock.c", "eats")]);
  await w.until("the hint", (m) => m.say === "state" && m.state.waiting === "threads");
  await w.ask({ do: "pause" });
  const s = await w.shot();
  assert.equal(s.knot?.length, 2);
  const held = s.threads.filter((t) => t.waits?.kind === "lock");
  assert.deepEqual(held.map((t) => t.waits!.what).sort(), ["forks[0]", "forks[1]"]);
  assert.ok(held.every((t) => t.waits!.by && t.waits!.by !== t.id));
  assert.match(s.detail!, /2 threads wait for each other/);
  await w.ask({ do: "stop" });
  w.close();
});

test("an endless loop is paused, input is asked for, and children end with the session", async () => {
  const w = await open();
  void w.launch("spin.c", [point("spin.c", "printf")]);
  await w.says(/round and round/);
  await w.ask({ do: "pause" });
  const s = await w.shot();
  assert.equal(s.title, "Paused");
  assert.equal(s.frames[0].name, "main");
  void w.launch("ask.c", [point("ask.c", 'printf("sum')]);
  await w.until("waiting for input", (m) => m.say === "state" && m.state.waiting === "input");
  w.s.send(JSON.stringify({ do: "input", data: "19 23\n" }));
  const t = await w.shot();
  assert.deepEqual([row(t.locals, "a").text, row(t.locals, "b").text], ["19", "23"]);
  w.go("continue");
  await w.ended();
  await w.says(/sum 42/);
  void w.launch("ask.c", [], { stdin: "1 2\n" }, {});
  await w.shot();
  w.go("continue");
  await w.ended();
  await w.says(/sum 3/);
  void w.launch("fork.c", [point("fork.c", "return x")]);
  await w.shot();
  await w.says(/child x 2/);
  await w.ask({ do: "stop" });
  const left = () =>
    readdirSync("/proc").filter((p) => {
      try {
        return (
          /^\d+$/.test(p) &&
          readFileSync(`/proc/${p}/environ`, "utf8").includes("OCSR_DEBUG=") &&
          readFileSync(`/proc/${p}/cmdline`, "utf8").includes(`/debug/${ws}/`)
        );
      } catch {
        return false;
      }
    });
  for (const end = Date.now() + 4000 * patience; left().length; await new Promise((r) => setTimeout(r, 50)))
    if (Date.now() > end)
      assert.fail(
        "a process stayed behind: " +
          left().map((p) => readFileSync(`/proc/${p}/cmdline`, "utf8").replaceAll("\0", " ") + /State.*/.exec(readFileSync(`/proc/${p}/status`, "utf8"))), // prettier-ignore
      );
  w.close();
});

test("a window that comes back finds its program where it was", async () => {
  const a = await open("same");
  void a.launch("list.c", []);
  const one = await a.shot();
  assert.equal(one.title, "Paused at the start");
  a.s.terminate();
  const b = await open("same");
  const two = await b.shot();
  assert.equal(two.n, one.n);
  b.go("over");
  assert.equal((await b.shot()).frames[0].line, one.frames[0].line! + 1);
  await b.ask({ do: "stop" });
  b.close();
});

test("a program that does not build says what the compiler said", async () => {
  await d.api("PUT", `/workspaces/${ws}/file/broken.c`, { text: "int main(void) { return missing; }\n" });
  const w = await open();
  void w.launch("broken.c");
  const e = await w.ended();
  assert.equal(e.title, "Did not build");
  await w.says(/missing.*undeclared/);
  w.close();
});

test("C++: containers, smart pointers, the real class, and the exception", async () => {
  const w = await open();
  await w.ask({
    do: "want",
    views: { "*": { "locals/shape": { open: true }, "locals/big": { open: true, count: 2 } } },
  });
  void w.launch("box.cpp", [point("box.cpp", "first = 30"), { id: "throw", kind: "exception", name: "throw" }]);
  let s = await w.shot();
  const t = texts(s.locals);
  assert.deepEqual(
    [t.v, t.word, t.ages, t.seen, t.maybe, t.none, t.grid],
    ["{3, 1, 2, 4}", '"hello, world"', '{["ada"] = 36, ["alan"] = 41}', "{5, 6}", "4", "nothing", "{{1, 2}, {3, 4}}"],
  );
  assert.equal(row(s.locals, "ages").type, "std::map<std::string, int>");
  assert.deepEqual(texts(row(s.locals, "shape").inside!), { name: '"square"', side: "2.5" });
  const big = row(s.locals, "big");
  assert.equal(big.note, "100,000 items");
  assert.equal(big.inside!.length, 2);
  assert.ok(big.more);
  w.go("continue");
  s = await w.shot();
  assert.equal(s.title, "std::out_of_range");
  assert.match(s.detail!, /n is too large/);
  assert.equal(s.frames[s.frame].name, "risky");
  await w.ask({ do: "stop" });
  w.close();
});

test("Rust: strings, collections, enums, and a panic", { skip: !has("rustc") && "no rustc" }, async () => {
  const w = await open();
  void w.launch("shapes.rs", [point("shapes.rs", "let i = v.len()")]);
  let s = await w.shot();
  const t = texts(s.locals);
  assert.deepEqual(
    [t.word, t.slice, t.v, t.ages, t.maybe, t.none, t.shapes],
    ['"hello"', '"el"', "{1, 2, 3}", '{["ada"] = 36}', "Some(4)", "None", "[Circle(1), Rect{w: 2, h: 3}, Empty]"],
  );
  w.go("continue");
  s = await w.shot();
  assert.equal(s.title, "Panicked");
  assert.match(s.detail!, /the len is 3 but the index is \d+\. In \S+, called from \w+\.$/);
  assert.equal(s.frames[s.frame].line, at("shapes.rs", "v[i]"));
  await w.ask({ do: "stop" });
  w.close();
});

test("Python: a part of a package, and a test beside it, find the project they belong to", async () => {
  const files = {
    "shop/pay/__init__.py": "",
    "shop/pay/money.py": "def add(a, b):\n    return a + b\n",
    "shop/pay/till.py": "from .money import add\ntotal = add(2, 2)\nprint(total)\n",
    "shop/tests/test_money.py": "from pay.money import add\n\ndef test_add():\n    assert add(1, 2) == 3\n",
  };
  await d.api("POST", `/workspaces/${ws}/files`, { do: "write", path: "", files });
  const w = await open();
  for (const [path, line] of [
    ["shop/pay/till.py", 3],
    ["shop/tests/test_money.py", 4],
  ] as const) {
    void w.launch(path, [{ id: path, kind: "line", path, line }]);
    const s = await w.shot();
    assert.deepEqual([s.title, s.frames[0].path, s.frames[0].line], ["Stopped at a breakpoint", path, line]);
    w.go("continue");
    assert.equal((await w.ended()).title, "Ended normally");
  }
  w.close();
});
test("Python: objects, generators, a library call, and an exception nobody catches", async () => {
  const w = await open();
  await w.ask({
    do: "want",
    views: { "*": { "locals/orders": { open: true }, "locals/orders/0": { open: true } } },
    watches: ["len(orders)"],
  });
  void w.launch("shop.py", [point("shop.py", "bad = parse")]);
  let s = await w.shot();
  assert.equal(s.title, "Stopped at a breakpoint");
  assert.equal(row(s.locals, "seen").text, "[3, 2, 1]");
  assert.equal(row(s.locals, "till").text, "Till(coins=[1, 2], open=False)");
  assert.equal(row(s.watches, "len(orders)").text, "2");
  assert.equal(row(row(row(s.locals, "orders").inside!, "0").inside!, "name").text, "'ada'");
  await w.ask({ do: "set", id: "locals/seen", value: "[1]" });
  s = w.now();
  assert.equal(row(s.locals, "seen").text, "[1]");
  await w.ask({ do: "set", id: "locals/seen", value: "[1, 2, 3]" });
  w.now();
  w.go("over");
  s = await w.shot();
  assert.equal(s.returned?.name, "parse");
  assert.equal(row(s.locals, "bad").text, "None");
  w.go("continue");
  s = await w.shot();
  assert.equal(s.title, "IndexError");
  assert.match(s.detail!, /list index out of range/);
  w.go("continue");
  assert.equal((await w.ended()).title, "Ended with code 1");
  await w.says(/Traceback/);
  w.close();
});

test("TypeScript: classes, maps and code after an await", async () => {
  const w = await open();
  await w.ask({ do: "want", views: { "*": { "locals/queue": { open: true } } } });
  void w.launch("queue.ts", [point("queue.ts", "finished++")]);
  let s = await w.shot();
  assert.equal(s.frames[0].name, "work");
  assert.equal(row(s.locals, "job").text, '{id: 1, name: "read", done: true}');
  assert.equal(row(s.locals, "queue").inside![0].note, "2 items");
  await w.ask({ do: "set", id: "locals/finished", value: "10" });
  s = w.now();
  assert.equal(row(s.locals, "finished").text, "10");
  await w.ask({ do: "points", list: [] });
  w.go("continue");
  assert.equal((await w.ended()).title, "Ended normally");
  assert.match(w.out().replace(/\x1b\[\d+m/g, ""), /12 2/);
  assert.ok(!/Debugger|Waiting/.test(w.out()));
  w.close();
});
