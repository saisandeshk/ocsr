// Child processes that read PDFs: two for what someone is waiting for, and one of low priority that indexes the shelves.
import { fork, type ChildProcess } from "node:child_process";
import { constants, setPriority } from "node:os";
import { join } from "node:path";

type Task = { job: string; data: object; ms: number; done: (v: any) => void; fail: (e: Error) => void };
type Worker = { p: ChildProcess; task?: Task; timer?: NodeJS.Timeout };
/** Why a file could not be read, in a sentence. */
export class Unreadable extends Error {
  locked: boolean;
  constructor(message: string, locked = false) {
    super(message);
    this.locked = locked;
  }
}

class Line {
  private workers: Worker[] = [];
  private queue: Task[] = [];
  private most: number;
  private quiet: boolean;
  private shut = false;
  constructor(most: number, quiet: boolean) {
    this.most = most;
    this.quiet = quiet;
  }
  add(t: Task, first = false) {
    if (first) this.queue.unshift(t);
    else this.queue.push(t);
    this.next();
  }
  /** Starts a process before there is work for it: it takes longer to start than to draw a page. */
  ready() {
    if (!this.shut && !this.workers.length) this.rest(this.start());
  }
  private rest(w: Worker) {
    clearTimeout(w.timer);
    w.timer = setTimeout(() => this.end(w), 20_000).unref();
  }
  private next() {
    if (this.shut || !this.queue.length) return;
    const w = this.workers.find((w) => !w.task) || (this.workers.length < this.most ? this.start() : undefined);
    if (!w) return;
    const t = (w.task = this.queue.shift()!);
    clearTimeout(w.timer);
    w.timer = setTimeout(() => this.end(w, "Reading this file took too long."), t.ms);
    w.p.send({ job: t.job, ...t.data });
  }
  private start() {
    const w: Worker = {
      p: fork(join(import.meta.dirname, "read.ts"), { stdio: ["ignore", "ignore", "ignore", "ipc"] }),
    };
    this.workers.push(w);
    if (this.quiet && w.p.pid) setPriority(w.p.pid, constants.priority.PRIORITY_LOW);
    w.p.on("message", (m: any) => {
      const t = w.task;
      if (!t) return;
      w.task = undefined;
      this.rest(w);
      if (m.error) t.fail(new Unreadable(m.error, m.locked));
      else t.done(m.value);
      this.next();
    });
    w.p.on("error", () => this.end(w));
    w.p.on("exit", () => this.end(w));
    return w;
  }
  private end(w: Worker, why = "This file stopped the reader, so it cannot be opened.") {
    const i = this.workers.indexOf(w);
    if (i < 0) return;
    this.workers.splice(i, 1);
    clearTimeout(w.timer);
    w.p.kill("SIGKILL");
    w.task?.fail(new Unreadable(why));
    this.next();
  }
  close() {
    this.shut = true;
    for (const w of this.workers.splice(0)) {
      clearTimeout(w.timer);
      w.p.kill("SIGKILL");
    }
  }
}

export class Readers {
  private now = new Line(2, false);
  private later = new Line(1, true);
  /** `quiet` leaves the machine to others. `first`: before the shelves that wait there too, because someone reads it. */
  ask<T = any>(job: string, data: object, o: { ms?: number; quiet?: boolean; first?: boolean } = {}): Promise<T> {
    return new Promise((done, fail) =>
      (o.quiet ? this.later : this.now).add({ job, data, ms: o.ms ?? 60_000, done, fail }, o.first),
    );
  }
  ready() {
    this.now.ready();
  }
  close() {
    this.now.close();
    this.later.close();
  }
}
