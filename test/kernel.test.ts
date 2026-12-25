// What a program asks of the kernel: strace's lines read right however they arrive, calls with their lines and with what ended
// their waits, sentences that say what happened, and programs that behave under watch as they do without it. The saved outputs
// in test/kernel come from the programs beside them; in their stacks the address of a frame is its line.
import assert from "node:assert/strict";
import { chmodSync, copyFileSync, existsSync, readdirSync, readFileSync, readlinkSync, writeFileSync } from "node:fs";
import { delimiter, join } from "node:path";
import { after, before, describe, test } from "node:test";
import { gunzipSync } from "node:zlib";
import { draw, rowAt, rows, tops, under, type Want } from "../client/src/features/kernel/lanes.ts";
import * as say from "../client/src/features/kernel/say.ts";
import { Story } from "../client/src/features/kernel/story.ts";
import { Reader, type About } from "../server/modules/kernel/reader.ts";
import { bytes, fd, field, items, split, text, way, type Call, type News } from "../shared/kernel.ts";
import type { RunState } from "../shared/types.ts";
import { patience, startDesk, type Desk } from "./lib/desk.ts";
import { skip } from "./lib/kernel.ts";
import { scratch } from "./lib/scratch.ts";

const here = join(import.meta.dirname, "kernel");
const saved = (name: string) => readFileSync(join(here, name + ".txt"), "latin1").replaceAll("\r\n", "\n");
const desk = "/home/me/desk";
function reader(name: string, about: About = {}) {
  const exe = `${desk}/${name}`;
  const file = join(here, name + ".c");
  const source = existsSync(file) ? readFileSync(file, "utf8").split("\n") : [];
  return new Reader(
    {
      read: (stack) => {
        const all = [...stack.matchAll(/^ > (.+?)\((.*?)\) \[0x([\da-f]+)\]$/gm)];
        return {
          own: all.filter((m) => m[1] === exe && m[3] !== "0").map((m) => [name + ".c", parseInt(m[3], 16), m[2]]),
          modules: all.map((m) => m[1]),
        };
      },
      mine: (path) => path.startsWith(desk + "/"),
      has: (program) => program === exe,
      source: (_, line) => source[line - 1] ?? "",
    },
    { name, ...about },
  );
}
const run = (name: string, done = true) => ({ id: name, path: name + ".c", lang: "c", dir: desk, done });
/** What the window knows when it has been told everything. */
function story(name: string, output = saved(name), about?: About) {
  const r = reader(name, about);
  r.feed(Buffer.from(output, "latin1"));
  r.end();
  const w = new Story();
  w.apply({ run: run(name), all: true, ...r.whole() });
  return { r, w };
}
const line = (w: Story, c: Call | undefined) => w.places[c?.place ?? -1]?.[0]?.[1];
/** The rows as they are read: line, who, what. */
const lines = (w: Story, want: Want = {}) =>
  rows(w, want).map((r) => {
    const c = r.c;
    if (!c) return "~ " + say.plain("fold" in r ? say.folded(r.fold, w) : say.skipped(r.gap.calls));
    const who = w.procs.size > 1 ? say.plain(say.who(c.pid, w, c.id)).replace(/ \d{4,}$/, "") + ": " : "";
    return `${line(w, c) ?? "-"} ${say.failed(c) ? "! " : ""}${who}${say.plain(say.tell(c, w))}`;
  });
const find = (w: Story, what: RegExp) => {
  const c = w.calls.find((c) => c.fold === undefined && what.test(say.plain(say.tell(c, w))));
  assert.ok(c, `${what} is not among\n${lines(w).join("\n")}`);
  return c;
};

/* ── Reading ─────────────────────────────────────────────────────────────── */

