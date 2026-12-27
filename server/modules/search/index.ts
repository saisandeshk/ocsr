// Finds anything in the lessons, exercises, problems and topics: GET /api/search?q=…&topic=&course=&kind=&limit=
// The index is a file in the cache, made in the background and kept up to date; everything here only reads it.
import { fork, type ChildProcess } from "node:child_process";
import { existsSync } from "node:fs";
import { join } from "node:path";
import { DatabaseSync, type StatementSync } from "node:sqlite";
import { fileURLToPath } from "node:url";
import type { Found, SearchAnswer } from "../../../shared/search.ts";
import type { App } from "../../app.ts";
import { cache } from "../../config.ts";
import type { Content } from "../content/index.ts";
import { FORMAT, type Work } from "./indexer.ts";

const STOP = new Set(
  "a an and are as at be by can do does for from how i in into is it its of on or that the then this to was what when where which who why will with you your vs".split(
    " ",
  ),
);
/** Signs that mean something in code, as words the index knows. */
const SIGNS: [RegExp, string][] = [
  [/->/g, " member pointer "],
  [/\bc\+\+/gi, " cpp c++ "],
  [/&&/g, " logical and "],
  [/\|\|/g, " logical or "],
];
/** What people say, and what the lessons write. */
const SAME: Record<string, string> = Object.fromEntries(
  "segfault segmentation fault|sigsegv segmentation fault|ptr pointer|oom out of memory|regex regular expression|dp dynamic programming|bst binary search tree|gd gradient descent|sgd stochastic gradient descent|mle maximum likelihood|pdf probability density|cdf cumulative distribution|clt central limit theorem|svd singular value decomposition|pca principal component|os operating system|db database|ds data structure|ddp distributed data parallel|rnn recurrent|cnn convolutional|nn neural network|nlp natural language|rl reinforcement learning|rag retrieval augmented|ot operational transformation|cas compare and swap|tlb translation lookaside buffer|vm virtual memory|fs file system|dfs depth first|bfs breadth first|gc garbage collection|asm assembly|ub undefined behavior|repl read eval print|fp floating point|sync synchronization|async asynchronous|mutex mutual exclusion|softirq software interrupt"
    .split("|")
    .map((s) => [s.slice(0, s.indexOf(" ")), s.slice(s.indexOf(" ") + 1)]),
);
const quote = (s: string) => `"${s.replaceAll('"', '""')}"`;
type Row = {
  id: number;
  ref: string;
  anchor: string;
  kind: string;
  title: string;
  head: string;
  rank: number;
  bit: string;
};

/** How many letters differ (Damerau-Levenshtein), or 9 when more than `most`. */
function apart(a: string, b: string, most: number): number {
  if (Math.abs(a.length - b.length) > most) return 9;
  let before: number[] = [];
  let last = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const now = [i];
    let least = i;
    for (let j = 1; j <= b.length; j++) {
      let c = Math.min(last[j] + 1, now[j - 1] + 1, last[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) c = Math.min(c, before[j - 2] + 1);
      now.push(c);
      if (c < least) least = c;
    }
    if (least > most) return 9;
    before = last;
    last = now;
  }
  return last[b.length] > most ? 9 : last[b.length];
}

export class Search {
  db: DatabaseSync | null = null;
  done = 0;
  total = 0;
  busy = false;
  private file: string;
  private find!: StatementSync;
  private about!: StatementSync;
  private has!: StatementSync;
  private words: [string, number][] | null = null;
  constructor(file: string) {
    this.file = file;
  }
  open() {
    this.close();
    if (!existsSync(this.file)) return false;
    const db = new DatabaseSync(this.file, { readOnly: true });
    try {
      if ((db.prepare("select value from meta where key='format'").get() as any)?.value !== String(FORMAT)) {
        db.close();
        return false;
      }
    } catch {
      db.close();
      return false;
    }
    db.exec("pragma mmap_size=400000000; pragma cache_size=-32000; pragma busy_timeout=2000");
    this.db = db;
    this.words = null;
    this.find = db.prepare(
      "select p.id, p.ref, p.anchor, p.kind, p.title, p.head, bm25(s, 12, 9, 5, 1) as rank, snippet(s, 3, char(2), char(3), '…', 26) as bit from s join pieces p on p.id = s.rowid where s match ? order by rank limit ?",
    );
    this.about = db.prepare("select * from docs where ref=?");
    this.has = db.prepare("select 1 from s where s match ? limit 1");
    return true;
  }
  close() {
    this.db?.close();
    this.db = null;
  }
  stamp() {
    return this.db ? ((this.db.prepare("select value from meta where key='stamp'").get() as any)?.value ?? "") : "";
  }

