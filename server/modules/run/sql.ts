// The PostgreSQL of each workspace: started with the first query, kept warm for a while, stopped with the desk.
import { fork, type ChildProcess } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, readFileSync, rmSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import type { App } from "../../app.ts";
import { cache, expand } from "../../config.ts";
import type { SqlAnswer, SqlJob } from "./sql-worker.ts";

const IDLE = 10 * 60_000;
type Db = { p: ChildProcess; busy: ((m: SqlAnswer) => void) | null; idle?: NodeJS.Timeout };
/** The tables of the example database, to recognize a query that wants it. */
export const bookshop = new Set(
  "bookshop authors genres books customers wallets orders order_items reviews staff".split(" "),
);

export class Postgres {
  private app: App;
  private open = new Map<string, Db>();
  private ready = new Map<string, Db>();
  private made = new Map<string, Promise<string>>();
  constructor(app: App) {
    this.app = app;
    app.onClose(() => {
      for (const id of this.open.keys()) this.stop(id);
      for (const d of this.ready.values()) d.p.kill("SIGKILL");
    });
  }
  private db(id: string, dir: string): Db {
    return this.open.get(id) ?? this.begin(id, [join(dir, ".ocsr", "pg")]);
  }
  private begin(id: string, args: string[]): Db {
    const p = fork(join(import.meta.dirname, "sql-worker.ts"), args, {
      stdio: ["ignore", "ignore", "pipe", "ipc"],
      env: { ...process.env, TZ: process.env.TZ || Intl.DateTimeFormat().resolvedOptions().timeZone },
    });
    const d: Db = { p, busy: null };
    let said = "";
    p.stderr!.on("data", (b) => (said = (said + b).slice(-2000)));
    p.on("message", (m: SqlAnswer) => d.busy?.(m));
    p.on("exit", (code, signal) => {
      if (this.open.get(id) === d) this.open.delete(id);
      d.busy?.({
        t: "broken",
        text: signal ? "stopped" : said.trim().split("\n").at(-1) || `PostgreSQL ended with exit code ${code}`,
      });
    });
    this.open.set(id, d);
    return d;
  }
  /** Runs one job and reports what it prints. Resolves with the last answer: "done" or "broken". */
  do(id: string, dir: string, job: SqlJob, print: (text: string) => void): Promise<SqlAnswer> {
    const d = this.db(id, dir);
    return this.ask(d, job, print).finally(() => {
      if (this.open.get(id) === d) d.idle = setTimeout(() => this.stop(id), IDLE).unref();
    });
  }
  private ask(d: Db, job: SqlJob, print: (text: string) => void): Promise<SqlAnswer> {
    clearTimeout(d.idle);
    return new Promise((done) => {
      const end = (m: SqlAnswer) => {
        d.busy = null;
        done(m);
      };
      d.busy = (m) => {
        if (m.t === "out") print(m.text);
        else if (m.t !== "ready") end(m);
      };
      d.p.send(job);
    });
  }
  /** The example databases as archives, made once. */
  private archive(kind: "bookshop" | "empty"): Promise<string> {
    const script = kind === "bookshop" ? this.bookshop() : "";
    const to = join(
      cache,
      "pg",
      `${kind}-${createHash("sha1")
        .update(script ?? "")
        .digest("hex")
        .slice(0, 10)}.tar`,
    );
    let p = this.made.get(to);
    if (!p) {
      p = existsSync(to)
        ? Promise.resolve(to)
        : (async () => {
            if (script === null)
              throw new Error("The Bookshop's script comes with the Databases course, which is not on this machine.");
            const d = this.begin("archive:" + kind, ["memory"]);
            try {
              if (script) await this.ask(d, { t: "load", name: "bookshop", sql: script }, () => {});
              const r = await this.ask(d, { t: "dump", to }, () => {});
              if (r.t !== "done")
                throw new Error(r.t === "broken" ? r.text : "The example database could not be made.");
              return to;
            } finally {
              this.stop("archive:" + kind);
            }
          })();
      this.made.set(to, p);
      p.catch(() => this.made.delete(to));
    }
    return p;
  }
  /** One run on a database that begins as the example every time and is gone afterwards: the blocks of a lesson. The next one waits, warm. */
  async once(id: string, kind: "bookshop" | "empty", job: SqlJob, print: (text: string) => void): Promise<SqlAnswer> {
    const from = await this.archive(kind);
    let d = this.ready.get(kind);
    this.ready.delete(kind);
    if (!d || d.p.exitCode !== null) d = this.begin("spare", ["memory", from]);
    clearTimeout(d.idle);
    this.open.delete("spare");
    this.stop(id);
    this.open.set(id, d);
    try {
      return await this.ask(d, job, print);
    } finally {
      this.stop(id);
      if (!this.ready.has(kind)) {
        const next = this.begin("spare", ["memory", from]);
        this.open.delete("spare");
        this.ready.set(kind, next);
        next.idle = setTimeout(() => {
          if (this.ready.get(kind) === next) {
            this.ready.delete(kind);
            next.p.kill("SIGKILL");
          }
        }, IDLE).unref();
      }
    }
  }
  /** Ends the server of a workspace, whatever it is doing. The data stays. */
  stop(id: string) {
    const d = this.open.get(id);
    if (!d) return;
    this.open.delete(id);
    clearTimeout(d.idle);
    d.p.kill("SIGKILL");
  }
  /** Starts over with an empty database. */
  empty(id: string, dir: string) {
    this.stop(id);
    rmSync(join(dir, ".ocsr", "pg"), { recursive: true, force: true });
  }
  /** The script of the Databases course's example database, from the course itself. */
  bookshop(): string | null {
    const own = Object.values(this.app.config.sources).flatMap((s) => (s?.path ? [expand(s.path)] : []));
    const at = [
      ...own,
      join(homedir(), "Resources/FPA-courses"),
      join(cache, "content/courses"),
      join(cache, "content/learn"),
    ]
      .map((d) => join(d, "courses/databases/appendix-setting-up-your-lab.md"))
      .find((f) => existsSync(f));
    return (at && /^```sql\n(-- The Bookshop:[\s\S]*?)^```$/m.exec(readFileSync(at, "utf8"))?.[1]) || null;
  }
}
