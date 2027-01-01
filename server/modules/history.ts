// Every version of everything the owner wrote, in ~/ocsr/history.db: outside the workspaces, so nothing that happens
// to a folder can take its past with it. Texts are stored once however often they return, compressed, and thinned with age.
import { createHash } from "node:crypto";
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { zstdCompressSync, zstdDecompressSync } from "node:zlib";
import { compare, lines } from "../../shared/merge.ts";
import type { Version } from "../../shared/types.ts";
import type { App } from "../app.ts";
import { home } from "../config.ts";
import { Fail, inside, typeOf } from "../http.ts";
import { decode, skip, type Files } from "./files.ts";
import type { Workspaces } from "./workspaces.ts";

type Row = {
  id: number;
  path: string;
  hash: string;
  at: number;
  size: number;
  why: string | null;
  name: string | null;
  gone: number;
};
/** Larger files are not copied. The client says so before it deletes one. */
export const KEEP = 64 << 20;
const HOUR = 3_600_000;
const DAY = 24 * HOUR;

export class History {
  private db: DatabaseSync;
  private spaces: Workspaces;
  private kept = 0;
  private counts = new Map<string, [number, number]>();
  /** What a file reads as, and what of it is kept. `files` knows more kinds than this. */
  read: (path: string, data: Buffer) => { text: string } | null = (_, data) => decode(data);
  lean: (path: string, data: Buffer) => Buffer = (_, data) => data;
  /** Called after a version was added. */
  onKeep: (workspace: string, path: string) => void = () => {};
  constructor(spaces: Workspaces, path = join(home, "history.db")) {
    this.spaces = spaces;
    this.db = new DatabaseSync(path);
    this.db
      .exec(`pragma auto_vacuum=incremental; pragma journal_mode=wal; pragma synchronous=normal; pragma busy_timeout=3000;
      create table if not exists texts (hash text primary key, data blob not null) without rowid;
      create table if not exists versions (id integer primary key autoincrement, space integer not null, path text not null, hash text not null, at integer not null, size integer not null, why text, name text, gone integer not null default 0);
      create index if not exists by_path on versions (space, path, id); create index if not exists by_hash on versions (hash);
      create index if not exists by_time on versions (at);`);
  }
  // A workspace is known by when it was made: that survives renaming, the trash and a move to another machine,
  // and a new workspace that takes an old one's folder name does not inherit its past.
  private space(id: string) {
    return Math.round(this.spaces.get(id).created);
  }
  private last(space: number, path: string) {
    return this.db
      .prepare("select * from versions where space=? and path=? order by id desc limit 1")
      .get(space, path) as Row | undefined;
  }

