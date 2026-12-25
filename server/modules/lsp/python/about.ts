// The documentation of libraries, from the Python that runs the reader's programs: two small processes for each Python, kept for a
// while: one reads, and the other loads what has its documentation only when it runs. Whoever asks for the first need not wait for the other.
import { spawn, type ChildProcess } from "node:child_process";
import { join } from "node:path";
import { createInterface } from "node:readline";

export type About = {
  name?: string;
  kind?: string;
  doc?: string;
  call?: string;
  error?: string;
  holds?: boolean;
  inside?: Record<string, "c" | "f" | "v">;
};
export type Question = { file: string; line: number; call?: boolean } | { module: string; name?: string };

type Said = About & { later?: boolean };
const IDLE = 10 * 60_000;
export class Library {
  private reads: Asked;
  private runs: Asked;
  private known = new Map<string, Promise<About>>();
  constructor(python: string) {
    this.reads = new Asked(python, "read");
    this.runs = new Asked(python, "run");
  }
  /** What there is to say, or nothing. Loading a package for the first time takes a moment; `most`: how long that may be. */
  async about(q: Question, most = 4000): Promise<About> {
    const key = JSON.stringify(q);
    let p = this.known.get(key);
    if (!p) {
      p = this.reads.ask(q).then((a) => (a.later ? this.runs.ask(q) : a));
      this.known.set(key, p);
      if (this.known.size > 2000) this.known.delete(this.known.keys().next().value!);
    }
    return Promise.race([p, new Promise<About>((done) => setTimeout(done, most, {}).unref())]);
  }
  private held = new Map<string, boolean | undefined>();
  /** Whether a module has a name when it runs, which its text may not show. Nothing until that is known: then `then` hears of it. */
  holds(module: string, name: string, then: () => void): boolean | undefined {
    const key = `${module} ${name}`;
    if (!this.held.has(key)) {
      this.held.set(key, undefined);
      void this.runs.ask({ module, holds: name }).then((a) => {
        this.held.set(key, a.holds ?? false);
        then();
      });
    }
    return this.held.get(key);
  }
  /** The names that a module makes for itself while it is loaded. */
  inside = async (module: string) => (await this.runs.ask({ module, inside: true })).inside ?? {};
  /** Loads what a text uses before anybody asks about it. */
  load(modules: string[]) {
    void this.runs.ask({ load: modules });
  }
  stop() {
    this.reads.stop();
    this.runs.stop();
  }
}
class Asked {
  private python: string;
  private how: string;
  private child?: ChildProcess;
  private waiting = new Map<number, (a: Said) => void>();
  private next = 1;
  private idle?: NodeJS.Timeout;
  private loaded = new Set<string>();
  constructor(python: string, how: string) {
    this.python = python;
    this.how = how;
  }
  ask(q: Question | { load: string[] } | { module: string; holds: string } | { module: string; inside: true }) {
    return new Promise<Said>((done) => {
      const id = this.next++;
      const p = this.start();
      if ("load" in q) {
        q = { load: q.load.filter((m) => !this.loaded.has(m) && this.loaded.add(m)) };
        if (!q.load.length) return done({});
      }
      this.waiting.set(id, done);
      p.stdin!.write(JSON.stringify({ id, ...q }) + "\n");
      clearTimeout(this.idle);
      this.idle = setTimeout(() => this.stop(), IDLE).unref();
    });
  }
  private start() {
    if (this.child) return this.child;
    const p = (this.child = spawn(this.python, ["-u", join(import.meta.dirname, "about.py"), this.how], {
      stdio: ["pipe", "pipe", "ignore"],
      cwd: "/",
    }));
    this.loaded.clear();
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
