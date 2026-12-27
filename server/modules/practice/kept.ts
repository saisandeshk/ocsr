// What the last check of an exercise said, so that it is still there after the desk was started again. One row for each file, with the
// text that was checked: that is how a window sees that the code has changed since.
import type { Checked, Kept, Result } from "../../../shared/practice.ts";
import type { Store } from "../../store.ts";

/** So many exercises are remembered, and so much of each. A page of the panel is far less. */
const ROWS = 400;
const MOST = 100_000;
const TEXTS = ["call", "returned", "got", "want", "asserted", "message", "out", "args", "stdin"] as const;

/** The same result with every text cut to `most` letters. */
const cut = (r: Checked, most: number): Checked => ({
  ...r,
  problems: r.problems?.slice(0, 20),
  results: r.results.map((t) => {
    const n: Result = { ...t };
    for (const k of TEXTS) if (n[k] && n[k].length > most) n[k] = n[k].slice(0, most) + "…";
    return n;
  }),
});
/** As much of it as fits: first the texts get shorter, then the shapes go, for they come back with the next run. */
export function small(r: Checked): string {
  const { again: _, ...rest } = r;
  for (const most of [4000, 800, 160]) {
    const text = JSON.stringify(cut(rest, most));
    if (text.length <= MOST) return text;
  }
  const text = JSON.stringify({ ...cut(rest, 160), shapes: undefined });
  return text.length <= MOST ? text : "";
}

export class Results {
  private db: Store["db"];
  constructor(store: Store) {
    this.db = store.db;
    this.db.exec(
      "create table if not exists checks (workspace text, path text, at integer not null, code text not null, result text not null, primary key (workspace, path)) without rowid",
    );
  }
  /** Tests that lack a package have said nothing about the code: what is known of it stays. */
  keep(workspace: string, path: string, r: Checked, code: string, at = Date.now()) {
    if (r.missing?.length) return;
    const text = small(r);
    if (!text || code.length > MOST) return this.drop(workspace, path);
    this.db.prepare("insert or replace into checks values (?,?,?,?,?)").run(workspace, path, at, code, text);
    this.db
      .prepare("delete from checks where at < (select min(at) from (select at from checks order by at desc limit ?))")
      .run(ROWS);
  }
  private drop(workspace: string, path: string) {
    this.db.prepare("delete from checks where workspace=? and path=?").run(workspace, path);
  }
  /** What was said about it, if the file still belongs to the same exercise. */
  last(workspace: string, path: string, of: { ref?: string; hunt?: string }): Kept | undefined {
    const row = this.db
      .prepare("select at, code, result from checks where workspace=? and path=?")
      .get(workspace, path);
    if (!row) return;
    const { at, code, result } = row as { at: number; code: string; result: string };
    const r: Checked = JSON.parse(result);
    return r.ref === of.ref && r.hunt === of.hunt ? { at, code, result: r } : undefined;
  }
  /** Those of workspaces that are gone. One that was deleted can come back within the month. */
  clean(there: (workspace: string) => boolean) {
    for (const { workspace } of this.db
      .prepare("select workspace from checks group by workspace having max(at) < ?")
      .all(Date.now() - 30 * 864e5) as { workspace: string }[])
      if (!there(workspace)) this.db.prepare("delete from checks where workspace=?").run(workspace);
  }
}