test("arguments are told apart, whatever is in them", () => {
  const args = (s: string) => split(s).args;
  assert.deepEqual(args('3</tmp/a, b>, "x\\", )", 10) = 10'), ["3</tmp/a, b>", '"x\\", )"', "10"]);
  assert.deepEqual(args('[{iov_base="a]", iov_len=2}, {iov_base="b", iov_len=1}], 2)'), [
    '[{iov_base="a]", iov_len=2}, {iov_base="b", iov_len=1}]',
    "2",
  ]);
  assert.deepEqual(args("5<TCP:[127.0.0.1:80->127.0.0.1:4711]>, NULL)"), [
    "5<TCP:[127.0.0.1:80->127.0.0.1:4711]>",
    "NULL",
  ]);
  assert.deepEqual(args("1<<3, 2)"), ["1<<3", "2"]);
  assert.deepEqual(args(")"), []);
  assert.deepEqual(items("[4<pipe:[12]>, 5<pipe:[12]>]"), ["4<pipe:[12]>", "5<pipe:[12]>"]);
  assert.equal(field('{sa_family=AF_UNIX, sun_path="a, b}"}', "sun_path"), '"a, b}"');
  assert.deepEqual(fd("3</dev/pts/4<char 136:4>>"), { n: 3, name: "/dev/pts/4" });
  assert.deepEqual(fd('7</home/me/a \\"b\\">'), { n: 7, name: '/home/me/a "b"' });
  assert.deepEqual(fd("8</home/me/gone>(deleted)"), { n: 8, name: "/home/me/gone" });
  assert.equal(fd("77"), undefined);
  assert.deepEqual(bytes('"\\1\\303\\251\\n\\x7f\\0"'), { bytes: [1, 0xc3, 0xa9, 10, 127, 0], cut: false });
  assert.deepEqual(bytes('"ab"...'), { bytes: [97, 98], cut: true });
  assert.equal(text('"caf\\303\\251"'), "café");
  // What one side writes is what the other one reads.
  assert.equal(way("TCP:[a:1->b:2]", true), way("TCP:[b:2->a:1]", false));
});

test("more than thirty kinds of calls are said in words, and why some of them failed", () => {
  const { w } = story("kinds");
  const kinds = new Set(w.calls.filter((c) => c.fold === undefined && !c.house).map((c) => c.name));
  assert.ok(kinds.size > 45, `${kinds.size} kinds: ${[...kinds].join(" ")}`);
  const expected = readFileSync(join(here, "kinds.said.txt"), "utf8").trimEnd().split(/\r?\n/);
  assert.deepEqual(lines(w), expected);
  assert.equal(say.whole(w), "1 process, 118 calls, 7 failed, 5.1 ms of 44 ms waiting for a pipe, ended with 3.");
});

test("lines that arrive in pieces, and calls that others come between, make the same story", () => {
  const whole = story("pipeline").r.whole();
  const b = Buffer.from(saved("pipeline"), "latin1");
  for (const size of [1009, 64]) {
    const r = reader("pipeline");
    const w = new Story();
    w.apply({ run: run("pipeline", false), all: true, ...r.whole() });
    const tell = () => {
      const news = r.flush();
      if (news) w.apply(JSON.parse(JSON.stringify(news)));
    };
    for (let i = 0; i < b.length; i += size) {
      r.feed(b.subarray(i, i + size));
      // The window is told now and then, also in the middle of a line.
      if (i % (size * 7) === 0) tell();
    }
    r.end();
    tell();
    assert.deepEqual(w.calls, JSON.parse(JSON.stringify(whole.calls)), `in pieces of ${size}`);
    assert.deepEqual([...w.procs.values()], JSON.parse(JSON.stringify(whole.procs)));
    assert.deepEqual(w.sum, whole.sum);
  }
});

