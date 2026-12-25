// Notebooks that are on the web, as documents to read. The file is fetched and kept for a day; its cells, their saved results
// and the colors of its code go to the window, which makes the page (client/src/features/lesson/notebook.ts).
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, renameSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import type { Output } from "../../../shared/cells.ts";
import { addressOf, called, notebookAt, type WebNotebook } from "../../../shared/notebooks.ts";
import type { Doc, LessonRef, NotebookCell } from "../../../shared/types.ts";
import { cache } from "../../config.ts";
import { Fail } from "../../http.ts";
import { keepNewest } from "../../newest.ts";
import { langId, paint, ready } from "../content/paint.ts";
import { get as read, nameIn } from "../web.ts";
import { controlsIn, kept, refsOf } from "./controls.ts";
import { Notebook, type Saved } from "./notebook.ts";
import { Paper } from "./paper.ts";
import { opened } from "./saved.ts";
import type { Store } from "./store.ts";

const DAY = 86_400_000;
const LARGEST = 80 << 20;
const OPEN = 12;
// Whatever a site calls it: some call a notebook text, some nothing at all.
const web = (href: string, o: { limit: number; ms: number }) => read(href, { ...o, want: /^/ });

/** What a cell is written in when it begins with one of these. */
const others: Record<string, string> = {
  bash: "bash",
  sh: "bash",
  script: "bash",
  html: "html",
  HTML: "html",
  javascript: "javascript",
  js: "javascript",
  latex: "latex",
  sql: "sql",
  markdown: "markdown",
  cython: "python",
  R: "r",
};
const langIn = (source: string, lang: string) => others[/^%%(\w+)/.exec(source)?.[1] ?? ""] ?? lang;
/** Programs inside a text: what stands between fences, and in which language. */
const fences = (text: string) =>
  [...text.matchAll(/^([ \t]*)(`{3,}|~{3,})[ \t]*([\w+#-]*)[^\n]*\n([^]*?)\n?^[ \t]*\2[ \t]*$/gm)].map((m) => ({
    lang: m[3].toLowerCase(),
    code: m[1] ? m[4].replaceAll(new RegExp(`^${m[1]}`, "gm"), "") : m[4],
  }));

/** The first heading, when the notebook begins with one: what it calls itself. */
export function titleIn(cells: { kind: string; source: string }[]) {
  for (const c of cells.slice(0, 4)) {
    if (c.kind !== "text") continue;
    const m =
      /^ {0,3}#{1,4}[ \t]+(.+?)[ \t]*#*$/m.exec(c.source) ??
      /<h[1-3][^>]*>([^]*?)<\/h[1-3]>/i.exec(c.source) ??
      /^(?![ \t]*$)(.+)\n={3,}[ \t]*$/m.exec(c.source);
    const title = m?.[1]
      .replace(/!\[[^\]]*\]\([^)]*\)|<[^>]*>/g, "")
      .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
      .replace(/(\*\*|__|[*`])(.+?)\1/g, "$2")
      .replace(/\s+/g, " ")
      .trim();
    // A line of the licence is no title.
    if (title && !/^copyright\b/i.test(title)) return title.slice(0, 140);
  }
  return "";
}

type Kept = { at: number; doc: Promise<Doc>; refs: string[] };
export class WebNotebooks {
  private open = new Map<string, Kept>();
  private store: Store;
  private dir: string;
  private get: typeof web;
  constructor(store: Store, o: { dir?: string; get?: typeof web } = {}) {
    this.store = store;
    this.dir = o.dir ?? join(cache, "notebooks");
    this.get = o.get ?? web;
  }
  /** Everything of theirs that is in the store. */
  *refs(): Iterable<string> {
    for (const k of this.open.values()) yield* k.refs;
  }

  doc(ref: string, fresh = false): Promise<Doc> {
    const old = this.open.get(ref);
    this.open.delete(ref);
    if (old && !fresh && Date.now() - old.at < DAY) {
      this.open.set(ref, old);
      return old.doc;
    }
    const at = notebookAt(addressOf(ref));
    if (!at || at.ref !== ref) return Promise.reject(new Fail(404, "That is not the address of a notebook."));
    const kept: Kept = { at: Date.now(), refs: [], doc: this.make(at, fresh, (r) => kept.refs.push(r)) };
    this.open.set(ref, kept);
    kept.doc.catch(() => this.open.get(ref) === kept && this.open.delete(ref));
    for (const [k] of [...this.open].slice(0, -OPEN)) this.open.delete(k);
    return kept.doc;
  }