  private match(tokens: string[], joiner: string, open: boolean) {
    return tokens
      .map((t, i) => {
        const w = t.split(/[^\p{L}\p{N}_]+/u).filter(Boolean);
        const other = SAME[w.join(" ").toLowerCase()];
        const own = `${quote(w.join(" "))}${open && i === tokens.length - 1 && w.at(-1)!.length > 1 ? "*" : ""}`;
        return !w.length ? "" : other ? `(${own} OR ${quote(other)})` : own;
      })
      .filter(Boolean)
      .join(joiner);
  }
  /** The nearest word the lessons use, when they never use this one. */
  private near(word: string): string | null {
    const w = word.toLowerCase();
    if (w.length < 4 || /\d/.test(w)) return null;
    this.words ??= (this.db!.prepare("select word, n from vocabulary").all() as { word: string; n: number }[]).map(
      (r) => [r.word, r.n],
    );
    const most = w.length < 6 ? 1 : 2;
    let best = "";
    let score = Infinity;
    for (const [x, n] of this.words) {
      const d = apart(w, x, most);
      if (d === 9) continue;
      const s = d + (x[0] === w[0] ? 0 : 0.6) - Math.min(0.5, Math.log10(n) / 8);
      if (s < score) {
        score = s;
        best = x;
      }
    }
    return best && best !== w ? best : null;
  }

