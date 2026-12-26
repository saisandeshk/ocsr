// Building something again. What was solved once comes back weeks later, from its empty starter. Questions show what is
// remembered; only this shows what can still be done. One a day at most, the one that has waited longest.
//   GET  /api/again                                      the one to offer now, or null
//   POST /api/again  { ref, do: "begin" | "later" | "never" }
import { span, type Rebuild } from "../../../shared/review.ts";
import type { App } from "../../app.ts";
import { Fail } from "../../http.ts";
import type { Content } from "../content/index.ts";
import type { Maker } from "../made/index.ts";

const DAY = 86_400_000;
/** Days until it comes back, after it was built once, twice, three times and more. */
const STEPS = [12, 35, 100, 280];
type Row = { ref: string; workspace: string; path: string; times: number; last: number; due: number | null; begun: number | null }; // prettier-ignore

export type Again = { passed(ref: string, workspace: string, path: string): { in: string; last: number } | undefined };

export default function (app: App, morning: () => number) {
  const db = app.store.db;
  db.exec(
    "create table if not exists builds (ref text primary key, workspace text not null, path text not null, times integer not null, last integer not null, due integer, begun integer) without rowid",
  );
  const row = (ref: string) => db.prepare("select * from builds where ref=?").get(ref) as Row | undefined;
  const wait = (times: number) => STEPS[Math.min(times, STEPS.length) - 1] * DAY;
  /** All of its tests have passed. Says when it comes back, if this was a second time. */
  const passed: Again["passed"] = (ref, workspace, path) => {
    const b = row(ref);
    const now = Date.now();
    if (!b) db.prepare("insert into builds values (?,?,?,1,?,?,null)").run(ref, workspace, path, now, now + wait(1));
    else if (b.begun) {
      db.prepare("update builds set workspace=?, path=?, times=times+1, last=?, due=?, begun=null where ref=?").run(
        workspace,
        path,
        now,
        now + wait(b.times + 1),
        ref,
      );
      app.emit("again");
      return { in: span(wait(b.times + 1)), last: b.last };
    } else db.prepare("update builds set workspace=?, path=? where ref=?").run(workspace, path, ref);
  };
  /** One that was begun goes on. Otherwise the longest due, unless something was built again today. */
  const next = (): Rebuild | null => {
    const now = Date.now();
    const list = db
      .prepare("select * from builds where begun is not null or due<=? order by begun is null, due")
      .all(now) as Row[];
    if (!list.length) return null;
    const today = (db.prepare("select count(*) as n from builds where times>1 and last>=?").get(morning()) as any).n;
    const known = new Map(
      [
        ...app.use<Content>("content").known(),
        // One that was made for the reader is as good as those of the library.
        ...app
          .use<Maker>("made")
          .list()
          .map(({ ref, title }) => ({ ref, title, kind: "problem" })),
      ].map((k) => [k.ref, k]),
    );
    const b = list.find((x) => known.has(x.ref) && (x.begun || !today));
    if (!b) return null;
    const { title, kind } = known.get(b.ref)!;
    return {
      ref: b.ref,
      title,
      kind,
      workspace: b.workspace,
      path: b.path,
      last: b.last,
      times: b.times,
      begun: !!b.begun,
    };
  };
  app.offer("again", { passed } satisfies Again);
  app.route("GET", "/api/again", () => ({ build: next() }));
  app.route("POST", "/api/again", async (c) => {
    const { ref, do: what } = await c.json();
    if (!row(ref)) throw new Fail(404, "This has not been built yet.");
    const now = Date.now();
    if (what === "begin") db.prepare("update builds set begun=? where ref=?").run(now, ref);
    else if (what === "later") db.prepare("update builds set begun=null, due=? where ref=?").run(now + 3 * DAY, ref);
    else if (what === "never") db.prepare("update builds set begun=null, due=null where ref=?").run(ref);
    else throw new Fail(400, "Begin it, leave it for later, or never.");
    app.emit("again");
    return { build: next() };
  });
}
