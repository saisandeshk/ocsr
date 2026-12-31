// What a lesson's code blocks need before they can run. In a course, one program is spread over many blocks: a plain
// Python block uses names that others define, a program includes a header written above it, a query needs a table made
// in an earlier lesson. The rules are those of the course website (fpasite/cells.py), so its record of what really ran
// (tools/site/cells.json, by a hash of a cell and everything before it) applies here too.
import { execFile } from "node:child_process";
import { createHash } from "node:crypto";
import { join } from "node:path";
import type { Cell, RunRequest } from "../../../shared/types.ts";
import { parseInfo, type Node } from "./markdown.ts";
import { langId } from "./paint.ts";

/** Everything a cell needs to run in a folder of its own. */
export type CellFiles = {
  /** Files to write, `main` among them. */
  files: { path: string; text: string }[];
  /** Folders and files of the course to copy in, as they are on disk: from here, to there. */
  copy: { from: string; to: string }[];
  /** The file to open and run. */
  main: string;
  run: Omit<RunRequest, "path">;
  /** Files to run first, in order, without showing what they print (SQL). */
  setup?: string[];
  /** Python packages it imports. */
  packages?: string[];
  /** Something a folder cannot hold: a GPU, a data set. */
  note?: string;
};
/** What is known about a block without its text. `uses`: cells to run before it; `work`: what fills its folder, in page order. */
export type Plan = Omit<Cell, "code" | "output"> & {
  uses?: string[];
  work?: ({ path: string; cell: string } | { copy: string })[];
  cls?: string;
  db?: "bookshop" | "empty";
  packages?: string[];
  note?: string;
  /** The fence that shows what it printed. */ out?: number;
};
type Names = {
  defines: string[];
  needs: string[];
  data: string[];
  touched: string[];
  modules: string[];
  stars: string[];
  cls: string;
};
export type Fence = Extract<Node, { t: "fence" }>;