test("ls | wc: two children, a pipe between them, and who waits for whom", () => {
  const { w } = story("pipeline");
  const all = lines(w);
  for (const l of [
    "~ The loader opened 1 library, 29 calls",
    "10 pipeline: Made a pipe: reads from 4, writes to 5",
    "12 child 1: Made 1 the same as 5: the writing end of the pipe",
    "15 child 1: Became /usr/bin/ls",
    "18 child 2: Made 0 the same as 4: the reading end of the pipe",
    "21 child 2: Became /usr/bin/wc",
    "~ The loader opened 6 libraries, 87 calls",
    "- wc: Read 30 bytes from the pipe: notes.txt\\npipeline\\npipeline.c\\n",
    "- wc: Learned that nobody writes to the pipe any more: this is its end",
    "27 ! pipeline: There is no /no/such (ENOENT)",
    "- pipeline: Ended with 0. Still open: 3 (notes.txt)",
  ])
    assert.ok(all.includes(l), `${l} is not among\n${all.join("\n")}`);
  const ls = find(w, /^Wrote 30 bytes to the pipe/);
  assert.equal(find(w, /^Read 30 bytes/).from, ls.id, "the bytes come from the one who wrote them");
  const end = w.calls.find((c) => c.name === "end" && c.pid === ls.pid)!;
  assert.equal(find(w, /^Learned that nobody/).from, end.id, "the pipe ends with its last writer");
  assert.equal(find(w, /^Waited .* for ls/).from, end.id);
  assert.deepEqual([...w.lines.get("pipeline.c")!].slice(0, 4), [[7, 1], [8, 1], [10, 1], [11, 1]]); // prettier-ignore
  assert.equal(w.lines.get("pipeline.c")!.get(15), 1, "the folders in which execvp did not find it are not counted");

  // What is open, at any moment and in each of them.
  const open = (c: Call, after = true) =>
    [...w.table(c.pid, c.id, after)].sort(([a], [b]) => a - b).map(([n, o]) => `${n} ${say.plain(say.held(o, w))}`);
  const second = w.calls.filter((c) => /^clone/.test(c.name))[1];
  assert.deepEqual(open(second).slice(3), [
    "3 notes.txt",
    "4 the reading end of the pipe",
    "5 the writing end of the pipe",
  ]);
  assert.deepEqual(
    open(find(w, /^Read 30 bytes/)).filter((x) => /pipe/.test(x)),
    ["0 the reading end of the pipe"],
  );
  assert.deepEqual(
    w.writers(second.fds?.[0]?.[1]?.name ?? find(w, /^Made a pipe/).fds![0][1]!.name, end.id - 1).length,
    1,
  );
});

test("the lanes: from birth to end, and where one gives another something", () => {
  const { w } = story("pipeline");
  const all = rows(w, {});
  const g = draw(all, w);
  assert.deepEqual(g.lanes.map((l) => [l.x, l.alive, l.born?.x]), [[0, false, undefined], [1, false, 0], [2, false, 0]]); // prettier-ignore
  const [main, one] = g.lanes;
  assert.equal(all[one.born!.row].c?.name, "clone");
  assert.equal(all[one.to].c?.name, "end");
  assert.equal(main.to, all.length - 1);
  // The wait for ls stands until the row in which ls ends, and a line leads there.
  const wait = all.findIndex((r) => r.c?.name === "wait4");
  const bar = g.bars.find((b) => b.from === wait)!;
  assert.ok(bar.to >= one.to && bar.x === 0, "the wait lasts as long as the child");
  assert.ok(g.links.some((l) => l.from === one.to && l.to === wait && l.waited));
  // Rows have different heights, and each is found by its height again.
  const y = tops(all);
  for (let i = 0; i < all.length; i++) assert.equal(under(y, y[i] + 1), i);
  assert.equal(rowAt(all, 1), 0);
});

test("a server and its clients: who was heard, and what for", () => {
  const { w } = story("server");
  const all = lines(w);
  const nth = (what: RegExp, n: number) =>
    w.calls.filter((c) => c.fold === undefined && what.test(say.plain(say.tell(c, w))))[n];
  assert.ok(
    all.some((l) => /^37 server: Waited \d+ ms until the socket at :\d+ has somebody who wants to connect$/.test(l)),
  );
  assert.ok(all.some((l) => /^37 server: Waited \d+ ms until the connection with :\d+ has something to read$/.test(l)));
  assert.equal(w.call(nth(/^Accepted/, 0).from)?.name, "connect");
  assert.equal(w.call(nth(/^Accepted/, 1).from)?.name, "connect");
  assert.notEqual(nth(/^Accepted/, 0).from, nth(/^Accepted/, 1).from);
  const heard = nth(/^Read 8 bytes/, 0);
  assert.match(say.plain(say.tell(w.call(heard.from)!, w)), /^Wrote 8 bytes to the connection with :\d+: GET \/one$/);
  assert.match(all.at(-1)!, /^- server: Ended with 0\. Still open: 3 \(the socket at :\d+\), 4 \(the watch list\)$/);
  assert.deepEqual(
    say.given(heard).slice(0, 1),
    [["fd", String(fd(heard.args[0])!.n)]],
    "a number, without its addresses",
  );
  // Only some of it.
  assert.ok(lines(w, { kind: "network" }).every((l) => /connect|socket|watch list|listen|:\d+/.test(l)));
  assert.equal(lines(w, { search: "get /two" }).length, 2);
  assert.ok(!lines(w, { search: "close" }).some((l) => /ld\.so|libc/.test(l)));
  assert.match(
    lines(w, { search: "ld.so.cache" })[0],
    /Opened \/etc\/ld\.so\.cache/,
    "what is folded away is found too",
  );
  const child = [...w.procs.values()][1].pid;
  assert.ok(lines(w, { pid: child }).every((l) => /child 1: /.test(l)));
  assert.deepEqual(lines(w, { kind: "failures" }), []);
});

