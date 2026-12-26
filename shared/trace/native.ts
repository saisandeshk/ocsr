// Turns the recorder's bytes (native/recorder.c) into a timeline.
//
// The stream is a list of records. Numbers are little-endian base 128; signed ones are zigzag coded.
//   1 begin      where the program was loaded, where its thread storage starts, where its arguments are, how many, and how many names the environment has
//   2 point      an extra place to stop, after a call: its number, its address
//   3 output     1 or 2, length, bytes
//   4 heap       what (1 allocated, 2 freed, 3 moved, 5 mapped, 6 unmapped; 16 added when a library asked, 32 when a shared one did, 64 when it holds a file, 128 when a piece grew), address, size, for "moved" the old address
//   5 wrote      an address from the frame's top, size: stored to, whether or not the bytes changed
//   6 returns    length, the registers a function returns in, or none when it gives nothing back
//   7 signal     number, flags (1 fatal, 2 in another thread, 4 with an address), address
//   8 note       1 a thread began, 2 a child process, 3 became another program, 4 output cut; a number
//   9 paused    10 last: the next step shows how things ended    11 end: 0 exit or 1 signal, number
//   13 held      1 when it goes on where the last one ended, length, bytes: printed, but still in the buffer of stdout
//   12 others    a count and that many times an address and a length: memory of the libraries, which is not followed
//   128…  step   flags (1 the frame changed, 2 memory changed, 4 leftovers), point, [frame], [leftovers], [changes]
// Leftovers and changes are a count and that many runs: distance from the run before (at first from the top of the frame
// at the step before),
// length, bytes. Leftovers are what lay in memory when the program got it; nobody has stored them there.
// Everything before a step happened on the way to it.
import type { Fn, Loc, Member, Program, Type, Var, Whole } from "./program.ts";
import {
  atMost,
  Column,
  Timeline,
  type Frame,
  type Leak,
  type Obj,
  type State,
  type Target,
  type Value,
  type Write,
} from "./timeline.ts";
import { langOf } from "../syntax.ts";

