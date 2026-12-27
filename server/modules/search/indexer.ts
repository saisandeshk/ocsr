// Builds the index: gives documents to the renderers, writes what comes back. Only what changed is written.
// It is a program of its own, which the desk starts (search/index.ts). Reading thousands of lessons takes a lot of memory,
// and only the end of a process gives all of it back.
import { existsSync, mkdirSync, rmSync } from "node:fs";
import { availableParallelism, freemem, getPriority, setPriority } from "node:os";
import { dirname } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { fileURLToPath } from "node:url";
import { Worker } from "node:worker_threads";
import type { Atlas } from "../../../shared/types.ts";
import type { Rendered } from "./render.ts";
export type Work = { file: string; stamp: string; refs: string[]; atlas: Atlas; cache: string; sources: unknown };

/** Raise when the tables change. */
export const FORMAT = 4;
export const schema = `
  create table if not exists meta (key text primary key, value text) without rowid;
  create table if not exists docs (ref text primary key, hash text, kind text, title text, no text, course text, part text, topics text) without rowid;
  create table if not exists pieces (id integer primary key, ref text, anchor text, kind text, title text, head text, words text, body text);
  create index if not exists pieces_ref on pieces (ref);
  create table if not exists vocabulary (word text primary key, n integer) without rowid;
  create virtual table if not exists s using fts5(title, head, words, body, content='pieces', content_rowid='id', prefix='2 3 4', tokenize="porter unicode61 remove_diacritics 2 tokenchars '_'");`;

/** What one renderer may hold, in megabytes. Two thirds of it are the lessons and the grammars that every one of them needs, and a
 *  first index with all of the material has taken more than 480. */
const EACH = 640;

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  // Whoever is working goes first. A desk that was started lower still may not raise it to this.
  if (getPriority() < 10) setPriority(10);
  process.on("disconnect", () => process.exit()); // the desk has gone
  process.once("message", (w: Work) =>
    build(w).then(
      () => process.exit(),
      (e) => {
        console.error(e);
        process.exit(1);
      },
    ),
  );
}
async function build(w: Work) {
  mkdirSync(dirname(w.file), { recursive: true });
  let db = new DatabaseSync(w.file);
  const format = () => {
    try {
      return (db.prepare("select value from meta where key='format'").get() as any)?.value;
    } catch {
      return undefined;
    }
  };
  if (format() !== String(FORMAT)) {
    db.close();
    for (const x of ["", "-wal", "-shm"]) if (existsSync(w.file + x)) rmSync(w.file + x);
    db = new DatabaseSync(w.file);
  }
  db.exec(
    `pragma journal_mode=wal; pragma synchronous=off; pragma busy_timeout=8000; pragma cache_size=-64000; ${schema}`,
  );
  db.prepare("insert or replace into meta values ('format', ?)").run(String(FORMAT));
  const old = new Map(
    (db.prepare("select ref, hash from docs").all() as { ref: string; hash: string }[]).map((r) => [r.ref, r.hash]),
  );
  const first = !old.size;
  const words = new Map<string, number>();
  const gone = db.prepare("select id, title, head, words, body from pieces where ref=?");
  const unlist = db.prepare("insert into s(s, rowid, title, head, words, body) values ('delete', ?, ?, ?, ?, ?)");
  const drop = db.prepare("delete from pieces where ref=?");
  const dropDoc = db.prepare("delete from docs where ref=?");
  const put = db.prepare("insert into pieces (ref, anchor, kind, title, head, words, body) values (?,?,?,?,?,?,?)");
  const list = db.prepare("insert into s(rowid, title, head, words, body) values (?,?,?,?,?)");
  const putDoc = db.prepare("insert or replace into docs values (?,?,?,?,?,?,?,?)");
  const forget = (ref: string) => {
    for (const p of gone.all(ref) as any[]) unlist.run(p.id, p.title, p.head, p.words, p.body);
    drop.run(ref);
    dropDoc.run(ref);
  };
  type Doc = Extract<Rendered, { hash: string }>;
  const add = (d: Doc) => {
    for (const p of d.pieces)
      for (const m of `${p.head} ${p.body}`.toLowerCase().matchAll(/[a-z][a-z0-9_-]{3,24}/g))
        words.set(m[0], (words.get(m[0]) ?? 0) + 1);
    if (old.get(d.ref) === d.hash) return;
    if (old.has(d.ref)) forget(d.ref);
    for (const p of d.pieces) {
      const title = p.kind === "word" ? "" : d.title;
      const { lastInsertRowid } = put.run(
        d.ref,
        p.anchor,
        p.kind === "word" ? "word" : d.kind,
        title,
        p.head,
        p.words,
        p.body,
      );
      list.run(lastInsertRowid, title, p.head, p.words, p.body);
    }
    putDoc.run(d.ref, d.hash, d.kind, d.title, d.no, d.course, d.part, JSON.stringify(d.topics));
  };
  // Topics, and what they send you to read and watch, need no rendering.
  const own: Doc[] = Object.values(w.atlas.topics).map((t) => {
    const pieces: Doc["pieces"] = [
      { kind: "section", anchor: "", head: "", words: "", body: t.scope },
      ...t.resources.map((r) => ({
        kind: "section" as const,
        anchor: r.url,
        head: r.title,
        words: "",
        body: [r.by, r.use].filter(Boolean).join(". "),
      })),
    ];
    return {
      ref: "topic/" + t.id,
      hash: String(JSON.stringify([t.title, pieces]).length) + t.title,
      kind: "topic",
      title: t.title,
      no: "",
      course: "",
      part: "",
      topics: [t.id],
      pieces,
    };
  });
  const queue = [...w.refs];
  const total = queue.length;
  const wanted = new Set([...queue, ...own.map((d) => d.ref)]);
  let n = 0;
  let open = 0;
  const tell = () => process.send!({ done: n, total });
  db.exec("begin");
  for (const d of own) add(d);
  for (const ref of old.keys()) if (!wanted.has(ref)) forget(ref);
  // The first time someone is waiting for it; later it is housekeeping. A small machine gets fewer renderers.
  const most = Math.min(first ? 5 : 2, availableParallelism() - 2, Math.floor(freemem() / 2 ** 20 / (EACH * 2)));
  await new Promise<void>((done, fail) => {
    const threads = Array.from(
      { length: Math.max(1, most) },
      () =>
        new Worker(new URL("./render.ts", import.meta.url), {
          workerData: { cache: w.cache, sources: w.sources },
          resourceLimits: { maxOldGenerationSizeMb: EACH },
        }),
    );
    const next = (t: Worker) => {
      const ref = queue.shift();
      if (ref) {
        open++;
        t.postMessage(ref);
      } else if (!open) {
        for (const x of threads) void x.terminate();
        done();
      }
    };
    for (const t of threads) {
      t.on("error", fail);
      t.on("message", (r: Rendered) => {
        open--;
        n++;
        if ("hash" in r) add(r);
        if (n % 40 === 0) tell();
        if (n % 400 === 0) db.exec("commit; begin");
        next(t);
      });
      next(t);
      next(t);
    }
  });
  const word = db.prepare("insert or replace into vocabulary values (?,?)");
  db.exec("delete from vocabulary");
  for (const [k, c] of words) if (c > 2) word.run(k, c);
  db.prepare("insert or replace into meta values ('stamp', ?)").run(w.stamp);
  db.exec("commit");
  if (first) db.exec("insert into s(s) values ('optimize')");
  db.exec("pragma wal_checkpoint(truncate)");
  db.close();
  await new Promise((sent) => process.send!({ ready: true, done: total, total }, sent));
}
