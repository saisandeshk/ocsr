// Reads what strace writes while the program runs, and makes of it what the window shows: calls with their lines, processes, what
// was waiting for what. A run may have millions of calls. Those that repeat become one, the beginning and the end of a program are
// marked so that they can be folded, and between the oldest and the newest there may be a gap.
import {
  about,
  sets,
  cause,
  fd,
  field,
  items,
  locks,
  memory,
  mild,
  naps,
  polls,
  reads,
  result,
  sort,
  split,
  starts,
  text,
  waits,
  way,
  writes,
  type Call,
  type Change,
  type Fold,
  type Gap,
  type News,
  type Open,
  type Proc,
  type Spot,
  type Sum,
} from "../../../shared/kernel.ts";
import type { Stack } from "./stacks.ts";

/** What the reader has to know about files and lines. In a test it is made up. */
export type Sight = {
  read(stack: string, exact?: boolean): Stack;
  /** Whether a file is the reader's. */ mine(path: string): boolean;
  /** Whether the lines of a program are known. */ has(program: string): boolean;
  source(path: string, line: number): string;
};
export type About = {
  /** What the first process is called. */ name?: string;
  /** The program is one that runs scripts: its own beginning lasts until it opens a file of the reader's. */ script?: boolean;
  /** The language brings something along that works on its own in between and has threads for it, as Go does. */ busy?: boolean;
  /** What 0, 1 and 2 are at first, as far as that is known. */ given?: string[];
  /** How many calls are kept from the beginning, and from the end. */ keep?: [number, number];
};
type Row = { c: Call; sign: string; sent?: boolean };
/** A program within a process: `execve` puts another one in its place. `from`: the call that did. `begun`: its first own one, or 0. */
type Image = { exe: string; from: number; begun: number; script: boolean; fold?: Fold };
type Life = {
  proc: Proc;
  /** The process, for a thread; otherwise itself. */ main: Life;
  files: Map<number, Open>;
  image: Image;
  row?: Row;
  /** What stood before "<unfinished ...>". */ half?: string;
  /** Its last rows, and the loop it is in: which row the next call would belong to. */
  recent: Row[];
  loop?: { rows: Row[]; next: number };
  end?: Row;
  /** An `execve` that found nothing. */ tried?: Call;
  /** Signals that the program has a function for. */ hears: Set<string>;
  /** Where the kernel tells of its end, which is what `pthread_join` waits at. */ tid?: string;
};
/** What went through a pipe, or one way through a connection. */
type Flow = { wrote: number; read: number; writes: { id: number; to: number }[]; shut?: number };

const LOADER = /^\/(?:usr\/)?(?:lib\S*|local\/lib)\/(?:\S*\/)?ld[-.]\S*$/;
const LIBRARY = /\.so(?:\.[\d.]+)?$/;
const SCRIPTS = /^(?:python[\d.]*|node|bash|sh|dash|zsh|perl|ruby\S*|java)$/;
/** Folders in which a program finds what it is made of, and not what it is about. */
const PARTS =
  /^\/(?:usr|lib\w*|snap|opt|sys)\/|^\/etc\/(?:ld\.so|locale|nsswitch|localtime|gai|host\.conf|ssl|bash|apt|default|apport)|^\/proc\/(?:self|sys|filesystems|\d+)\b|\/(?:site-packages|dist-packages|__pycache__|python3[\d.]*|node_modules|locale)\/|\.(?:mo|pyc|pth)$|pyvenv\.cfg$/;
const set = (s: string) => new Set(s.split(" "));
/** Calls that a library makes for its own purposes, unless the line names them. */
const HOUSE = set(
  "rt_sigaction rt_sigprocmask rt_sigreturn set_robust_list set_tid_address rseq gettid getrandom prlimit64 arch_prctl sigaltstack madvise mprotect membarrier sched_getaffinity sched_yield restart_syscall fstat newfstatat statx fcntl epoll_create1 epoll_ctl eventfd2 io_uring_setup io_uring_enter io_uring_register",
);
/** The same for programs that are not the reader's. */
const THEIRS = set(
  "stat lstat access faccessat faccessat2 uname getuid geteuid getgid getegid getpid getppid getpgrp getpgid getsid statfs fstatfs sysinfo getcwd umask fcntl ioctl lseek readlink prctl capget fadvise64 futex clock_gettime getrusage",
);
const LEAST = 5;
const LONGEST = 12;