const PAGE = 4096;
const GRAIN = 8;
/** What the C library gives its user to hold, and not to look into. Drawn, it would be the inside of somebody else's house. */
const HELD: Record<string, string> = { _IO_FILE: "an open file", __dirstream: "an open folder" };
const handle = (t: Type | undefined) => HELD[t?.name.replace(/^struct /, "") ?? ""];
/** Registers look like memory where no program has any: the whole ones, and from 512 on the ones for floating numbers. */
const register = (n: number) => (n < 17 ? 256 + 8 * n : 512 + 16 * (n - 17));
/** The ones a function gives back the way it found them. */
const KEPT = [3, 6, 12, 13, 14, 15];
const SCRATCH = 2 ** 50;
const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);
/** No program has memory above this, but it may well hold numbers that would lead there. */
const HIGHEST = 2 ** 47;
const LIST = 200;
const DEEP = 60;
/** Where C treats a whole number as a character: `c = getc(f)`, `c == 'a'`, `'a' <= c`, `isalpha(c)`, `putchar(c)`. */
const LETTERS = [
  /\b(\w+)\s*=\s*(?:f?getc|getchar)(?:_unlocked)?\s*\(/g,
  /\b(\w+)\s*(?:[=!<>]=|[<>])\s*'/g,
  /'\s*(?:[=!<>]=|[<>])\s*(\w+)/g,
  /\b(?:is(?:alnum|alpha|blank|cntrl|digit|graph|lower|print|punct|space|upper|xdigit)|tolower|toupper|f?putc|putchar)\s*\(\s*(?:\(\s*unsigned char\s*\)\s*)?(\w+)\s*[,)]/g,
];
const SHORT: Record<number, string> = {
  [-1]: "EOF",
  0: "'\\0'",
  9: "'\\t'",
  10: "'\\n'",
  13: "'\\r'",
  39: "'\\''",
  92: "'\\\\'",
};
const signals: Record<number, [string, string]> = {
  1: ["SIGHUP", "a hangup"],
  2: ["SIGINT", "an interrupt"],
  3: ["SIGQUIT", "a quit"],
  4: ["SIGILL", "an illegal instruction"],
  5: ["SIGTRAP", "a trap"],
  6: ["SIGABRT", "abort"],
  7: ["SIGBUS", "a bus error"],
  8: ["SIGFPE", "an arithmetic error, such as dividing by zero"],
  9: ["SIGKILL", "a kill"],
  10: ["SIGUSR1", "SIGUSR1"],
  11: ["SIGSEGV", "a segmentation fault"],
  12: ["SIGUSR2", "SIGUSR2"],
  13: ["SIGPIPE", "a broken pipe"],
  14: ["SIGALRM", "an alarm"],
  15: ["SIGTERM", "a request to end"],
  24: ["SIGXCPU", "its time limit"],
  25: ["SIGXFSZ", "its file size limit"],
  31: ["SIGSYS", "a forbidden system call"],
};
export const signalName = (n: number) => signals[n]?.[0] ?? `signal ${n}`;

/** Memory as a set of pages; what was never written reads as zero. */
class Memory {
  pages = new Map<number, Uint8Array>();
  private lastKey = -1;
  private last: Uint8Array = new Uint8Array();
  page(key: number) {
    if (key === this.lastKey) return this.last;
    let p = this.pages.get(key);
    if (!p) this.pages.set(key, (p = new Uint8Array(PAGE)));
    this.lastKey = key;
    return (this.last = p);
  }
  /** Puts `n` bytes at an address, keeping the ones they replace in `old`. */
  swap(at: number, from: Uint8Array, fromAt: number, n: number, old: Uint8Array | null) {
    for (let i = 0; i < n;) {
      const a = at + i;
      const key = Math.floor(a / PAGE);
      const off = a - key * PAGE;
      const k = Math.min(n - i, PAGE - off);
      const p = this.page(key);
      if (old) for (let j = 0; j < k; j++) old[fromAt + i + j] = p[off + j];
      for (let j = 0; j < k; j++) p[off + j] = from[fromAt + i + j];
      i += k;
    }
  }
  read(at: number, n: number) {
    const out = new Uint8Array(n);
    for (let i = 0; i < n;) {
      const a = at + i;
      const key = Math.floor(a / PAGE);
      const off = a - key * PAGE;
      const k = Math.min(n - i, PAGE - off);
      const p = this.pages.get(key);
      if (p) out.set(p.subarray(off, off + k), i);
      i += k;
    }
    return out;
  }
  byte(at: number) {
    const key = Math.floor(at / PAGE);
    return this.pages.get(key)?.[at - key * PAGE] ?? 0;
  }
}

type Block = {
  at: number;
  size: number;
  born: number;
  died: number;
  library: boolean;
  /** A shared library made it, and what that stores goes unseen. */ unseen: boolean;
  /** The block it was moved from. */ was: number;
  /** When its memory was first there: what is left of a block, or grew from one, is older than it is itself. */
  since: number;
  mapped: boolean;
  /** A file's: what is in it is known only when the program has come to it. */ file: boolean;
  /** What argv and envp point to. */ args?: boolean;
};
/** A variable, block or global that holds an address. `since` is when it came to be. `passed`: a parameter, which has a value from the start. */
type Owner = {
  id: string;
  at: number;
  size: number;
  type: number;
  since: number;
  name: string;
  frame: number;
  passed?: boolean;
};
type Slot = { fn: Fn; frame: number };

export class NativeTimeline extends Timeline {
  program: Program;
  private types: Type[];
  private bias = 0;
  private others: [number, number][] = [];
  private zig: boolean;
  /** Whether it has exceptions, as only C++ does. */
  private detours: boolean;
  private tls = 0;
  private memory = new Memory();
  private cursor = -1;
  private pointOf = new Column(Int32Array);
  private frameTop = new Column(Float64Array);
  private runEnd = new Column(Int32Array);
  private wroteEnd = new Column(Int32Array);
  /** Where the runs of a step begin that were stored, after the leftovers. */
  private storedFrom = new Column(Int32Array);
  private runAt = new Column(Float64Array);
  private runSize = new Column(Int32Array);
  private runFrom = new Column(Float64Array);
  private now = new Column(Uint8Array, 65536);
  private old = new Uint8Array(65536);
  private wroteAt = new Column(Float64Array);
  private wroteSize = new Column(Float64Array);
  private grains = new Map<number, number[]>();
  private large: number[] = [];
  private madeAt = new Column(Float64Array);
  private madeSize = new Column(Float64Array);
  private madeStep = new Column(Int32Array);
  /** Which of them lie in one grain of memory, and which are too large to be listed by it. */
  private madeIn = new Map<number, number[]>();
  private madeLarge: number[] = [];
  private blocks: Block[] = [];
  /** Those that are mapped now. */
  private mapped = new Set<number>();
  private blockPages = new Map<number, number[]>();
  private largeBlocks: number[] = [];
  private slots: Slot[] = [];
  private results = new Map<number, Uint8Array>();
  private fresh = true;
  private lastStop = { line: -1, call: -1 };
  private ends = [new TextDecoder(), new TextDecoder()];
  private held8 = new TextDecoder();
  private last = false;
  private returning = false;
  private failed = false;
  /** How many points the debug information gave. Those after calls come behind them, in no order. */
  private planned: number;
  /** Where the stack began. */
  private bottom = 0;
  private anchor: { at: number; stop: number[] } = { at: 0, stop: [] };

  constructor(program: Program, sources: Record<string, string>) {
    super();
    this.program = {
      ...program,
      points: {
        ...program.points,
        at: [...program.points.at],
        line: [...program.points.line],
        file: [...program.points.file],
        fn: [...program.points.fn],
        quiet: [...program.points.quiet],
      },
    };
    this.planned = program.points.at.length;
    this.zig = program.files.some((f) => f.endsWith(".zig"));
    this.detours = program.files.some((f) => langOf(f) === "cpp");
    this.types = program.types;
    this.files = program.files;
    this.sources = sources;
    // `for x in xs` makes an iterator of that name in Rust, which nobody has written.
    if (
      program.files.some((f) => f.endsWith(".rs")) &&
      !Object.values(sources).some((s) => /\blet\s+(?:mut\s+)?iter\b/.test(s))
    )
      this.hidden.add("iter");
  }

  /* ── Reading the stream ── */

  add(d: Uint8Array) {
    let i = 0;
    const number = () => {
      let r = 0;
      let m = 1;
      let b;
      do {
        b = d[i++];
        r += (b & 127) * m;
        m *= 128;
      } while (b & 128);
      return r;
    };
    const signed = () => {
      const n = number();
      return n % 2 ? -(n + 1) / 2 : n / 2;
    };
    const wrote: [number, number][] = [];
    while (i < d.length) {
      const tag = d[i++];
      if (tag & 128) {
        const p = number();
        const before = this.frameTop.n ? this.frameTop.data[this.frameTop.n - 1] : 0;
        const top = tag & 1 ? before + signed() : before;
        const n = this.length;
        const runs = (stored: boolean) => {
          let at = before;
          for (let k = number(); k > 0; k--) {
            at += signed();
            const size = number();
            this.runAt.push(at);
            this.runSize.push(size);
            this.runFrom.push(this.now.n);
            this.now.room(size);
            this.now.data.set(d.subarray(i, i + size), this.now.n);
            this.now.n += size;
            i += size;
            if (stored) this.index(at, size, n);
            at += size;
          }
        };
        if (tag & 4) runs(false);
        this.storedFrom.push(this.runAt.n);
        if (tag & 2) runs(true);
        const quiet = !(tag & 2) && !wrote.length;
        for (const [a, size] of wrote) {
          this.wroteAt.push(a + top);
          this.wroteSize.push(size);
          this.index(a + top, size, n);
        }
        wrote.length = 0;
        this.step(p, top, quiet);
      } else if (tag === 1) {
        this.bias = number();
        this.tls = number();
        const at = number();
        const count = number();
        const names = number();
        this.bottom = at - 8;
        this.heap(5, at, 8 * (count + 1), 0, 16);
        this.heap(5, at + 8 * (count + 1), 8 * (names + 1), 0, 16);
        for (const b of this.blocks) b.args = true;
        this.mapped.clear();
      } else if (tag === 2) {
        const n = number();
        const at = number();
        // Only the places of the plan are in the order of their addresses.
        this.after(n, at, atMost(this.program.points.at, at, this.planned));
      } else if (tag === 3) {
        const e = d[i++] === 2;
        const size = number();
        this.addOutput(e, this.ends[+e].decode(d.subarray(i, i + size), { stream: true }));
        i += size;
      } else if (tag === 13) {
        const more = !!d[i++];
        const size = number();
        if (!more) this.held8 = new TextDecoder();
        this.addHeld(this.held8.decode(d.subarray(i, i + size), { stream: true }), more);
        i += size;
      } else if (tag === 14) {
        const at = number();
        const size = number();
        const i = this.madeAt.n;
        this.madeAt.push(at);
        this.madeSize.push(size);
        this.madeStep.push(this.length);
        if (size > PAGE) this.madeLarge.push(i);
        else
          for (let g = Math.floor(at / GRAIN); g <= Math.floor((at + size - 1) / GRAIN); g++) {
            const l = this.madeIn.get(g);
            if (l) l.push(i);
            else this.madeIn.set(g, [i]);
          }
      } else if (tag === 4) {
        const what = d[i++];
        const op = what & 15;
        const at = number();
        const size = op === 2 ? 0 : number();
        const was = op === 3 ? number() : 0;
        this.heap(op, at, size, was, what);
      } else if (tag === 5) wrote.push([signed(), number()]);
      else if (tag === 6) {
        const size = d[i++];
        if (size && this.top >= 0) this.results.set(this.top, d.slice(i, i + size));
        this.returning = true;
        i += size;
      } else if (tag === 7) {
        const n = d[i++];
        const flags = d[i++];
        const at = number();
        const [name, words] = signals[n] ?? [`signal ${n}`, `signal ${n}`];
        if (flags & 1) this.failed = true;
        if (flags & 1)
          this.event(
            "crash",
            (flags & 2 ? "Another thread was stopped" : "Stopped") +
              ` by ${words}` +
              (flags & 4
                ? at < 65536
                  ? `: it used the address ${at ? "0x" + at.toString(16) + ", close to NULL" : "NULL"}`
                  : `: it used the address 0x${at.toString(16)}, which is not its own`
                : ""),
            this.length,
          );
        else this.event("signal", `${name} arrived`, this.length);
      } else if (tag === 8) {
        const what = d[i++];
        const n = number();
        if (what === 1)
          this.event(
            "thread",
            `Thread ${n + 1} began. Only the main thread is followed; what others change appears at its next line.`,
          );
        else if (what === 2) this.event("fork", `A child process began (${n}). Only this process is followed.`);
        else if (what === 3) this.event("exec", "The program became another program here.");
        else this.event("cut", "It printed too much. The rest of the output was not kept.");
      } else if (tag === 12) {
        this.others = Array.from({ length: number() }, () => {
          const lo = number();
          return [lo, lo + number()];
        });
      } else if (tag === 9) this.paused = true;
      else if (tag === 10) this.last = true;
      else if (tag === 11) {
        const signal = d[i++];
        const n = number();
        this.paused = false;
        this.ending = signal
          ? { ok: false, code: null, signal: signalName(n), text: `Stopped by ${signals[n]?.[1] ?? "signal " + n}` }
          : { ok: n === 0, code: n, text: n ? `Ended with exit code ${n}` : "Ended normally" };
        if (!this.events.some((e) => e.kind === "crash")) this.event("end", this.ending.text);
      } else throw new Error("The recording is damaged.");
    }
  }
  private after(n: number, at: number, near: number) {
    const p = this.program.points;
    p.at[n] = at;
    p.line[n] = p.line[near];
    p.file[n] = p.file[near];
    p.fn[n] = p.fn[near];
    p.quiet[n] = 0;
  }
  private index(at: number, size: number, step: number) {
    if (at > HIGHEST) return;
    if (size > PAGE) return void this.large.push(step);
    for (let g = Math.floor(at / GRAIN), e = Math.floor((at + size - 1) / GRAIN); g <= e; g++) {
      const l = this.grains.get(g);
      if (!l) this.grains.set(g, [step]);
      else if (l[l.length - 1] !== step) l.push(step);
    }
  }
  private heap(op: number, at: number, size: number, was: number, what: number, since = this.length - 1) {
    const n = this.length;
    const before = op === 5 || op === 6 ? this.cut(at, at + size, n) : undefined;
    if (before && what & 128) since = before.since;
    if (op === 1 || op === 5) {
      const by = { library: !!(what & 16), unseen: !!(what & 32), file: !!(what & 64), mapped: op === 5 };
      const b = this.blocks.push({ at, size, born: n, since, died: Infinity, ...by, was: -1 }) - 1;
      if (op === 5) this.mapped.add(b);
      if (size > PAGE * 16) this.largeBlocks.push(b);
      else
        for (let p = Math.floor(at / PAGE); p <= Math.floor((at + Math.max(size, 1) - 1) / PAGE); p++) {
          const l = this.blockPages.get(p);
          if (l) l.push(b);
          else this.blockPages.set(p, [b]);
        }
    } else if (op === 2) {
      const b = this.blockAt(at, n);
      if (b >= 0) this.blocks[b].died = Math.min(this.blocks[b].died, n);
    } else if (op === 3) {
      const b = this.blocks.length - 1;
      let old = -1;
      for (let i = b - 1; i >= 0 && old < 0; i--)
        if (this.blocks[i].at === was && this.blocks[i].died === Infinity) old = i;
      if (old >= 0) {
        this.blocks[old].died = n;
        this.blocks[b].was = old;
      }
    }
  }
  /** Mapped memory that goes back to the system, or is replaced. That may be only a part of a block: the rest goes on.
   *  Gives back the one that began there. */
  private cut(lo: number, hi: number, n: number) {
    let first: Block | undefined;
    for (const i of this.mapped) {
      const b = this.blocks[i];
      if (b.at >= hi || b.at + b.size <= lo) continue;
      b.died = n;
      this.mapped.delete(i);
      if (b.at === lo) first = b;
      const what = (b.library ? 16 : 0) + (b.unseen ? 32 : 0) + (b.file ? 64 : 0);
      if (b.at < lo) this.heap(5, b.at, lo - b.at, 0, what, b.since);
      if (b.at + b.size > hi) this.heap(5, hi, b.at + b.size - hi, 0, what, b.since);
    }
    return first;
  }
  private step(p: number, top: number, quiet: boolean) {
    const points = this.program.points;
    const f = points.fn[p];
    const fn = this.program.functions[f];
    const at = points.at[p];
    const entry = at === fn.low;
    if (this.returning && !this.last && this.top >= 0) this.leave();
    this.returning = false;
    let slot = this.slots[this.top];
    if (this.last) {
      this.fresh = true;
    } else if (entry) {
      while (slot && slot.frame <= top && this.near(slot.frame, top)) {
        this.leave();
        slot = this.slots[this.top];
      }
      this.slots[this.enter(fn.name)] = { fn, frame: top };
    } else {
      let c = this.top;
      while (c >= 0 && (this.slots[c].frame !== top || this.slots[c].fn !== fn)) c = this.calls[c].parent;
      if (c < 0) {
        while (slot && slot.frame <= top && this.near(slot.frame, top)) {
          this.leave();
          slot = this.slots[this.top];
        }
        this.slots[this.enter(fn.name)] = { fn, frame: top };
      } else while (this.top !== c) this.leave();
    }
    this.pointOf.push(p);
    this.frameTop.push(top);
    this.runEnd.push(this.runAt.n);
    this.wroteEnd.push(this.wroteAt.n);
    const n = this.length;
    const line = points.line[p];
    const prev = n - 1;
    const again = prev >= 0 && this.callOf.data[prev] === this.top && points.at[this.pointOf.data[prev]] >= at;
    const stop = this.last
      ? (!quiet && this.failed) || line !== this.lastStop.line || this.top !== this.lastStop.call
      : !points.quiet[p] && (line !== this.lastStop.line || this.top !== this.lastStop.call || again);
    if (stop) this.lastStop = { line, call: this.top };
    this.addStep(line, points.file[p], this.top, stop);
  }
  /** Two frames on the same stack. A coroutine or a signal handler may run on another. */
  private near(a: number, b: number) {
    return Math.abs(a - b) < 2 ** 30;
  }

  /* ── Moving ── */

  private seek(n: number) {
    const end = (k: number) => (k < 0 ? 0 : this.runEnd.data[Math.min(k, this.runEnd.n - 1)]);
    const target = end(n);
    let at = end(this.cursor);
    this.cursor = n;
    if (this.old.length < this.now.data.length) {
      const o = new Uint8Array(this.now.data.length);
      o.set(this.old);
      this.old = o;
    }
    while (at > target) {
      at--;
      this.memory.swap(this.runAt.data[at], this.old, this.runFrom.data[at], this.runSize.data[at], null);
    }
    while (at < target) {
      this.memory.swap(this.runAt.data[at], this.now.data, this.runFrom.data[at], this.runSize.data[at], this.old);
      at++;
    }
  }

  /* ── Who wrote it ── */

  private hits(step: number, at: number, size: number) {
    for (let i = this.storedFrom.data[step]; i < this.runEnd.data[step]; i++)
      if (this.runAt.data[i] < at + size && this.runAt.data[i] + this.runSize.data[i] > at) return true;
    return this.noted(step, at, size);
  }
  /** Whether a store to these bytes was seen as such, not by what it changed. */
  private noted(step: number, at: number, size: number) {
    for (let i = step ? this.wroteEnd.data[step - 1] : 0; i < this.wroteEnd.data[step]; i++)
      if (this.wroteAt.data[i] < at + size && this.wroteAt.data[i] + this.wroteSize.data[i] > at) return true;
    return false;
  }
  /** The last step in (since, n] whose memory shows a store to these bytes, or -1. */
  private written(at: number, size: number, since: number, n: number): number {
    if (!(at >= 0 && at + size <= HIGHEST)) return -1;
    let best = -1;
    const look = (l: number[]) => {
      for (let i = atMost(l, n); i >= 0 && l[i] > since && l[i] > best; i--)
        if (this.hits(l[i], at, size)) {
          best = l[i];
          return;
        }
    };
    if (size > PAGE) {
      for (let k = n; k > since; k--) if (this.hits(k, at, size)) return k;
      return -1;
    }
    for (let g = Math.floor(at / GRAIN), e = Math.floor((at + Math.max(size, 1) - 1) / GRAIN); g <= e; g++) {
      const l = this.grains.get(g);
      if (l) look(l);
    }
    look(this.large);
    return best;
  }
  /** When a variable came to be. What a call passes on the stack is written just before the call begins. */
  private beginsCall(id: string, frame: number, n: number) {
    const [call, i] = id.slice(1).split(".").map(Number);
    const passed = this.isPassed(this.slots[call].fn.vars[i], frame);
    if (passed) return { since: this.calls[call].start - 1, passed };
    // Everything it has ever been, or what it is to someone who stands at step n.
    const at = n < Infinity ? this.stack(n).find((x) => x.call.id === call)?.at : undefined;
    return { since: this.began(call, i, at ?? this.calls[call].end) };
  }
  /** What a caller passes on the stack is there from the start. What it passes in a register the function stores first. */
  private isPassed(v: Var | undefined, frame: number) {
    return (
      !!v &&
      (!!v.where || !!v.param) &&
      !(!v.where && v.loc.in === "frame" && !v.loc.then && this.resolve(v.loc, frame) < frame)
    );
  }
  /** Zig fills what is `undefined` with this byte, which tells no more than if nothing had been stored. */
  private blank(at: number, size: number, n: number) {
    if (!this.zig || !size || size > PAGE) return false;
    for (let i = 0; i < size; i++) if (this.memory.byte(at + i) !== 0xaa) return false;
    if (size > 1) return true;
    // A single byte may well be meant. It is not when others came with it.
    const k = this.written(at, 1, -1, n);
    const wide = (from: number, to: number, starts: Column<Float64Array>, sizes: Column<any>) => {
      for (let i = from; i < to; i++)
        if (sizes.data[i] > 1 && starts.data[i] <= at && starts.data[i] + sizes.data[i] > at) return true;
      return false;
    };
    return (
      k >= 0 &&
      (wide(k ? this.runEnd.data[k - 1] : 0, this.runEnd.data[k], this.runAt, this.runSize) ||
        wide(k ? this.wroteEnd.data[k - 1] : 0, this.wroteEnd.data[k], this.wroteAt, this.wroteSize))
    );
  }
  /** The last step up to n at which a constructor began to make what lies here, or -1. */
  private made(at: number, size: number, n: number): number {
    const last = atMost(this.madeStep.data, n, this.madeStep.n);
    let best = -1;
    for (const l of [this.madeIn.get(Math.floor(at / GRAIN)) ?? [], this.madeLarge])
      for (let i = atMost(l, last); i >= 0 && l[i] > best; i--)
        if (this.madeAt.data[l[i]] <= at && this.madeAt.data[l[i]] + this.madeSize.data[l[i]] >= at + size) best = l[i];
    return best < 0 ? -1 : this.madeStep.data[best];
  }
  /** Whether anything was stored here since its owner came to be. A moved block keeps what it held. */
  private isSet(at: number, size: number, o: Owner, n: number): boolean {
    if (this.blank(at, size, n)) return false;
    const made = this.made(at, size, n);
    // What nobody has stored to is still zero where it was from the start.
    if (made > o.since)
      return this.written(at, size, made, n) >= 0 || (/^[gs]/.test(o.id) && this.written(at, size, -1, made) < 0);
    const b = o.id[0] === "b" ? this.blocks[Number(o.id.slice(1))] : undefined;
    const was = b && this.blocks[b.was];
    // What arrived in a block when it was moved there is known if it was known before.
    const moved = !!was && at - b.at < was.size;
    if (o.passed || this.written(at, size, moved ? b.born : o.since, n) >= 0) return true;
    if (!b) return o.id[0] === "g" || o.id[0] === "s";
    if ((b.mapped && !b.file) || b.unseen || this.noted(b.born, at, size)) return true;
    if (!moved) return false;
    // At the step that moved it, malloc writes notes of its own into the old block.
    const then = was.at + at - b.at;
    const before = { ...o, id: "b" + b.was, at: was.at, size: was.size, since: was.since };
    return this.noted(b.born, then, size) || this.isSet(then, size, before, b.born - 1);
  }

  /* ── Where things are ── */

  private blockAt(at: number, n: number): number {
    const l = this.blockPages.get(Math.floor(at / PAGE));
    let best = -1;
    const inside = (b: Block) => b.born <= n && at >= b.at && at < b.at + Math.max(b.size, 1);
    if (l) {
      let i = l.length - 1;
      if (l.length > 32) {
        let lo = 0;
        while (lo < i) {
          const m = (lo + i + 1) >> 1;
          if (this.blocks[l[m]].born <= n) lo = m;
          else i = m - 1;
        }
      }
      for (let k = 0; i >= 0 && k < 4096; i--, k++)
        if (inside(this.blocks[l[i]])) {
          best = l[i];
          break;
        }
    }
    for (let i = this.largeBlocks.length - 1; i >= 0; i--)
      if (this.largeBlocks[i] > best && inside(this.blocks[this.largeBlocks[i]])) return this.largeBlocks[i];
    return best;
  }
  private type(i: number): Type | undefined {
    let t = this.types[i];
    while (t?.k === "alias") t = this.types[t.to];
    return t;
  }
  private resolve(l: Loc, frame: number, saved?: Map<number, number>, then = l.then): number {
    let at =
      l.in === "frame"
        ? l.at + frame
        : l.in === "fixed"
          ? l.at + this.bias
          : l.in === "thread"
            ? l.at + this.tls
            : (saved?.get(l.at) ?? register(l.at));
    for (const t of then || []) at = t === "*" ? this.word(at) : at + t;
    return at;
  }
  private word(at: number) {
    let v = 0;
    for (let i = 7; i >= 0; i--) v = v * 256 + this.memory.byte(at + i);
    return v;
  }
  private counts(t: Type & { k: "array" }, frame: number) {
    return t.counts.map((c) => (typeof c === "number" ? c : this.countAt(c, frame)));
  }
  // The bound of a variable-length array is a number kept in the frame; its location ends in the one to add.
  private countAt(l: Loc, frame: number) {
    const then = l.then || [];
    const more = then.at(-1);
    const at = this.resolve({ ...l, then: then.slice(0, -1) }, frame);
    return Math.max(
      0,
      Math.min(2 ** 31, (then.length > 1 ? at : this.word(at)) + (typeof more === "number" ? more : 0)),
    );
  }
  private sizeOf(i: number, frame = 0): number {
    const t = this.type(i);
    return !t
      ? 1
      : t.k === "array"
        ? this.counts(t, frame).reduce((n, c) => n * Math.max(c, 0), this.sizeOf(t.of, frame))
        : t.size || 1;
  }

  /** Pages that Zig's own allocators cut into pieces. What a piece is only the pointers to it say. */
  private pool(b: number, n: number) {
    return this.zig && this.blocks[b].mapped && !this.blocks[b].args && this.blocks[b].died > n;
  }
  /** Constants, temporaries, pieces of a pool and what belongs to a caller who is not the reader's have no name, only a
   *  place. The id says which it is (k, u, m or f), where, how large, and in which call or block. */
  private nameless(id: string) {
    const [at, size, of] = id.slice(1).split(".");
    const since = id[0] === "u" ? this.calls[Number(of)].start : id[0] === "m" ? this.blocks[Number(of)].born : 0;
    return { at: parseInt(at, 36), size: Number(size), since: since - 1, passed: id[0] === "k" || id[0] === "m" };
  }
  private unnamed(at: number, size: number, n: number, alive = false): Owner | undefined {
    const id = `${at.toString(36)}.${size}`;
    const found = (id: string): Owner => ({ id, type: -1, name: "", frame: 0, ...this.nameless(id) });
    const b = this.blockAt(at, n);
    if (b >= 0 && this.pool(b, n)) return found(`m${id}.${b}`);
    if (this.elsewhere(at)) return;
    if (!this.onStack(at)) return this.memory.pages.has(Math.floor(at / PAGE)) ? found("k" + id) : undefined;
    const all = this.stack(n);
    const i = all.findIndex((x) => at < this.slots[x.call.id].frame);
    if (i < 0) return found("f" + id);
    const { call, at: step } = all[i];
    const here = this.program.points.at[this.pointOf.data[step]];
    const { fn, frame } = this.slots[call.id];
    const places = fn.vars.filter((v) => !v.where && v.loc.in === "frame" && !v.loc.then);
    // A function that calls no other may use some room below the stack pointer. Then it has variables there.
    const sp = this.word(register(7));
    const end = i ? 0 : places.some((v) => frame + v.loc.at < sp) ? sp - 128 : sp;
    // What was a variable, in a block that has ended, is one no more.
    const was = places.some(
      (v) =>
        at >= frame + v.loc.at &&
        at < frame + v.loc.at + this.sizeOf(v.type, frame) &&
        v.scope &&
        !within(v.scope, here) &&
        this.firstIn(call.id, v.scope, n) < n,
    );
    return at < end || (was && !alive) ? undefined : found(`u${id}.${call.id}`);
  }
  /** Whether a library keeps this memory. What is in it is not known. */
  private elsewhere(at: number) {
    return this.others.some(([lo, hi]) => at >= lo && at < hi);
  }

  /* ── Values ── */

  private place(o: Owner, at: number, size: number, type: number, bits?: [number, number]) {
    return `${o.id}/${at.toString(36)}/${size}/${type}/${o.frame.toString(36)}${bits ? `/${bits[0]}/${bits[1]}` : ""}`;
  }
  private owner(id: string, frame: number, n = Infinity): Owner {
    const base = { id, size: 0, type: -1, name: "", at: 0, frame: 0 };
    return id[0] === "b"
      ? { ...base, since: this.blocks[Number(id.slice(1))].since }
      : id[0] === "c"
        ? { ...base, ...this.beginsCall(id, frame, n) }
        : /^[kumf]/.test(id)
          ? { ...base, ...this.nameless(id) }
          : { ...base, since: 0 };
  }
  private parse(place: string, n?: number) {
    const [id, at, size, type, frame, bit, width] = place.split("/");
    const top = parseInt(frame, 36);
    const o = this.owner(id, top, n);
    return {
      o: { ...o, frame: top },
      at: parseInt(at, 36),
      size: Number(size),
      type: Number(type),
      bits: bit === undefined ? undefined : ([Number(bit), Number(width)] as [number, number]),
    };
  }

  private value(
    name: string,
    type: number,
    at: number,
    o: Owner,
    n: number,
    depth = 0,
    bits?: [number, number],
  ): Value {
    const t = this.type(type);
    const label = this.types[type]?.name ?? "void";
    const size = bits ? Math.ceil((bits[0] + bits[1]) / 8) : this.sizeOf(type, o.frame);
    const place = this.place(o, at, size, type, bits);
    const set = this.isSet(at, size, o, n);
    const v = (kind: Value["kind"], text: string, more: Partial<Value> = {}): Value => ({
      name,
      type: label,
      kind,
      text,
      place,
      set,
      ...more,
    });
    if (!t) return v("opaque", "?");
    if (t.k === "int" && !t.size) return v("none", t.name === "()" ? "()" : "{}"); // a type with only one value
    // Zig tells a slice that is missing from an empty one by where it leads.
    if (this.zig && label.startsWith("?[") && t.k === "struct" && t.members[0]?.name === "ptr" && !this.word(at))
      return v("none", "null");
    switch (t.k) {
      case "int":
      case "char":
      case "bool":
      case "enum": {
        const count = bits ?? ("width" in t && t.width ? ([0, t.width] as [number, number]) : undefined);
        const raw = this.integer(at, bits ? size : t.size, t.k === "bool" ? false : !!t.signed, count);
        const num = typeof raw === "bigint" ? undefined : raw;
        if (t.k === "bool") return v("bool", raw ? "true" : "false", { num });
        if (t.k === "char") return v("char", quoted(Number(raw)), { num });
        if (t.k === "enum") {
          const plain = (x: string | number | bigint) => BigInt.asUintN(t.size * 8, BigInt(x));
          const is = plain(raw);
          const one = t.names.find((x) => plain(x[1]) === is);
          if (one) return v("enum", one[0], { num });
          const flags = t.names.filter((x) => plain(x[1]) && (is & plain(x[1])) === plain(x[1]));
          const sum = flags.reduce((a, x) => a | plain(x[1]), 0n);
          return v("enum", flags.length && sum === is ? flags.map((x) => x[0]).join(" | ") : String(raw), { num });
        }
        return v("number", String(raw), { num });
      }
      case "float": {
        const [text, num] = float(this.memory.read(at, t.size), t.format);
        return v("number", text, { num });
      }
      case "complex": {
        const half = t.size / 2;
        const part = (at: number) =>
          t.format === "int"
            ? String(this.integer(at, half, !!t.signed))
            : float(this.memory.read(at, half), t.format)[0];
        const a = part(at);
        const b = part(at + half);
        return v("number", `${a} ${b.startsWith("-") ? "-" : "+"} ${b.replace("-", "")}i`);
      }
      case "pointer":
        return this.pointer(name, label, t, at, place, set, n);
      case "member":
        return v("opaque", this.member(t, at));
      case "array":
        return this.array(v, this.counts(t, o.frame), t.of, at, o, n, depth);
      case "struct":
        return this.struct(v, t, type, at, o, n, depth);
      default:
        return v("opaque", t.k === "function" ? t.name : "…");
    }
  }
  private integer(at: number, size: number, signed: boolean, bits?: [number, number]): number | bigint {
    if (bits) {
      // A packed field may reach into the bytes after its type's own.
      let x = 0n;
      for (let i = Math.max(size, Math.ceil((bits[0] + bits[1]) / 8)) - 1; i >= 0; i--)
        x = (x << 8n) | BigInt(this.memory.byte(at + i));
      x = (x >> BigInt(bits[0])) & ((1n << BigInt(bits[1])) - 1n);
      if (signed && x >> BigInt(bits[1] - 1)) x -= 1n << BigInt(bits[1]);
      return Number.isSafeInteger(Number(x)) ? Number(x) : x;
    }
    if (size <= 4) {
      let x = 0;
      for (let i = size - 1; i >= 0; i--) x = x * 256 + this.memory.byte(at + i);
      return signed && x >= 2 ** (size * 8 - 1) ? x - 2 ** (size * 8) : x;
    }
    let x = 0n;
    for (let i = size - 1; i >= 0; i--) x = (x << 8n) | BigInt(this.memory.byte(at + i));
    if (signed && x >> BigInt(size * 8 - 1)) x -= 1n << BigInt(size * 8);
    const small = Number(x);
    return Number.isSafeInteger(small) ? small : x;
  }
  /** Text at an address, up to its end, `max` bytes, or the first zero. */
  private chars(at: number, size: number) {
    return { text: new TextDecoder().decode(this.memory.read(at, Math.min(size, 400))), whole: size <= 400 };
  }
  /** What is written at an address, to the zero that ends it. With dots when it goes on where nobody has stored anything, or
   *  past the end of its owner. "" when nothing is known of it. */
  private text(at: number, o: Owner | undefined, n: number, room = o ? o.at + o.size - at : Infinity, full = false) {
    const b = this.memory.read(at, Math.min(room, 400));
    const zero = b.indexOf(0);
    const all = zero < 0 ? b.length : zero + 1;
    let known = o && /^[bcu]/.test(o.id) ? 0 : all;
    while (known < all && this.isSet(at + known, 1, o!, n)) known++;
    if (!known) return "";
    const whole = known === all && (zero >= 0 || (full && room <= 400));
    return (
      JSON.stringify(new TextDecoder().decode(b.subarray(0, zero < 0 ? known : Math.min(known, zero)))) +
      (whole ? "" : "…")
    );
  }

  /** A text whose characters have two or four bytes each. */
  private wide(at: number, size: number, each: number) {
    const b = this.memory.read(at, Math.min(size, 400) * each);
    const v = new DataView(b.buffer, b.byteOffset, b.byteLength);
    const code = (i: number) => (each === 2 ? v.getUint16(i * 2, true) : v.getUint32(i * 4, true));
    const all = Array.from({ length: b.length / each }, (_, i) => code(i));
    const text = all.map((c) =>
      each === 2 ? String.fromCharCode(c) : String.fromCodePoint(c < 0x110000 ? c : 0xfffd),
    );
    return { text: text.join(""), whole: size <= 400 };
  }

  private pointer(
    name: string,
    label: string,
    t: Type & { k: "pointer" },
    at: number,
    place: string,
    set: boolean,
    n: number,
  ): Value {
    const address = this.word(at);
    const to = this.target(address, t.to, n, name === "this");
    const v: Value = { name, type: label, kind: "pointer", text: "", place, set, to };
    const target = this.type(t.to);
    const seen = to.state === "ok" && !this.elsewhere(address);
    if (t.reference && seen) {
      // another name for the same thing: show the thing
      const o = this.ownerAt(address, n) ??
        this.unnamed(address, this.sizeOf(t.to), n) ?? {
          id: "g",
          at: address,
          size: 0,
          type: t.to,
          since: 0,
          name: "",
          frame: 0,
        };
      const it = this.value(name, t.to, address, o, n, 5);
      if (it.kind !== "opaque")
        return { ...v, text: it.text, num: it.num, ...(it.items || it.kind === "pointer" ? {} : { kind: it.kind }) };
    }
    // In Rust a reference to a box stands for what is in the box.
    if (to.state === "ok" && target?.k === "pointer" && /^&(mut )?(alloc::boxed::)?Box</.test(label))
      return this.pointer(name, label, target, address, place, set, n);
    const empty = target?.k === "struct" && target.cases && seen ? this.caseAt(target.cases, address) : undefined;
    const holds = empty && this.type(empty.member.type);
    if (to.state === "null") v.text = "NULL";
    else if (to.state === "ok" && handle(target)) v.text = handle(target) + this.descriptor(target!, address, n);
    else if (empty && (!holds?.size || (holds.k === "struct" && !holds.members.length))) v.text = empty.member.name;
    else if (to.state === "function") v.text = "&" + this.functionAt(address);
    else if (
      to.state === "ok" &&
      ((target?.k === "char" && target.size === 1) || /^\*(const )?\[\d+:0\]u8$/.test(label)) &&
      this.readable(address, n)
    )
      v.text = this.text(address, this.ownerAt(address, n), n);
    v.text ||= "0x" + BigInt(this.integer(at, 8, false)).toString(16);
    return v;
  }
  /** The number under which the kernel knows an open file, where that has been seen. */
  private descriptor(t: Type, address: number, n: number) {
    const m = t.k === "struct" && t.members.find((x) => x.name === "_fileno");
    const o = m && this.ownerAt(address, n);
    return o && this.isSet(address + m.at, 4, o, n) ? `, descriptor ${this.integer(address + m.at, 4, true)}` : "";
  }
  private member(t: Type & { k: "member" }, at: number): string {
    const what = this.integer(at, 8, true);
    const of = this.type(t.of);
    if (what === (t.function ? 0 : -1)) return "NULL";
    if (!t.function) {
      const m = of?.k === "struct" ? of.members.find((x) => x.at === Number(what) && x.name && !x.base) : undefined;
      return m ? `&${of!.name}::${m.name}` : `${what} bytes into it`;
    }
    const address = Number(what);
    if (address % 2) return `virtual function ${(address - 1) / 8 + 1} of ${of?.name}`;
    const name = this.functionAt(address);
    return name ? "&" + name : "0x" + address.toString(16);
  }
  /** The function at an address. Where a call returns to, or a label of `goto *p`, lies inside of one. */
  private functionAt(address: number) {
    const at = address - this.bias;
    const f = this.program.functions.find((x) => at >= x.low && at < x.high);
    const [name, low] = f ? [f.name, f.low] : (this.program.others.find((x) => at >= x[1] && at < x[2]) ?? []);
    return low === undefined ? undefined : name + (at > low ? `+${at - low}` : "");
  }
  private readable(at: number, n: number) {
    return this.memory.pages.has(Math.floor(at / PAGE)) || this.blockAt(at, n) >= 0;
  }
  /** `alive`: what a member function runs for is there, also while it is being made in the place of one that has gone. */
  private target(address: number, type: number, n: number, alive = false): Target {
    if (!address) return { state: "null" };
    if (this.functionAt(address)) return { state: "function" };
    const size = this.sizeOf(type);
    const find = (a: number) => {
      const o = this.ownerAt(a, n);
      return (
        o && {
          o,
          state: (o.id[0] === "b" && this.blocks[Number(o.id.slice(1))].died <= n ? "freed" : "ok") as Target["state"],
        }
      );
    };
    const here = find(address);
    if (here && handle(this.type(type))) return { state: here.state };
    if (here && here.state === "ok") {
      const into = this.partAt(here.o, address, type, size);
      if (into !== null) return { state: "ok", id: here.o.id, into };
    }
    if (here && here.o.at === address) return { state: here.state, id: here.o.id };
    // One past the end of an array is a place programs like to point at.
    const before = find(address - 1);
    const t = this.type(type);
    if (before && before.state === "ok" && before.o.at + before.o.size === address && this.endsWith(before.o, t))
      return { state: "end", id: before.o.id };
    if (here) return { state: here.state, id: here.o.id };
    const o = this.unnamed(address, size, n, alive);
    if (!o) return { state: this.elsewhere(address) ? "ok" : this.onStack(address) ? "gone" : "wild" };
    return !t || t.k === "char" || t.k === "opaque" || t.k === "function" ? { state: "ok" } : { state: "ok", id: o.id };
  }
  /** Whether what comes after this could be its end, seen by a pointer to `t`: a string literal may lie behind a table. */
  private endsWith(o: Owner, t: Type | undefined) {
    if (o.id[0] === "b") return !this.blocks[Number(o.id.slice(1))].args;
    let e = this.type(o.type);
    if (e?.k !== "array") return false;
    while (e?.k === "array") e = this.type(e.of);
    while (t?.k === "array") t = this.type(t.of);
    if (!t || t.k === "opaque") return true;
    return t.name === e?.name && !(t.k === "char" && this.types[o.type].name.startsWith("const "));
  }
  /** Above where it began lie the arguments and the surroundings the program was started with. Linux keeps the 128 MB below
   *  the stack's end free for it, and puts what is mapped under them. */
  private onStack(at: number) {
    return at < this.bottom && at > this.bottom - 2 ** 27 + 2 ** 21;
  }

  private live: Owner[] = [];
  private liveAt = -1;
  /** What holds an address at step n: a block of the heap, a variable of an active call, or a global. */
  private ownerAt(at: number, n: number): Owner | undefined {
    const v = this.live.find((o) => at >= o.at && at < o.at + o.size);
    if (v) return v;
    const b = this.blockAt(at, n);
    if (b >= 0 && !this.pool(b, n)) {
      const x = this.blocks[b];
      return { id: "b" + b, at: x.at, size: x.size, type: -1, since: x.since, name: "", frame: 0 };
    }
  }
  /** The part of an object that starts at an address and has the size a pointer expects: "" for the whole, null when there is none. */
  private partAt(o: Owner, address: number, type: number, size: number): string | null {
    if (o.id[0] === "b") {
      const each = size || 1;
      return address === o.at && o.size < each * 2 ? "" : this.place(o, address, each, type);
    }
    let at = o.at;
    let i = o.type;
    for (let d = 0; d < 12; d++) {
      const t = this.type(i);
      if (at === address && (this.sizeOf(i, o.frame) === size || !t || (t.k !== "array" && t.k !== "struct")))
        return at === o.at && i === o.type ? "" : this.place(o, at, this.sizeOf(i, o.frame), i);
      if (t?.k === "array") {
        const inner = this.counts(t, o.frame);
        const each = inner.slice(1).reduce((a, c) => a * c, this.sizeOf(t.of, o.frame));
        if (inner.length > 1 || !each) {
          const el = this.sizeOf(t.of, o.frame) || 1;
          at += Math.floor((address - at) / el) * el;
        } else at += Math.floor((address - at) / each) * each;
        i = t.of;
      } else if (t?.k === "struct") {
        const m = t.members.findLast(
          (x) => at + x.at <= address && address < at + x.at + Math.max(1, this.sizeOf(x.type)),
        );
        if (!m) break;
        at += m.at;
        i = m.type;
      } else break;
    }
    return "";
  }

  private array(
    v: (k: Value["kind"], text: string, more?: Partial<Value>) => Value,
    counts: number[],
    of: number,
    at: number,
    o: Owner,
    n: number,
    depth: number,
    from = 0,
    limit = LIST,
  ): Value {
    const count = Math.max(
      0,
      counts[0] < 0 ? Math.floor(Math.max(0, o.at + o.size - at) / this.sizeOf(of, o.frame)) : counts[0],
    );
    const inner = counts.slice(1);
    const each = inner.reduce((a, c) => a * c, this.sizeOf(of, o.frame));
    const t = this.type(of);
    if (t?.k === "char" && !inner.length) {
      const items =
        depth < 4
          ? Array.from({ length: Math.max(0, Math.min(count - from, limit)) }, (_, i) =>
              this.value(String(from + i), of, at + from + i, o, n, depth + 1),
            )
          : undefined;
      return v("text", this.text(at, o, n, count, true) || '""', { items, total: count });
    }
    const shown = depth > 5 ? 0 : Math.min(count - from, inner.length ? 64 : limit);
    const items = Array.from({ length: Math.max(0, shown) }, (_, i) => {
      const a = at + (from + i) * each;
      return inner.length
        ? this.array(
            (k, text, more) => ({
              name: String(from + i),
              type: "",
              kind: k,
              text,
              place: this.place(o, a, each, of),
              set: true,
              ...more,
            }),
            inner,
            of,
            a,
            o,
            n,
            depth + 1,
          )
        : this.value(String(from + i), of, a, o, n, depth + 1);
    });
    return v("array", brief(items, count, "[", "]"), {
      items,
      total: count,
      shape: inner.length ? [count, ...inner] : undefined,
    });
  }
  private struct(
    v: (k: Value["kind"], text: string, more?: Partial<Value>) => Value,
    t: Type & { k: "struct" },
    type: number,
    at: number,
    o: Owner,
    n: number,
    depth: number,
  ): Value {
    if (t.view) {
      const seen = this.view(v, t, at, o, n, depth);
      if (seen) return seen;
    }
    if (depth > 6) return v("struct", "{…}");
    if (t.cases && t.name.startsWith("Option<")) {
      // Option<Box<Node>> is a pointer that may be empty, and reads like one
      const some = t.cases.of.find((x) => x.member.name === "Some")?.member;
      const held = some && this.type(some.type);
      const it = held?.k === "struct" ? held.members[0] : undefined;
      const inner = it && this.type(it.type);
      if (some && it && (inner?.k === "pointer" || (inner?.k === "struct" && inner.view?.as === "pointer"))) {
        const own = v("pointer", "None", { to: { state: "null" } });
        const x = this.value(own.name, it.type, at + some.at + it.at, o, n, depth);
        return x.to?.state === "null" || !x.to ? own : { ...x, type: own.type };
      }
    }
    if (t.cases) {
      const hit = this.caseAt(t.cases, at);
      if (hit) {
        const inner = this.value(hit.member.name, hit.member.type, at + hit.member.at, o, n, depth + 1);
        if (inner.kind !== "struct" && inner.kind !== "none")
          return v("struct", `${hit.member.name}(${short(inner)})`, { items: [inner] });
        const empty = !inner.items?.length;
        const bare = inner.items?.every((x) => /^\d+$/.test(x.name));
        const said = empty ? "" : bare ? `(${inner.items!.map(short).join(", ")})` : ` ${inner.text}`;
        return v(empty ? "enum" : "struct", hit.member.name + said, empty ? {} : { items: inner.items });
      }
    }
    const items: Value[] = [];
    for (const m of t.members) {
      const from = m.virtual === undefined ? at + m.at : this.shared(at, m.virtual, o, n);
      if (m.name.startsWith("_vptr") || from === undefined) continue;
      const x = this.value(m.name, m.type, from, o, n, depth + 1, m.bits);
      // two bases may share a third: once is enough
      if (m.base || (!m.name && x.items))
        items.push(...(x.items ?? []).filter((i) => !items.some((j) => j.place === i.place && j.name === i.name)));
      else items.push(x);
    }
    if (items.length && items.every((x, i) => x.name === String(i)))
      return v("struct", `(${items.map(short).join(", ")}${items.length === 1 ? "," : ""})`, { items }); // a tuple
    return v(
      "struct",
      `{${items
        .slice(0, 6)
        .map((x) => `${x.name}: ${short(x)}`)
        .join(", ")}${items.length > 6 ? ", …" : ""}}`,
      { items },
    );
  }

  /** Where a virtual base lies: only the object knows, once it has been told what it is. */
  private shared(at: number, back: number, o: Owner, n: number) {
    const table = this.word(at);
    if (!this.isSet(at, 8, o, n) || table > HIGHEST) return;
    const far = Number(this.integer(table - back, 8, true));
    return far >= 0 && far < 2 ** 30 && at + far < Math.max(o.at + o.size, at + 1) ? at + far : undefined;
  }

  /** The library's containers, shown as what they hold. */
  private view(
    v: (k: Value["kind"], text: string, more?: Partial<Value>) => Value,
    t: Type & { k: "struct" },
    at: number,
    o: Owner,
    n: number,
    depth: number,
  ): Value | undefined {
    const w = t.view!;
    // Memory that was given back holds leftovers. Showing them as the contents would be a lie.
    let why = "";
    const nothing = () => (why ? v("opaque", why, { set: true }) : v("opaque", "not made yet", { set: false }));
    // What lies there from before may look like one that is empty, or like the one that was there.
    if (!this.isSet(at, t.size || 1, o, n)) return nothing();
    /** A mapped file is read page by page, when the program comes to it. */
    const unread = (address: number, x: Owner) =>
      x.id[0] === "b" && this.blocks[Number(x.id.slice(1))].file && !this.isSet(address, 1, x, n);
    const held = (address: number, size: number): Owner | null => {
      const x = this.ownerAt(address, n);
      if (x?.id[0] === "b" && this.blocks[Number(x.id.slice(1))].died <= n) why = "freed";
      else if (x && size && unread(address, x)) why = "not read yet";
      if (x) return !why && x.at + x.size >= address + size ? x : null;
      if (!address) return null;
      const u = this.unnamed(address, size, n);
      if (!u) why = this.elsewhere(address) ? "in a library" : this.onStack(address) ? "gone" : "";
      return u ?? null;
    };
    // What a container counts as its own has been stored, also when it was a zero that nobody could see arrive.
    const kept = (x: Value): Value => {
      x.set = true;
      return x;
    };
    const list = (
      kind: Value["kind"],
      places: { at: number; o: Owner }[],
      of: number,
      total: number,
      map = false,
    ): Value => {
      const items = places.map((p, i) => {
        const x = this.value(String(i), of, p.at, p.o, n, depth + 1);
        return unread(p.at, p.o) ? x : kept(x);
      });
      if (map) for (const x of items) x.items?.forEach(kept);
      if (map)
        for (const x of items) {
          const [k, y] = x.items ?? [];
          if (k && y) {
            x.kind = "table";
            x.text = `${short(k)}: ${short(y)}`;
          }
        }
      return v(
        kind,
        map
          ? `{${items
              .slice(0, 5)
              .map((x) => x.text)
              .join(", ")}${total > 5 ? ", …" : ""}}`
          : brief(items, total, kind === "table" ? "{" : "[", kind === "table" ? "}" : "]"),
        { items, total },
      );
    };
    switch (w.as) {
      case "string": {
        const data = this.word(at + w.data);
        const size = this.word(at + w.length);
        if (size > 2 ** 32 || (size && !held(data, 1))) return nothing();
        const s = w.each ? this.wide(data, size, w.each) : this.chars(data, size);
        return v("text", JSON.stringify(s.text) + (s.whole ? "" : "…"), { total: size });
      }
      case "sequence": {
        const from = this.word(at + w.from);
        const each = this.sizeOf(w.of);
        const count =
          w.count !== undefined ? this.word(at + w.count) : each ? (this.word(at + w.to!) - from) / each : 0;
        if (count < 0 || count > 2 ** 32 || !Number.isInteger(count)) return nothing();
        if (!count) return v("array", "[]", { items: [], total: 0 });
        const x = held(from, count * each);
        if (!x) return nothing();
        return list(
          "array",
          Array.from({ length: depth > 5 ? 0 : Math.min(count, LIST) }, (_, i) => ({ at: from + i * each, o: x })),
          w.of,
          count,
        );
      }
      case "bits": {
        const from = w.count ? at + w.at : this.word(at + w.at);
        const count = w.count ?? (this.word(at + w.to!) - from) * 8 + this.memory.byte(at + w.rest!);
        if (!(count >= 0 && count < 2 ** 36)) return nothing();
        const x = w.count || !count ? o : held(from, Math.ceil(count / 8));
        if (!x) return nothing();
        const items = Array.from({ length: depth > 5 ? 0 : Math.min(count, LIST) }, (_, i) => {
          const bit = this.value(String(i), w.of, from + (i >> 3), x, n, depth + 1, [i & 7, 1]);
          return w.count ? bit : kept(bit);
        });
        return v("array", brief(items, count, "[", "]"), { items, total: count });
      }
      case "same": {
        const inner = this.value("", w.of, at + w.at, o, n, depth);
        return {
          ...v(inner.kind, inner.text),
          num: inner.num,
          items: inner.items,
          total: inner.total,
          shape: inner.shape,
          to: inner.to,
          set: inner.set,
        };
      }
      case "chain": {
        const count = w.count === undefined ? -1 : this.word(at + w.count);
        const places: { at: number; o: Owner }[] = [];
        if (count > 2 ** 32) return nothing();
        let node = this.word(at + w.first);
        let total = 0;
        const end = w.ring ? at + w.first : 0;
        for (; node && node !== end && total < 10000 && (count < 0 || total < count); total++) {
          const x = held(node, w.at);
          if (!x) {
            if (!total) return nothing();
            break;
          }
          if (places.length < LIST) places.push({ at: node + w.at, o: x });
          node = this.word(node);
        }
        return list(
          w.map || !w.ring ? (w.ring ? "array" : count < 0 ? "array" : "table") : "array",
          places,
          w.of,
          count < 0 ? total : count,
          w.map,
        );
      }
      case "tree": {
        const count = this.word(at + w.count);
        const head = at + w.head;
        const places: { at: number; o: Owner }[] = [];
        if (count > 2 ** 32) return nothing();
        // The library's own walk: go right once and left to the end, or else climb.
        let node = this.word(head + 16);
        for (let i = 0; i < count && i < LIST; i++) {
          const x = held(node, w.at);
          if (!x) {
            if (!i) return nothing();
            break;
          }
          places.push({ at: node + w.at, o: x });
          let right = this.word(node + 24);
          if (right) {
            for (let k = 0, l; k < 64 && (l = this.word(right + 16)); k++) right = l;
            node = right;
          } else {
            let up = this.word(node + 8);
            for (let k = 0; k < 64 && node === this.word(up + 24); k++) {
              node = up;
              up = this.word(up + 8);
            }
            if (this.word(node + 24) !== up) node = up;
          }
        }
        return list("table", places, w.of, count, w.map);
      }
      case "deque": {
        const each = this.sizeOf(w.of);
        const per = each < 512 ? Math.floor(512 / each) : 1;
        const cur = this.word(at + w.start);
        const last = this.word(at + w.start + 16);
        let map = this.word(at + w.start + 24);
        const endCur = this.word(at + w.finish);
        const endFirst = this.word(at + w.finish + 8);
        const endMap = this.word(at + w.finish + 24);
        const count = ((endMap - map) / 8) * per - (cur - (last - per * each)) / each + (endCur - endFirst) / each;
        if (!(count >= 0) || count > 2 ** 32 || !Number.isInteger(count)) return nothing();
        const places: { at: number; o: Owner }[] = [];
        let p = cur;
        let stop = last;
        for (let i = 0; i < count && i < LIST; i++) {
          if (p === stop) {
            map += 8;
            p = this.word(map);
            stop = p + per * each;
          }
          const x = held(p, each);
          if (!x) break;
          places.push({ at: p, o: x });
          p += each;
        }
        return list("array", places, w.of, count);
      }
      case "ring": {
        const data = this.word(at + w.data);
        const first = this.word(at + w.head);
        const count = this.word(at + w.count);
        const room = this.word(at + w.room);
        const each = this.sizeOf(w.of);
        if (!count) return v("array", "[]", { items: [], total: 0 });
        const x = count <= room && room < 2 ** 32 ? held(data, room * each) : null;
        if (!x) return nothing();
        return list(
          "array",
          Array.from({ length: Math.min(count, LIST) }, (_, i) => ({ at: data + ((first + i) % room) * each, o: x })),
          w.of,
          count,
        );
      }
      case "swiss": {
        // a byte for each place says whether it is taken; the entries lie in front of those bytes, backwards
        const control = this.word(at + w.control);
        const mask = this.word(at + w.mask);
        const count = this.word(at + w.count);
        const each = this.sizeOf(w.of);
        const places: { at: number; o: Owner }[] = [];
        if (count > 2 ** 32 || mask > 2 ** 32) return nothing();
        for (let i = 0; i <= mask && places.length < Math.min(count, LIST); i++) {
          if (this.memory.byte(control + i) & 0x80) continue;
          const a = control - (i + 1) * each;
          const x = held(a, each);
          if (!x) break;
          places.push({ at: a, o: x });
        }
        if (!w.map) {
          const items = places.map((p, i) => {
            const pair = this.value("", w.of, p.at, p.o, n, depth + 1);
            return kept({ ...(pair.items?.[0] ?? pair), name: String(i) });
          });
          return v("table", brief(items, count, "{", "}"), { items, total: count });
        }
        return list("table", places, w.of, count, true);
      }
      case "btree": {
        const count = this.word(at + w.count);
        const items: Value[] = [];
        if (!count) return v("table", "{}", { items: [], total: 0 });
        if (count > 2 ** 32) return nothing();
        const kSize = this.sizeOf(w.key);
        const vSize = this.sizeOf(w.value);
        const walk = (node: number, height: number) => {
          const x = height < 20 ? held(node, w.edges) : null;
          if (!x) return;
          const length = Number(this.integer(node + w.length, 2, false));
          for (let i = 0; i <= length && i <= 11; i++) {
            if (height) walk(this.word(node + w.edges + i * 8), height - 1);
            if (i === length || items.length >= LIST) continue;
            const key = kept(this.value("key", w.key, node + w.keys + i * kSize, x, n, depth + 1));
            const name = String(items.length);
            if (!w.map) {
              items.push({ ...key, name });
              continue;
            }
            const value = kept(this.value("value", w.value, node + w.values + i * vSize, x, n, depth + 1));
            items.push({
              name: short(key),
              type: "",
              kind: "table",
              text: `${short(key)}: ${short(value)}`,
              place: value.place,
              set: true,
              items: [key, value],
            });
          }
        };
        walk(this.word(at + w.root), this.word(at + w.height));
        return v(
          "table",
          w.map
            ? `{${items
                .slice(0, 5)
                .map((x) => x.text)
                .join(", ")}${count > 5 ? ", …" : ""}}`
            : brief(items, count, "{", "}"),
          { items, total: count },
        );
      }
      case "optional": {
        const has = this.memory.byte(at + w.has);
        if (!has) return v("none", w.none ?? "empty");
        const inner = this.value("", w.of, at + w.at, o, n, depth + 1);
        return { ...v(inner.kind, inner.text), num: inner.num, items: inner.items, total: inner.total, to: inner.to };
      }
      case "result": {
        const wrong = this.value("", w.errors, at + w.error, o, n, depth + 1);
        if (wrong.num) return v("enum", wrong.text, { num: wrong.num });
        const inner = this.value("", w.of, at + w.at, o, n, depth + 1);
        return { ...v(inner.kind, inner.text), num: inner.num, items: inner.items, total: inner.total, to: inner.to };
      }
      case "pointer": {
        const p = this.pointer("", "", { k: "pointer", to: w.to, size: 8, name: "" }, at + w.at, "", true, n);
        const control = w.count !== undefined ? this.word(at + w.count) : 0;
        const uses = control && this.readable(control, n) ? Number(this.integer(control + 8, 4, true)) : 0;
        return v("pointer", p.text === "NULL" ? "empty" : p.text, { to: p.to, ...(uses ? { num: uses } : {}) });
      }
      case "parts": {
        const items = w.parts.map((m) => this.value(m.name, m.type, at + m.at, o, n, depth + 1));
        return v("struct", `(${items.map(short).join(", ")})`, { items });
      }
      case "variant": {
        const which = this.memory.byte(at + w.which);
        const of = w.options[which];
        if (of === undefined) return v("none", "valueless");
        const inner = this.value("", of, at, o, n, depth + 1);
        return { ...v(inner.kind, inner.text), num: inner.num, items: inner.items, total: inner.total, to: inner.to };
      }
    }
  }

  /** Which case of an enum with contents stands at a place. */
  private caseAt(c: NonNullable<(Type & { k: "struct" })["cases"]>, at: number) {
    // Without a mark there is only one case that a value can be: the others hold something that no value can be.
    if (!c.size) return c.of.find((x) => this.possible(x.member.type)) ?? c.of[0];
    const which = BigInt(this.integer(at + c.at, c.size, false));
    return (
      c.of.find((x) => x.is !== null && BigInt.asUintN(c.size * 8, BigInt(x.is)) === which) ??
      c.of.find((x) => x.is === null)
    );
  }
  /** Rust has types without any value, like `!` and Infallible, and what holds one of them cannot exist either. */
  private possible(i: number, depth = 0): boolean {
    const t = this.type(i);
    if (t?.name === "!") return false;
    if (t?.k !== "struct" || depth > 6) return true;
    if (t.cases && !t.cases.of.some((x) => this.possible(x.member.type, depth + 1))) return false;
    return t.members.every((m) => this.possible(m.type, depth + 1));
  }

  /* ── The whole state ── */

  /** Entering a block again starts its variables' lives again: the last step at which this call came in from outside. */
  private enteredScope(call: number, scope: [number, number][], n: number) {
    const at = this.program.points.at;
    let into = 0;
    for (let k = n; k > this.calls[call].start; k--) {
      if (n - k > 20000) break;
      if (this.callOf.data[k] !== call) {
        const c = this.calls[this.callOf.data[k]];
        if (c && c.depth > this.calls[call].depth) {
          k = Math.min(k, Math.max(c.start, this.outer(c.id, call).start));
        }
        continue;
      }
      const a = at[this.pointOf.data[k]];
      if (within(scope, a)) into = a;
      // An exception makes a detour through code that belongs to no block, and comes back into the middle of this one.
      else if (!this.detours || into <= this.opening(scope)) return k;
    }
    return this.calls[call].start;
  }
  private openings = new Map<[number, number][], number>();
  /** The first place in a scope where the program can stop. */
  private opening(scope: [number, number][]) {
    let first = this.openings.get(scope);
    if (first === undefined) {
      const at = this.program.points.at;
      const lo = Math.min(...scope.map((x) => x[0]));
      first = at[atMost(at, lo - 1, this.planned) + 1];
      this.openings.set(scope, first);
    }
    return first;
  }
  /** The call that `call` made, on the way to one somewhere below it. */
  private outer(id: number, call: number) {
    let c = this.calls[id];
    while (c.parent !== call && c.parent >= 0) c = this.calls[c.parent];
    return c;
  }
  /** Where the statement began that gave a variable its value, when its scope begins only after that, at step `n`. */
  private given(call: number, line: number, n: number) {
    let from = n - 1;
    let met = false;
    for (let k = n - 1; k >= this.calls[call].start && n - k < 20000; k--) {
      const c = this.callOf.data[k];
      if (c !== call) {
        if (this.calls[c].depth > this.calls[call].depth) k = this.outer(c, call).start;
        continue;
      }
      if (this.lines.data[k] === line) from = k;
      else if (met || this.lines.data[k] < line) break;
      met ||= this.lines.data[k] === line;
    }
    return from;
  }
  /** The first step at which a call stood in a scope, or `n`. */
  private firstIn(call: number, scope: [number, number][], n: number) {
    for (let k = this.calls[call].start; k < n; k++) {
      const c = this.callOf.data[k];
      if (c === call && within(scope, this.program.points.at[this.pointOf.data[k]])) return k;
      if (c !== call && this.calls[c].depth > this.calls[call].depth) k = Math.max(k, this.outer(c, call).end);
    }
    return n;
  }
  private begun = new Map<string, number>();
  private hidden = new Set<string>();
  /** A variable begins where its line is first reached. Until then the compiler may have lent its place to something else. */
  private begins(call: number, i: number, v: Var, from: number, n: number): number {
    const key = `${call}.${i}.${from}`;
    const known = this.begun.get(key);
    const quiet = this.program.points.quiet;
    if (known !== undefined) return known <= n ? known : Infinity;
    for (let k = from; k <= n; k++) {
      const c = this.callOf.data[k];
      if (c !== call) {
        const o = this.calls[c].depth > this.calls[call].depth ? this.outer(c, call) : undefined;
        if (o && o.end > k) k = o.end;
        continue;
      }
      if (!quiet[this.pointOf.data[k]] && this.lines.data[k] >= v.line) {
        this.begun.set(key, k);
        return k;
      }
    }
    return Infinity;
  }

  /** The variables of every active call, innermost first, or of those in `wanted`, whether or not they have a value yet. */
  private variables(n: number, all = this.stack(n), wanted = all) {
    const points = this.program.points;
    const out: { call: number; at: number; p: number; vars: { v: Var; o: Owner; loc?: Loc; seen: boolean }[] }[] = [];
    /** Where the calls below have put the registers they borrowed. */
    const saved = new Map<number, number>();
    let pc = points.at[this.pointOf.data[n]];
    let lost = false;
    all.forEach(({ call, at }, depth) => {
      const { fn, frame } = this.slots[call.id];
      if (depth) {
        // Where exactly this call waits is where the one below it will return to. If that is not in it, a library's
        // function lies between the two, and may have borrowed any register.
        const below = this.slots[all[depth - 1].call.id];
        const rows = below.fn.saved;
        const rbp = this.word(saved.get(6) ?? register(6));
        const back = this.word(below.fn.back === null ? rbp + 8 : below.frame + below.fn.back) - this.bias;
        for (const [reg, off] of pc < 0
          ? []
          : (rows[
              atMost(
                rows.map((x) => x[0]),
                pc,
              )
            ]?.[1] ?? []))
          saved.set(reg, off === null ? rbp : below.frame + off);
        const direct = back > fn.low && back <= fn.high;
        pc = direct ? back - 1 : -1;
        lost ||= !direct;
      }
      if (!wanted.some((x) => x.call === call)) return;
      const last = this.pointOf.data[at];
      // The call may be on a later line than the last stop before it.
      const near = pc < 0 ? last : atMost(points.at, pc, this.planned);
      const p = depth && points.fn[near] === points.fn[last] ? near : last;
      const here = pc < 0 ? points.at[last] : pc;
      // Where a library's function was called from is not known. Unless the compiler has moved it, it is in this line.
      const next = pc < 0 && !fn.optimised ? atMost(points.at, here, this.planned) + 1 : this.planned;
      const until = next < this.planned ? points.at[next] : here + 1;
      const begun = !points.quiet[last] || at > call.start;
      const vars: { v: Var; o: Owner; loc?: Loc; seen: boolean }[] = [];
      fn.vars.forEach((v, i) => {
        if ((v.scope && !within(v.scope, here)) || this.hidden.has(v.name)) return;
        const places = v.where?.filter(([a, b]) => a < until && b > here).map((x) => x[2]) ?? [v.loc];
        let loc: Loc | undefined = places.every((x) => same(x, places[0])) ? places[0] : undefined;
        if (loc?.in === "register" && depth && (lost || !KEPT.includes(loc.at))) loc = undefined;
        const fixed = !!v.fixed;
        const nowhere = !loc || loc.value || loc.in === "constant";
        const passed = nowhere || !!v.where || this.isPassed(v, frame);
        const since = fixed ? 0 : passed ? call.start - 1 : this.began(call.id, i, at);
        const id = fixed ? `s${this.program.functions.indexOf(fn)}.${i}` : `c${call.id}.${i}`;
        const place = nowhere ? SCRATCH : this.resolve(loc!, frame, saved);
        if (!nowhere && !(place >= 0 && place < HIGHEST)) return; // it lies behind a pointer that is not set yet
        const o: Owner = {
          id,
          at: place,
          size: this.sizeOf(v.type, frame),
          type: v.type,
          since,
          name: v.name,
          frame,
          passed,
        };
        if (loc?.value) o.at = this.keep(loc, frame, saved);
        else if (loc?.bytes) o.at = this.keep(loc);
        const known = fixed || passed || this.written(place, o.size, since, n) >= 0;
        const later = v.param || fn.optimised || (since < Infinity && v.line < points.line[p]);
        vars.push({ v, o, loc, seen: v.param || v.where ? begun : known || !!later });
      });
      // An inner variable hides an outer one of the same name.
      out.push({
        call: call.id,
        at,
        p,
        vars: vars.filter((x, i) => !vars.some((y, j) => j > i && y.v.name === x.v.name && y.v.scope && y.seen)),
      });
    });
    return out;
  }
  private kept = 0;
  /** Gives a value that lies nowhere a place to be read from. */
  private keep(l: Loc, frame = 0, saved?: Map<number, number>) {
    const at = SCRATCH + 64 * (1 + (this.kept++ % 4096));
    let bytes = l.bytes;
    if (!bytes) {
      const last = l.then?.lastIndexOf("*") ?? -1;
      const more = (l.then ?? []).slice(last + 1).reduce<number>((n, x) => n + Number(x), 0);
      const from = this.resolve(l, frame, saved, l.then?.slice(0, Math.max(0, last)));
      const v = BigInt(last < 0 ? from : this.integer(from, 8, false)) + BigInt(more);
      bytes = Array.from({ length: 16 }, (_, i) => Number((v >> BigInt(8 * i)) & 255n));
    }
    this.memory.swap(
      at,
      Uint8Array.from({ length: 64 }, (_, i) => bytes[i] ?? 0),
      0,
      64,
      null,
    );
    return at;
  }
  /** When the variable `i` of a call came to be, for someone who stands at the call's step `at`. */
  private began(call: number, i: number, at: number) {
    const { fn } = this.slots[call];
    const v = fn.vars[i];
    const start = this.calls[call].start;
    if (!v || v.param || fn.optimised) return start;
    let entered = v.scope ? this.enteredScope(call, v.scope, at) : start;
    if (v.lasting && !v.scope) {
      const b = this.blocks[this.blockAt(this.resolve(v.loc, this.slots[call].frame), at)];
      if (b) return b.since;
    }
    if (v.lasting && v.scope) {
      // It came to be in an earlier call, if that one stopped where the variable was in use and this one goes on there.
      const inside = (c: number) => within(v.scope!, this.program.points.at[this.pointOf.data[this.calls[c].now]]);
      for (let c = call; this.firstIn(c, v.scope, entered) >= entered;) {
        let before = c - 1;
        while (before >= 0 && this.slots[before].fn !== fn) before--;
        if (before < 0 || !inside(before)) break;
        call = c = before;
        entered = this.enteredScope(c, v.scope, this.calls[c].now);
        at = this.calls[c].now;
      }
    }
    if (!v.late || !v.scope) return this.begins(call, i, v, entered, at);
    // A constant is stored when the function begins, well before its line. What code inside of the scope has stored may be
    // from the last turn of a loop.
    const { frame } = this.slots[call];
    const pcs = this.program.points.at;
    const from = v.scope.find(([a, b]) => within([[a, b]], pcs[this.pointOf.data[at]]))?.[0] ?? 0;
    let k = this.written(this.resolve(v.loc, frame), this.sizeOf(v.type, frame), start, at) - 1;
    while (k > start && this.callOf.data[k] !== call) k--;
    return k >= 0 && pcs[this.pointOf.data[k]] < from ? start : this.given(call, v.line, entered);
  }
  private lettered = new Map<string, Set<string>>();
  /** The character that a number is, where the text of the program says that it is one. */
  private letter(v: Value, path: string): Value {
    if (v.kind !== "number" || !v.set || v.num === undefined || !/^((un)?signed )?(int|short|long)$/.test(v.type))
      return v;
    let names = this.lettered.get(path);
    if (!names) {
      const text = this.sources[path] ?? "";
      names = new Set(LETTERS.flatMap((re) => [...text.matchAll(re)].map((m) => m[1])));
      this.lettered.set(path, names);
    }
    const means = SHORT[v.num] ?? (v.num > 31 && v.num < 127 ? `'${String.fromCharCode(v.num)}'` : "");
    return means && names.has(v.name) ? { ...v, means } : v;
  }
  private variable({ v, o, loc }: { v: Var; o: Owner; loc?: Loc }, n: number): Value {
    if (loc) return this.value(v.name, v.type, o.at, o, n);
    const type = this.types[v.type]?.name ?? "void";
    return {
      name: v.name,
      type,
      kind: "opaque",
      text: "optimised away",
      place: this.place(o, 0, 0, v.type),
      set: true,
    };
  }

  state(n: number): State {
    n = Math.max(0, Math.min(n, this.length - 1));
    this.seek(n);
    const frames: Frame[] = [];
    const all = this.stack(n);
    const deep = all.length > DEEP + 40;
    const stack = this.variables(n, all, deep ? [...all.slice(0, DEEP), ...all.slice(-8)] : all);
    const objects = new Map<string, Obj>();
    this.live = [];
    this.program.globals.forEach((g, i) => {
      const at = this.resolve(g.loc, 0);
      this.live.push({ id: "g" + i, at, size: this.sizeOf(g.type), type: g.type, since: 0, name: g.name, frame: 0 });
    });
    for (const f of stack) for (const x of f.vars) if (x.seen && x.loc) this.live.push(x.o);
    for (const f of stack) {
      const c = this.calls[f.call];
      const path = this.files[this.program.points.file[f.p]] ?? this.path(f.at);
      frames.push({
        call: f.call,
        name: c.name,
        path,
        line: this.program.points.line[f.p],
        vars: f.vars.filter((x) => x.seen).map((x) => this.letter(this.variable(x, n), path)),
        ...(c.end === n && !c.open && this.results.has(c.id) ? { result: this.resultOf(c.id, n) } : {}),
      });
    }
    const globals = this.program.globals.map((g, i) => this.value(g.name, g.type, this.live[i].at, this.live[i], n));
    // Objects are found by following pointers. The pointer that knows most about its target says what is there.
    const queue: { v: Value; type: number }[] = [];
    const claims = new Map<string, { type: number; size: number }>();
    const walk = (v: Value) => {
      if (v.to?.id && v.place) queue.push({ v, type: this.pointedType(v) });
      v.items?.forEach(walk);
    };
    for (const f of frames) f.vars.forEach(walk);
    globals.forEach(walk);
    for (let q = 0; q < queue.length && objects.size < 400; q++) {
      const { v, type } = queue[q];
      const id = v.to!.id!;
      if (/^[kumf]/.test(id)) {
        if (objects.has(id)) continue;
        const o = this.owner(id, 0);
        const value = this.value("", type, o.at, o, n);
        const where = id[0] === "u" || id[0] === "f" ? "stack" : id[0] === "k" ? "global" : "heap";
        objects.set(id, { id, where, type: value.type, value, size: o.size, address: hex(o.at) });
        walk(value);
        continue;
      }
      if (id[0] !== "b") {
        if (!objects.has(id)) {
          const o = this.live.find((x) => x.id === id);
          if (o)
            objects.set(id, {
              id,
              where: id[0] === "c" ? "stack" : "global",
              type: this.types[o.type]?.name ?? "",
              name: o.name,
              value: this.value(o.name, o.type, o.at, o, n),
              size: o.size,
              address: hex(o.at),
            });
        }
        continue;
      }
      const b = this.blocks[Number(id.slice(1))];
      const t = this.type(type);
      const size = this.sizeOf(type);
      const known = claims.get(id);
      const rank = !t || t.k === "opaque" ? 0 : size;
      if (known && known.size >= rank) continue;
      if (t && rank > b.size && known) continue;
      claims.set(id, { type, size: rank });
      // A library may keep notes of its own in front of what it was asked to make: make_shared does.
      const address = this.address(v);
      const into = address - b.at;
      const one = this.counted(v);
      const start = into > 0 && into < b.size && (one || (size && into % size)) ? into : 0;
      const o: Owner = { id, at: b.at, size: b.size, type, since: b.since, name: "", frame: 0 };
      const value = this.blockValue(o, type, n, start, one);
      objects.set(id, {
        id,
        where: b.args ? "stack" : "heap",
        type: value.type,
        value,
        size: b.size,
        address: hex(b.at),
        freed: b.died <= n || undefined,
      });
      walk(value);
    }
    const before =
      n > 0 && this.callOf.data[n - 1] !== this.callOf.data[n] ? this.calls[this.callOf.data[n - 1]] : undefined;
    const ended =
      before &&
      !before.open &&
      before.end === n - 1 &&
      before.parent === this.callOf.data[n] &&
      this.results.has(before.id);
    return {
      step: n,
      path: this.path(n),
      line: this.line(n),
      frames,
      ...(deep ? { gap: { after: DEEP, count: all.length - DEEP - 8 } } : {}),
      globals,
      objects: [...objects.values()],
      ...(ended ? { returned: { name: before.name, text: this.resultOf(before.id, n) } } : {}),
    };
  }
  /** The address a pointer value holds, and whether the library counts how often the thing is in use. */
  private address(v: Value) {
    const { at, type } = this.parse(v.place);
    const t = this.type(type);
    return this.word(t?.k === "struct" && t.view?.as === "pointer" ? at + t.view.at : at);
  }
  private counted(v: Value) {
    const t = this.type(this.parse(v.place).type);
    return t?.k === "struct" && t.view?.as === "pointer" && t.view.count !== undefined;
  }
  private pointedType(v: Value): number {
    const { type } = this.parse(v.place);
    const t = this.type(type);
    if (t?.k === "pointer") return t.to;
    if (t?.k === "struct" && t.view?.as === "pointer") return t.view.to;
    if (t?.k === "struct" && t.view?.as === "same") {
      const s = this.type(t.view.of);
      return s?.k === "pointer" ? s.to : -1;
    }
    return -1;
  }
  /** What a block holds, seen through a pointer's type: one thing, or as many as fit. */
  private blockValue(o: Owner, type: number, n: number, start = 0, one = false): Value {
    const t = this.type(type);
    const size = this.sizeOf(type);
    const label = this.types[type]?.name ?? "";
    const v = (kind: Value["kind"], text: string, more: Partial<Value> = {}): Value => ({
      name: "",
      type: label,
      kind,
      text,
      place: this.place(o, o.at, o.size, type),
      set: this.isSet(o.at, o.size, o, n),
      ...more,
    });
    if (!t || t.k === "opaque" || t.k === "function")
      return v("opaque", `${o.size} bytes`, { type: `${o.size} bytes` });
    const from = o.at + start;
    const count = one ? 1 : Math.floor((o.size - start) / size);
    const tail = t.k === "struct" ? this.type(t.members.at(-1)?.type ?? -1) : undefined;
    const open = tail?.k === "array" && Number(tail.counts[0]) <= 0;
    if (count < 1) return v("opaque", `${o.size} bytes, too few for ${label}`, { type: `${o.size} bytes` });
    if (count === 1 || open) return this.value("", type, from, o, n, 1);
    const inner = t.k === "array" ? { counts: [count, ...this.counts(t, 0)], of: t.of } : { counts: [count], of: type };
    return this.array(
      (k, text, more) => v(k, text, { type: `${label}[${count}]`, ...more }),
      inner.counts,
      inner.of,
      from,
      o,
      n,
      1,
    );
  }
  private resultOf(call: number, n: number) {
    const fn = this.slots[call].fn;
    const raw = this.results.get(call)!;
    const size = this.sizeOf(fn.returns);
    const t = this.type(fn.returns);
    if (!t) return "";
    const scalars: { at: number; float: boolean; wide: boolean; whole: boolean }[] = [];
    const flat = (i: number, at: number) => {
      const x = this.type(i);
      if (x?.k === "struct") x.members.forEach((m) => flat(m.type, at + m.at));
      else if (x?.k === "array")
        for (let k = 0; k < Math.min(4, x.counts[0] as number); k++) flat(x.of, at + k * this.sizeOf(x.of));
      else if (x)
        scalars.push({
          at,
          float: x.k === "float" || (x.k === "complex" && x.format !== "int"),
          wide: x.k === "float" && x.size === 16 && !x.format,
          whole: x.k === "float" && x.size === 16 && !!x.format, // one register holds all of it
        });
    };
    flat(fn.returns, 0);
    const o: Owner = { id: "g", at: SCRATCH, size, type: fn.returns, since: 0, name: "", frame: 0 };
    let at = SCRATCH;
    if (t.k === "complex" && size === 32) {
      // both numbers on top of the old floating point stack
      const both = Uint8Array.from({ length: 32 }, (_, i) => (i % 16 < 10 ? raw[48 + i] : 0));
      this.memory.swap(at, both, 0, 32, null);
    } else if (size > 16 || (t.k === "struct" && t.byReference))
      at = Number(new DataView(raw.buffer, raw.byteOffset).getBigUint64(0, true));
    else {
      const out = new Uint8Array(16);
      let ints = 0;
      let floats = 0;
      if (scalars.some((s) => s.wide)) out.set(raw.subarray(48, 58));
      else
        for (let part = 0; part * 8 < size; part++) {
          const own = scalars.filter((s) => s.at >= part * 8 && s.at < part * 8 + 8);
          const sse = (own.length > 0 && own.every((s) => s.float)) || (t.k === "complex" && t.format !== "int");
          if (own[0]?.whole) {
            out.set(raw.subarray(16 + floats * 16, 32 + floats++ * 16), part++ * 8);
            continue;
          }
          out.set(
            sse ? raw.subarray(16 + floats * 16, 24 + floats++ * 16) : raw.subarray(ints * 8, ++ints * 8),
            part * 8,
          );
        }
      this.memory.swap(SCRATCH, out, 0, 16, null);
    }
    return short(this.value("", fn.returns, at, o, n, 2));
  }

  lastWrite(place: string, n: number): number | null {
    const { o, at, size } = this.parse(place, n);
    if (at < PAGE) return null; // a register holds now this and now that
    const k = this.written(at, size, o.since, n);
    if (k > 0) return k - 1;
    if (o.id[0] === "b") {
      const b = this.blocks[Number(o.id.slice(1))];
      if (b.was >= 0) {
        const was = this.blocks[b.was];
        if (at - b.at < was.size) {
          const w = this.written(was.at + at - b.at, size, was.since, b.born);
          return w > 0 ? w - 1 : null;
        }
      }
    }
    return null;
  }
  writes(place: string): Write[] {
    const { o, at, size, type, bits } = this.parse(place);
    if (at < PAGE) return [];
    const back = this.cursor;
    const steps = new Set<number>();
    const out: Write[] = [];
    const until =
      o.id[0] === "b"
        ? this.blocks[Number(o.id.slice(1))].died
        : o.id[0] === "c"
          ? this.calls[Number(o.id.slice(1).split(".")[0])].end + 1
          : o.id[0] === "u"
            ? this.calls[Number(o.id.split(".")[2])].end + 1
            : Infinity;
    if (size > PAGE) {
      for (let k = Math.max(1, o.since + 1); k < this.length; k++) if (this.hits(k, at, size)) steps.add(k);
    } else
      for (let g = Math.floor(at / GRAIN), e = Math.floor((at + size - 1) / GRAIN); g <= e; g++)
        for (const k of this.grains.get(g) ?? []) if (k > o.since && k <= until && this.hits(k, at, size)) steps.add(k);
    for (const k of this.large) if (k > o.since && k <= until && this.hits(k, at, size)) steps.add(k);
    let before = "";
    for (const k of [...steps].sort((a, b) => a - b).slice(-5000)) {
      this.seek(k);
      const v = this.value("", type, at, o, k, 1, bits);
      const text = short(v);
      if (text !== before || !out.length) out.push({ step: k - 1, text, num: v.num });
      before = text;
    }
    this.seek(back);
    return out;
  }
  part(place: string, from: number, count: number): Value[] {
    const { o, at, size, type } = this.parse(place);
    const t = this.type(type);
    void size;
    const inner = t?.k === "array" ? { counts: this.counts(t, o.frame), of: t.of } : null;
    if (o.id[0] === "b") {
      const b = this.blocks[Number(o.id.slice(1))];
      o.at = b.at;
      o.size = b.size;
    }
    if (!inner) {
      const each = this.sizeOf(type);
      const n = Math.floor(o.size / each);
      return (
        this.array(
          (k, text, more) => ({ name: "", type: "", kind: k, text, place, set: true, ...more }),
          [n],
          type,
          o.at,
          o,
          this.cursor,
          1,
          from,
          count,
        ).items ?? []
      );
    }
    return (
      this.array(
        (k, text, more) => ({ name: "", type: "", kind: k, text, place, set: true, ...more }),
        inner.counts,
        inner.of,
        at,
        o,
        this.cursor,
        1,
        from,
        count,
      ).items ?? []
    );
  }
  /** By the line that asked for it, once the program has ended by itself. */
  override leaks(): Leak[] {
    if (!this.ending || this.ending.signal) return [];
    const lines = new Map<string, Leak>();
    for (const b of this.blocks) {
      if (b.died !== Infinity || b.library || b.mapped) continue;
      const step = Math.max(0, b.born - 1);
      const path = this.path(step);
      const line = this.line(step);
      const l = lines.get(`${path}:${line}`) ?? { step, path, line, name: this.call(step).name, count: 0, bytes: 0 };
      l.count++;
      l.bytes += b.size;
      lines.set(`${path}:${line}`, l);
    }
    return [...lines.values()].sort((a, b) => b.bytes - a.bytes);
  }
}

/* ── Writing values down ─────────────────────────────────────────────────── */

const within = (scope: [number, number][], at: number) => scope.some(([lo, hi]) => at >= lo && at < hi);
const hex = (n: number) => "0x" + n.toString(16);
const escapes: Record<number, string> = {
  0: "\\0",
  7: "\\a",
  8: "\\b",
  9: "\\t",
  10: "\\n",
  11: "\\v",
  12: "\\f",
  13: "\\r",
  27: "\\e",
  39: "\\'",
  92: "\\\\",
};
const quoted = (n: number) =>
  `'${escapes[n] ?? (n >= 32 && n < 127 ? String.fromCharCode(n) : n > 159 && n < 0x110000 ? String.fromCodePoint(n) : "\\x" + (n & 255).toString(16).padStart(2, "0"))}'`;
/** Inside another value an address says nothing: that it leads somewhere is enough. */
const short = (v: Value) =>
  v.set === false && !v.items
    ? "?"
    : v.kind === "pointer" && v.text.startsWith("0x")
      ? "→"
      : v.text.length > 48
        ? v.text.slice(0, 46) + "…"
        : v.text;
const brief = (items: Value[], total: number, open: string, close: string) =>
  open + items.slice(0, 12).map(short).join(", ") + (total > 12 ? ", …" : "") + close;

/** A floating number in the fewest digits that name it exactly, and as a double. */
function float(b: Uint8Array, format?: string): [string, number] {
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength);
  const special = (x: number) => (Number.isNaN(x) ? "nan" : x < 0 ? "-inf" : "inf");
  /** The shortest text that means x and not one of its neighbours, which lie `apart` from it, or half of that below a power of two. */
  const shortest = (x: number, apart: number, power = false): [string, number] => {
    if (!Number.isFinite(x)) return [special(x), x];
    if (!x) return [Object.is(x, -0) ? "-0" : "0", x];
    for (let p = apart ? 1 : 18; p < 18; p++) {
      const s = Number(x.toPrecision(p));
      const over = Math.abs(s) - Math.abs(x);
      if (over < apart / 2 && -over < apart / (power ? 4 : 2)) return [String(s), x];
    }
    return [String(x), x];
  };
  if (format === "decimal") return decimal(b);
  if (b.length === 8) {
    const x = v.getFloat64(0, true);
    return shortest(x, 0);
  }
  if (b.length === 4) {
    const x = v.getFloat32(0, true);
    const raw = v.getUint32(0, true);
    return shortest(x, 2 ** (Math.max(1, (raw >> 23) & 255) - 150), !(raw & 0x7fffff));
  }
  if (b.length === 2) {
    const h = v.getUint16(0, true);
    const brain = format === "brain"; // 8 bits of exponent and 7 of mantissa, where the usual one has 5 and 10
    const [bits, bias] = brain ? [7, 127] : [10, 15];
    const e = (h & 0x7fff) >> bits;
    const m = h & (2 ** bits - 1);
    const sign = h >> 15 ? -1 : 1;
    const apart = 2 ** (Math.max(1, e) - bias - bits);
    return shortest(sign * (e > 2 * bias ? (m ? NaN : Infinity) : ((e ? 2 ** bits : 0) + m) * apart), apart, !m);
  }
  // 15 bits of exponent and a sign. The x87 format has 64 bits of mantissa with the leading one written out, the other one 112.
  const quad = format === "quad";
  const top = v.getUint16(quad ? 14 : 8, true);
  const e = top & 0x7fff;
  const sign = top >> 15 ? "-" : "";
  const bits = quad ? 112n : 63n;
  const low = v.getBigUint64(0, true);
  const part = quad ? low | ((v.getBigUint64(8, true) & 0xffffffffffffn) << 64n) : low;
  const rest = part & ((1n << bits) - 1n);
  if (e === 0x7fff) return rest ? ["nan", NaN] : [sign + "inf", sign ? -Infinity : Infinity];
  const m = quad && e ? part | (1n << bits) : part;
  if (!m) return [sign + "0", sign ? -0 : 0];
  const text = sign + scaled(m, Math.max(1, e) - 16383 - Number(bits), quad ? 33 : 18);
  return [text, Number(text)];
}
/** m × 2^e, rounded to so many digits. */
function scaled(m: bigint, e: number, digits: number) {
  let num = m;
  let den = 1n;
  if (e > 0) num <<= BigInt(e);
  else den <<= BigInt(-e);
  let ten = num.toString().length - den.toString().length - digits;
  if (ten > 0) den *= 10n ** BigInt(ten);
  else num *= 10n ** BigInt(-ten);
  let q = (num * 2n + den) / (den * 2n);
  if (q >= 10n ** BigInt(digits)) {
    ten += 1;
    q = (num * 2n + den * 10n) / (den * 20n);
  }
  return written(
    q.toString().replace(/0+$/, (z) => ((ten += z.length), "")),
    ten,
  );
}
/** Digits times a power of ten, the way numbers are written. */
function written(digits: string, ten: number) {
  const power = ten + digits.length - 1;
  if (power < -6 || power > 20)
    return `${digits[0]}${digits.length > 1 ? "." + digits.slice(1) : ""}e${power < 0 ? "-" : "+"}${Math.abs(power)}`;
  if (power < 0) return "0." + "0".repeat(-power - 1) + digits;
  return digits.length <= power + 1
    ? digits.padEnd(power + 1, "0")
    : digits.slice(0, power + 1) + "." + digits.slice(power + 1);
}
/** _Decimal32, 64 and 128: a whole number and a power of ten, in the form x86 uses. */
function decimal(b: Uint8Array): [string, number] {
  let x = 0n;
  for (let i = b.length - 1; i >= 0; i--) x = (x << 8n) | BigInt(b[i]);
  const width = b.length * 8;
  const [bits, bias] = { 4: [8, 101], 8: [10, 398], 16: [14, 6176] }[b.length]!;
  const sign = x >> BigInt(width - 1) ? "-" : "";
  const lead = Number((x >> BigInt(width - 6)) & 31n);
  if (lead === 31) return ["nan", NaN];
  if (lead === 30) return [sign + "inf", sign ? -Infinity : Infinity];
  const large = lead >> 3 === 3; // the first digit is 8 or 9, and the exponent begins two bits later
  const under = BigInt(width - 1 - bits - (large ? 2 : 0));
  const power = Number((x >> under) & ((1n << BigInt(bits)) - 1n)) - bias;
  const m = (x & ((1n << under) - 1n)) | (large ? 4n << under : 0n);
  const text = sign + (m ? written(m.toString(), power) : "0");
  return [text, Number(text)];
}
