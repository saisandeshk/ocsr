// A PostgreSQL in a process of its own: a query that never ends can be stopped, and the desk goes on. Its data is a folder,
// <workspace>/.ocsr/pg (a stop in the middle of a write is what PostgreSQL calls a crash; it recovers), or, for the blocks
// of a lesson, only memory: "memory" and the archive of the database it begins as.
import { mkdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { PGlite, protocol } from "@electric-sql/pglite";
import { command, expanded, message, split, table, type Message, type Result, type Settings } from "./psql.ts";

export type SqlJob =
  | {
      t: "run";
      sql: string;
      cols: number;
      cwd: string;
      /** Files that go first, without a word. */ setup?: string[];
      /** How null is written. */ nil?: string;
    }
  | { t: "load"; name: string; sql: string }
  | { t: "dump"; to: string };
export type SqlError = { message: string; code?: string; from: number; to: number; detail?: string; hint?: string };
export type SqlAnswer =
  | { t: "out"; text: string }
  | { t: "ready"; ms: number }
  | { t: "done"; ms: number; statements: number; errors: SqlError[]; bookshop: boolean }
  | { t: "broken"; text: string };

const names = [
  "pageinspect",
  "pg_buffercache",
  "pg_visibility",
  "pg_freespacemap",
  "pg_walinspect",
  "pg_trgm",
  "pg_stat_statements",
  "btree_gist",
  "btree_gin",
  "hstore",
  "citext",
  "tablefunc",
  "bloom",
  "ltree",
  "pgcrypto",
  "uuid_ossp",
  "fuzzystrmatch",
  "unaccent",
];
const dir = process.argv[2];
const archive = process.argv[3];
const tell = (m: SqlAnswer) => process.send!(m);
let db: PGlite;
let tx = "I";
let pending = "";
let quiet = false;
const print = (text: string) => {
  if (quiet) return;
  pending += text;
  if (pending.length > 32768) {
    tell({ t: "out", text: pending });
    pending = "";
  }
};

async function open() {
  const t = performance.now();
  const extensions = Object.fromEntries(
    await Promise.all(names.map(async (n) => [n, (await import(`@electric-sql/pglite/contrib/${n}`))[n]] as const)),
  );
  if (dir === "memory")
    db = await PGlite.create({
      extensions,
      relaxedDurability: true,
      ...(archive ? { loadDataDir: new Blob([readFileSync(archive)]) } : {}),
    });
  else {
    mkdirSync(dirname(dir), { recursive: true });
    db = await PGlite.create(dir, { extensions, relaxedDurability: true });
  }
  tell({ t: "ready", ms: performance.now() - t });
}
async function send(sql: string) {
  const { messages } = await db.execProtocol(protocol.serialize.query(sql), { throwOnError: false });
  for (const m of messages as any[]) if (m.name === "readyForQuery") tx = m.status;
  return messages as any[];
}
async function ask(sql: string): Promise<Result> {
  const out: Result = { fields: [], rows: [] };
  for (const m of await send(sql))
    if (m.name === "rowDescription") out.fields = m.fields;
    else if (m.name === "dataRow") out.rows.push(m.fields);
    else if (m.name === "error") throw new Error(m.message);
  return out;
}
const has = async (schema: string) =>
  (await ask(`select 1 from pg_catalog.pg_namespace where nspname = '${schema}'`)).rows.length > 0;

/** Every run is a session of its own, as when psql is started again: nothing is left from the one before but the data. */
async function fresh() {
  if (tx !== "I") await send("ROLLBACK");
  await send("DISCARD ALL");
  if (await has("bookshop")) await send("SET search_path = bookshop, public");
}

async function script(sql: string, cwd: string, s: Settings, errors: SqlError[] | null, depth = 0): Promise<number> {
  let n = 0;
  for (const st of split(sql)) {
    if (st.meta !== undefined) {
      if (st.meta === "\\q") break;
      const file = /^\\(?:i|ir|include)\s+'?(.+?)'?$/.exec(st.meta);
      if (file) {
        try {
          if (depth > 8) throw new Error("too many files inside each other");
          n += await script(readFileSync(resolve(cwd, file[1]), "utf8"), cwd, s, null, depth + 1);
        } catch (e: any) {
          print(`\x1b[31mERROR:\x1b[0m  ${file[1]}: ${e.code === "ENOENT" ? "no such file" : e.message}\n`);
        }
      } else print(await command(st.meta, ask, s).catch((e) => message({ message: e.message }, "")));
      continue;
    }
    const t = performance.now();
    let r: Result | null = null;
    n++;
    for (const m of await send(st.text)) {
      if (m.name === "rowDescription") r = { fields: m.fields, rows: [] };
      else if (m.name === "dataRow") r?.rows.push(m.fields);
      else if (m.name === "commandComplete") {
        if (r) print(s.expanded ? expanded(r, s) || "(0 rows)\n\n" : table(r, s));
        if (!r || !/^(SELECT|EXPLAIN|SHOW|FETCH|VALUES|TABLE)\b/.test(m.text)) print(`${m.text}\n`);
        r = null;
      } else if (m.name === "copyInResponse")
        print(
          "\x1b[33mWARNING:\x1b[0m  COPY FROM stdin has no input here. Read a file with INSERT, or COPY from a path.\n",
        );
      else if (m.name === "notice") print(message(m as Message, "", s.cols));
      else if (m.name === "error") {
        print(message(m, st.text, s.cols));
        if (!errors) continue;
        const at = [...st.text].slice(0, Number(m.position || 1) - 1).join("").length;
        const word = m.position
          ? /^(?:"[^"]*"|'[^']*'|[\p{L}\w$.]+|\S)/u.exec(st.text.slice(at))?.[0].length || 1
          : st.text.length;
        errors.push({
          message: m.message,
          code: m.code,
          detail: m.detail,
          hint: m.hint,
          from: st.at + at,
          to: st.at + at + word,
        });
      }
    }
    if (s.timing) print(`\x1b[2mTime: ${(performance.now() - t).toFixed(3)} ms\x1b[0m\n`);
  }
  return n;
}

const opened = open().catch((e) => {
  tell({ t: "broken", text: String(e?.message || e) });
  process.exit(1);
});
let queue: Promise<unknown> = opened;
process.on("message", (job: SqlJob) => {
  queue = queue.then(async () => {
    const t = performance.now();
    const errors: SqlError[] = [];
    let statements = 0;
    try {
      if (job.t === "load") {
        await fresh();
        if (await has(job.name)) await send(`DROP SCHEMA ${job.name} CASCADE`);
        await db.exec(job.sql);
        await db.exec("ANALYZE");
        await fresh();
        print(`The ${job.name} database is loaded.\n\n`);
        print(await command("\\dt", ask, { expanded: false, timing: false, cols: 120 }));
      } else if (job.t === "dump") {
        const f = await db.dumpDataDir("none");
        mkdirSync(dirname(job.to), { recursive: true });
        writeFileSync(job.to + ".new", Buffer.from(await f.arrayBuffer()));
        renameSync(job.to + ".new", job.to);
      } else {
        await fresh();
        quiet = true;
        for (const f of job.setup ?? [])
          await script(
            readFileSync(resolve(job.cwd, f), "utf8"),
            job.cwd,
            { expanded: false, timing: false, cols: job.cols },
            null,
          );
        quiet = false;
        statements = await script(
          job.sql,
          job.cwd,
          { expanded: false, timing: false, cols: job.cols, nil: job.nil },
          errors,
        );
        if (tx !== "I") {
          await send("ROLLBACK");
          print(
            "\x1b[33mWARNING:\x1b[0m  The transaction was still open at the end, so its changes were undone. Add COMMIT to keep them.\n",
          );
        }
      }
    } catch (e: any) {
      errors.push({ message: String(e?.message || e), from: 0, to: 0 });
      print(message({ message: String(e?.message || e) }, ""));
    }
    if (pending) tell({ t: "out", text: pending });
    pending = "";
    tell({
      t: "done",
      ms: performance.now() - t,
      statements,
      errors,
      bookshop: await has("bookshop").catch(() => false),
    });
  });
});
process.on("disconnect", () => process.exit(0));
