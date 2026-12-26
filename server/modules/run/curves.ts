// The numbers that a program prints again and again, picked out of its output as it comes, for the curves beside it. What an
// earlier run of the same program printed is kept, with what was changed since, so that every run can be laid over the last.
import { StringDecoder } from "node:string_decoder";
import { changed, charts, Lines, type Before, type Table } from "../../../shared/curves.ts";
import type { App } from "../../app.ts";

/** The rows of a table from `from` on. Numbers that are none (nan, inf) travel as null. */
export type More = {
  table: number;
  form: string;
  names: string[];
  units: string[];
  from: number;
  rows: (number | null)[][];
};
/** Of each second, so much may go into reading. A program that prints faster than this is not reading matter. */
const SHARE = 60;

export class Curves {
  tables: Table[] = [];
  private read: Lines;
  private decoder = new StringDecoder("utf8");
  private rest = "";
  private second = 0;
  private spent = 0;
  private timer?: NodeJS.Timeout;
  private tell: (more: More[]) => void;
  constructor(program: string, tell: (more: More[]) => void) {
    this.read = new Lines(program);
    this.tell = tell;
  }
  push(b: Buffer) {
    const now = performance.now();
    if (now - this.second > 1000) [this.second, this.spent] = [now, 0];
    if (this.spent > SHARE) return void (this.rest = "");
    const lines = (this.rest + this.decoder.write(b)).split(/[\r\n]+/);
    this.rest = lines.pop()!.slice(-600);
    for (const [i, line] of lines.entries()) {
      if (i % 64 === 63 && this.spent + performance.now() - now > SHARE) break;
      const f = this.read.line(line);
      if (f && f.t.rows.length > 2) this.timer ??= setTimeout(() => this.look(), 250);
    }
    this.spent += performance.now() - now;
  }
  look() {
    clearTimeout(this.timer);
    this.timer = undefined;
    const more: More[] = [];
    for (const e of this.read.forms.values()) {
      if (e.t.rows.length < 3 || e.told === e.t.rows.length) continue;
      if (!this.tables.includes(e.t)) this.tables.push(e.t);
      more.push(this.part(e.t, e.told));
      e.told = e.t.rows.length;
    }
    if (more.length) this.tell(more);
  }
  private part = (t: Table, from: number): More => ({
    table: this.tables.indexOf(t),
    form: t.form,
    names: t.names,
    units: t.units,
    from,
    rows: t.rows.slice(from).map((r) => r.map((n) => (Number.isFinite(n) ? n : null))),
  });
  /** All of it, for a window that comes later. */
  get all(): More[] {
    return this.tables.map((t) => this.part(t, 0));
  }
}

/** What earlier runs printed, for each program of a workspace. */
export class Runs {
  private app: App;
  /** `now`: the run of a program that is not over yet. */
  constructor(app: App, now: (workspace: string, path: string) => { at: number; program: string } | null) {
    this.app = app;
    app.store.db.exec(
      `create table if not exists curves (workspace text, path text, at integer, ok integer, program text, tables text, primary key (workspace, path, at))`,
    );
    app.route("GET", "/api/run/:workspace/curves", (c) => {
      const { workspace } = c.params;
      const path = c.query("path");
      return this.before(workspace, path, now(workspace, path));
    });
    app.route("GET", "/api/run/:workspace/curves/:at", (c) => ({
      program: this.program(c.params.workspace, c.query("path"), +c.params.at),
    }));
  }
  keep(workspace: string, path: string, at: number, ok: boolean, program: string, tables: Table[]) {
    const worth = tables.filter((t) => charts([t]).length);
    if (!worth.length) return;
    const thin = worth.map((t) => {
      const step = Math.ceil(t.rows.length / 300);
      const rows = t.rows.filter((_, i) => i % step === 0 || i === t.rows.length - 1);
      return { ...t, rows: rows.map((r) => r.map((n) => (Number.isFinite(n) ? n : null))) };
    });
    const db = this.app.store.db;
    db.prepare("insert or replace into curves values (?, ?, ?, ?, ?, ?)").run(
      ...[workspace, path, at, ok ? 1 : 0, program.length < 300_000 ? program : "", JSON.stringify(thin)],
    );
    db.prepare(
      "delete from curves where workspace = ? and path = ? and at not in (select at from curves where workspace = ? and path = ? order by at desc limit 12)",
    ).run(workspace, path, workspace, path);
  }
  /** Those of workspaces that have been gone for a month. */
  clean(there: (workspace: string) => boolean) {
    const { db } = this.app.store;
    for (const { workspace } of db
      .prepare("select workspace from curves group by workspace having max(at) < ?")
      .all(Date.now() - 30 * 864e5) as { workspace: string }[])
      if (!there(workspace)) db.prepare("delete from curves where workspace = ?").run(workspace);
  }
  private rows(workspace: string, path: string) {
    return this.app.store.db
      .prepare("select at, ok, program, tables from curves where workspace = ? and path = ? order by at")
      .all(workspace, path) as { at: number; ok: number; program: string; tables: string }[];
  }
  /** The latest first. */
  before(workspace: string, path: string, now?: { at: number; program: string } | null): Before[] {
    const rows = this.rows(workspace, path);
    if (now && rows.at(-1)?.at !== now.at) rows.push({ ...now, ok: 1, tables: "[]" });
    return rows
      .map((r, i) => ({
        at: r.at,
        ok: !!r.ok,
        change: i ? changed(rows[i - 1].program, r.program) : null,
        tables: JSON.parse(r.tables) as Table[],
      }))
      .reverse();
  }
  private program(workspace: string, path: string, at: number) {
    return this.rows(workspace, path).find((r) => r.at === at)?.program ?? "";
  }
}