/** A block of text after a program that is pseudocode or a drawing, and not what it printed. */
const SKETCH = /^\s*(?:for|while|if|def|elif|else)\b.*:\s*(?:#.*)?$|^\s*[|v]\s*$|-->|──/m;
type Mode = "nb" | "script" | "file" | "sql" | "c" | "sh" | "out" | "show";
type Block = {
  ref: string;
  l: number;
  n: number;
  lang: string;
  mode: Mode;
  code: string;
  attrs: Record<string, string>;
  names: (Omit<Names, "defines" | "needs"> & { defines: Set<string>; needs: Set<string> }) | null;
  before: Block[];
  work: [string, Block | null][];
  db: "" | "bookshop" | "empty";
  why: string;
  note: string;
  key: string;
  no: number;
  out?: Block;
};

/** A program that only runs on a graphics card: it is written for one, and does not ask whether there is any. */
const CARD = /^\s*(?:import|from)\s+(?:triton|vllm)\b/m;
const ON_CARD = /\.cuda\(\)|(?:device\s*=\s*|\.to\(\s*)["']cuda/;
const onCard = (b: Block) => CARD.test(b.code) || (ON_CARD.test(b.code) && !/cuda\.is_available/.test(b.code));
const TWO_SESSIONS = /\bsession\s+(?:B|2|two)\b/i;
const PSQL_ONLY = /^(?:\\\w+|--[^\n]*|\s)*$/;
const MODULE = /^(?:#\s*|""")([a-z]\w*):\s/;
/** Packages in a course's code/ folder that its plain blocks import. */
const LAB: Record<string, string[]> = { databases: ["bookshopdb"], "llms-from-scratch": ["pets"] };
/** Packages from PyPI that the courses use. A module that is neither here nor in the standard library is a file the lesson has the reader write. */
const PYPI = new Set(
  "numpy torch pytest pandas hypothesis sklearn scipy polars statsmodels triton transformers duckdb vllm pyarrow sentence_transformers matplotlib torchvision tokenizers datasets faiss redis llmcompressor timm prometheus_client peft onnx onnxruntime uvicorn fastapi httpx pydantic numba torch_geometric implicit catboost lightgbm xgboost packaging tqdm requests yaml joblib networkx sympy PIL regex tiktoken einops accelerate safetensors huggingface_hub trl bitsandbytes openai anthropic starlette mypy ruff psutil shap optuna cvxpy lifelines nltk spacy jinja2 rich click flask sqlalchemy psycopg boto3 kafka grpc google outlines xgrammar setuptools wheel pip numexpr threadpoolctl tomli_w".split(
    " ",
  ),
);
const HERE = new Set([
  "needs a dataset that is not on this page",
  "reads a file that is not on this page",
  "needs forge's compiled C code",
  "is an excerpt of a longer program",
]);

function modeOf(lang: string, attrs: Record<string, string>): Mode {
  if (lang === "text" && "output" in attrs) return "out";
  if ("run" in attrs)
    return ({ python: "script", c: "c", bash: "sh", sh: "sh" } as Record<string, Mode>)[lang] ?? "show";
  if ("file" in attrs) return "file";
  return ({ python: "nb", py: "nb", sql: "sql" } as Record<string, Mode>)[lang] ?? "show";
}
const rank = (a: Block, b: Block) => a.l - b.l || a.n - b.n;

/** Reads every block's names with Python's own parser, in one go. Without Python, blocks are shown but not linked. */
export function readNames(
  lessons: [boolean, string][][],
): Promise<{ std: string[]; lessons: (Names | null)[][] } | null> {
  return new Promise((done) => {
    const p = execFile(
      "python3",
      ["-I", join(import.meta.dirname, "pynames.py")],
      { maxBuffer: 1 << 30, timeout: 120_000 },
      (e, out) => {
        try {
          done(e ? null : JSON.parse(out));
        } catch {
          done(null);
        }
      },
    );
    p.stdin!.on("error", () => {});
    p.stdin!.end(JSON.stringify(lessons));
  });
}

export async function planCourse(
  course: string,
  lessons: { ref: string; fences: Fence[] }[],
  record: Map<string, string>,
): Promise<Record<string, (Plan | null)[]>> {
  const all: Block[][] = lessons.map(({ ref, fences }, l) =>
    fences.map((f, n) => {
      const { lang, attrs } = parseInfo(f.info);
      return {
        ref,
        l,
        n,
        lang,
        mode: modeOf(lang, attrs),
        code: f.text,
        attrs,
        names: null,
        before: [],
        work: [],
        db: "",
        why: "",
        note: "",
        key: "",
        no: 0,
      };
    }),
  );
  const isPy = (b: Block) =>
    b.mode === "nb" || b.mode === "script" || (b.mode === "file" && b.attrs.file.endsWith(".py"));
  const read = await readNames(all.map((l) => l.filter(isPy).map((b) => [b.mode === "nb", b.code])));
  read?.lessons.forEach((names, l) =>
    all[l].filter(isPy).forEach((b, i) => {
      const x = names[i];
      b.names = x && { ...x, defines: new Set(x.defines), needs: new Set(x.needs) };
    }),
  );
  const std = new Set(read?.std);
  for (const l of all) {
    let no = 0;
    for (const b of l) if (b.mode !== "out" && b.mode !== "show") b.no = ++no;
    // What a block printed is the block right after it.
    l.forEach((b, i) => {
      const next = l[i + 1];
      if (
        next &&
        b.mode !== "out" &&
        (next.mode === "out" ||
          ((b.mode === "nb" || b.mode === "sql") &&
            next.mode === "show" &&
            next.lang === "text" &&
            !SKETCH.test(next.code)))
      )
        b.out = next;
    });
  }
  new Planner(course, all, std, record).run();
  const id = (b: Block, from: Block) => (b.ref === from.ref ? "" : `${b.ref}#`) + `c${b.n + 1}`;
  return Object.fromEntries(
    all.map((l, i) => [
      lessons[i].ref,
      l.map((b): Plan | null => {
        if (b.mode === "out" || (b.mode === "show" && ["text", ""].includes(b.lang))) return null;
        const { run: _, file, ...attrs } = b.attrs;
        const plan: Plan = {
          id: `c${b.n + 1}`,
          no: b.no,
          lang: langId(b.lang),
          mode: b.mode === "file" ? "file" : "show",
          attrs,
        };
        if (file) plan.file = file;
        if (b.out) plan.out = b.out.n;
        if (b.note) plan.note = b.note;
        if (b.mode === "file") return plan;
        // A whole C program that the lesson only shows still runs.
        if (b.mode === "show") {
          if (
            ["c", "cpp"].includes(plan.lang) &&
            /\bint\s+main\s*\(/.test(b.code) &&
            !/^\s*(\/\/\s*)?(\.\.\.|…)/m.test(b.code)
          )
            plan.mode = "run";
          else plan.why = "is here to be read";
          return plan;
        }
        if (b.why) {
          plan.why = b.why;
          return plan;
        }
        const needs = [...new Set([...b.work.flatMap(([, x]) => (x ? [x] : [])), ...b.before])]
          .filter((x) => x !== b)
          .map((x) => id(x, b));
        plan.mode = needs.length ? "part" : "run";
        if (needs.length) plan.needs = needs;
        if (b.before.length) plan.uses = b.before.map((x) => id(x, b));
        if (b.work.length) plan.work = b.work.map(([path, x]) => (x ? { path, cell: id(x, b) } : { copy: path }));
        if (b.names?.cls) plan.cls = b.names.cls;
        if (b.db) plan.db = b.db;
        const packages = [...new Set([b, ...b.before].flatMap((x) => x.names?.modules ?? []))]
          .filter((m) => PYPI.has(m))
          .sort();
        if (packages.length) plan.packages = packages;
        return plan;
      }),
    ]),
  );
}

/** Every word of a script that could name a file: "./hello", "alloc/build/libmyalloc.so" (and each folder on the way to it). */
function mentions(code: string): Set<string> {
  const out = new Set<string>();
  for (const [w] of code.matchAll(/[\w.@+-]+(?:\/[\w.@+-]+)*\/?/g)) {
    const p = w.replace(/^(?:\.\/)+|\/$/g, "").split("/");
    for (let i = 1; i <= p.length; i++) out.add(p.slice(0, i).join("/"));
    out.add(p.at(-1)!);
  }
  return out;
}
/** The name of a file in a Python text, and how one is written. */
const FILE = /["']([\w./-]*[\w-]\.[A-Za-z]\w{0,9})["']/g;
const READ = (name: string) =>
  new RegExp(
    `(?:read_\\w+|load\\w*|open|Path)\\(\\s*["'][\\w./-]*${name.replaceAll(".", "\\.")}["']\\s*[,)](?!\\s*["'][wax])(?!\\.write_)`,
  );
function written(code: string): Set<string> {
  const out = new Set<string>();
  const name = `["']([\\w./-]*[\\w-]\\.[A-Za-z]\\w{0,9})["']`;
  for (const how of [
    `\\.(?:to_(?!datetime)\\w+|save\\w*|savefig|write_\\w+|write)\\(\\s*${name}`,
    `\\bopen\\(\\s*${name}\\s*,\\s*(?:mode\\s*=\\s*)?["'][wax]`,
    `\\bPath\\(\\s*${name}\\s*\\)\\.(?:write_\\w+|open\\(\\s*["'][wax])`,
    `\\bto\\s+${name}`,
    // save_checkpoint(model, "digits.ckpt")
    `\\bsave\\w*\\((?:[^()"']|\\([^()]*\\))*?${name}`,
  ])
    for (const [, path] of code.matchAll(new RegExp(how, "gi"))) out.add(path.split("/").at(-1)!);
  return out;
}
/** What a block leaves behind in the folder. */
function makes(b: Block): string[] {
  if (b.mode === "c") return ["prog"];
  const out: string[] = [];
  const add = (s?: string) => {
    for (const w of s?.split(/\s+/) ?? []) {
      const p = w.replace(/^["']|["';,)]+$/g, "").replace(/^(?:\.\/)+|\/$/g, "");
      if (p && !/^[-$<>&|(]/.test(p) && p !== "/dev/null") out.push(p, p.split("/").at(-1)!);
    }
  };
  for (const line of b.code.replace(/\\\n/g, " ").split("\n")) {
    const l = line.replace(/(^|\s)#.*$/, "");
    for (const m of l.matchAll(/(?:^|\s)-o\s*(\S+)/g)) add(m[1]);
    for (const m of l.matchAll(/(?<![0-9&])>>?\s*(?![&(])(\S+)/g)) add(m[1]);
    for (const m of l.matchAll(/\b(?:mkdir|touch|tee|mkfifo|truncate)\s+((?:-\S+\s+(?:\d+\S*\s+)?)*)([^;&|<>]+)/g))
      add(m[2]);
    for (const m of l.matchAll(/\b(?:cp|mv|ln|install|objcopy)\s+([^;&|<>]+)/g)) {
      const w = m[1].trim().split(/\s+/);
      add(w.at(-1));
      if (/\/$/.test(w.at(-1)!))
        add(
          w
            .slice(0, -1)
            .map((x) => x.split("/").at(-1))
            .join(" "),
        );
    }
    for (const m of l.matchAll(/\bar\s+\w+\s+(\S+)/g)) add(m[1]);
    for (const m of l.matchAll(/\b(?:gcc|cc|clang|as)\b([^;&|<>]*)/g)) {
      const src = [...m[1].matchAll(/([\w./-]+)\.(?:c|s|S|i)\b/g)].map((x) => x[1].split("/").at(-1)!);
      if (/\s-c\b/.test(m[1])) add(src.map((x) => x + ".o").join(" "));
      else if (/\s-S\b/.test(m[1])) add(src.map((x) => x + ".s").join(" "));
      else if (!/\s-o/.test(m[1])) add("a.out");
      if (/-save-temps/.test(m[1])) add(src.flatMap((x) => [x + ".i", x + ".s", x + ".o"]).join(" "));
    }
    // What a Makefile builds is not said here: the names of its folder, and the usual ones.
    for (const m of l.matchAll(/\bmake\b([^;&|<>]*)/g)) {
      const w = m[1]
        .trim()
        .split(/\s+/)
        .filter((x) => x && !/^-j|=|^-[^C]/.test(x));
      const dir = w.indexOf("-C");
      add(dir >= 0 ? w[dir + 1] : "");
      add(w.filter((x, i) => x !== "-C" && i !== dir + 1).join(" "));
      const cd = /\bcd\s+(\S+)/.exec(l)?.[1];
      add(cd);
      if (!cd && dir < 0) add(b.work.flatMap(([p]) => [p]).join(" "));
    }
    for (const m of l.matchAll(/\bgit\s+(?:init|clone)\b([^;&|<>]*)/g)) add(m[1].trim().split(/\s+/).at(-1));
  }
  return [...new Set(out)].filter((p) => p.length > 1);
}

class Planner {
  private course: string;
  private all: Block[][];
  private std: Set<string>;
  private record: Map<string, string>;
  private nb: Block[][];
  private shared = new Map<string, Block[]>();
  private modules = new Map<string, Block>();
  private creates = new Map<Block, Set<string>>();
  private tables = new Map<string, Block[]>();
  constructor(course: string, all: Block[][], std: Set<string>, record: Map<string, string>) {
    this.course = course;
    this.all = all;
    this.std = std;
    this.record = record;
    this.nb = all.map((l) => l.filter((b) => b.mode === "nb" && b.names));
    // A block that opens with "# servesim: a simulator …" is also the file servesim.py, which later blocks import.
    for (const b of this.nb.flat()) {
      const m = MODULE.exec(b.code)?.[1];
      if (m && !std.has(m) && !this.modules.has(m)) this.modules.set(m, b);
    }
    for (const b of all.flat())
      for (const m of b.names?.stars ?? [])
        for (const n of this.modules.get(m)?.names?.defines ?? [])
          if (!n.startsWith("_")) {
            b.names!.defines.add(n);
            b.names!.needs.delete(n);
          }
    for (const b of this.nb.flat())
      for (const n of b.names!.defines)
        if (!b.names!.data.includes(n) || (n === n.toUpperCase() && n !== n.toLowerCase())) push(this.shared, n, b);
    for (const b of all.flat())
      if (b.mode === "sql") {
        const made = creates(b.code);
        this.creates.set(b, made);
        if (!TWO_SESSIONS.test(b.code)) for (const n of made) push(this.tables, n, b);
      }
  }
  run() {
    for (const l of this.all) {
      this.sql(l);
      const work: [string, Block | null][] = [];
      for (const b of l) {
        for (const item of (b.attrs.copy || "").split(",")) if (item.trim()) work.push([item.trim(), null]);
        if (b.mode === "file") work.push([b.attrs.file, b]);
        else if (b.mode === "nb") {
          this.notebook(b);
          if (work.length && /^py/.test(b.lang)) this.beside(b, l, work);
        } else if (b.mode === "script") {
          if (/^py/.test(b.lang)) b.before = this.writers(b, l, new Set(work.map(([p]) => p.split("/").at(-1)!)));
          this.script(b, [...work]);
        } else if (b.mode === "c" || b.mode === "sh") b.work = [...work];
        if (b.mode === "sh") this.shell(b, l);
        if (b.mode === "c" && b.attrs.file) work.push([b.attrs.file, b]);
        if ("host" in b.attrs) b.note = "The lesson ran it on a machine with a GPU.";
        else if (!b.note && /^py/.test(b.lang) && [b, ...b.before].some(onCard))
          b.note = "It needs an NVIDIA graphics card.";
      }
    }
  }

  /* ── shell: which commands above made the files this one uses ── */
  private shell(b: Block, l: Block[]) {
    const ran = l.filter((x) => x.n < b.n && (x.mode === "sh" || x.mode === "c") && !("host" in x.attrs));
    const taken = new Set<Block>();
    const todo = [b];
    while (todo.length) {
      const x = todo.pop()!;
      const uses = mentions(x.mode === "c" ? "" : x.code);
      for (const [p, f] of x.work)
        if (f && (uses.has(p) || (/makefile$/i.test(p) && uses.has("make"))))
          for (const w of mentions(f.code)) uses.add(w);
      for (const y of ran.filter((y) => y.n < x.n && !taken.has(y)))
        if (
          makes(y).some((m) => uses.has(m)) ||
          (/\bgit\b/.test(x.code) &&
            y.mode === "sh" &&
            /\bgit (?:init|add|commit|switch|checkout|branch|merge|rebase|clone|tag|stash|reset|restore|config)\b/.test(
              y.code,
            ))
        ) {
          taken.add(y);
          todo.push(y);
        }
    }
    // A file nobody above names outright (made in a loop, or by a program) may come from any of the commands above.
    const vague = /\$\{?\w+\}?\.\w|\$\{?\w+\}?\//.test(b.code);
    const known = new Set([
      ...b.work.flatMap(([p]) => [p, p.split("/").at(-1)!, p.split("/")[0]]),
      ...ran.flatMap(makes),
      ...makes(b),
    ]);
    if (
      vague ||
      [
        ...b.code.matchAll(
          /(?:^|[\s<="'(])((?:\.\/)?[\w-]+(?:\/[\w.-]+)*\.(?:txt|bin|dat|data|trace|log|out|csv|o|so|a|gdb)|\.\/[\w-]+)(?=$|[\s;|)"'])/gm,
        ),
      ].some(([, f]) => {
        const p = f.replace(/^\.\//, "");
        return !known.has(p) && !known.has(p.split("/")[0]) && !known.has(p.split("/").at(-1)!);
      })
    )
      for (const x of ran) taken.add(x);
    // Of the C programs above, only the last one is ./prog.
    const c = [...taken]
      .filter((x) => x.mode === "c")
      .sort((a, z) => a.n - z.n)
      .at(-1);
    b.before = [...taken].filter((x) => x.mode === "sh" || x === c).sort((a, z) => a.n - z.n);
  }

  /* ── plain Python: which blocks give the names this one uses ── */
  private providers(b: Block, name: string): Block[] {
    const here = this.nb[b.l].filter((x) => x !== b && x.names!.defines.has(name));
    const p = here.filter((x) => x.n < b.n).at(-1);
    // Between a value and its use, other blocks may have changed it in place.
    if (p)
      return p.names!.data.includes(name)
        ? [p, ...this.nb[b.l].filter((x) => x.n > p.n && x.n < b.n && x.names!.touched.includes(name))]
        : [p];
    if (here.length) return [here[0], ...here.slice(1).filter((x) => x.names!.cls)]; // shown before it is built
    const older = this.shared.get(name)?.findLast((x) => x.l < b.l);
    return older ? [older] : [];
  }
  private closure(b: Block): [Block[], Set<string>] {
    const needs = new Map<Block, Set<Block>>();
    const missing = new Set<string>();
    const todo = [b];
    while (todo.length) {
      const x = todo.pop()!;
      if (needs.has(x)) continue;
      const own = new Set<Block>();
      needs.set(x, own);
      for (const name of x.names!.needs) {
        const found = this.providers(x, name);
        if (!found.length) missing.add(name);
        for (const f of found) if (f !== x) own.add(f);
      }
      todo.push(...own);
    }
    return [order(needs, b), missing];
  }
  private notebook(b: Block) {
    if (!b.names) {
      b.why = this.std.size
        ? "is not a whole program"
        : "cannot be linked to the blocks it needs: python3 is not installed";
      return;
    }
    let missing;
    [b.before, missing] = this.closure(b);
    const used = [b, ...b.before];
    for (let i = 0; i < used.length; i++)
      for (const m of used[i].names!.modules) {
        const f = this.modules.get(m);
        if (f && f !== b && !b.work.some(([, x]) => x === f)) {
          b.work.push([`${m}.py`, f]);
          if (!used.includes(f)) used.push(f);
        }
      }
    const lab = [...new Set(used.flatMap((x) => x.names!.modules))].filter((m) => LAB[this.course]?.includes(m)).sort();
    const local = new Set([...lab, ...b.work.map(([p]) => p.replace(/\.py$/, ""))]);
    for (const m of lab) b.work.push([m, null]);
    b.key = keyOf(b);
    if (missing.size) {
      b.why = `is an excerpt: it uses ${[...missing].sort(byCode).slice(0, 3).join(", ")}, which no block of the course defines`;
      return;
    }
    this.python(b, local);
  }
  /** An answer in a lesson of whole programs: it may import a file that they were given, or read one that they wrote. */
  private beside(b: Block, l: Block[], work: [string, Block | null][]) {
    if (!b.names || (b.why && !b.why.startsWith("imports "))) return;
    const there = new Set(work.map(([p]) => p.split("/").at(-1)!));
    const above = this.writers(b, l, there);
    const reads = [...b.code.matchAll(FILE)].some(
      ([, p]) => there.has(p.split("/").at(-1)!) || there.has(p.split("/")[0]),
    );
    const local = new Set([...there].map((p) => p.replace(/\.py$/, "")));
    if (!above.length && !reads && !b.names.modules.some((m) => local.has(m))) return;
    b.why = "";
    b.work = [...work];
    b.before = [...new Set([...b.before, ...above])].sort(rank);
    this.python(b, local);
  }
  /** The programs above this one that write a file it reads: each has a folder of its own, so they have to run in this one first. */
  private writers(b: Block, l: Block[], there: Set<string>): Block[] {
    const above = l.filter(
      (x) => x.n < b.n && x.mode === "script" && /^py/.test(x.lang) && !x.attrs.exit && !x.attrs.signal,
    );
    const found = new Set<Block>();
    for (const todo = [b]; todo.length;) {
      const x = todo.pop()!;
      const own = written(x.code);
      for (const [, path] of x.code.matchAll(FILE)) {
        const name = path.split("/").at(-1)!;
        const by = there.has(name) ? undefined : above.findLast((y) => y.n < x.n && written(y.code).has(name));
        // What a program writes itself before it reads it needs nobody else.
        if (!by || found.has(by) || (own.has(name) && !READ(name).test(x.code))) continue;
        found.add(by);
        todo.push(by);
      }
    }
    // A folder that both name, and that one of them has filled.
    const folders = (x: Block) => [...x.code.matchAll(/["']([\w-][\w.-]*(?:\/[\w.-]+)+)\/?["']/g)].map((m) => m[1]);
    const read = new Set(folders(b));
    const by = above.findLast((y) => /\.write_(?:text|bytes)\(/.test(y.code) && folders(y).some((f) => read.has(f)));
    if (by) found.add(by);
    // A folder that was copied for it may be made ready in a shell further up: a library is built there, or a file taken away.
    const uses = new Set([...(b.names?.modules ?? []), ...folders(b).map((f) => f.split("/")[0])]);
    for (const y of l) {
      if (y.n >= b.n || y.mode !== "sh" || "host" in y.attrs) continue;
      const dir = /^\s*(?:make\b[^\n]*?\s-C\s+|rm\s+(?:-\w+\s+)?)([\w-]+)\//m.exec(y.code + "/")?.[1];
      if (dir && there.has(dir) && uses.has(dir)) found.add(y);
    }
    return [...found].sort(rank);
  }
  private script(b: Block, work: [string, Block | null][]) {
    b.work = work;
    b.key = keyOf(b);
    if (!b.names) return; // meant not to parse: it still runs
    this.python(
      b,
      new Set(
        work.map(([p, f]) => (f ? p.split("/")[0] : p.replace(/\/+$/, "").split("/").pop()!).replace(/\.py$/, "")),
      ),
    );
  }
  private python(b: Block, local: Set<string>) {
    const known = this.record.get(b.key) ?? "";
    const odd = [...new Set([b, ...b.before].flatMap((x) => x.names?.modules ?? []))]
      .filter((m) => !local.has(m) && !this.std.has(m) && !PYPI.has(m))
      .sort(byCode)[0];
    const lacks = odd
      ? `imports ${odd}, a file that is not on this page`
      : HERE.has(known)
        ? known.replace("dataset", "data set")
        : "";
    // A program in the lesson's folder may find there what a command above it made; a plain block has only the page.
    if (lacks && b.mode === "nb") b.why = lacks;
    else if (lacks) b.note = `It ${lacks}.`;
    if (known === "all" && b.mode === "script") b.note = "It uses what the programs above it write.";
    if (known === "all" && b.mode === "nb")
      b.before = [...new Set([...this.nb[b.l].filter((x) => x.n < b.n), ...this.closure(b)[0]])].sort(
        (x, y) => Number(x.n > b.n && x.l === b.l) - Number(y.n > b.n && y.l === b.l) || rank(x, y),
      );
  }

  /* ── SQL: the session so far, and what earlier lessons made ── */
  private sql(l: Block[]) {
    const own = l.filter((b) => b.mode === "sql");
    const session = this.earlier(own);
    for (const b of own) {
      b.db = this.course === "databases" ? "bookshop" : "empty";
      b.before = [...session];
      b.key = keyOf(b);
      const known = this.record.get(b.key) ?? "";
      if (TWO_SESSIONS.test(b.code)) b.why = "needs two sessions open at once";
      else if (PSQL_ONLY.test(b.code)) b.why = "is for the psql client";
      else if (known && known !== "ok") b.why = known;
      else session.push(b);
    }
  }
  private earlier(own: Block[]): Block[] {
    const found = new Set<Block>();
    const todo = [...own];
    while (todo.length) {
      const b = todo.pop()!;
      const before = this.all[b.l].filter((x) => x.mode === "sql" && x.n <= b.n);
      const here = new Set(before.flatMap((x) => [...this.creates.get(x)!]));
      const used = names(b.code);
      for (const name of used) {
        if (here.has(name) || BOOKSHOP.has(name)) continue;
        const made =
          this.tables.get(name)?.findLast((x) => x.l < b.l) ??
          (own.includes(b) ? undefined : this.tables.get(name)?.findLast((x) => x.l === b.l && x.n < b.n));
        if (made && made !== b && !found.has(made)) {
          found.add(made);
          todo.push(made);
        }
      }
      if (!own.includes(b))
        for (const x of before)
          if (x !== b && !found.has(x) && [...this.creates.get(x)!].some((n) => used.has(n))) {
            found.add(x);
            todo.push(x);
          }
    }
    return [...found].sort(rank);
  }
}
const push = <K, V>(m: Map<K, V[]>, k: K, v: V) => {
  const l = m.get(k);
  if (l) l.push(v);
  else m.set(k, [v]);
};
const byCode = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0);

/** The order of the page, except that a block always follows the ones it needs. */
function order(needs: Map<Block, Set<Block>>, last: Block): Block[] {
  const waiting = new Map(
    [...needs].filter(([x]) => x !== last).map(([x, s]) => [x, new Set([...s].filter((y) => y !== last))] as const),
  );
  const out: Block[] = [];
  while (waiting.size) {
    const ready = [...waiting].filter(([, s]) => !s.size).map(([x]) => x);
    const x = (ready.length ? ready : [...waiting.keys()]).sort(rank)[0]; // two that need each other: the page's order
    waiting.delete(x);
    out.push(x);
    for (const s of waiting.values()) s.delete(x);
  }
  return out;
}
/** A cell together with everything that runs before it. Must stay as cells.py has it: the record is kept by this. */
function keyOf(b: Block): string {
  const h = createHash("sha1");
  const mode = b.mode;
  for (const part of [
    mode,
    b.db,
    b.names?.cls ?? "",
    b.code,
    ...b.before.map((x) => (x.names?.cls ?? "") + x.code),
    "|work|",
    ...b.work.map(([path, x]) => `${path}\n${x ? x.code : ""}`),
  ])
    h.update(part).update("\0");
  return h.digest("hex").slice(0, 12);
}

/* ── names in SQL ── */
const BOOKSHOP = new Set(
  "bookshop bookshop. authors genres books customers wallets orders order_items reviews staff".split(" "),
);
const COMMENT = /--[^\n]*|\/\*[\s\S]*?\*\//g;
const EXTENSION = /\bCREATE\s+EXTENSION\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)/gi;
const CREATE =
  /\bCREATE\s+(?:OR\s+REPLACE\s+)?(TEMP(?:ORARY)?\s+)?(?:UNLOGGED\s+|UNIQUE\s+|MATERIALIZED\s+|RECURSIVE\s+)*(TABLE|VIEW|FUNCTION|PROCEDURE|TYPE|DOMAIN|INDEX|SCHEMA|SEQUENCE)\s+(?:CONCURRENTLY\s+)?(?:IF\s+NOT\s+EXISTS\s+)?(\w+(?:\.\w+)?)/gi;
const ADDS: Record<string, string[]> = {
  pageinspect: [
    "get_raw_page",
    "page_header",
    "heap_page_items",
    "heap_page_item_attrs",
    "bt_metap",
    "bt_page_stats",
    "bt_page_items",
  ],
  pg_buffercache: ["pg_buffercache"],
  pg_visibility: ["pg_visibility", "pg_visibility_map"],
  pg_walinspect: ["pg_get_wal_records_info", "pg_get_wal_record_info", "pg_get_wal_stats"],
  pg_freespacemap: ["pg_freespace"],
  pg_stat_statements: ["pg_stat_statements"],
};
/** The lasting things a block creates: not temporary ones, nor what it rolls back. A schema has a dot after its name. */
function creates(code: string): Set<string> {
  const made = new Set<string>();
  let pending: Set<string> | null = null;
  for (const s of code.replace(COMMENT, " ").split(";")) {
    const words = s.trim().toUpperCase().split(/\s+/);
    if (words[0] === "BEGIN" || words[0] === "START") pending = new Set();
    else if ((words[0] === "COMMIT" || words[0] === "END") && pending) {
      for (const n of pending) made.add(n);
      pending = null;
    } else if (words[0] === "ROLLBACK" && !words.includes("TO")) pending = null;
    const into = pending ?? made;
    for (const m of s.matchAll(EXTENSION)) for (const n of ADDS[m[1].toLowerCase()] ?? []) into.add(n);
    for (const m of s.matchAll(CREATE)) {
      const n = m[3].toLowerCase();
      if (!m[1] && n !== "on") into.add(m[2].toUpperCase() === "SCHEMA" ? n + "." : n.split(".").pop()!);
    } // CREATE INDEX ON t gives the index no name
  }
  return made;
}
/** Every name a block mentions, also in strings: bt_metap('orders_date_idx') needs that index. */
function names(code: string): Set<string> {
  const text = code.replace(COMMENT, " ").toLowerCase();
  const out = new Set(text.match(/\w+/g));
  for (const m of text.matchAll(/\b(\w+)\s*\./g)) out.add(m[1] + ".");
  for (const m of text.matchAll(/search_path\s*(?:=|to)([^;]*)/g))
    for (const w of m[1].match(/\w+/g) ?? []) out.add(w + ".");
  return out;
}
export const recordOf = (text: string | null): Map<string, string> => {
  if (!text) return new Map();
  const d = JSON.parse(text) as { ok: string[]; all: string[]; not: Record<string, string[]> };
  return new Map([
    ...d.ok.map((k) => [k, "ok"] as const),
    ...d.all.map((k) => [k, "all"] as const),
    ...Object.entries(d.not).flatMap(([why, keys]) => keys.map((k) => [k, why] as const)),
  ]);
};