  query(q: string, o: { topic?: string; course?: string; kind?: string; limit?: number } = {}): SearchAnswer {
    const t0 = performance.now();
    const none = { hits: [], ms: 0 };
    if (!this.db) return none;
    for (const [re, to] of SIGNS) q = q.replace(re, to);
    const phrases = [...q.matchAll(/"([^"]+)"/g)].map((m) => m[1]);
    const loose = q
      .replace(/"[^"]*"?/g, " ")
      .split(/\s+/)
      .filter((t) => /[\p{L}\p{N}_]/u.test(t));
    const telling = loose.filter((t) => !STOP.has(t.toLowerCase()));
    const tokens = [...phrases, ...(telling.length || phrases.length ? telling : loose)];
    if (!tokens.length) return none;
    const open = !/["\s]$/.test(q);
    const limit = o.limit ?? 40;
    let used = tokens;
    let instead: string | undefined;
    // A word nobody ever wrote is most likely a slip of the finger.
    const fixed = tokens.map((t, i) => {
      const m = this.match([t], " ", open && i === tokens.length - 1);
      return !m || this.has.get(m) ? t : (this.near(t) ?? t);
    });
    if (fixed.some((t, i) => t !== tokens[i])) {
      used = fixed;
      instead = fixed.join(" ");
    }
    let rows = this.find.all(this.match(used, " AND ", open), 400) as Row[];
    if (rows.length < 8 && used.length > 1) {
      const seen = new Set(rows.map((r) => r.id));
      rows = [
        ...rows,
        ...(this.find.all(this.match(used, " OR ", open), 200) as Row[])
          .filter((r) => !seen.has(r.id))
          .map((r) => ({ ...r, rank: r.rank * 0.45 })),
      ];
    }
    const plain = used.join(" ").toLowerCase();
    const docs = new Map<string, any>();
    const by = new Map<string, Found>();
    for (const r of rows) {
      if (o.kind && !o.kind.split(",").includes(r.kind)) continue;
      let d = docs.get(r.ref);
      if (!d) {
        d = this.about.get(r.ref);
        d.topics = JSON.parse(d.topics);
        docs.set(r.ref, d);
      }
      if (o.course && r.ref.split("/")[0] !== o.course) continue;
      const head = r.head.toLowerCase();
      const title = d.title.toLowerCase();
      const fits = (x: string) =>
        x === plain || x === plain + "s" || x + "s" === plain
          ? 3
          : x.startsWith(plain)
            ? 1.9
            : new RegExp(`\\b${plain.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`).test(x)
              ? 1.45
              : 1;
      // Exact titles first; the course you are in before the others; a whole lesson before one line of an exercise.
      let score =
        -r.rank *
        (r.kind === "word"
          ? fits(head.replace(/\s*\(.*$/, "")) * 1.1
          : Math.max(fits(title) * (r.anchor ? 0.9 : 1.15), fits(head)));
      if (o.topic && d.topics.includes(o.topic)) score *= 1.35;
      if (r.kind === "problem") score *= 0.72;
      else if (r.kind === "exercise") score *= 0.92;
      const key = r.kind === "word" ? `${r.ref}#${r.anchor}` : r.kind === "topic" ? `${r.ref}#${r.anchor}` : r.ref;
      const hit = { anchor: r.anchor, head: r.head, text: r.bit, score };
      const old = by.get(key);
      if (old) {
        if (hit.score > old.score) {
          old.more.unshift({ anchor: old.anchor, head: old.head, text: old.text, score: old.score });
          Object.assign(old, hit);
        } else old.more.push(hit);
        if (old.more.length > 6) old.more.length = 6;
      } else
        by.set(key, {
          kind: (r.kind === "topic" && r.anchor ? "resource" : r.kind) as Found["kind"],
          ref: r.kind === "topic" ? r.ref.slice(6) : r.ref,
          title: r.kind === "word" || (r.kind === "topic" && r.anchor) ? r.head : d.title,
          of: r.kind === "word" || r.kind === "topic" ? d.title : undefined,
          no: d.no || undefined,
          course: d.course || undefined,
          part: d.part || undefined,
          topics: d.topics,
          more: [],
          ...hit,
        });
    }
    // Looked for by its name, a page opens at its beginning, wherever in it the words stand closest together.
    const name = used.map((t) => new RegExp(`\\b${t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`, "i"));
    for (const h of by.values())
      if (h.anchor && /^(lesson|exercise|problem)$/.test(h.kind) && name.every((w) => w.test(h.title))) {
        h.more.unshift({ anchor: h.anchor, head: h.head, text: h.text, score: h.score });
        h.anchor = h.head = "";
      }
    // The same word is explained in several lessons: the best explanation stands for all.
    const words = new Set<string>();
    const urls = new Set<string>();
    const hits = [...by.values()]
      .sort((a, b) => b.score - a.score)
      .filter((h) => {
        if (h.kind === "resource") {
          if (urls.has(h.anchor)) return false;
          urls.add(h.anchor);
          return true;
        }
        if (h.kind !== "word") return true;
        const k = h.title.toLowerCase();
        if (words.has(k)) return false;
        words.add(k);
        return true;
      });
    const counts: Record<string, number> = {};
    for (const h of hits) counts[h.kind] = (counts[h.kind] || 0) + 1;
    return { hits: hits.slice(0, limit), counts, instead, ms: Math.round((performance.now() - t0) * 10) / 10 };
  }
}

export default function (app: App) {
  const lib = app.use<Content>("content");
  const search = new Search(join(cache, "search.db"));
  let worker: ChildProcess | undefined;
  let again = false;
  let failed = 0;
  app.offer("search", search);
  const build = () => {
    if (worker) {
      again = true;
      return;
    }
    if (search.stamp() === lib.stamp || !lib.known().length) return;
    search.busy = true;
    worker = fork(fileURLToPath(new URL("./indexer.ts", import.meta.url)));
    worker.send({
      file: join(cache, "search.db"),
      stamp: lib.stamp,
      refs: lib.known().map((k) => k.ref),
      atlas: lib.atlas,
      cache,
      sources: app.config.sources,
    } satisfies Work);
    worker.on("message", (m: { done: number; total: number; ready?: boolean }) => {
      search.done = m.done;
      search.total = m.total;
      if (!search.db) search.open();
      if (m.ready) search.open();
      app.emit("search", { done: m.done, total: m.total, ready: !!m.ready });
    });
    worker.on("error", (e) => app.log("The search index could not be made:", (e as Error).message));
    worker.on("exit", (code) => {
      worker = undefined;
      search.busy = false;
      // It keeps what it has done, so a second try has less to do. After three it waits until the material changes.
      failed = code === 0 || code === null ? 0 : failed + 1;
      if (again || (failed && failed < 3)) {
        again = false;
        build();
      }
    });
  };
  // The first question should not wait for the disk: the index is touched while nobody is asking.
  const warm = () => {
    if (search.open()) for (const q of ["pointer", "the gradient of a function", "memroy"]) search.query(q);
  };
  setTimeout(warm, 60).unref();
  setTimeout(build, 2500).unref();
  app.on("content", (e) => {
    if (!e?.source) build();
  });
  app.onClose(() => {
    search.close();
    worker?.kill();
  });
  app.route("GET", "/api/search", (c) => ({
    ...search.query(c.query("q").slice(0, 200), {
      topic: c.query("topic"),
      course: c.query("course"),
      kind: c.query("kind"),
      limit: Math.min(200, Number(c.query("limit")) || 40),
    }),
    ...(search.busy ? { building: { done: search.done, total: search.total } } : {}),
  }));
}