test("threads wait for a lock and for each other", () => {
  const { w } = story("threads");
  assert.match(say.whole(w), /^1 process with 3 more threads, \d+ calls, .* waiting for a thread to end\.$/);
  const lock = w.calls.find((c) => /^Waited .* for another thread$/.test(say.plain(say.tell(c, w))))!;
  assert.equal(line(w, lock), 11);
  assert.equal(say.plain(say.tell(w.call(lock.from)!, w)), "Woke 1 thread that waited");
  const join = find(w, /^Waited .* for thread 1 to end$/);
  assert.equal(say.plain(say.tell(w.call(join.from)!, w)), "The thread ended");
});

test("a crash is at its line, with what the kernel said about it", () => {
  const { r, w } = story("crash");
  assert.match(say.whole(w), /, ended by SIGSEGV\.$/);
  assert.deepEqual(r.fault, { code: "SEGV_MAPERR", addr: "0x8", place: [["crash.c", 16, "main"]] });
  assert.ok(lines(w).includes("16 ! SIGSEGV arrived: it followed a null pointer, to the address 0x8"));
  assert.match(lines(w).at(-1)!, /^- ! Ended by SIGSEGV/);
  assert.equal(w.lines.get("crash.c")!.get(16), undefined, "a signal is no call");
});

/* ── Long runs ───────────────────────────────────────────────────────────── */

const at = (i: number) => (1_700_000_000 + i / 10_000).toFixed(6);
const start = `9 ${at(0)} execve("${desk}/x", ["x"], 0x1) = 0 <0.0001>\n > /lib/ld-linux.so() [0x0]\n`;
const own = (n: number) => ` > ${desk}/x(main) [0x${n.toString(16)}]\n`;

test("a loop stands as one call, or as the few it goes round", () => {
  let s = start;
  for (let i = 1; i <= 1200; i++) s += `9 ${at(i)} read(3</home/me/big>, "aaaa"..., 4096) = 4096 <0.00001>\n${own(4)}`;
  s += `9 ${at(1300)} read(3</home/me/big>, "", 4096) = 0 <0.00001>\n${own(4)}`;
  for (let i = 0; i < 300; i++)
    s += `9 ${at(1400 + i * 2)} read(3</home/me/desk/a>, "x", 1) = 1 <0.00001>\n${own(6)}9 ${at(1401 + i * 2)} write(4</home/me/desk/b>, "x", 1) = 1 <0.00001>\n${own(7)}`;
  const { w } = story("x", s);
  assert.deepEqual(lines(w), [
    "- Began as x",
    "4 Read 5 MB from ~/big in 1,200 calls, 4,096 bytes each".replace("5 MB", "4.7 MB"),
    "4 Reached the end of ~/big",
    "6 Read 300 bytes from a in 300 calls, 1 byte each",
    "7 Wrote 300 bytes to b in 300 calls, 1 byte each",
  ]);
  assert.equal(w.sum.calls, 1802);
  assert.deepEqual([...w.lines.get("x.c")!], [[4, 1201], [6, 300], [7, 300]]); // prettier-ignore
});