  private async make(at: WebNotebook, fresh: boolean, hold: (ref: string) => void): Promise<Doc> {
    const [{ data, ...said }, near] = await Promise.all([
      this.file(at, fresh),
      this.near(at).catch((): string[] => []),
    ]);
    const nb = new Notebook(data);
    const name = at.name || said.name || nb.metadata.colab?.name || "Notebook.ipynb";
    const lang = nb.foreign ? langId(nb.foreign.slice(1)) : "python";
    const names = nb.cells.map((_, i) => "c" + i);
    const number = new Map(nb.cells.map((c, i) => [c.value("execution_count") ?? null, names[i]]));
    const texts = nb.cells.filter((c) => c.kind === "text").flatMap((c) => fences(c.source));
    await ready([lang, ...nb.cells.map((c) => langIn(c.source, lang)), ...texts.map((f) => f.lang)]);
    const cells = nb.cells.map((c, i): NotebookCell => {
      const base = { id: names[i], kind: c.kind, source: c.source };
      if (c.kind !== "code") {
        const own = c.value("attachments");
        if (!own || typeof own !== "object") return base;
        const files = Object.entries(this.pictures(own));
        for (const [, r] of files) hold(r);
        return { ...base, files: Object.fromEntries(files) };
      }
      const outputs = opened(c.outputs, this.store, (n) => number.get(n)).map((o) =>
        o instanceof Paper ? o.all() : o,
      );
      for (const r of held(outputs)) hold(r);
      const meta = c.value("metadata") ?? {};
      return {
        ...base,
        html: paint(c.source, langIn(c.source, lang)),
        n: c.value("execution_count") ?? null,
        ...(outputs.length ? { outputs } : {}),
        ...(meta.cellView === "form" ||
        meta.jupyter?.source_hidden ||
        meta._kg_hide_input ||
        [meta.tags].flat().some((t) => /^(?:hide|remove)[-_](?:input|cell)$|-setup$/.test(String(t))) ||
        /^#\s*(hide|hide_input|hidden)\b/i.test(c.source)
          ? { hidden: true }
          : {}),
      };
    });
    const shows = controlsIn(cells.flatMap((c) => c.outputs ?? []));
    const saved = kept(nb.metadata, shows, this.store, (n) => number.get(n));
    for (const r of [...refsOf(saved), ...held(Object.values(saved.sheets).flat())]) hold(r);
    const { title, no } = called(name);
    const i = near.indexOf(at.name);
    const beside = (k: number): LessonRef | undefined => {
      const name = near[k];
      if (i < 0 || !name || !at.folder) return undefined;
      const c = called(name);
      const page = at.page.replace(/[^/]+$/, encodeURIComponent(name));
      return { ref: notebookAt(page)!.ref, title: c.title, ...(c.no ? { no: c.no } : {}) } as LessonRef;
    };
    return {
      ref: at.ref,
      kind: "lesson",
      title: said.title || titleIn(cells) || title,
      ...(no ? { no } : {}),
      courseTitle: at.by,
      html: "",
      toc: [],
      cells: [],
      questions: [],
      needs: [],
      topics: [],
      prev: beside(i - 1),
      next: beside(i + 1),
      credit: { text: at.page.replace(/^https?:\/\/(www\.)?/, ""), url: at.page },
      notebook: {
        page: at.page,
        raw: at.raw,
        name,
        lang,
        cells,
        colors: Object.fromEntries(texts.map((f) => [`${f.lang}\0${f.code}`, paint(f.code, f.lang)])),
        ...(shows.length ? { controls: saved.all, sheets: saved.sheets } : {}),
      },
    };
  }
  private pictures(own: Record<string, any>): Record<string, string> {
    return Object.fromEntries(
      Object.entries(own).flatMap(([name, d]) => {
        const kind = Object.keys(d ?? {}).find((k) => k.startsWith("image/") && k !== "image/svg+xml");
        return kind ? [[name, this.store.put(kind, Buffer.from([d[kind]].flat().join(""), "base64")).ref]] : [];
      }),
    );
  }

  /* ── The file ────────────────────────────────────────────────────────── */