export class Reader {
  private sight: Sight;
  private about: About;
  private rest: Buffer | null = null;
  private stack = "";
  /** It has returned; its stack may still follow. */
  private late: { row: Row; life: Life; exact: boolean; by?: number } | null = null;
  private n = 0;
  private from = 0;
  private lives = new Map<number, Life>();
  private folds: Fold[] = [];
  private spots = new Map<string, number>();
  private places: Spot[][] = [];
  private lines = new Map<string, [string, number, number]>();
  private head: Row[] = [];
  private tail: Row[] = [];
  private keep: [number, number];
  private gap?: Gap;
  private lost = new Map<number, Map<number, Open | null>>();
  private sum: Sum = { calls: 0, failed: 0, ms: 0, waits: {} };
  /** Which row a call has become part of. */
  private into = new Map<number, number>();
  private flows = new Map<string, Flow>();
  private kills = new Map<string, number>();
  private dials = new Map<string, number[]>();
  private wakes = new Map<string, number>();
  /** What a program wrote beside a descriptor when it gave it to `epoll`: only by this does it know it again. */
  private listed = new Map<string, string>();
  /** Descriptors nobody has opened here, and whose exact name only their first use tells. */
  private guessed = new Set<Open>();
  private news = {
    calls: new Set<Row>(),
    gone: new Set<number>(),
    procs: new Set<Proc>(),
    folds: new Set<Fold>(),
    places: 0,
    lines: new Set<[string, number, number]>(),
    gap: false,
  };

  constructor(sight: Sight, about: About = {}) {
    this.sight = sight;
    this.about = about;
    this.keep = about.keep ?? [8000, 12_000];
  }

  /* ── The text ──────────────────────────────────────────────────────────── */

  feed(chunk: Buffer) {
    // Line by line out of the bytes: a string cut from a larger one would keep all of that in memory.
    const b = this.rest ? Buffer.concat([this.rest, chunk]) : chunk;
    let at = 0;
    for (let end; (end = b.indexOf(10, at)) >= 0; at = end + 1) {
      if (b[at] === 32 && b[at + 1] === 62) {
        while (b[end + 1] === 32 && b[end + 2] === 62) {
          const next: number = b.indexOf(10, end + 1);
          if (next < 0) break;
          end = next;
        }
        this.stack += b.toString("latin1", at, end + 1);
      } else {
        this.settle();
        if (end > at) this.line(b.toString("latin1", at, end));
      }
    }
    this.rest = at < b.length ? Buffer.from(b.subarray(at)) : null;
  }
  /** The program is gone, and nothing follows. */
  end() {
    if (this.rest) this.feed(Buffer.from("\n"));
    this.settle();
  }
  private line(s: string, whole = true) {
    const m = /^(\d+)\s+(\d+\.\d+) /.exec(s);
    if (!m) return;
    const pid = Number(m[1]);
    const time = Number(m[2]) * 1000;
    this.from ||= time;
    const at = Math.max(0, Math.round((time - this.from) * 1000) / 1000);
    this.sum.ms = Math.max(this.sum.ms, at);
    const body = s.slice(m[0].length);
    if (body.startsWith("<... ")) {
      const life = this.life(pid);
      const row = life.row;
      if (!row || life.half === undefined) return;
      const full = life.half + body.slice(body.indexOf("resumed>") + 8);
      life.half = undefined;
      return this.back(life, row, full);
    }
    if (body.startsWith("--- ")) return this.signal(this.life(pid), at, body);
    if (body.startsWith("+++ ")) return this.over(this.life(pid), at, body);
    const open = body.indexOf("(");
    if (open < 0) return;
    const name = body.slice(0, open);
    if (!/^\w+$/.test(name)) return;
    const life = this.life(pid);
    const cut = body.endsWith("<unfinished ...>");
    const known = cut ? body.slice(0, -16).trimEnd() : body;
    // A call that waits may have been heard already, when its line had only begun.
    const row = life.row?.c.at === at && life.row.c.name === name ? life.row : this.begin(life, at, name);
    if (!cut && whole) return this.back(life, row, known);
    life.half = known;
    row.c.args = split(known, open + 1).args;
    this.asks(life, row.c);
    this.touch(row);
  }
  /** What is known by now of a line that has only begun: the call that is being waited for. */
  private glance() {
    if (!this.rest || this.rest[0] === 32) return;
    const s = this.rest.toString("latin1");
    const m = /^(\d+) +\d+\.\d+ (\w+)\(/.exec(s);
    const row = m && this.lives.get(Number(m[1]))?.row;
    if (m && !row) {
      this.settle();
      this.line(s, false);
    }
  }

  /* ── Processes ─────────────────────────────────────────────────────────── */

  private life(pid: number): Life {
    const old = this.lives.get(pid);
    if (old) return old;
    // It may speak before the call that made it has returned.
    let by: Life | undefined;
    for (const l of this.lives.values())
      if (l.row && starts.has(l.row.c.name) && (!by || l.row.c.id > by.row!.c.id)) by = l;
    return this.born(pid, by, by?.row?.c);
  }
  private born(pid: number, parent?: Life, by?: Call): Life {
    const how = by?.args.join() ?? "";
    const thread = !!parent && /CLONE_THREAD/.test(how);
    const first = this.n + 1;
    const proc: Proc = {
      pid,
      first,
      names: [[first, parent ? parent.main.proc.names.at(-1)![1] : (this.about.name ?? "")]],
      ...(parent ? { parent: parent.proc.pid, by: by?.id } : {}),
      ...(thread ? { of: parent.main.proc.pid } : {}),
    };
    const life = {
      proc,
      files: parent ? (/CLONE_FILES/.test(how) ? parent.files : new Map(parent.files)) : new Map<number, Open>(),
      image: parent?.main.image ?? { exe: "", from: 0, begun: 0, script: !!this.about.script },
      recent: [],
      hears: new Set(parent?.main.hears),
      tid: /child_tid(?:ptr)?=(0x[\da-f]+)/.exec(how)?.[1],
    } as unknown as Life;
    life.main = thread ? parent.main : life;
    if (!thread && parent) life.image = { ...parent.main.image, fold: undefined };
    if (!parent) {
      proc.given = this.about.given ?? ["", "", ""];
      proc.given.forEach((name, n) => {
        const open: Open = { name, end: n ? "w" : "r", by: 0 };
        life.files.set(n, open);
        this.guessed.add(open);
      });
    }
    if (thread && this.theirs(life.main)) proc.house = true;
    this.lives.set(pid, life);
    this.news.procs.add(proc);
    return life;
  }

  /** Whether the threads of a process are nothing the reader has asked for: those of Go or Node, or of a program like `sort`. */
  private theirs(main: Life) {
    return !!this.about.busy || (main.image.from > 1 && !this.sight.has(main.image.exe));
  }
  private begin(life: Life, at: number, name: string): Row {
    // What was going on without an end will not have one: the thread was replaced, or this line belongs to a call it left.
    const row: Row = { c: { id: ++this.n, pid: life.proc.pid, at, name, args: [] }, sign: "" };
    life.row = row;
    if (!life.image.begun) row.c.fold = life.image.fold?.id;
    if (this.head.length < this.keep[0]) this.head.push(row);
    else this.tail.push(row);
    if (this.tail.length > this.keep[1] * 1.25) this.trim();
    return row;
  }
  private touch(row: Row) {
    this.news.calls.add(row);
  }
  private back(life: Life, row: Row, full: string) {
    const c = row.c;
    const { args, end } = split(full, full.indexOf("(") + 1);
    c.args = args;
    this.asks(life, c);
    const m = /^\)?\s*= (.*?)(?: <([\d.]+)>)?$/s.exec(full.slice(end));
    if (m) c.back = m[1];
    c.took = Math.round(Number(m?.[2] ?? 0) * 1e6) / 1000;
    const e = /^(?:-1|\?) (E[A-Z\d]+|ERESTART_RESTARTBLOCK)\b/.exec(c.back ?? "");
    if (e) c.err = e[1];
    if (this.n > c.id) c.until = this.n;
    this.sum.calls++;
    this.sum.ms = Math.max(this.sum.ms, c.at + c.took);
    life.row = undefined;
    life.half = undefined;
    if (c.name === "exit_group" || c.name === "exit") {
      // Its end follows, in a line of its own.
      c.name = "end";
      c.took = c.back = c.until = undefined;
      life.end = row;
      if (life.proc.of === undefined || full.startsWith("exit(")) this.closing(life, c.id);
      this.touch(row);
      this.settle();
      return;
    }
    const by = life.files.get(about(c)?.n ?? -1)?.by;
    this.effect(life, c);
    if (life.main === life && life.proc.parent === undefined && c.took >= 1) {
      const why = cause(c);
      if (why) this.sum.waits[why] = (this.sum.waits[why] ?? 0) + c.took;
    }
    this.late = { row, life, exact: false, by };
  }

