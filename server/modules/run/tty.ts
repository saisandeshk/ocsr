// A program in a terminal, and the windows that watch it. What it printed is kept within bounds and replayed to a
// window that opens later; a window that cannot keep up slows the program down instead of filling memory.
import { readFileSync } from "node:fs";
import { gzipSync } from "node:zlib";
import pty from "@lydell/node-pty";
import type { WebSocket } from "ws";

const LF = 10;
const count = (b: Buffer) => {
  let n = 0;
  for (let i = 0; i < b.length; i++) if (b[i] === LF) n++;
  return n;
};

/** The beginning and the end of a long text. What lies between is counted, not kept. */
export class Tape {
  bytes = 0;
  lines = 0;
  private head: Buffer[] = [];
  private tail: Buffer[] = [];
  private headSize = 0;
  private headLines = 0;
  private tailSize = 0;
  private full = false;
  private keep: { head: number; headLines: number; tail: number; tailLines: number };
  constructor(keep = { head: 256 << 10, headLines: 3000, tail: 512 << 10, tailLines: 5000 }) {
    this.keep = keep;
    this.full = !keep.head;
  }
  push(b: Buffer) {
    const n = count(b);
    this.bytes += b.length;
    this.lines += n;
    if (!this.full) {
      if (this.headSize + b.length <= this.keep.head && this.headLines + n <= this.keep.headLines) {
        this.head.push(b);
        this.headSize += b.length;
        this.headLines += n;
        return;
      }
      this.full = true;
    }
    // Small pieces are joined, or a chatty program would leave thousands of them.
    const last = this.tail.at(-1);
    if (last && last.length + b.length < 8192) this.tail[this.tail.length - 1] = Buffer.concat([last, b]);
    else this.tail.push(b);
    this.tailSize += b.length;
    while (this.tailSize - this.tail[0].length >= this.keep.tail) this.tailSize -= this.tail.shift()!.length;
  }
  /** Everything kept. Where something is missing, `gap` says how much. */
  text(
    gap = (lines: number, bytes: number) =>
      `\x1b[0m\r\n\x1b[2m⋯ ${lines.toLocaleString("en")} lines (${size(bytes)}) not shown ⋯\x1b[0m\r\n`,
  ): Buffer {
    const head = Buffer.concat(this.head);
    let tail: Buffer = Buffer.concat(this.tail);
    if (!tail.length) return head;
    if (head.length + tail.length === this.bytes && count(tail) <= this.keep.tailLines)
      return Buffer.concat([head, tail]);
    // Start at the beginning of a line, so no color code or letter is cut in half.
    let from = tail.length;
    let lines = 0;
    while (from > 0 && lines <= this.keep.tailLines) if (tail[--from] === LF) lines++;
    from = tail[from] === LF ? from + 1 : tail.indexOf(LF) + 1;
    tail = tail.subarray(from);
    const missing = this.bytes - head.length - tail.length;
    return Buffer.concat([
      head,
      Buffer.from(head.length ? gap(this.lines - this.headLines - count(tail), missing) : "\x1b[0m"),
      tail,
    ]);
  }
}
export const size = (b: number) =>
  b < 1024
    ? `${b} bytes`
    : b < 1 << 20
      ? `${Math.round(b / 1024)} KB`
      : b < 1 << 30
        ? `${(b / (1 << 20)).toFixed(1)} MB`
        : `${(b / (1 << 30)).toFixed(1)} GB`;

type Watcher = { ws: WebSocket; waiting: number };
const WINDOW = 512 << 10; // sent to a window and not drawn yet
const FLOOD = 1 << 20; // this much within a beat is more than anyone reads
const BEAT = 200;

