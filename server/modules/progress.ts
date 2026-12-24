// What has been opened, read and done. One row per thing: a lesson, an exercise, a problem, a topic, a PDF.
// Nothing about a topic's state is stored: shared/progress.ts works it out from these rows, so the rules can change and nothing goes stale.
import type { Atlas, Topic } from "../../shared/types.ts";
import { apply, standing, type Change, type Mark, type Marks, type Standing } from "../../shared/progress.ts";
import type { App } from "../app.ts";
import { Fail } from "../http.ts";

type What = "opened" | "read" | "done" | "passed";
const kinds = ["opened", "read", "done", "passed"] as const;
const columns = [...kinds, "due"] as const;
const valid = /^[a-z0-9][\w.+@:-]*(\/[\w.+@:-]+)*$/i;

export class Progress {
  private app: App;
  constructor(app: App) {
    this.app = app;
    app.store.db.exec(
      "create table if not exists progress (ref text primary key, opened integer, read integer, done integer, passed integer, due integer) without rowid",
    );
  }
  private clean(row: any): Mark | undefined {
    return row && Object.fromEntries(columns.filter((k) => row[k] !== null).map((k) => [k, row[k]]));
  }

  all(): Marks {
    return Object.fromEntries(
      (this.app.store.db.prepare("select * from progress").all() as any[]).map((r) => [r.ref, this.clean(r)!]),
    );
  }
  of(ref: string): Mark | undefined {
    return this.clean(this.app.store.db.prepare("select * from progress where ref=?").get(ref));
  }
  /** `mark("computer-systems/linked-structures", "read")`, `mark(ref, "passed")` when tests pass, `mark(ref, { due: time })` for the next review, `{ done: false }` to take something back. */
  mark(ref: string, what: What | Change) {
    return this.markAll({ [ref]: typeof what === "string" ? { [what]: true } : what })[ref];
  }
  markAll(changes: Record<string, Change>): Record<string, Mark | null> {
    const db = this.app.store.db;
    const now = Date.now();
    const out: Record<string, Mark | null> = {};
    let news = false;
    db.exec("begin");
    try {
      const put = db.prepare(
        "insert into progress values (?,?,?,?,?,?) on conflict do update set opened=excluded.opened, read=excluded.read, done=excluded.done, passed=excluded.passed, due=excluded.due",
      );
      const drop = db.prepare("delete from progress where ref=?");
      for (const [ref, change] of Object.entries(changes)) {
        const old = this.of(ref);
        const next = apply(old, change, now);
        out[ref] = next;
        // Coming back to something within a minute is not news.
        if (
          JSON.stringify({ ...old, opened: 0 }) === JSON.stringify({ ...next, opened: 0 }) &&
          !!old === !!next &&
          now - (old?.opened ?? 0) < 60_000
        )
          continue;
        news = true;
        if (next) put.run(ref, ...columns.map((k) => next[k] ?? null));
        else drop.run(ref);
      }
      db.exec("commit");
    } catch (e) {
      db.exec("rollback");
      throw e;
    }
    if (news) this.app.emit("progress", { marks: out });
    return out;
  }
  /** Where a topic stands: { state: "new" | "underway" | "known" | "fading", why, read, lessons, made, tasks }. */
  async topic(id: string): Promise<Standing | undefined> {
    const { atlas } = this.app.use<{ atlas: Atlas | (() => Atlas | Promise<Atlas>) }>("content");
    const t: Topic | undefined = (typeof atlas === "function" ? await atlas() : atlas).topics[id];
    if (!t) return;
    return standing(t, this.all());
  }
}

export default function (app: App) {
  const progress = new Progress(app);
  app.offer("progress", progress);
  app.route("GET", "/api/progress", () => ({ marks: progress.all() }));
  // { "<ref>": { read: true }, … }: several at once, so that one tap can mark a whole part and one more can take it back.
  app.route("PATCH", "/api/progress", async (c) => {
    const o = await c.json();
    const list = Object.entries(o ?? {}) as [string, any][];
    if (Array.isArray(o) || !list.length || list.length > 5000) throw new Fail(400, "Say what changed.");
    for (const [ref, change] of list) {
      if (ref.length > 240 || !valid.test(ref) || !change || typeof change !== "object")
        throw new Fail(400, "That cannot be marked.");
      if (
        Object.entries(change).some(([k, v]) =>
          k === "due" ? v !== null && !Number.isSafeInteger(v) : !kinds.includes(k as What) || typeof v !== "boolean",
        )
      )
        throw new Fail(400, "A mark is opened, read, done or passed, yes or no.");
    }
    return { marks: progress.markAll(o) };
  });
}
