// The terminal of a debugged program, and what /proc tells about the program while it runs.
import { closeSync, readdirSync, readFileSync, readlinkSync, write } from "node:fs";
import { ReadStream } from "node:tty";
import * as pty from "@lydell/node-pty";
import { held } from "../run/guard.ts";

const KEEP = 256 << 10;

/** A terminal with nobody in it yet: gdb starts the program on `path`, and it becomes the program's own, Ctrl+C included. */
export class Screen {
  /** The last of what was printed, for a window that comes back. */
  kept = "";
  path = "";
  private master?: ReadStream;
  private slave = -1;
  private child?: pty.IPty;
  private fd = -1;
  private queue: Buffer[] = [];
  private writing = false;
  private pending = "";
  private timer?: NodeJS.Timeout;
  private show: (data: string) => void;
  private size: [number, number];
  /** True while the window cannot keep up. The program then waits at its next print, as it would in any terminal. */
  full: () => boolean = () => false;
  /** Lines the runtime prints about being debugged. */
  hide?: RegExp;
  /** Hears what `hide` takes out. */
  onHide?: (text: string) => void;
  /** How such lines begin. One that has come in part waits a moment for the rest of it. */
  begin: string[] = [];
  private part = "";
  private late?: NodeJS.Timeout;

  constructor(size: [number, number] | undefined, show: (data: string) => void) {
    this.size = size ?? [80, 24];
    this.show = show;
  }
  open() {
    const t = (pty as any).native.open(...this.size);
    this.path = t.pty;
    this.fd = t.master;
    this.slave = t.slave;
    this.master = new ReadStream(t.master);
    this.master.setEncoding("utf8");
    this.master.on("data", (d) => this.take(String(d)));
    this.master.on("error", () => {});
    return this;
  }
  /** Runs a command in the terminal, for debuggers that start the program through us. */
  spawn(command: string[], cwd: string, env: Record<string, string>) {
    this.child = pty.spawn(...held(command[0], command.slice(1)), {
      cols: this.size[0],
      rows: this.size[1],
      cwd,
      env,
      name: "xterm-256color",
    });
    this.child.onData((d) => this.take(d));
    return this.child;
  }
  private take(d: string, whole = false) {
    if (this.hide) {
      clearTimeout(this.late);
      d = (this.part + d).replace(this.hide, (m) => (this.onHide?.(m), ""));
      this.part = "";
      const at = d.lastIndexOf("\n") + 1;
      const last = d.slice(at);
      if (last && !whole && this.begin.some((b) => b.startsWith(last) || last.startsWith(b))) {
        this.part = last;
        d = d.slice(0, at);
        this.late = setTimeout(() => this.take("", true), 120);
      }
    }
    if (!d) return;
    this.pending += d;
    this.timer ??= setTimeout(() => this.flush(), 12);
    if (this.pending.length > KEEP) {
      this.master?.pause();
      this.child?.pause();
    }
  }
  flush() {
    clearTimeout(this.timer);
    this.timer = undefined;
    if (!this.pending) return;
    if (this.full()) {
      this.timer = setTimeout(() => this.flush(), 60);
      return;
    }
    const d = this.pending;
    this.pending = "";
    this.kept = (this.kept + d).slice(-KEEP);
    this.show(d);
    this.master?.resume();
    this.child?.resume();
  }
  write(data: string) {
    if (this.child) return this.child.write(data);
    if (this.fd < 0) return;
    this.queue.push(Buffer.from(data));
    this.drain();
  }
  private drain() {
    const b = this.queue[0];
    if (!b || this.writing || this.fd < 0) return;
    this.writing = true;
    write(this.fd, b, (e, n) => {
      this.writing = false;
      if (e && (e as any).code !== "EAGAIN") {
        this.queue = [];
        return;
      }
      if (n) {
        if (n < b.length) this.queue[0] = b.subarray(n);
        else this.queue.shift();
      }
      if (e) setTimeout(() => this.drain(), 20);
      else this.drain();
    });
  }
  resize(cols: number, rows: number) {
    if (!(cols > 1 && rows > 1 && cols < 1000 && rows < 1000)) return;
    this.size = [cols, rows];
    try {
      if (this.child) this.child.resize(cols, rows);
      else if (this.fd >= 0) (pty as any).native.resize(this.fd, cols, rows, 0, 0);
    } catch {
      /* it just ended */
    }
  }
  close() {
    this.full = () => false;
    if (this.part) this.take("", true);
    this.flush();
    this.queue = [];
    if (this.fd < 0) return;
    this.fd = -1;
    this.master?.destroy();
    try {
      closeSync(this.slave);
    } catch {
      /* already closed */
    }
  }
}

const read = (path: string) => {
  try {
    return readFileSync(path, "utf8");
  } catch {
    return "";
  }
};
/** System calls that block, by number: x86-64 and arm64 have different ones. */
const calls =
  process.arch === "arm64"
    ? { read: 63, select: 72, poll: 73, wait: 98 }
    : ({ read: 0, select: 270, oldSelect: 23, poll: 7, ppoll: 271, wait: 202 } as Record<string, number>);

/** Is it waiting for someone to type, or are all its threads waiting for each other? */
export function waiting(pid: number, tty: string): "input" | "threads" | undefined {
  let tasks: string[];
  try {
    tasks = readdirSync(`/proc/${pid}/task`);
  } catch {
    return;
  }
  let stuck = tasks.length > 1;
  for (const t of tasks.slice(0, 64)) {
    const [n, ...args] = read(`/proc/${pid}/task/${t}/syscall`).trim().split(" ").map(Number);
    if (n !== calls.wait) stuck = false;
    const fd = n === calls.read ? args[0] : (n === calls.select || n === calls.oldSelect) && args[0] === 1 ? 0 : -1;
    if (fd >= 0)
      try {
        const to = readlinkSync(`/proc/${pid}/fd/${fd}`);
        if (to === tty || (!tty && to.startsWith("/dev/pts/"))) return "input";
      } catch {
        /* gone */
      }
  }
  return stuck ? "threads" : undefined;
}

/** Ends every process that carries our mark in its environment: the program, its children, and children that left its group. */
export function sweep(mark: string) {
  let found = 0;
  for (const p of readdirSync("/proc"))
    if (
      /^\d+$/.test(p) &&
      +p !== process.pid &&
      read(`/proc/${p}/environ`)
        .split("\0")
        .includes("OCSR_DEBUG=" + mark)
    ) {
      found++;
      try {
        process.kill(+p, "SIGKILL");
      } catch {
        /* already gone */
      }
    }
  return found;
}