test("of a hundred thousand calls the oldest and the newest are kept, and the window follows", () => {
  const r = reader("x", { keep: [400, 600] });
  const w = new Story();
  w.apply({ run: run("x", false), all: true, ...r.whole() });
  r.feed(Buffer.from(start));
  r.feed(Buffer.from(`9 ${at(1)} openat(AT_FDCWD<${desk}>, "log", O_WRONLY) = 3<${desk}/log> <0.00001>\n${own(3)}`));
  const began = performance.now();
  let most = 0;
  for (let i = 0; i < 25_000; i++) {
    const [n, a] = [i % 97, (k: number) => at(10 + i * 4 + k)];
    r.feed(
      Buffer.from(
        `9 ${a(0)} openat(AT_FDCWD<${desk}>, "f${n}", O_RDONLY) = 4<${desk}/f${n}> <0.00001>\n${own(5)}` +
          `9 ${a(1)} read(4<${desk}/f${n}>, "${i}", 99) = ${1 + (i % 5)} <0.00001>\n${own(6)}` +
          `9 ${a(2)} lseek(4<${desk}/f${n}>, ${i}, SEEK_SET) = ${i} <0.00001>\n${own(7)}` +
          `9 ${a(3)} close(4<${desk}/f${n}>) = 0 <0.00001>\n${own(8)}`,
      ),
    );
    if (i % 500 === 0) {
      const news = r.flush();
      if (news) w.apply(JSON.parse(JSON.stringify(news)));
      most = Math.max(most, w.calls.length);
    }
  }
  r.end();
  w.apply(JSON.parse(JSON.stringify(r.flush())));
  assert.ok(performance.now() - began < 8000 * patience, "it keeps up");
  assert.equal(w.sum.calls, 100_002);
  assert.ok(most < 3000 && w.calls.length <= 1200, `${most} at most, ${w.calls.length} at the end`);
  assert.deepEqual(w.calls, JSON.parse(JSON.stringify(r.whole().calls)), "both have the same");
  const all = lines(w);
  const gap = all.findIndex((l) => /calls in between are not kept/.test(l));
  assert.ok(gap > 300, "there is a place where they are missing");
  assert.ok(
    w.calls.every((c) => c.took !== undefined),
    "nothing is left waiting that has returned",
  );
  // Opened before the gap, and still there after it.
  assert.deepEqual([...w.table(9, w.calls.at(-1)!.id, true)].map(([n, o]) => [n, o.name]).filter(([n]) => (n as number) > 2), [[3, `${desk}/log`]]); // prettier-ignore
});

test("a reader that waits for ever is told who still holds the other end", () => {
  const s =
    start +
    `9 ${at(1)} pipe2([3<pipe:[7]>, 4<pipe:[7]>], 0) = 0 <0.00001>\n${own(3)}` +
    `9 ${at(2)} clone(child_stack=NULL, flags=SIGCHLD) = 10 <0.0001>\n${own(4)}` +
    `10 ${at(3)} close(4<pipe:[7]>) = 0 <0.00001>\n${own(5)}` +
    `10 ${at(4)} read(3<pipe:[7]>, `;
  const r = reader("x");
  r.feed(Buffer.from(s));
  const w = new Story();
  w.apply({ run: run("x", false), all: true, ...r.whole() });
  w.apply(r.flush()!);
  const c = w.calls.at(-1)!;
  assert.equal(say.plain(say.tell(c, w)), "Waits for something to read from the pipe", "before its line is complete");
  assert.match(say.hint(c, w)!, /The writing end is still open: 4 in x 9\./);
  assert.match(say.whole(w), /^2 processes, 4 calls\.$/);
  assert.deepEqual(
    draw(rows(w, {}), w).bars.map((b) => b.pending),
    [true],
  );
});

