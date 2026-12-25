// The documentation of libraries, from the Python that runs the reader's programs: one small process for each Python, kept for a while.
import { spawn, type ChildProcess } from "node:child_process";
import { join } from "node:path";
import { createInterface } from "node:readline";

export type About = { name?: string; kind?: string; doc?: string; call?: string; error?: string };
export type Question = { file: string; line: number; call?: boolean } | { module: string; name?: string };

const IDLE = 10 * 60_000;
export class Library {
  private python: string;
  private child?: ChildProcess;
  private waiting = new Map<number, (a: About) => void>();
  private next = 1;
  private idle?: NodeJS.Timeout;
  private known = new Map<string, Promise<About>>();
  constructor(python: string) {
    this.python = python;
  }
  /** What there is to say, or nothing. Loading a package for the first time takes a moment; `most`: how long that may be. */
  async about(q: Question, most = 4000): Promise<About> {
    const key = JSON.stringify(q);
    let p = this.known.get(key);
    if (!p) {
      p = this.ask(q);
      this.known.set(key, p);
      if (this.known.size > 2000) this.known.delete(this.known.keys().next().value!);
    }
    return Promise.race([p, new Promise<About>((done) => setTimeout(done, most, {}).unref())]);
  }
  private ask(q: Question) {
    return new Promise<About>((done) => {
      const id = this.next++;
      this.waiting.set(id, done);
      this.start().stdin!.write(JSON.stringify({ id, ...q }) + "\n");
      clearTimeout(this.idle);
      this.idle = setTimeout(() => this.stop(), IDLE).unref();
    });
  }
  private start() {
    if (this.child) return this.child;
    const p = (this.child = spawn(this.python, ["-u", join(import.meta.dirname, "about.py")], {
      stdio: ["pipe", "pipe", "ignore"],
      cwd: "/",
    }));
    p.stdin!.on("error", () => {});
    createInterface({ input: p.stdout! }).on("line", (l) => {
      try {
        const { id, ...a } = JSON.parse(l);
        this.waiting.get(id)?.(a);
        this.waiting.delete(id);
      } catch {}
    });
    const over = () => {
      if (this.child === p) this.child = undefined;
      for (const f of this.waiting.values()) f({});
      this.waiting.clear();
    };
    p.on("error", over);
    p.on("exit", over);
    return p;
  }
  stop() {
    clearTimeout(this.idle);
    this.child?.kill("SIGKILL");
    this.child = undefined;
  }
}