  private place(name: string, end: string) {
    return join(this.dir, createHash("sha1").update(name).digest("hex") + end);
  }
  private keep(file: string, data: Buffer | string) {
    mkdirSync(this.dir, { recursive: true });
    writeFileSync(file + ".new", data);
    renameSync(file + ".new", file);
    keepNewest(this.dir, 300);
  }
  /** The notebook itself, with what its site says of it: from here when it was fetched today, or when its site does not answer. */
  async file(at: WebNotebook, fresh = false): Promise<{ data: Buffer } & About> {
    const file = this.place(at.raw, ".ipynb");
    const about = this.place(at.raw, ".about.json");
    const age = Date.now() - (statSync(file, { throwIfNoEntry: false })?.mtimeMs ?? 0);
    const kept = () => {
      let said: About = {};
      try {
        said = JSON.parse(readFileSync(about, "utf8"));
      } catch {}
      return { data: readFileSync(file), ...said };
    };
    if (age < DAY && !fresh) return kept();
    try {
      const r = await this.get(at.raw, { limit: LARGEST, ms: 45_000 });
      const host = new URL(at.page).hostname;
      if (r.status === 404 || r.status === 403 || r.status === 401)
        throw new Fail(404, `${host} has no notebook here that everybody may read.`);
      if (r.status !== 200) throw new Fail(502, `${host} answered ${r.status}.`);
      if (r.body.length >= LARGEST) throw new Fail(413, "This notebook is larger than 80 MB.");
      const { data, ...said } = bare(r.body);
      if (!data.length) throw new Fail(422, "There is nothing in this file.");
      const named = nameIn(r.headers ?? {});
      if (named && !at.name) said.name = named;
      new Notebook(data); // throws, and says why, when it is none
      if (said.name || said.title) this.keep(about, JSON.stringify(said));
      this.keep(file, data);
      return { data, ...said };
    } catch (e) {
      if (age < 60 * DAY && !(e instanceof Fail && e.status === 404)) return kept();
      throw e;
    }
  }
  /** The notebooks in the same folder, in order: a book is often written that way. */
  private async near({ folder: f }: WebNotebook): Promise<string[]> {
    if (!f) return [];
    const file = this.place(Object.values(f).join("\0"), ".json");
    const at = statSync(file, { throwIfNoEntry: false })?.mtimeMs ?? 0;
    if (Date.now() - at < DAY) return JSON.parse(readFileSync(file, "utf8"));
    // Nobody waits long for this: without it there is no "next" for today.
    const list = `https://api.github.com/repos/${f.repo}/contents/${f.dir}?ref=${f.rev}`;
    const r = await this.get(list, { limit: 8 << 20, ms: 4000 });
    if (r.status !== 200) return at ? JSON.parse(readFileSync(file, "utf8")) : [];
    const order = await this.order(f);
    const rank = (name: string) => (name === "index.ipynb" ? -1 : (order.get(name.toLowerCase()) ?? order.size));
    const names: string[] = JSON.parse(r.body.toString())
      .filter((x: any) => x.type === "file" && /\.ipynb$/i.test(x.name))
      .map((x: any) => x.name)
      .sort((a: string, b: string) => rank(a) - rank(b) || a.localeCompare(b, "en", { numeric: true }));
    this.keep(file, JSON.stringify(names));
    return names;
  }
  /** Dive into Deep Learning does not number its files. Its text says in which order a chapter is read. */
  private async order({ repo, dir }: NonNullable<WebNotebook["folder"]>): Promise<Map<string, number>> {
    const text =
      repo === "smolix/d2l-neu"
        ? "smolix/d2l-neu/main"
        : /^d2l-ai\/d2l-\w+-colab$/.test(repo)
          ? "d2l-ai/d2l-en/master"
          : "";
    const url = `https://raw.githubusercontent.com/${text}/${dir.split("/").at(-1)}/index.md`;
    const r = text ? await this.get(url, { limit: 1 << 20, ms: 4000 }).catch(() => null) : null;
    const list = r?.status === 200 ? /^```toc\s([^]*?)^```/m.exec(r.body.toString())?.[1] : undefined;
    return new Map((list?.match(/^[\w-]+$/gm) ?? []).map((name, i) => [name + ".ipynb", i]));
  }
}

/** What a site says of a notebook besides what is in it. */
type About = { name?: string; title?: string };
/** Kaggle wraps the file into an answer of its own. */
function bare(body: Buffer): { data: Buffer } & About {
  if (!/^\s*\{\s*"metadata"\s*:/.test(body.subarray(0, 60).toString())) return { data: body };
  try {
    const { blob, metadata } = JSON.parse(body.toString());
    if (typeof blob?.source === "string")
      return { data: Buffer.from(blob.source), ...(metadata?.title ? { title: String(metadata.title) } : {}) };
  } catch {}
  return { data: body };
}
function* held(all: Output[]): Iterable<string> {
  for (const o of all)
    if (o.t === "show")
      for (const d of [...Object.values(o.data), o.dark, o.live, o.script]) if (d && typeof d === "object") yield d.ref;
}
export type { Saved };