  /* ── What a call does ──────────────────────────────────────────────────── */

  /** What can be said as soon as it is asked. */
  private asks(life: Life, c: Call) {
    const { name, args } = c;
    if (locks.has(name)) {
      if (/_WAKE|_REQUEUE|UNLOCK/.test(args[1] ?? "")) this.wakes.set(life.main.proc.pid + args[0], c.id);
      else if (/_WAIT/.test(args[1] ?? ""))
        for (const l of this.lives.values())
          if (l.tid === args[0] && l.main === life.main && l !== life) c.whom = l.proc.pid;
    } else if (/^(?:kill|tkill|tgkill|rt_sigqueueinfo|pidfd_send_signal)$/.test(name))
      this.kills.set(life.proc.pid + args.find((a) => /^SIG/.test(a))!, c.id);
    else if (name === "connect") {
      const to = host(args[1]);
      const all = this.dials.get(to) ?? [];
      if (to && !all.includes(c.id)) this.dials.set(to, [...all, c.id].slice(-256));
    }
    this.learn(life, c);
  }
  /** A name that was not known, or is another one by now: a socket that has got its address, a file that was renamed. */
  private learn(life: Life, c: Call) {
    for (const f of [about(c), fd(c.args[1])]) {
      if (!f || (f !== undefined && c.name === "close" && c.back?.startsWith("-1"))) continue;
      const old = life.files.get(f.n);
      if (!old) this.put(life, c, f.n, { name: f.name, by: 0 });
      else if (this.guessed.delete(old)) {
        const { proc } = this.lives.values().next().value!;
        const given = proc.given!.slice();
        for (const [n, open] of life.files) if (open === old && n < 3) given[n] = f.name;
        old.name = f.name; // this is what it was all the time
        proc.given = given;
        this.news.procs.add(proc);
      } else if (old.name !== f.name) this.put(life, c, f.n, { ...old, name: f.name });
    }
  }
  private put(life: Life, c: Call, n: number, open: Open | null) {
    if (open) life.files.set(n, open);
    else life.files.delete(n);
    c.fds = [...(c.fds ?? []).filter((x) => x[0] !== n), [n, open]];
  }
  private effect(life: Life, c: Call) {
    const { name, args } = c;
    const n = result(c);
    if (c.err) {
      if (name === "connect" && c.err !== "EINPROGRESS") {
        const to = host(args[1]);
        this.dials.set(to, (this.dials.get(to) ?? []).filter((x) => x !== c.id)); // prettier-ignore
      }
      return;
    }
    if (starts.has(name)) {
      if (!n || n < 0) return;
      const child = this.lives.get(n);
      if (!child) this.born(n, life, c);
      else if (child.proc.by !== c.id) {
        child.proc.parent = life.proc.pid;
        child.proc.by = c.id;
        this.news.procs.add(child.proc);
      }
    } else if (name === "execve" || name === "execveat") {
      const main = life.main;
      const path = text(args.find((a) => a[0] === '"')) ?? "";
      const called = text(items(args.find((a) => a[0] === "["))[0]) || path;
      for (const [f, open] of [...life.files]) if (open.exec) this.put(life, c, f, null);
      main.hears.clear();
      main.image = {
        exe: path,
        from: c.id,
        begun: 0,
        script: main.proc.parent === undefined ? !!this.about.script : SCRIPTS.test(path.split("/").pop()!),
      };
      if (main.proc.parent !== undefined || c.id > 1) {
        main.proc.names.push([c.id + 1, called.split("/").pop()!]);
        this.news.procs.add(main.proc);
      }
    } else if (name === "pipe" || name === "pipe2")
      items(args[0]).forEach((x, i) => {
        const f = fd(x);
        if (f) this.put(life, c, f.n, { name: f.name, end: i ? "w" : "r", by: c.id, ...exec(args[1]) });
      });
    else if (name === "socketpair")
      for (const x of items(args[3])) {
        const f = fd(x);
        if (f) this.put(life, c, f.n, { name: f.name, by: c.id, ...exec(args[1]) });
      }
    else if (name === "close") {
      const f = fd(args[0]);
      if (f) {
        const old = life.files.get(f.n);
        this.put(life, c, f.n, null);
        this.shut(life, old, c.id);
      }
    } else if (name === "close_range" && !/CLOEXEC/.test(args[2] ?? "")) {
      for (const [f, open] of [...life.files])
        if (f >= Number(args[0]) && f <= Number(args[1])) {
          this.put(life, c, f, null);
          this.shut(life, open, c.id);
        }
    } else if (name === "fcntl" && args[1] === "F_SETFD") {
      const f = fd(args[0]);
      const old = f && life.files.get(f.n);
      if (old) this.put(life, c, f.n, { ...old, exec: /CLOEXEC/.test(args[2]) || undefined });
    } else if (name === "rt_sigaction") {
      if (/sa_handler=0x/.test(args[1])) life.main.hears.add(args[0]);
      else if (args[1] !== "NULL") life.main.hears.delete(args[0]);
    } else if (waits.has(name)) {
      const pid = name === "waitid" ? Number(field(args[2], "si_pid")) : n;
      if (pid) c.from = this.lives.get(pid)?.end?.c.id;
    } else if (name === "epoll_ctl") {
      const data = field(args[3], "data");
      if (data) this.listed.set(life.main.proc.pid + args[0] + data, args[2]);
    } else if (polls.has(name)) {
      if (n) this.ready(life, c);
    } else if (locks.has(name)) {
      if (c.whom) c.from = this.lives.get(c.whom)?.end?.c.id;
      else if (/_WAIT/.test(args[1] ?? "")) c.from = this.wakes.get(life.main.proc.pid + args[0]);
    } else {
      const f = fd(c.back);
      if (f) {
        const from = /^dup|^fcntl$/.test(name) ? life.files.get(fd(args[0])?.n ?? -1) : undefined;
        const old = life.files.get(f.n);
        const flags = args.slice(1).join();
        this.put(life, c, f.n, {
          name: f.name,
          ...(from?.end ? { end: from.end } : {}),
          by: c.id,
          ...(name === "dup2" || name === "dup" ? {} : exec(flags)),
        });
        if (name === "dup2" || name === "dup3") this.shut(life, old, c.id);
      }
      if (name === "accept" || name === "accept4") {
        const to = /\[(.+)->/.exec(f?.name ?? "")?.[1] ?? "";
        c.from = this.dialed(to)?.shift();
      }
    }
    if (n === undefined || !(reads.has(name) || writes.has(name))) return;
    const f = about(c);
    const out = writes.has(name);
    const on = f && way(f.name, out);
    if (!on) return;
    let flow = this.flows.get(on);
    if (!flow) this.flows.set(on, (flow = { wrote: 0, read: 0, writes: [] }));
    if (out) {
      flow.wrote += n;
      if (n) flow.writes.push({ id: c.id, to: flow.wrote });
      if (flow.writes.length > 5000) flow.writes.splice(0, 2500);
    } else if (n) {
      flow.read += n;
      const i = flow.writes.findIndex((w) => w.to >= flow.read);
      if (i >= 0) {
        c.from = flow.writes[i].id;
        flow.writes.splice(0, i);
      } else c.from = this.giving(on);
    } else c.from = flow.shut;
  }
  /** Who wants to connect to an address. A server may listen at every address there is. */
  private dialed(to: string) {
    const all = this.dials.get(to);
    if (all?.length || !/^(?:0\.0\.0\.0|\[::\]):/.test(to)) return all;
    const port = to.slice(to.lastIndexOf(":"));
    for (const [at, l] of this.dials) if (l.length && at.endsWith(port)) return l;
  }
  /** What has something for a program that waited for several at once, and who put it there. */
  private ready(life: Life, c: Call) {
    const { name, args } = c;
    const said = items(/\((.*)\)$/s.exec(c.back ?? "")?.[1]);
    const all: [string, string][] =
      /poll$/.test(name) && !name.startsWith("epoll")
        ? items(args[0]).flatMap((x) => {
            const f = field(x, "fd") ?? "";
            const y = said.find((y) => field(y, "fd") === f.split("<")[0]);
            return y ? [[f, field(y, "revents") ?? ""] as [string, string]] : [];
          })
        : /^epoll/.test(name)
          ? items(args[1]).map((x) => [
              this.listed.get(life.main.proc.pid + args[0] + field(x, "data")) ?? "",
              field(x, "events") ?? "",
            ])
          : sets(c).flatMap((set, i) => {
              const on = new RegExp(`${["in", "out", "except"][i]} \\[([\\d ]*)\\]`).exec(c.back ?? "")?.[1].split(" ");
              return set
                .filter((f) => on?.includes(f.split("<")[0]))
                .map((f) => [f, ["POLLIN", "POLLOUT", "POLLPRI"][i]] as [string, string]);
            });
    if (!all.length) return;
    c.ready = all.slice(0, 8);
    const f = fd(all[0][0])?.name;
    const on = f && way(f, false);
    if (on) {
      const flow = this.flows.get(on);
      c.from = flow?.writes.find((w) => w.to > flow.read)?.id ?? this.giving(on) ?? flow?.shut;
    } else if (f) c.from = this.dialed(/\[(.+)\]$/.exec(f)?.[1] ?? "")?.[0];
  }
  /** A write that has not returned yet, though what it wrote has been read already. */
  private giving(on: string) {
    for (const { row } of this.lives.values())
      if (row && writes.has(row.c.name) && way(about(row.c)?.name ?? "", true) === on) return row.c.id;
  }
  /** One less that could write there. The last one to go is why a reader is told that there is no more. */
  private shut(life: Life, open: Open | undefined, id: number) {
    if (!open || (open.end === "r" && sort(open.name) === "pipe")) return;
    const on = way(open.name, true);
    if (!on) return;
    const flow = this.flows.get(on);
    if (flow) flow.shut = id;
    else this.flows.set(on, { wrote: 0, read: 0, writes: [], shut: id });
  }
  private closing(life: Life, id: number) {
    for (const open of life.files.values()) this.shut(life, open, id);
  }

  private signal(life: Life, at: number, body: string) {
    const m = /^--- (SIG\w+|stopped by \w+)(?: (\{.*\}))? ---$/.exec(body);
    if (!m) return;
    const waiting = life.row; // a signal can arrive before the call it interrupts is written down as returned
    const row = this.begin(life, at, "signal");
    life.row = waiting;
    const c = row.c;
    c.args = [m[1].replace("stopped by ", ""), m[2] ?? ""];
    c.took = 0;
    const by = Number(field(m[2], "si_pid"));
    if (m[1] === "SIGCHLD") c.from = this.lives.get(by)?.end?.c.id;
    else if (by) c.from = this.kills.get(by + m[1]);
    this.late = { row, life, exact: /si_addr=/.test(m[2] ?? "") };
  }
  private over(life: Life, at: number, body: string) {
    const m = /^\+\+\+ (?:exited with (\d+)|killed by (\w+)|superseded by execve in pid (\d+))/.exec(body);
    if (!m) return;
    if (m[3]) {
      // A thread has become the whole process, and goes on under its number.
      life.row = undefined;
      return;
    }
    const row = life.end ?? this.begin(life, at, "end");
    const c = row.c;
    if (!life.end) this.closing(life, c.id);
    life.end = row;
    const open = life.row;
    if (open && open !== row && open.c.took === undefined) {
      open.c.took = Math.max(0, Math.round((at - open.c.at) * 1000) / 1000);
      open.c.back = "?";
      open.c.until = c.id;
      this.touch(open);
    }
    life.row = undefined;
    if (life.proc.house) {
      c.house = true;
      if (open) open.c.house = true;
    }
    c.args = m[2] ? ["", m[2], ...(body.includes("core dumped") ? ["core"] : [])] : [m[1]];
    c.took = Math.max(0, Math.round((at - c.at) * 1000) / 1000);
    c.fold = undefined;
    if (this.n > c.id && c.took >= 1) c.until = this.n;
    life.proc.last = c.id;
    if (m[2]) life.proc.signal = m[2];
    else life.proc.code = Number(m[1]);
    this.news.procs.add(life.proc);
    this.touch(row);
  }

  /* ── Where it belongs ──────────────────────────────────────────────────── */

  /** The stack of the last call is complete: now it can be given its line, and its place among the others. */
  private settle() {
    const late = this.late;
    const stack = this.stack;
    this.stack = "";
    if (!late) return;
    this.late = null;
    const { row, life } = late;
    const c = row.c;
    const s = stack ? this.sight.read(stack, late.exact) : undefined;
    c.fold = undefined;
    if (s?.own.length) c.place = this.place(s.own);
    this.sorted(life, c, s, late.by);
    if (c.err && !mild.has(c.err) && !c.house && c.fold === undefined) this.sum.failed++;
    if (s?.own.length && !c.house && c.name !== "signal") {
      const [path, line] = s.own[0];
      const key = path + ":" + line;
      let l = this.lines.get(key);
      if (!l) this.lines.set(key, (l = [path, line, 0]));
      l[2]++;
      this.news.lines.add(l);
    }
    if (life.proc.house && !c.house && c.fold === undefined) {
      life.proc.house = false; // it does something that is shown
      this.news.procs.add(life.proc);
    }
    this.touch(row);
    this.join(life, row);
  }
  private place(own: Spot[]) {
    const key = own.join("\n");
    let n = this.spots.get(key);
    if (n === undefined) {
      this.spots.set(key, (n = this.places.length));
      this.places.push(own);
    }
    return n;
  }
  /** Whether the reader's program asked for it, or whoever begins and ends programs, or a library for itself. */
  private sorted(life: Life, c: Call, s: Stack | undefined, by = 0) {
    const { name } = c;
    const main = life.main;
    if (name === "signal") {
      // To the one nobody listens. By the other, Go takes a thread its turn away.
      const [what] = c.args;
      const heard = main.hears.has(what) && this.sight.has(main.image.exe);
      if ((what === "SIGCHLD" && !heard) || (what === "SIGURG" && this.about.busy)) c.house = true;
      return;
    }
    if (name === "execve" || name === "execveat") {
      // `execvp` tries one folder after the other. Only the last answer matters.
      // Whoever tries the same file again does not search; but a folder can be named twice.
      const was = life.tried;
      const same = (i: number) => was?.args[i] === c.args[i];
      if (was && was.place === c.place && name === "execve" && same(1) && (was.tries || !same(0))) {
        if (c.err) c.tries = (was.tries ?? 1) + (same(0) ? 0 : 1);
        was.house = true;
        this.sum.failed--;
        const at = this.places[c.place ?? -1]?.[0];
        const l = at && this.lines.get(at[0] + ":" + at[1]);
        if (l) l[2]--;
        this.news.calls.add(this.row(was)!);
      }
      life.tried = c.err ? c : undefined;
      return;
    }
    const image = main.image;
    const loading = !!s?.modules.some((m) => LOADER.test(m));
    // By a link a program can have another name than the file it is.
    if (!image.begun && main === life && s?.modules.length && !loading) image.exe = s.modules.at(-1)!;
    const own = !!s?.own.length;
    const lines = this.sight.has(image.exe);
    if (!image.begun) {
      const begun = lines
        ? own
        : s?.modules.length && !image.script
          ? s.modules.filter((m) => m === image.exe).length > 1
          : this.shows(c);
      if (!begun) return this.fold(life, c, image.script && !loading ? "start" : "load");
      image.begun = c.id;
      image.fold = undefined;
    }
    if (own) {
      image.fold = undefined;
      const room = /MAP_STACK/.test(c.args[3] ?? "") ? "mmap" : ""; // for a thread
      const asks = name === "brk" && c.args[0] === "NULL";
      if ((HOUSE.has(name) || room || asks || (name === "ioctl" && c.err)) && !this.named(s.own, room || name))
        c.house = true;
      return;
    }
    if (writes.has(name) && (about(c)?.n ?? 9) < 3) return;
    if (starts.has(name) && !(/CLONE_THREAD/.test(c.args.join()) && this.theirs(main))) return;
    if (lines) {
      if (main === life && !this.about.busy && !loading && name !== "rt_sigreturn") return this.fold(life, c, "end");
      c.house = true;
      return;
    }
    const at = about(c)?.name ?? fd(c.back)?.name ?? text(c.args.find((a) => a[0] === '"')) ?? "";
    // It looks for a file of the reader's that is not there.
    if (c.err && /stat|access/.test(name) && !PARTS.test(at) && this.sight.mine(whole(c))) return;
    // Some close everything once more, and ask for children until there are none.
    const habit = (name === "close" && c.err) || c.err === "ECHILD";
    // Pipes from the time before its first own call are for its own threads.
    const inside = sort(at) === "pipe" && by > image.from && by < image.begun;
    const idle = (name === "poll" && c.args[2] === "0") || (/^epoll/.test(name) && c.args[3] === "0");
    const inner = starts.has(name) || HOUSE.has(name) || THEIRS.has(name) || memory.has(name);
    if (loading || inner || inside || idle || habit || PARTS.test(at) || (sort(at) === "events" && !polls.has(name)))
      c.house = true;
  }
  private row = (c: Call) => this.tail.findLast((r) => r.c === c) ?? this.head.findLast((r) => r.c === c);
  /** Whether one of the lines says what the call does: then it was meant. */
  private named(own: Spot[], name: string) {
    const word = /stat/.test(name) ? "stat" : /^rt_sig/.test(name) ? "sig" : name.replace(/\d+$/, "");
    return own.slice(0, 2).some(([path, line]) => this.sight.source(path, line).includes(word));
  }
  /** Signs that a program which is not known has come to its work. */
  private shows(c: Call) {
    const f = fd(c.back);
    if (f && !c.err && sort(f.name) === "file" && this.sight.mine(f.name) && !PARTS.test(f.name)) return true;
    if (writes.has(c.name) && (about(c)?.n ?? 9) < 3) return true;
    return !this.about.busy && (/^(?:v?fork|clone3?|socket|wait4)$/.test(c.name) || naps.has(c.name));
  }
  private fold(life: Life, c: Call, what: Fold["what"]) {
    const image = life.main.image;
    let f = image.fold;
    if (f && f.what !== what) f = undefined;
    if (!f) {
      f = { id: this.folds.length, pid: life.main.proc.pid, what, first: c.id, at: c.at, calls: 0, libs: [], ms: 0 };
      image.fold = f;
      this.folds.push(f);
    }
    f.calls++;
    f.ms = Math.round((c.at + (c.took ?? 0) - f.at) * 1000) / 1000;
    const lib = fd(c.back)?.name;
    if (lib && LIBRARY.test(lib)) f.libs.push(lib.split("/").pop()!);
    c.fold = f.id;
    this.news.folds.add(f);
  }

  /* ── Repetition ────────────────────────────────────────────────────────── */

  /** What makes two calls alike. Those that each have a story of their own are like no other. */
  private sign(c: Call) {
    const { name } = c;
    const f = about(c);
    const kind = f && sort(f.name);
    if (
      starts.has(name) ||
      name === "signal" ||
      name.startsWith("execve") ||
      (waits.has(name) && !c.err) ||
      c.took! >= 1000 ||
      c.whom ||
      (kind === "terminal" && reads.has(name))
    )
      return "";
    const n = result(c) ?? 0;
    const what = f
      ? kind === "socket"
        ? f.name.replace(/->.*|\d+(?=\])/g, "")
        : f.name
      : (c.args.find((a) => a[0] === '"') ?? (locks.has(name) ? c.args.slice(0, 2).join() : ""));
    return [name, what, c.place, c.fold, c.house, c.err, writes.has(name) || reads.has(name) ? n > 0 : 0].join("|");
  }
  private join(life: Life, row: Row) {
    const sign = (row.sign = this.sign(row.c));
    const loop = life.loop;
    if (loop) {
      const to = loop.rows[loop.next];
      if (sign && sign === to.sign) {
        this.merge(to, row);
        loop.next = (loop.next + 1) % loop.rows.length;
        return;
      }
      life.loop = undefined;
    }
    const all = life.recent;
    all.push(row);
    if (all.length > LONGEST * 3) all.shift();
    if (!sign) return void all.splice(0, all.length - 1);
    for (let k = 1; k <= LONGEST; k++) {
      const need = k === 1 ? LEAST : 3 * k;
      if (all.length < need) return;
      if (all.at(-1 - k)!.sign !== sign) continue;
      const round = all.slice(-need);
      if (!round.every((r, i) => i < k || r.sign === round[i - k].sign)) continue;
      const rows = round.slice(0, k);
      for (let i = k; i < need; i++) this.merge(rows[i % k], round[i]);
      life.loop = { rows, next: 0 };
      life.recent = [];
      return;
    }
  }
  private merge(to: Row, row: Row) {
    const [a, b] = [to.c, row.c];
    const move = reads.has(a.name) || writes.has(a.name);
    if (!a.times) {
      a.times = 1;
      if (move) a.sum = result(a) ?? 0;
    }
    a.times++;
    if (move) a.sum! += result(b) ?? 0;
    a.took = Math.round((a.took! + b.took!) * 1000) / 1000;
    a.last = { args: b.args, back: b.back };
    a.until = Math.max(a.until ?? 0, b.until ?? 0, b.id);
    if (b.fds) {
      const all = new Map<number, Open | null>([...(a.fds ?? []), ...b.fds]);
      a.fds = [...all];
    }
    this.into.set(b.id, a.id);
    if (this.into.size > 40_000) {
      let n = 20_000;
      for (const id of this.into.keys()) if (n-- > 0) this.into.delete(id);
    }
    for (const list of [this.tail, this.head]) {
      const i = list.lastIndexOf(row);
      if (i >= 0) list.splice(i, 1);
    }
    this.news.calls.delete(row);
    if (row.sent) this.news.gone.add(b.id);
    this.touch(to);
  }
  /** Which row a call is to be found in now. */
  private now(id: number | undefined) {
    for (let to; id && (to = this.into.get(id)); ) id = to; // prettier-ignore
    return id;
  }