  /** Keeps a version of a file: what is on disk now, or `data`. Nothing is added when the newest version already says the same.
   *  Of a notebook that is its cells, without the pictures; `whole`: with all it holds. */
  keep(
    id: string,
    path: string,
    o: { data?: Buffer; at?: number; why?: string; name?: string; whole?: boolean } = {},
  ): number | undefined {
    const file = inside(this.spaces.dir(id), path);
    if (path.split("/").some((p) => skip.has(p))) return;
    let data = o.data;
    let at = o.at ?? Date.now();
    if (!data) {
      const s = statSync(file, { throwIfNoEntry: false });
      if (!s?.isFile() || s.size > KEEP) return;
      data = readFileSync(file);
      at = Math.min(at, Math.round(s.mtimeMs));
    }
    if (!o.whole) data = this.lean(path, data);
    if (data.length > KEEP) return;
    const space = this.space(id);
    const hash = createHash("sha256").update(data).digest("base64url");
    const last = this.last(space, path);
    if (last && last.hash === hash && !last.gone) {
      if ((o.why && !last.why) || o.name) {
        this.db
          .prepare("update versions set why=coalesce(why, ?), name=coalesce(?, name) where id=?")
          .run(o.why ?? null, o.name ?? null, last.id);
        this.onKeep(id, path);
      }
      return last.id;
    }
    this.db.exec("begin immediate");
    try {
      if (!this.db.prepare("select 1 from texts where hash=?").get(hash))
        this.db.prepare("insert into texts values (?,?)").run(hash, zstdCompressSync(data));
      const { lastInsertRowid } = this.db
        .prepare("insert into versions (space, path, hash, at, size, why, name) values (?,?,?,?,?,?,?)")
        .run(space, path, hash, at, data.length, o.why ?? null, o.name ?? null);
      this.db.exec("commit");
      if (++this.kept % 400 === 0) this.thin();
      this.onKeep(id, path);
      return Number(lastInsertRowid);
    } catch (e) {
      this.db.exec("rollback");
      throw e;
    }
  }
  /** Call before deleting: keeps the last version of the file, or of every file in the folder, and notes that it is gone. */
  gone(id: string, path: string) {
    const full = inside(this.spaces.dir(id), path);
    const s = statSync(full, { throwIfNoEntry: false });
    if (!s) return;
    if (s.isDirectory()) {
      for (const e of readdirSync(full, { withFileTypes: true }))
        if (!skip.has(e.name) && !e.isSymbolicLink()) this.gone(id, path + "/" + e.name);
      return;
    }
    const kept = this.keep(id, path, { whole: true });
    if (kept)
      this.db
        .prepare(
          "insert into versions (space, path, hash, at, size, gone) select space, path, hash, ?, size, 1 from versions where id=?",
        )
        .run(Date.now(), kept);
  }
  moved(id: string, from: string, to: string) {
    this.db
      .prepare("update versions set path = ? || substr(path, ?) where space=? and (path=? or substr(path, 1, ?)=?)")
      .run(to, from.length + 1, this.space(id), from, from.length + 1, from + "/");
  }

  list(id: string, path: string): Version[] {
    const rows = this.db
      .prepare("select * from versions where space=? and path=? order by id desc limit 600")
      .all(this.space(id), path) as Row[];
    return rows.map((r, i) => {
      const [added, removed] = this.count(rows[i + 1], r);
      return {
        id: r.id,
        path: r.path,
        at: r.at,
        size: r.size,
        added,
        removed,
        ...(r.why ? { why: r.why } : {}),
        ...(r.name ? { name: r.name } : {}),
        ...(r.gone ? { gone: true } : {}),
      };
    });
  }
  // How many lines came and went since the version before. Remembered, because a timeline asks for all of them at once.
  private count(from: Row | undefined, to: Row): [number, number] {
    if (from?.hash === to.hash || Math.max(from?.size ?? 0, to.size) > 256 << 10) return [0, 0];
    const key = (from?.hash ?? "") + to.hash;
    const known = this.counts.get(key);
    if (known) return known;
    const text = (r?: Row) => {
      const t = r && this.read(r.path, this.data(r.hash));
      return t?.text ? lines(t.text.replace(/\n$/, "")) : [];
    };
    const n = compare(text(from), text(to), 600).reduce<[number, number]>(
      ([a, r], h) => [a + h.b1 - h.b0, r + h.a1 - h.a0],
      [0, 0],
    );
    if (this.counts.size > 5000) this.counts.clear();
    this.counts.set(key, n);
    return n;
  }
  private data(hash: string) {
    const r = this.db.prepare("select data from texts where hash=?").get(hash) as { data: Uint8Array } | undefined;
    if (!r) throw new Fail(404, "That version is no longer kept.");
    return zstdDecompressSync(r.data);
  }
  get(id: string, version: number) {
    const r = this.db.prepare("select * from versions where id=? and space=?").get(version, this.space(id)) as
      Row | undefined;
    if (!r) throw new Fail(404, "That version is no longer kept.");
    return { ...r, data: this.data(r.hash) };
  }
  name(id: string, version: number, name: string) {
    this.db
      .prepare("update versions set name=? where id=? and space=?")
      .run(name.trim().slice(0, 120) || null, version, this.space(id));
  }
  /** Files that were deleted and have not come back, newest first. */
  deleted(id: string) {
    const dir = this.spaces.dir(id);
    const rows = this.db
      .prepare(
        "select * from versions where id in (select max(id) from versions where space=? group by path) order by id desc",
      )
      .all(this.space(id)) as Row[];
    return rows
      .filter((r) => !existsSync(join(dir, r.path)))
      .slice(0, 500)
      .map(({ id, path, at, size }) => ({ id, path, at, size }));
  }