type Printed = { bytes: number; lines: number };
/** Output as it goes to the windows that watch it. `skip`: when far too much comes, stop sending and show the end once it is calm. */
export class Show {
  tape: Tape;
  flooding = false;
  behind = false;
  private o: {
    tape?: Tape;
    skip?: boolean;
    onFlood?: (now?: Printed) => void;
    onBehind?: (behind: boolean) => void;
    /** Hears all of it. */ onData?: (b: Buffer) => void;
  };
  private watchers = new Set<Watcher>();
  private queue: Buffer[] = [];
  private timer?: NodeJS.Timeout;
  private flushed = 0;
  private beat?: NodeJS.Timeout;
  private inBeat = 0;
  private calm = 0;
  private alt = false;
  constructor(o: Show["o"] = {}) {
    this.o = o;
    this.tape = o.tape ?? new Tape();
  }
  push(b: Buffer) {
    this.o.onData?.(b);
    this.queue.push(b);
    if (performance.now() - this.flushed > 8) this.flush();
    else this.timer ??= setTimeout(() => this.flush(), 6);
  }
  private flush() {
    clearTimeout(this.timer);
    this.timer = undefined;
    this.flushed = performance.now();
    if (!this.queue.length) return;
    const b = this.queue.length === 1 ? this.queue[0] : Buffer.concat(this.queue);
    this.queue = [];
    this.tape.push(b);
    this.inBeat += b.length;
    this.beat ??= setInterval(() => this.onBeat(), BEAT).unref();
    const on = b.lastIndexOf("\x1b[?1049h");
    const off = b.lastIndexOf("\x1b[?1049l");
    if (on >= 0 || off >= 0) this.alt = on > off;
    if (this.o.skip && !this.alt && !this.flooding && this.inBeat > FLOOD) {
      this.flooding = true;
      this.calm = 0;
      this.o.onFlood?.(this.printed);
      this.pace();
    }
    if (this.flooding) return;
    for (const w of this.watchers) {
      w.ws.send(b);
      w.waiting += b.length;
    }
    this.pace();
  }
  private get printed() {
    return { bytes: this.tape.bytes, lines: this.tape.lines };
  }
  // The source waits while every window is behind. One slow window among several does not hold the others up.
  private pace() {
    const now =
      this.watchers.size > 0 &&
      !this.flooding &&
      [...this.watchers].every((w) => w.waiting > (this.behind ? WINDOW / 4 : WINDOW));
    if (now !== this.behind) {
      this.behind = now;
      this.o.onBehind?.(now);
    }
  }
  private onBeat() {
    const n = this.inBeat;
    this.inBeat = 0;
    if (!n && !this.flooding) {
      clearInterval(this.beat);
      this.beat = undefined;
    }
    if (!this.flooding) return;
    this.calm = n < 64 << 10 ? this.calm + 1 : 0;
    if (this.calm > 1) this.settle();
    else this.o.onFlood?.(this.printed);
  }
  private settle() {
    this.flooding = false;
    this.o.onFlood?.();
    for (const w of this.watchers) this.replay(w);
    this.pace();
  }
  private replay(w: Watcher) {
    const b = this.tape.text();
    const text = this.alt && b.lastIndexOf("\x1b[?1049h") < 0 ? Buffer.concat([Buffer.from("\x1b[?1049h"), b]) : b;
    const zip = text.length > 16 << 10;
    // Over a tunnel a few megabytes of old output take seconds; packed, a moment.
    w.ws.send(JSON.stringify({ replay: text.length, zip }));
    if (text.length) w.ws.send(zip ? gzipSync(text, { level: 1 }) : text);
    w.waiting = text.length;
  }
  /** Nothing more will come. */
  end() {
    this.flush();
    clearInterval(this.beat);
    this.beat = undefined;
    if (this.flooding) this.settle();
  }
  /** Shows a window everything so far, and then what comes. The window answers with how much it has drawn. */
  watch(ws: WebSocket) {
    this.flush();
    const w: Watcher = { ws, waiting: 0 };
    this.watchers.add(w);
    this.replay(w);
    return {
      drawn: (n: number) => {
        w.waiting = Math.max(0, w.waiting - n);
        this.pace();
      },
      leave: () => {
        this.watchers.delete(w);
        this.pace();
      },
    };
  }
}

