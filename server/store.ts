// One SQLite file for everything that is not a file in a workspace: preferences, progress, reviews, highlights.
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { home } from "./config.ts";

export class Store {
  db: DatabaseSync;
  constructor(path = join(home, "desk.db")) {
    this.db = new DatabaseSync(path);
    this.db.exec(
      "pragma journal_mode=wal; pragma synchronous=normal; pragma busy_timeout=3000; pragma foreign_keys=on; create table if not exists docs (kind text not null, id text not null, value text not null, at integer not null, primary key (kind, id)) without rowid",
    );
  }
  /** Simple documents, by kind and id. Modules that need more create their own tables with `db.exec("create table if not exists …")`. */
  get<T = any>(kind: string, id: string): T | undefined {
    const r = this.db.prepare("select value from docs where kind=? and id=?").get(kind, id) as any;
    return r && JSON.parse(r.value);
  }
  put(kind: string, id: string, value: unknown) {
    this.db
      .prepare("insert into docs values (?,?,?,?) on conflict do update set value=excluded.value, at=excluded.at")
      .run(kind, id, JSON.stringify(value), Date.now());
  }
  drop(kind: string, id: string) {
    this.db.prepare("delete from docs where kind=? and id=?").run(kind, id);
  }
  all<T = any>(kind: string): { id: string; at: number; value: T }[] {
    return (this.db.prepare("select id, value, at from docs where kind=? order by at desc").all(kind) as any[]).map(
      (r) => ({ id: r.id, at: r.at, value: JSON.parse(r.value) }),
    );
  }
}