  /** Files that were worked on: with a version of that time which is not their first. What was unpacked and never touched has only one. */
  touched(from: number, to: number) {
    return this.db
      .prepare(
        "select space, path, max(at) as at from versions v where at >= ? and at < ? and gone=0 and exists (select 1 from versions w where w.space=v.space and w.path=v.path and w.id<v.id) group by space, path, cast((at - ?) / 3600000 as integer) order by at desc",
      )
      .all(from, to, from) as { space: number; path: string; at: number }[];
  }
  first() {
    return (this.db.prepare("select min(at) as at from versions").get() as { at: number | null }).at ?? undefined;
  }

  /** The older it gets, the fewer are needed: everything for an hour, then one every 2 minutes for a day, 10 minutes for a week, an hour for a month, a day for good. Named versions and those kept for a reason stay. */
  thin(now = Date.now()) {
    this.db
      .prepare(
        `delete from versions where name is null and why is null and gone=0 and at < ? and id not in (select max(id) from versions group by space, path,
      case when at > ? then 'a' || id when at > ? then 'b' || (at / 120000) when at > ? then 'c' || (at / 600000) when at > ? then 'd' || (at / 3600000) else 'e' || (at / 86400000) end)`,
      )
      .run(now - HOUR, now - HOUR, now - DAY, now - 7 * DAY, now - 30 * DAY);
    this.db.exec("delete from texts where hash not in (select hash from versions); pragma incremental_vacuum");
  }
  close() {
    this.db.close();
  }
}

export default function (app: App) {
  const spaces = app.use<Workspaces>("workspaces");
  const all = new History(spaces);
  app.offer("history", all);
  all.onKeep = (workspace, path) => app.emit("history", { workspace, path });
  const tidy = setInterval(() => all.thin(), 6 * HOUR).unref();
  setTimeout(() => all.thin(), 60_000).unref();
  app.onClose(() => {
    clearInterval(tidy);
    all.close();
  });
  const files = () => app.use<Files>("files");

  app.route("GET", "/api/history/:ws", (c) => {
    files().settle(); // with what was typed a moment ago
    return { versions: all.list(c.params.ws, c.query("path")) };
  });
  app.route("GET", "/api/history/:ws/deleted", (c) => all.deleted(c.params.ws));
  app.route("GET", "/api/history/:ws/version/:id", (c) => {
    const v = all.get(c.params.ws, Number(c.params.id));
    if (c.query("raw"))
      return void c.res
        .writeHead(200, {
          "Content-Type": typeOf(v.path),
          "Content-Length": v.data.length,
          "Content-Security-Policy": "sandbox",
        })
        .end(v.data);
    const t = all.read(v.path, v.data);
    return { id: v.id, path: v.path, at: v.at, ...(t ? { text: t.text } : { binary: true }) };
  });
  // Keep a version on purpose: under a name, or a text the editor is about to give up.
  app.route("POST", "/api/history/:ws", async (c) => {
    const o = await c.json<{ path: string; text?: string; why?: string; name?: string }>();
    const id = all.keep(c.params.ws, o.path, {
      data: typeof o.text === "string" ? Buffer.from(o.text) : undefined,
      why: o.why,
      name: o.name,
    });
    if (!id) throw new Fail(404, "That file no longer exists.");
    return { id };
  });
  app.route("PATCH", "/api/history/:ws/version/:id", async (c) => {
    const { name } = await c.json();
    const v = all.get(c.params.ws, Number(c.params.id));
    all.name(c.params.ws, v.id, String(name ?? ""));
    app.emit("history", { workspace: c.params.ws, path: v.path });
    return { ok: true };
  });
  app.route("POST", "/api/history/:ws/restore", async (c) => {
    const v = all.get(c.params.ws, Number((await c.json()).id));
    const why = "Before going back";
    // Of a notebook the cells were kept: they go back into the file as it is, and what they gave stays.
    const text = files().guise(v.path) && decode(v.data)?.text;
    const put = text
      ? files().write(c.params.ws, v.path, text, { why })
      : files().put(c.params.ws, v.path, v.data, { why });
    return { path: v.path, ...put };
  });
}