test("a program that is nowhere was looked for in every folder; the same one tried twice failed twice", () => {
  const tries = (...paths: string[]) =>
    paths
      .map(
        (p, i) =>
          `9 ${at(i + 1)} execve("${p}", ["x"], 0x1) = -1 ENOENT (No such file or directory) <0.0001>\n${own(3)}`,
      )
      .join("");
  const nowhere = story("x", start + tries("/usr/bin/nosuch", "/bin/nosuch", "/bin/nosuch", "/opt/nosuch")).w;
  assert.deepEqual(lines(nowhere), [
    "- Began as x",
    "3 ! There is no program nosuch in the 3 folders of PATH (ENOENT)",
  ]);
  assert.equal(nowhere.sum.failed, 1);
  const twice = story("x", start + tries("./nosuch", "./nosuch")).w;
  assert.equal(twice.sum.failed, 2);
  assert.ok(!lines(twice).some((l) => /PATH/.test(l)));
});

test("select says which of its descriptors has something, and what the wait was for", () => {
  const said = (s: string) => {
    const { w } = story("x", `${start}9 ${at(1)} pselect6(20, ${s}\n${own(3)}`);
    return [lines(w)[1], w.calls.at(-1)!.args.length, say.given(w.calls.at(-1)!)[1][1]];
  };
  assert.deepEqual(
    said(
      "[3<pipe:[5]> 7<TCP:[127.0.0.1:80->127.0.0.1:4711]>], [8</dev/pts/0<char 136:0>>], NULL, NULL, NULL) = 1 (in [7]) <0.020000>",
    ),
    ["3 Waited 20 ms until the connection with :4711 has something to read", 6, "[3 7]"],
  );
  assert.equal(said("[3<pipe:[5]> 4<pipe:[6]>], NULL, NULL, NULL, NULL) = 2 (in [3 4]) <0.000008>")[0], "3 Saw that 2 descriptors are ready"); // prettier-ignore
  assert.equal(said("[0</dev/pts/0<char 136:0>>], NULL, NULL, {tv_sec=0, tv_nsec=5000000}, NULL) = 0 (Timeout) <0.005000>")[0], "3 Waited 5.0 ms for the keyboard: nothing came"); // prettier-ignore
});

test("the end of a child is told by its signal only to a program that listens for it", () => {
  const signal = `9 ${at(3)} --- SIGCHLD {si_signo=SIGCHLD, si_code=CLD_EXITED, si_pid=10, si_uid=1000, si_status=0} ---\n${own(5)}`;
  const listens = `9 ${at(1)} rt_sigaction(SIGCHLD, {sa_handler=0x401136, sa_mask=[], sa_flags=0}, NULL, 8) = 0 <0.00001>\n${own(3)}`;
  const closes = `9 ${at(2)} close(3</home/me/desk/a>) = 0 <0.00001>\n${own(4)}`;
  const told = (s: string) => lines(story("x", start + s).w).filter((l) => /arrived/.test(l)).length;
  assert.equal(told(closes + signal), 0);
  assert.equal(told(listens + closes + signal), 1);
});

test("what breaks off, or was never strace's, does no harm", () => {
  for (const s of [
    "",
    "\n\n\0\0\n",
    "strace: Process 12 attached\n",
    `9 ${at(0)} <... read resumed>"x", 1) = 1 <0.1>\n`,
    `9 ${at(0)} read(3<pipe:[1]>, "abc`,
    `9 ${at(0)} read(3<pi`,
    `9 ${at(0)} ???( = ?\n9 ${at(1)} +++ exited with 0 +++\n`,
    `9 ${at(0)} write(1</dev/pts/0<char 136:0>>, "\\`,
    `9 ${at(0)} what_is_this(1, {a=[}, "]) = -1 ENOSYS (Function not implemented) <0.1>\n > \n > x\n`,
    saved("kinds").slice(5000, 20_000),
  ]) {
    const { w } = story("kinds", s);
    lines(w, { house: true });
    say.whole(w);
    draw(rows(w, {}), w);
    for (const c of w.calls) say.given(c);
  }
});

/* ── Programs ────────────────────────────────────────────────────────────── */