/** A program in a terminal of its own. */
export class Tty {
  show: Show;
  pid: number;
  alive = true;
  cols: number;
  rows: number;
  private pty: pty.IPty;
  private reading = 0;
  private heard = 0;
  private rested = false;
  private held = false;
  constructor(o: {
    file: string;
    args: string[];
    cwd: string;
    env: Record<string, string>;
    cols?: number;
    rows?: number;
    show: ConstructorParameters<typeof Show>[0] | Show;
    onOutput?: () => void;
    onExit: (code: number, signal: number) => void;
  }) {
    this.cols = o.cols || 80;
    this.rows = o.rows || 24;
    this.show = o.show instanceof Show ? o.show : new Show({ ...o.show, onBehind: (b) => this.hold(b) });
    this.pty = pty.spawn(o.file, o.args, {
      name: "xterm-256color",
      cols: this.cols,
      rows: this.rows,
      cwd: o.cwd,
      env: o.env,
      encoding: null,
    });
    this.pid = this.pty.pid;
    (this.pty.onData as any)((b: Buffer) => {
      // A flood would take the whole event loop. After 8ms without a pause the program waits for 8ms.
      const now = performance.now();
      if (now - this.heard > 2) this.reading = now;
      this.heard = now;
      this.show.push(b);
      o.onOutput?.();
      if (now - this.reading > 8 && !this.rested) {
        this.rested = true;
        this.pty.pause();
        setTimeout(() => {
          this.rested = false;
          this.reading = performance.now();
          this.go();
        }, 8);
      }
    });
    this.pty.onExit(({ exitCode, signal }) => {
      this.alive = false;
      this.show.end();
      o.onExit(exitCode, signal ?? 0);
    });
  }
  private go() {
    if (this.alive && !this.held && !this.rested) this.pty.resume();
  }
  hold(held: boolean) {
    this.held = held;
    if (held && this.alive) this.pty.pause();
    else this.go();
  }
  write(text: string) {
    if (this.alive) this.pty.write(text);
  }
  resize(cols: number, rows: number) {
    cols = Math.max(2, Math.min(1000, cols | 0));
    rows = Math.max(1, Math.min(500, rows | 0));
    if (!this.alive || (cols === this.cols && rows === this.rows)) return;
    this.cols = cols;
    this.rows = rows;
    try {
      this.pty.resize(cols, rows);
    } catch {}
  }
  /** The process group the keyboard belongs to: a program that was started, or the shell itself. */
  get front() {
    const stat = readFileSync(`/proc/${this.pid}/stat`, "utf8");
    return +stat.slice(stat.lastIndexOf(")") + 2).split(" ")[5];
  }
  /** Whether the shell itself waits for a key at its prompt. Only there it stands in a poll: while a program runs it waits for that,
   *  and for `read -s` it stands in a read. A shell that reads at its prompt too, as zsh does, is never said to be there. */
  get prompt() {
    try {
      const wait = readFileSync(`/proc/${this.pid}/wchan`, "utf8");
      return this.front === this.pid && /^(poll_schedule_timeout|do_select|do_sys_poll|ep_poll)/.test(wait);
    } catch {
      return false;
    }
  }
  /** Whether a program in front is waiting for something to be typed: it stands in a read of standard input. */
  asks() {
    if (!this.alive || performance.now() - this.heard < 30) return false;
    const [read, ...select] = process.arch === "arm64" ? [63, 72] : [0, 270, 23];
    try {
      const look = (pid: number, depth = 0): boolean => {
        const c = readFileSync(`/proc/${pid}/syscall`, "utf8").split(" ");
        if ((+c[0] === read && +c[1] === 0) || (select.includes(+c[0]) && +c[1] === 1)) return true;
        return (
          depth < 6 &&
          readFileSync(`/proc/${pid}/task/${pid}/children`, "utf8")
            .split(" ")
            .some((k) => +k > 0 && look(+k, depth + 1))
        );
      };
      return look(this.front);
    } catch {
      return false;
    }
  }
  kill(signal: NodeJS.Signals) {
    if (this.alive)
      try {
        process.kill(this.pid, signal);
      } catch {}
  }
}
