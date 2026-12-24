// The PostgreSQL of each workspace: started with the first query, kept warm for a while, stopped with the desk.
import { fork, type ChildProcess } from "node:child_process";
import { existsSync, readFileSync, rmSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import type { App } from "../../app.ts";
import { cache, expand } from "../../config.ts";
import type { SqlAnswer, SqlJob } from "./sql-worker.ts";

const IDLE = 10 * 60_000;
type Db = { p: ChildProcess; busy: ((m: SqlAnswer) => void) | null; idle?: NodeJS.Timeout };
/** The tables of the example database, to recognize a query that wants it. */
export const bookshop = new Set("bookshop authors genres books customers wallets orders order_items reviews staff".split(" "));

export class Postgres {
  private app: App; private open = new Map<string, Db>();
  constructor(app: App) { this.app = app; app.onClose(() => { for (const id of this.open.keys()) this.stop(id); }); }
  private db(id: string, dir: string): Db {
    const old = this.open.get(id); if (old) return old;
    const p = fork(join(import.meta.dirname, "sql-worker.ts"), [join(dir, ".ocsr", "pg")], { stdio: ["ignore", "ignore", "pipe", "ipc"], env: { ...process.env, TZ: process.env.TZ || Intl.DateTimeFormat().resolvedOptions().timeZone } }), d: Db = { p, busy: null }; let said = "";
    p.stderr!.on("data", (b) => (said = (said + b).slice(-2000))); p.on("message", (m: SqlAnswer) => d.busy?.(m)); p.on("exit", (code, signal) => { if (this.open.get(id) === d) this.open.delete(id); d.busy?.({ t: "broken", text: signal ? "stopped" : said.trim().split("\n").at(-1) || `PostgreSQL ended with exit code ${code}` }); });
    this.open.set(id, d); return d;
  }
  /** Runs one job and reports what it prints. Resolves with the last answer: "done" or "broken". */
  do(id: string, dir: string, job: SqlJob, print: (text: string) => void): Promise<SqlAnswer> {
    const d = this.db(id, dir); clearTimeout(d.idle);
    return new Promise((done) => { const end = (m: SqlAnswer) => { d.busy = null; d.idle = setTimeout(() => this.stop(id), IDLE).unref(); done(m); }; d.busy = (m) => { if (m.t === "out") print(m.text); else if (m.t !== "ready") end(m); }; d.p.send(job); });
  }
  /** Ends the server of a workspace, whatever it is doing. The data stays. */
  stop(id: string) { const d = this.open.get(id); if (!d) return; this.open.delete(id); clearTimeout(d.idle); d.p.kill("SIGKILL"); }
  /** Starts over with an empty database. */
  empty(id: string, dir: string) { this.stop(id); rmSync(join(dir, ".ocsr", "pg"), { recursive: true, force: true }); }
  /** The script of the Databases course's example database, from the course itself. */
  bookshop(): string | null {
    const own = Object.values(this.app.config.sources).flatMap((s) => (s?.path ? [expand(s.path)] : [])), at = [...own, join(homedir(), "Resources/FPA-courses"), join(cache, "content/courses"), join(cache, "content/learn")].map((d) => join(d, "courses/databases/appendix-setting-up-your-lab.md")).find((f) => existsSync(f));
    return (at && /^```sql\n(-- The Bookshop:[\s\S]*?)^```$/m.exec(readFileSync(at, "utf8"))?.[1]) || null;
  }
}