describe("programs", { skip }, () => {
  let d: Desk;
  let w = "";
  let ws: WebSocket;
  const windows: WebSocket[] = [];
  let out = "";
  let state: RunState | null = null;
  let wake = () => {};
  const socket = async (path: string) => {
    const s = new WebSocket(`${d.base.replace("http", "ws")}/ws/${path}/${w}`, {
      headers: { Authorization: "Bearer " + d.key },
    } as any);
    s.binaryType = "arraybuffer";
    windows.push(s);
    return s;
  };
  /** A window that has the panel open. */
  const look = async () => {
    const s = await socket("kernel");
    const w = new Story();
    s.onmessage = (e) => {
      const m = JSON.parse(typeof e.data === "string" ? e.data : gunzipSync(Buffer.from(e.data)).toString()) as News;
      if (m.calls) w.apply(m);
      wake();
    };
    await new Promise((go) => (s.onopen = go));
    return w;
  };
  let seen: Story;
  before(async () => {
    d = await startDesk();
    w = (await d.api("POST", "/workspaces", { name: "Kernel" })).data.id;
    ws = await socket("run");
    ws.onmessage = (e) => {
      if (typeof e.data !== "string") {
        out += Buffer.from(e.data as ArrayBuffer);
        return ws.send(JSON.stringify({ drawn: (e.data as ArrayBuffer).byteLength }));
      }
      const m = JSON.parse(e.data);
      if (m.state) state = m.state;
      wake();
    };
    await new Promise((go) => (ws.onopen = go));
    seen = await look();
  });
  after(async () => {
    for (const s of windows) s.close();
    await d?.stop();
  });
  const until = async (ok: () => unknown) => {
    for (const end = Date.now() + 40_000 * patience; !ok();) {
      assert.ok(Date.now() < end, `it took too long: ${JSON.stringify(state)} ${out.slice(-500)}`);
      await new Promise<void>((go) => {
        wake = go;
        setTimeout(go, 100);
      });
    }
  };
  const begin = (path: string, options: object, more: object = {}) => {
    out = "";
    state = null;
    ws.send(JSON.stringify({ do: "run", request: { path, options, ...more }, cols: 80, rows: 24 }));
  };
  const over = () => state?.phase === "done" && (!state.kernel || (seen.run?.id === state.kernel && seen.run.done));
  const put = (name: string) => copyFileSync(join(here, name), join(d.home, "workspaces", w, name));
  /** What runs in the folder of the desk: programs, and what they started. */
  const running = () =>
    readdirSync("/proc").filter((p) => {
      try {
        return /^\d+$/.test(p) && readlinkSync(`/proc/${p}/cwd`).startsWith(join(d.home, "workspaces"));
      } catch {
        return false;
      }
    });
  /** Nothing of it is left behind; what was killed gets a moment to die in. */
  const gone = async (name: string) => {
    for (let i = 0; i < 20 && running().length; i++) await new Promise((go) => setTimeout(go, 50));
    assert.deepEqual(running(), [], `${name} is gone with all of its children`);
  };
  /** Runs a program as usual and under watch, and compares what the reader gets to see. */
  const both = async (path: string, more: object = {}) => {
    const all: any[] = [];
    for (const watch of [false, true]) {
      begin(path, watch ? { watch } : {}, more);
      await until(over);
      const { ok, code, signal, message, crash, runMs } = state!;
      all.push({ ok, code, signal, message, line: crash?.line, out: out.replace(/\b\d{4,}\b/g, "N") });
      if (watch) assert.ok(runMs! < 6000 * patience, `${path} took ${runMs} ms`);
    }
    assert.deepEqual(all[1], all[0], `${path} does the same under watch`);
    return state!;
  };

  test("a pipeline, a copy, a crash and an exit code: the same output and the same end as with Run", async () => {
    for (const f of ["pipeline.c", "copy.c", "crash.c", "kinds.c", "threads.c"]) put(f);
    await both("pipeline.c");
    const all = lines(seen);
    assert.ok(
      all.some((l) => /^10 pipeline: Made a pipe/.test(l)),
      all.join("\n"),
    );
    assert.ok(all.some((l) => /wc: Read \d+ bytes from the pipe: /.test(l)));
    assert.ok(all.some((l) => /wc: Wrote \d+ bytes to the terminal/.test(l)));
    await both("copy.c", { args: "300" });
    assert.ok(lines(seen).includes("12 Wrote 300 bytes to copy.out in 300 calls, 1 byte each"), lines(seen).join("\n"));
    assert.equal((await both("crash.c")).crash?.line, 16);
    await both("kinds.c");
    assert.equal(state!.code, 3);
    await both("threads.c");
    await gone("threads.c");
  });

  test("a server with two clients", async () => {
    put("server.c");
    begin("server.c", { watch: true });
    await until(over);
    assert.equal(state!.ok, true, out);
    const c = seen.calls.find((c) => /^accept/.test(c.name) && !c.err)!;
    assert.equal(seen.call(c.from)?.name, "connect");
    assert.equal(line(seen, c), 41);
  });

  test("one that asks shows that it waits, in every window, and goes on with what is typed", async () => {
    writeFileSync(
      join(d.home, "workspaces", w, "ask.c"),
      '#include <stdio.h>\nint main(void) {\n  char b[20];\n  fgets(b, 20, stdin);\n  printf("<%s>", b);\n}\n',
    );
    begin("ask.c", { watch: true });
    const waits = (s: Story) => s.calls.at(-1)?.took === undefined && lines(s).at(-1) === "- Waits for the keyboard";
    await until(() => waits(seen));
    const late = await look();
    await until(() => waits(late));
    assert.match(say.whole(late), /now waiting for the keyboard\.$/);
    ws.send(JSON.stringify({ in: "yes\r", n: 1, by: "test" }));
    await until(() => over() && late.run?.done);
    assert.ok(lines(seen).includes("4 Read 4 bytes from the keyboard: yes\\n"), lines(seen).join("\n"));
    assert.deepEqual(late.calls, seen.calls);
    assert.match(out, /<yes/);
  });

  test("one that never ends, and one that starts processes for ever, are stopped and leave nothing", async () => {
    for (const f of ["forever.c", "forks.c"]) {
      put(f);
      begin(f, { watch: true });
      await until(() => seen.run?.path === f && seen.sum.calls > 300);
      assert.ok(running().length, "it is seen while it runs");
      ws.send(JSON.stringify({ do: "stop" }));
      await until(over);
      assert.match(state!.message!, /^Stopped/);
      await gone(f);
      assert.ok(seen.calls.length < 21_000);
    }
  });

  test("a shell script, whose programs come and go", async () => {
    const at = (f: string) => join(d.home, "workspaces", w, f);
    writeFileSync(at("a.sh"), "echo one two > w.txt\ncat w.txt | tr ' ' '\\n' | wc -l\ncat nothing.txt\n");
    await both("a.sh");
    const all = lines(seen);
    assert.ok(
      all.some((l) => /^~ The shell got itself ready/.test(l)),
      all.join("\n"),
    );
    assert.ok(all.some((l) => /Became \S*tr ' ' /.test(l)));
    assert.deepEqual(lines(seen, { kind: "failures" }), ["- ! cat: There is no nothing.txt (ENOENT)"]);
  });

  test("a program that does not build leaves the last one where it is", async () => {
    const was = seen.run?.id;
    writeFileSync(join(d.home, "workspaces", w, "no.c"), "int main(void) { return x; }\n");
    begin("no.c", { watch: true });
    await until(over);
    assert.equal(state!.ok, false);
    assert.equal(state!.kernel, undefined);
    assert.equal(seen.run?.id, was);
  });

  test("a call has its manual page, and no more is asked for by its name than that", async () => {
    const page = await d.api("GET", "/kernel/manual/read");
    assert.equal(page.status, 200);
    if (page.data) assert.match(page.data.url, /read/);
    assert.equal((await d.api("GET", "/kernel/manual/no_such_call")).data, null);
  });
});

test(
  "where watching is not allowed, one sentence says so",
  { skip: process.platform !== "linux" && "Linux only" },
  async () => {
    const bin = scratch("ocsr-kernel-bin");
    writeFileSync(
      join(bin, "strace"),
      "#!/bin/sh\necho 'strace: ptrace(PTRACE_TRACEME): Operation not permitted' >&2\nexit 1\n",
    );
    chmodSync(join(bin, "strace"), 0o755);
    const d = await startDesk({ env: { PATH: bin + delimiter + process.env.PATH } });
    try {
      const { say } = (await d.api("GET", "/kernel")).data;
      assert.match(say, /^This machine does not let one program watch another/);
    } finally {
      await d.stop();
    }
  },
);
