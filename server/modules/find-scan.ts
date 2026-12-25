// The search used when ripgrep is missing. Runs in a worker thread; see find.ts.
import { execFileSync } from "node:child_process";
import { existsSync, readdirSync, readFileSync, statSync, type Dirent } from "node:fs";
import { join, matchesGlob } from "node:path";
import { parentPort, workerData } from "node:worker_threads";
import type { Query } from "../../shared/types.ts";
import { Notebook } from "./cells/notebook.ts";
const { dir, q, limit, skip, include, exclude, files } = workerData as {
  dir: string;
  q: Query;
  limit: number;
  skip: string[];
  include: string[];
  exclude: string[];
  files?: string[];
};

function list(): string[] {
  // In a repository git knows what is ignored.
  if (existsSync(join(dir, ".git")))
    try {
      return execFileSync("git", ["ls-files", "-co", "--exclude-standard", "-z"], {
        cwd: dir,
        maxBuffer: 64 << 20,
        stdio: ["ignore", "pipe", "ignore"],
      })
        .toString()
        .split("\0")
        .filter(Boolean)
        .sort();
    } catch {}
  const out: string[] = [];
  const walk = (at: string) => {
    let here: Dirent[];
    try {
      here = readdirSync(join(dir, at), { withFileTypes: true });
    } catch {
      return; // gone meanwhile, or nobody may look into it
    }
    for (const e of here.sort((a, b) => (a.name < b.name ? -1 : 1))) {
      if (skip.includes(e.name) || e.isSymbolicLink()) continue;
      const p = at ? at + "/" + e.name : e.name;
      if (e.isDirectory()) walk(p);
      else out.push(p);
    }
  };
  walk("");
  return out;
}
try {
  const source = q.regex ? q.text : q.text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const multi = /\n|\\n/.test(q.text);
  const re = new RegExp(
    q.word ? `(?<![\\p{L}\\p{N}_])(?:${source})(?![\\p{L}\\p{N}_])` : source,
    "gmu" + (q.case ? "" : "i"),
  );
  const to = q.to === undefined ? undefined : q.regex ? q.to.replace(/\\n/g, "\n").replace(/\\t/g, "\t") : q.to;
  const matches: any[] = [];
  let cut = false;
  for (const path of files ?? list()) {
    if (cut) break;
    if (
      path.split("/").some((p) => skip.includes(p)) ||
      (include.length && !include.some((g) => matchesGlob(path, g))) ||
      exclude.some((g) => matchesGlob(path, g))
    )
      continue;
    const book = path.endsWith(".ipynb");
    let b: Buffer;
    try {
      const s = statSync(join(dir, path));
      if (!s.isFile() || s.size > (book ? 64 : 16) << 20) continue;
      b = readFileSync(join(dir, path));
    } catch {
      continue; // gone meanwhile, or nobody may read it
    }
    if (b.subarray(0, 8000).includes(0)) continue;
    // latin1 would keep byte offsets but break the pattern's letters, so offsets are counted as we go.
    let text = b.toString("utf8");
    if (book)
      try {
        text = new Notebook(b).text;
      } catch {} // it is broken, and shown as it is
    let line = 1;
    let offset = 0;
    for (const part of multi ? [text] : text.split(/(?<=\n)/)) {
      const body = multi ? part : part.replace(/\r?\n$/, "");
      const spans: any[] = [];
      const fill = (m: RegExpMatchArray) =>
        to === undefined
          ? undefined
          : Buffer.from(
              q.regex
                ? to.replace(/\$(\$|&|\d{1,2})/g, (_, k) => (k === "$" ? "$" : k === "&" ? m[0] : (m[Number(k)] ?? "")))
                : to,
            );
      for (const m of body.matchAll(re)) {
        if (!m[0]) continue;
        const start = Buffer.byteLength(body.slice(0, m.index));
        const end = start + Buffer.byteLength(m[0]);
        if (!multi) {
          spans.push({ start, end, to: fill(m) });
          continue;
        }
        const l0 = body.lastIndexOf("\n", m.index - 1) + 1;
        const l1 = body.indexOf("\n", m.index + m[0].length - 1);
        const whole = body.slice(l0, l1 < 0 ? undefined : l1 + 1);
        const base = Buffer.byteLength(body.slice(0, l0));
        matches.push({
          path,
          line: body.slice(0, l0).split("\n").length,
          offset: base,
          text: Buffer.from(whole),
          spans: [{ start: start - base, end: end - base, to: fill(m) }],
        });
        if (matches.length >= limit) {
          cut = true;
          break;
        }
      }
      if (spans.length) {
        matches.push({ path, line, offset, text: Buffer.from(part), spans });
        if (matches.length >= limit) {
          cut = true;
          break;
        }
      }
      line++;
      offset += Buffer.byteLength(part);
    }
  }
  parentPort!.postMessage({ matches, cut });
} catch (e: any) {
  parentPort!.postMessage({ error: String(e.message).replace(/^Invalid regular expression: \/.*\/\w*: /s, "") + "." });
}