  /* ── What is kept, and what the window has not heard yet ───────────────── */

  private trim() {
    const out = this.tail.splice(0, this.tail.length - this.keep[1]);
    // What somebody still waits for stays, however long ago it began.
    const stay = out.filter((r) => r.c.took === undefined);
    this.tail.unshift(...stay);
    this.gap ??= { from: out[0].c.id, to: 0, calls: 0, stay: [], fds: [] };
    for (const r of out) {
      if (r.c.took === undefined) continue;
      this.gap.to = Math.max(this.gap.to, r.c.id);
      this.gap.calls += r.c.times ?? 1;
      for (const [n, open] of r.c.fds ?? []) {
        let l = this.lost.get(r.c.pid);
        if (!l) this.lost.set(r.c.pid, (l = new Map()));
        l.set(n, open);
      }
      this.news.calls.delete(r);
    }
    this.news.gap = true;
  }
  private shape(): Gap | undefined {
    const g = this.gap;
    if (!g) return;
    const stay = this.tail.filter((r) => r.c.id < g.to).map((r) => r.c.id);
    return { ...g, stay, fds: [...this.lost].map(([pid, l]) => [pid, [...l] as Change[]]) };
  }
  private call = (r: Row): Call => {
    r.sent = true;
    const from = this.now(r.c.from);
    return from === r.c.from ? r.c : { ...r.c, from };
  };
  /** What is new since the last time, or nothing. */
  flush(): News | null {
    this.glance();
    const n = this.news;
    if (!n.calls.size && !n.procs.size && !n.gone.size && !n.folds.size && !n.gap) return null;
    const out: News = {
      calls: [...n.calls].map(this.call).sort((a, b) => a.id - b.id),
      gone: [...n.gone],
      procs: [...n.procs],
      folds: [...n.folds],
      places: [n.places, this.places.slice(n.places)],
      lines: [...n.lines],
      ...(n.gap ? { gap: this.shape() } : {}),
      sum: this.sum,
    };
    for (const s of [n.calls, n.gone, n.procs, n.folds, n.lines]) s.clear();
    n.places = this.places.length;
    n.gap = false;
    return out;
  }
  /** Everything, for a window that comes later. */
  whole(): News {
    return {
      calls: [...this.head, ...this.tail].map(this.call),
      gone: [],
      procs: [...this.lives.values()].map((l) => l.proc),
      folds: this.folds,
      places: [0, this.places],
      lines: [...this.lines.values()],
      gap: this.shape(),
      sum: this.sum,
    };
  }
  /** How the first process ended, for the sentence under the program. */
  get fault() {
    const root = this.lives.values().next().value;
    const id = root?.proc.signal && root.proc.last;
    if (!id) return;
    const rows = [...this.head, ...this.tail].map((r) => r.c);
    const c = rows.findLast((c) => c.id < id && c.name === "signal" && c.args[0] === root.proc.signal);
    return (
      c && { code: field(c.args[1], "si_code"), addr: field(c.args[1], "si_addr"), place: this.places[c.place ?? -1] }
    );
  }
}

/** The path a call names, from the folder it names. */
const whole = (c: Call) => {
  const path = text(c.args.find((a) => a[0] === '"')) ?? "";
  const from = /^(?:\d+|AT_FDCWD)<(\/.*)>$/.exec(c.args[0])?.[1];
  return path[0] === "/" || !from ? path : `${from}/${path}`;
};
const exec = (flags = "") => (/CLOEXEC/.test(flags) ? { exec: true as const } : {});
/** "127.0.0.1:8080" out of a socket address. */
function host(a: string | undefined) {
  const port = /htons\((\d+)\)/.exec(a ?? "")?.[1];
  const ip = /inet_(?:addr\(|pton\(AF_INET6, )"([^"]+)"/.exec(a ?? "")?.[1];
  return port && ip ? `${ip.includes(":") ? `[${ip}]` : ip}:${port}` : "";
}
