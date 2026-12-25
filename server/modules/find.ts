// Finding and replacing text in all files of a workspace. ripgrep does the work when it is installed; otherwise a
// worker of our own does the same more slowly, off the main thread so that a hopeless pattern cannot stop the desk.
import { execFile, spawn } from "node:child_process";
import { accessSync, constants, existsSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { delimiter, join } from "node:path";
import { Worker } from "node:worker_threads";
import type { Findings, Query } from "../../shared/types.ts";
import { merge } from "../../shared/merge.ts";
import type { App } from "../app.ts";
import { Fail, inside } from "../http.ts";
import { skip, type Files } from "./files.ts";
import type { Workspaces } from "./workspaces.ts";

/** A stretch of text with matches: usually one line, several when the pattern spans lines. Offsets are bytes. */
export type Match = {
  path: string;
  line: number;
  offset: number;
  text: Buffer;
  spans: { start: number; end: number; to?: Buffer }[];
};
type Found = { matches: Match[]; cut: boolean };
const SHOWN = 2000;
const WINDOW = 200;

function rg() {
  for (const d of [...(process.env.PATH || "").split(delimiter), join(homedir(), ".cargo/bin"), "/usr/local/bin"]) {
    const f = join(d, "rg");
    try {
      if (d && existsSync(f)) {
        accessSync(f, constants.X_OK);
        return f;
      }
    } catch {}
  }
}
/** "src, *.c" → what ripgrep and Node call globs. A plain name means the file or the whole folder, at any depth. */
export const globs = (text = "") =>
  text
    .split(",")
    .map((s) => s.trim().replace(/^\.\//, "").replace(/\/+$/, ""))
    .filter(Boolean)
    .flatMap((g) => {
      const deep = g.startsWith("/") ? g.slice(1) : g.includes("/") ? g : "**/" + g;
      return /[*?[{]/.test(g.split("/").pop()!) ? [deep] : [deep, deep + "/**"];
    });
const replacement = (q: Query) =>
  q.regex
    ? q
        .to!.replace(/\\n/g, "\n")
        .replace(/\\t/g, "\t")
        .replace(/\$&/g, "$${0}")
        .replace(/\$(\d+)/g, "$${$1}")
    : q.to!.replaceAll("$", "$$$$");

export async function search(dir: string, q: Query, limit: number, signal?: AbortSignal): Promise<Found> {
  const bin = process.env.OCSR_NO_RG ? undefined : rg();
  if (!bin) return scan(dir, q, limit, signal);
  const args = [
    "--json",
    "--hidden",
    "--crlf",
    "--no-config",
    "--sort=path",
    "--max-filesize=16M",
    "--max-columns=0",
    q.case ? "--case-sensitive" : "--ignore-case",
    ...(q.word ? ["--word-regexp"] : []),
    ...(q.regex ? ["--engine=auto"] : ["--fixed-strings"]),
    ...(/\n|\\n/.test(q.text) ? ["--multiline"] : []),
    ...(q.to !== undefined ? ["--replace", replacement(q)] : []),
  ];
  // Our own exclusions come last: in ripgrep the last glob that matches decides.
  for (const g of globs(q.include)) args.push("--glob", "/" + g);
  for (const g of globs(q.exclude)) args.push("--glob", "!/" + g);
  const never = [...skip].flatMap((s) => ["--glob", `!**/${s}`]);
  args.push(...never, "--glob", "!*.ipynb");
  // Notebooks are searched as they are read: in their cells, not in the JSON around them.
  const books = new Promise<string[]>((done) =>
    execFile(
      bin,
      ["--files", "--hidden", "--no-config", "--glob", "*.ipynb", ...never],
      { cwd: dir, signal, maxBuffer: 16 << 20 },
      (_, out) => done(out ? out.trim().split("\n") : []),
    ),
  ).then((files) => (files.length ? scan(dir, q, limit, signal, files) : { matches: [], cut: false }));
  const others = new Promise<Found>((done, fail) => {
    const p = spawn(bin, [...args, "--regexp", q.text, "./"], { cwd: dir, stdio: ["ignore", "pipe", "pipe"], signal });
    const matches: Match[] = [];
    const bytes = (x: any) => (x?.text !== undefined ? Buffer.from(x.text) : Buffer.from(x?.bytes ?? "", "base64"));
    let rest = "";
    let wrong = "";
    let n = 0;
    let cut = false;
    const line = (l: string) => {
      if (cut || !l.startsWith('{"type":"match"')) return;
      const { data: d } = JSON.parse(l);
      matches.push({
        path: bytes(d.path).toString().replace(/^\.\//, ""),
        line: d.line_number,
        offset: d.absolute_offset,
        text: bytes(d.lines),
        spans: d.submatches.map((s: any) => ({
          start: s.start,
          end: s.end,
          ...(s.replacement ? { to: bytes(s.replacement) } : {}),
        })),
      });
      if (++n >= limit) {
        cut = true;
        p.kill();
      }
    };
    p.stdout.setEncoding("utf8").on("data", (d: string) => {
      const all = (rest + d).split("\n");
      rest = all.pop()!;
      all.forEach(line);
    });
    p.stderr.on("data", (d) => (wrong += d));
    p.on("error", fail);
    p.on("close", (code) =>
      !cut && code === 2 && !matches.length && wrong ? fail(new Fail(400, sentence(wrong))) : done({ matches, cut }),
    );
  });
  // Which patterns there are is for ripgrep to say. One that our own search does not know finds nothing in notebooks.
  const [a, b] = await Promise.all([others, books.catch((): Found => ({ matches: [], cut: true }))]);
  if (!b.matches.length) return { ...a, cut: a.cut || b.cut };
  const all = [...a.matches, ...b.matches].sort((x, y) => (x.path === y.path ? 0 : x.path < y.path ? -1 : 1));
  return { matches: all.slice(0, limit), cut: a.cut || b.cut || all.length > limit };
}
const sentence = (e: string) =>
  /regex|PCRE|pattern|parse/i.test(e)
    ? "That pattern is not finished: " +
      (e
        .trim()
        .split("\n")
        .filter(Boolean)
        .pop()!
        .replace(/^(rg: )?(error: )?(PCRE2: error compiling pattern at offset \d+: )?/i, "")
        .replace(/\.$/, "") +
        ".")
    : "The search did not work: " + e.trim().split("\n").pop();

/** `files`: only in these. */
function scan(dir: string, q: Query, limit: number, signal?: AbortSignal, files?: string[]): Promise<Found> {
  return new Promise((done, fail) => {
    const w = new Worker(new URL("./find-scan.ts", import.meta.url), {
      workerData: { dir, q, limit, skip: [...skip], include: globs(q.include), exclude: globs(q.exclude), files },
    });
    const end = (f: () => void) => {
      clearTimeout(late);
      void w.terminate();
      f();
    };
    const late = setTimeout(
      () => end(() => fail(new Fail(400, "That pattern takes too long. Make it more exact."))),
      4000,
    );
    signal?.addEventListener("abort", () => end(() => fail(signal.reason)));
    w.on("message", (m) =>
      end(() =>
        m.error
          ? fail(new Fail(400, "That pattern is not finished: " + m.error))
          : done({
              cut: m.cut,
              matches: m.matches.map((x: any) => ({
                ...x,
                text: Buffer.from(x.text),
                spans: x.spans.map((s: any) => ({ ...s, ...(s.to ? { to: Buffer.from(s.to) } : {}) })),
              })),
            }),
      ),
    );
    w.on("error", (e) => end(() => fail(e)));
  });
}

export default function (app: App) {
  const spaces = app.use<Workspaces>("workspaces");
  const files = app.use<Files>("files");
  const check = (q: Query) => {
    if (typeof q.text !== "string" || !q.text) throw new Fail(400, "Type what to look for.");
    if (q.text.length > 5000) throw new Fail(400, "That is too long to look for.");
  };

  app.route("POST", "/api/workspaces/:id/find", async (c) => {
    const q = await c.json<Query>();
    check(q);
    const stop = new AbortController();
    c.res.on("close", () => stop.abort());
    const { matches, cut } = await search(spaces.dir(c.params.id), q, SHOWN, stop.signal).catch((e) => {
      if (stop.signal.aborted) return { matches: [], cut: false };
      throw e;
    });
    const out: Findings = { files: [], count: 0, cut };
    for (const m of matches) {
      let f = out.files[out.files.length - 1];
      if (f?.path !== m.path) out.files.push((f = { path: m.path, lines: [] }));
      out.count += m.spans.length;
      // Bytes become columns. A very long line is shown around its first match.
      const text = m.text.toString("utf8").replace(/\r?\n$/, "");
      const col = (b: number) => m.text.subarray(0, b).toString("utf8").length;
      const first = col(m.spans[0]?.start ?? 0);
      const indent = /^\s*/.exec(text)![0].length;
      const from = first > WINDOW * 0.6 + indent ? first - 60 : Math.min(indent, first);
      f.lines.push({
        line: m.line,
        from,
        text: text.slice(from, from + WINDOW),
        spans: m.spans.map((s) => ({
          start: col(s.start),
          end: col(s.end),
          ...(s.to ? { to: s.to.toString("utf8") } : {}),
        })),
      });
    }
    return out;
  });

  /** A file as the search sees it, and back: of a notebook, its cells. */
  const read = (dir: string, path: string) => {
    const b = readFileSync(inside(dir, path));
    const t = files.guise(path) && files.read(path, b);
    return t && !t.broken ? Buffer.from(t.text) : b;
  };
  const put = (id: string, path: string, data: Buffer, why?: string) =>
    files.guise(path) ? files.write(id, path, data.toString(), { why }) : files.put(id, path, data, { why });

  // Replaces everything the search finds, except what the owner left out ("path" or "path:line").
  const undos = new Map<string, { id: string; files: { path: string; before: Buffer; after: Buffer }[] }>();
  app.route("POST", "/api/workspaces/:id/replace", async (c) => {
    const { skip: out = [], ...q } = await c.json<Query & { skip?: string[] }>();
    check(q);
    if (typeof q.to !== "string") throw new Fail(400, "Type what to put in its place.");
    const id = c.params.id;
    const dir = spaces.dir(id);
    const left = new Set(out);
    const { matches } = await search(dir, q, 200_000);
    const by = Map.groupBy(
      matches.filter((m) => !left.has(m.path) && !left.has(`${m.path}:${m.line}`)),
      (m) => m.path,
    );
    const done: { path: string; before: Buffer; after: Buffer }[] = [];
    let count = 0;
    for (const [path, list] of by) {
      const before = read(dir, path);
      const parts: Buffer[] = [];
      let at = 0;
      let n = 0;
      for (const m of list) {
        if (!before.subarray(m.offset, m.offset + m.text.length).equals(m.text)) continue;
        for (const s of m.spans) {
          parts.push(before.subarray(at, m.offset + s.start), s.to ?? Buffer.alloc(0));
          at = m.offset + s.end;
          n++;
        }
      }
      const after = Buffer.concat([...parts, before.subarray(at)]);
      if (!n || after.equals(before)) continue;
      put(id, path, after, `Before replacing “${q.text.slice(0, 40)}”`);
      done.push({ path, before, after });
      count += n;
    }
    const undo = crypto.randomUUID();
    undos.set(undo, { id, files: done });
    if (undos.size > 5) undos.delete(undos.keys().next().value!);
    return { count, files: done.map((f) => f.path), undo };
  });
  app.route("POST", "/api/workspaces/:id/replace/undo", async (c) => {
    const u = undos.get((await c.json()).undo);
    if (!u || u.id !== c.params.id)
      throw new Fail(404, "That can no longer be undone here. The history of each file still has it.");
    const dir = spaces.dir(u.id);
    const kept: string[] = [];
    // A file edited since keeps those edits, when the two do not touch.
    for (const f of u.files) {
      const full = inside(dir, f.path);
      const now = existsSync(full) ? read(dir, f.path) : f.after;
      const back = now.equals(f.after)
        ? f.before
        : merge(f.after.toString("latin1"), now.toString("latin1"), f.before.toString("latin1"));
      if (back === null) kept.push(f.path);
      else put(u.id, f.path, typeof back === "string" ? Buffer.from(back, "latin1") : back);
    }
    return { files: u.files.map((f) => f.path).filter((p) => !kept.includes(p)), kept };
  });
}
