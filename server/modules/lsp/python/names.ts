// What a Python can import: every name that the packages in it offer, learned once by reading them (names.py) and kept on the disk. For
// a name that is typed and not there yet, the places it can come from, the likeliest first, and the line that brings it.
import { spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { statSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { setPriority } from "node:os";
import { dirname, join, relative, sep } from "node:path";
import { createInterface } from "node:readline";
import { ordinary } from "../../../../shared/ordinary.ts";
import { cache } from "../../../config.ts";
import { place } from "./popular.ts";

type Kind = "c" | "f" | "v" | "m";
/** `as`: the name everybody gives it. `via`: what its module is called in this file, where it needs no import: np, for np.linspace.
 *  `known`: whoever writes this name means this, if he has nothing of his own that is called so. */
export type Offer = { name: string; module: string; kind: Kind; as?: string; via?: string; known?: boolean };
/** What a file has: the packages it uses, what its names stand for, and the other way round; and what the reader's own files offer. */
type Here = {
  used: Set<string>;
  names: Map<string, string>;
  via: Map<string, string>;
  mine: Map<string, Offer[]>;
};
type Edit = { range: { start: Spot; end: Spot }; newText: string };
type Spot = { line: number; character: number };

/** What people call these, wherever they learned it. */
const usual: Record<string, [module: string, name?: string]> = {
  np: ["numpy"],
  pd: ["pandas"],
  plt: ["matplotlib.pyplot"],
  mpl: ["matplotlib"],
  sns: ["seaborn"],
  nn: ["torch.nn"],
  F: ["torch.nn.functional"],
  optim: ["torch", "optim"],
  tf: ["tensorflow"],
  jnp: ["jax.numpy"],
  sp: ["scipy"],
  sm: ["statsmodels.api"],
  nx: ["networkx"],
  pl: ["polars"],
  pa: ["pyarrow"],
  st: ["streamlit"],
  px: ["plotly.express"],
  go: ["plotly.graph_objects"],
  dt: ["datetime"],
  ET: ["xml.etree.ElementTree"],
  T: ["torchvision.transforms"],
};
/** The packages that programs of this kind use, the ones used most first. A name from any other is offered after them. */
const often =
  "pathlib collections math random dataclasses typing functools itertools time json os sys re datetime enum abc copy contextlib numpy torch pandas matplotlib sklearn scipy tqdm heapq bisect operator string subprocess threading concurrent multiprocessing asyncio queue socket struct statistics fractions decimal argparse logging csv sqlite3 pickle io shutil glob tempfile textwrap urllib http collections.abc unittest pytest hypothesis torchvision seaborn einops transformers datasets sympy networkx PIL cv2 requests polars plotly statsmodels xgboost lightgbm jax flax optax pydantic fastapi flask httpx aiohttp rich click yaml sqlalchemy duckdb numba dask gymnasium nltk spacy openai anthropic".split(
    " ",
  );
const rank = new Map(often.map((m, i) => [m, i]));
/** Whether that is a package everybody knows, and in the list of another one only because that needs it: `torch.os`. */
export const borrowed = (name: string) => rank.has(name);
/** Kept for old programs: what stands here has moved elsewhere. */
const former = /^(typing_extensions|_pydecimal|numpy\.(core|matlib|compat)|torch\.(ao|legacy|testing|package|onnx|masked)|scipy\.misc|pandas\.(core|compat)|matplotlib\.(pylab|cbook))\b/; // prettier-ignore

/** Of torch, what one meets first. The rest is for those who know what they are looking for. */
const prime = /^torch\.(nn(\.functional|\.init|\.utils)?|optim(\.lr_scheduler)?|utils\.data|autograd|linalg|distributions|amp|cuda|fft|special|func)$/; // prettier-ignore
const annotations = new Set("Any Callable ClassVar Dict Final Generic Iterable Iterator List Literal Mapping NamedTuple NewType Optional Protocol Self Sequence Set Tuple Type TypeAlias TypeVar TypedDict Union cast overload".split(" ")); // prettier-ignore
/** Short names that are clear by themselves. The others are only when their package is in use: `dt` and `st` may be anything. */
const clear = new Set("np pd plt mpl sns nn tf jnp nx optim".split(" "));
/** Ordinary words that hardly anybody uses for something of his own without making it first. */
const even = new Set("time random statistics struct signal field product date reduce operator".split(" "));
/** What people do by itself, and not to get something. Any other name that begins a statement is a module, or is being made there. */
const doing = new Set("Path heappush heappop heapify insort sleep shuffle manual_seed pprint print_exc rmtree copyfile warn simplefilter filterwarnings getLogger basicConfig display".split(" ")); // prettier-ignore
export const begins = (o: Offer) => o.kind === "m" || doing.has(o.name);
/** Things that have the name of their module, and are what people mean by it. */
const twice = new Set(["tqdm", "datetime", "pprint"]);

export class Names {
  private python: string;
  /** Where what is known of it is kept. */
  readonly folder: string;
  private byName = new Map<string, Offer[]>();
  private modules = new Map<string, Map<string, Kind>>();
  /** How much the documentation of the packages uses a name: of a module, and of their things, which are kept by the package. */
  private used = { modules: new Map<string, Map<string, number>>(), things: new Map<string, Map<string, number>>() };
  /** All names in small letters, in order, to find those that begin like this. */
  private sorted: [low: string, name: string][] = [];
  private own = new Map<string, { at: number; names: [string, Kind][] }>();
  /** Settled when everything that was new has been read. */
  ready: Promise<void> = Promise.resolve();
  /** Settled when what was read at another time is here. */
  first: Promise<void> = Promise.resolve();
  /** The folders that hold the packages. */
  where: Promise<string[]> = Promise.resolve([]);
  private going = false;
  constructor(python: string) {
    this.python = python;
    this.folder = join(cache, "names", createHash("sha1").update(python).digest("hex").slice(0, 12));
  }

  /** Reads what is new since the last time. `tell` hears which packages those are. */
  learn(tell: (what: string) => void = () => {}) {
    if (this.going) return this.ready;
    this.going = true;
    const dir = this.folder;
    let found: (site: string[]) => void;
    let here: () => void;
    this.where = new Promise((done) => (found = done));
    this.first = new Promise((done) => (here = done));
    return (this.ready = new Promise<void>((done) => {
      const p = spawn(this.python, [join(import.meta.dirname, "names.py"), dir], { cwd: "/", stdio: ["ignore", "pipe", "pipe"] }); // prettier-ignore
      let all: Record<string, string> = {};
      let taken = Promise.resolve();
      let more = false;
      createInterface({ input: p.stdout }).on("line", (l) => {
        try {
          const m = JSON.parse(l);
          if (m.all) {
            all = m.all;
            more = m.new.length > 0;
            found(m.site);
            // What was read before is there at once. The others are being written, and some of them would look like all.
            const now = Object.fromEntries(Object.entries(all).filter(([n]) => !m.new.includes(n)));
            taken = this.take(dir, { ...now, ...m.old }).then(here);
            const known = m.new.filter((n: string) => rank.has(n));
            if (known.length) tell(`Getting to know ${known.slice(0, 3).join(", ")}`);
          }
        } catch {}
      });
      p.stderr.resume();
      const over = async () => {
        await taken;
        if (more) await this.take(dir, all);
        this.going = false;
        found([]); // it says so before, unless it could not run
        here();
        tell("");
        done();
      };
      p.on("error", over);
      p.on("close", over);
    }));
  }
  /** Takes in what has been read. That may be some hundred thousand names, and the desk has others to answer: it never works at it
   *  for longer than a moment. What was known counts until all is there. */
  private async take(dir: string, all: Record<string, string>) {
    const byName: typeof this.byName = new Map();
    const modules: typeof this.modules = new Map();
    const used: typeof this.used = { modules: new Map(), things: new Map() };
    let since = performance.now();
    const breath = async () => {
      if (performance.now() - since < 6) return;
      await new Promise((done) => setImmediate(done));
      since = performance.now();
    };
    for (const [top, file] of Object.entries(all)) {
      let offers: Record<string, Partial<Record<Kind, string[]>>>;
      let often: Record<string, Record<string, number>>;
      try {
        ({ "": often = {}, ...offers } = JSON.parse(await readFile(join(dir, file), "utf8")));
      } catch {
        continue;
      }
      for (const [module, count] of Object.entries(often))
        (module ? used.modules : used.things).set(module || top, new Map(Object.entries(count)));
      for (const [module, kinds] of Object.entries(offers)) {
        const inside = new Map<string, Kind>();
        modules.set(module, inside);
        for (const [kind, names] of Object.entries(kinds) as [Kind, string[]][])
          for (const name of names) {
            inside.set(name, kind);
            const list = byName.get(name);
            const offer = { name, module, kind };
            if (list) list.push(offer);
            else byName.set(name, [offer]);
          }
        await breath();
      }
    }
    // In order, one first letter after the other.
    const heaps = new Map<string, [low: string, name: string][]>();
    for (const n of byName.keys()) {
      const low = n.toLowerCase();
      const heap = heaps.get(low[0]);
      if (heap) heap.push([low, n]);
      else heaps.set(low[0], [[low, n]]);
    }
    const sorted: typeof this.sorted = [];
    for (const first of [...heaps.keys()].sort()) {
      await breath();
      for (const one of heaps.get(first)!.sort((a, b) => (a[0] < b[0] ? -1 : 1))) sorted.push(one);
    }
    [this.byName, this.modules, this.sorted, this.used] = [byName, modules, sorted, used];
    this.last = undefined;
  }
  /** Whether a file of the reader's own has the name of a package, and stands in its place. */
  shadowed(module: string) {
    const top = module.split(".")[0];
    return [...this.own.keys()].some((p) => p.endsWith(`/${top}.py`) || p.endsWith(`/${top}/__init__.py`));
  }
  /** Whether it has been read what there is. */
  get known() {
    return this.modules.size > 0;
  }
  /** Whether there is a module of this name, and what it is that a module calls so. */
  has(module: string) {
    return this.modules.has(module);
  }
  kind(module: string, name: string) {
    return this.modules.get(module)?.get(name);
  }
  /** All that a module offers. */
  all(module: string) {
    return this.modules.get(module);
  }
  /** How much a name is used, 0 to 1000, by the documentation of its module; of a thing, by that of the packages it may be from. */
  use(module: string | undefined, packages: Iterable<string> = []): (name: string) => number {
    const own = module !== undefined && this.used.modules.get(module);
    const all = own ? [own] : [...packages].flatMap((p) => this.used.things.get(p) ?? []);
    return (name) => Math.max(0, ...all.map((m) => m.get(name) ?? 0));
  }
  /** What one can import by a single name, and the modules inside one. */
  roots() {
    return [...this.modules.keys()].filter((m) => !m.includes("."));
  }
  parts(module: string) {
    const from = module + ".";
    return [...this.modules.keys()].flatMap((m) =>
      m.startsWith(from) && !m.includes(".", from.length) ? [m.slice(from.length)] : [],
    );
  }

  /** The reader's own files, read again when they have changed. */
  files(paths: string[]) {
    const now = paths.filter((p) => p.endsWith(".py")).slice(0, 400);
    for (const p of this.own.keys()) if (!now.includes(p)) this.own.delete(p);
    const changed = now.filter((p) => {
      const at = statSync(p, { throwIfNoEntry: false })?.mtimeMs ?? 0;
      if (this.own.get(p)?.at === at) return false;
      this.own.set(p, { at, names: this.own.get(p)?.names ?? [] });
      return true;
    });
    if (!changed.length) return;
    const p = spawn(this.python, [join(import.meta.dirname, "names.py"), "-", ...changed], { cwd: "/", stdio: ["ignore", "pipe", "ignore"] }); // prettier-ignore
    p.on("error", () => {});
    createInterface({ input: p.stdout }).on("line", (l) => {
      try {
        const [path, kinds] = JSON.parse(l) as [string, Record<Kind, string[]>];
        const mine = this.own.get(path);
        if (mine) mine.names = Object.entries(kinds).flatMap(([k, all]) => all.map((n) => [n, k] as [string, Kind]));
      } catch {}
    });
  }
  private mine(from: string, top: string) {
    const out = new Map<string, Offer[]>();
    for (const [path, { names }] of this.own) {
      if (path === from) continue;
      const base = dirname(path) === dirname(from) ? dirname(path) : top;
      const parts = relative(base, path).replace(/(\/__init__)?\.py$/, "").split(sep); // prettier-ignore
      if (parts.some((p) => !/^[A-Za-z_]\w*$/.test(p))) continue;
      const module = parts.join(".");
      for (const [name, kind] of names) out.set(name, [...(out.get(name) ?? []), { name, kind, module }]);
    }
    return out;
  }
  /** What a file has already, worked out once for each state of it. */
  private last?: { text: string; from: string; here: Here };
  private here(text: string, from: string, top: string): Here {
    if (this.last?.text === text && this.last.from === from) return this.last.here;
    const names = bound(text);
    const here = {
      used: imported(text),
      names,
      via: new Map([...names].filter(([, m]) => this.modules.has(m)).map(([name, m]) => [m, name])),
      mine: this.mine(from, top),
    };
    this.last = { text, from, here };
    return here;
  }

  /** How likely it is that this place is meant, the higher the likelier. */
  private worth(o: Offer, { used, mine }: Here) {
    if (!o.module) return o.as ? 150 : rank.has(o.name) ? 100 : 20;
    if (mine.get(o.name)?.includes(o)) return 200;
    const top = o.module.split(".")[0];
    const place = rank.get(o.module) ?? rank.get(top);
    return (
      (used.has(o.module) ? 60 : used.has(top) ? 12 : 0) +
      (place === undefined ? -60 : 40 - place / 3) -
      9 * (o.module.split(".").length - 1) -
      (former.test(o.module) ? 45 : top === "torch" && !prime.test(o.module) ? 25 : 0) -
      (o.kind === "v" ? 12 : o.kind === "m" ? 6 : 0) +
      (o.as ? 90 : 0) +
      (/^typing/.test(o.module) ? (o.module === "typing" && annotations.has(o.name) ? 60 : -15) : 0) +
      (o.name === o.module && twice.has(o.name) ? 90 : 0)
    );
  }
  /** Whether this is what people mean by the name. */
  private sure(o: Offer, { used, mine }: Here) {
    if (ordinary.has(o.name) && !even.has(o.name)) return false;
    if (mine.get(o.name)?.includes(o)) return o.kind !== "v" || /^[A-Z]/.test(o.name);
    const top = (o.module || o.as || o.name).split(".")[0];
    if (o.as) return clear.has(o.name) || used.has(top);
    if (place(o.module, o.name) !== undefined) return true;
    if (!o.module) return rank.has(o.name);
    if (o.module === "typing" && annotations.has(o.name)) return true;
    // A class of a package that is in use here, from where the package itself offers it.
    return used.has(top) && !rank.has(top) && /^[A-Z]\w*[a-z]/.test(o.name) && o.module.split(".").length < 3;
  }
  /** What people write for a module after `as`. */
  usual(module: string) {
    return Object.keys(usual).find((n) => usual[n].join(".") === module);
  }
  /** The module that everyone means by a name such as `np` or `heapq`, if it is here, and the name is not used for something else. */
  meant(name: string, text: string): Offer | undefined {
    const [alias] = this.alias(name);
    if (alias || !rank.has(name) || !this.modules.has(name)) return alias;
    const code = text.replace(/("""|''')[^]*?\1|"[^"\n]*"|'[^'\n]*'|#.*/g, "");
    return new RegExp(`(?<![\\w.])${name}(?!\\w|\\s*\\.)`).test(code) ? undefined : { name, module: "", kind: "m" };
  }
  private alias(name: string): Offer[] {
    const [module, inside] = (Object.hasOwn(usual, name) && usual[name]) || [];
    if (!module || !this.modules.has(module)) return [];
    return inside ? [{ name, module, kind: "m", as: name }] : [{ name, module: "", kind: "m", as: module }];
  }
  private places(name: string, here: Here): [worth: number, o: Offer][] {
    const all: Offer[] = [
      ...this.alias(name),
      ...(here.mine.get(name) ?? []),
      ...(this.byName.get(name) ?? []),
      ...(this.modules.has(name) ? [{ name, module: "", kind: "m" as const }] : []),
    ];
    return all
      .map((o): [number, Offer] => {
        const known = this.sure(o, here);
        return [this.worth(o, here) + (known ? 30 : 0), known ? { ...o, known } : o];
      })
      .sort((a, b) => b[0] - a[0]);
  }
  /** The places a name can come from, the likeliest first. */
  of(name: string, text: string, from: string, top: string): Offer[] {
    const here = this.here(text, from, top);
    // The same thing is often offered by a package and by the file in it where it is made. The shorter way is the one people write.
    const seen: Offer[] = [];
    for (const [, o] of this.places(name, here))
      if (!seen.some((s) => s.module && o.module.startsWith(s.module + ".") && s.kind === o.kind))
        seen.push(here.via.has(o.module) ? { ...o, via: here.via.get(o.module) } : o);
    return seen;
  }
  /** Names that begin like this or have a part that does, each from its likeliest place. `more`: there are others besides. */
  find(word: string, text: string, from: string, top: string, most = 40): { offers: Offer[]; more: boolean } {
    const here = this.here(text, from, top);
    const low = word.toLowerCase();
    const found = new Map<string, number>();
    const add = (name: string, score: number) => {
      if (!found.has(name) && !here.names.has(name)) found.set(name, score);
    };
    if (this.alias(word).length) add(word, 80);
    for (const name of here.mine.keys()) if (name.toLowerCase().startsWith(low)) add(name, 60);
    for (const m of this.modules.keys()) if (!m.includes(".") && m.toLowerCase().startsWith(low)) add(m, 20);
    let [a, b] = [0, this.sorted.length];
    while (a < b) {
      const i = (a + b) >> 1;
      if (this.sorted[i][0] < low) a = i + 1;
      else b = i;
    }
    for (; a < this.sorted.length && this.sorted[a][0].startsWith(low); a++) {
      const name = this.sorted[a][1];
      add(name, (name.startsWith(word) ? 12 : 0) - Math.min(20, name.length - word.length));
    }
    // "loader" finds DataLoader, "split" train_test_split. Looked for only when it is long enough to mean something.
    if (low.length >= 4 && found.size < 400)
      for (const [l, name] of this.sorted) {
        const at = l.indexOf(low, 1);
        if (at > 0 && (name[at - 1] === "_" || (/[A-Z]/.test(name[at]) && /[a-z\d]/.test(name[at - 1]))))
          add(name, -60);
      }
    const best = [...found]
      .map(([name, score]) => {
        const [worth, o] = this.places(name, here)[0];
        return { o: here.via.has(o.module) ? { ...o, via: here.via.get(o.module) } : o, score: score + worth };
      })
      .sort((x, y) => y.score - x.score || (x.o.name < y.o.name ? -1 : 1));
    return { offers: best.slice(0, most).map((x) => x.o), more: best.length > most };
  }
}

/** Reads the packages of these Pythons as well, one after the other, when nothing else is to be done. That takes a while once for each
 *  version of them, and whoever opens a file later finds it done. */
export async function ahead(pythons: string[], signal: AbortSignal) {
  for (const python of pythons) {
    if (signal.aborted) return;
    await new Promise<void>((done) => {
      const p = spawn(python, [join(import.meta.dirname, "names.py"), new Names(python).folder], { cwd: "/", stdio: "ignore", signal }); // prettier-ignore
      if (p.pid) setPriority(p.pid, 15);
      p.on("error", () => done());
      p.on("close", () => done());
    });
  }
}

/* ── The line that brings it ─────────────────────────────────────────────── */

/** The packages and modules that a text imports. */
export function imported(text: string) {
  const out = new Set<string>();
  for (const m of text.matchAll(/^[ \t]*(?:from[ \t]+([\w.]+)[ \t]+import\b|import[ \t]+([\w., \t]+))/gm))
    for (const x of m[1] ? [m[1]] : m[2].split(",").map((s) => s.trim().split(/\s/)[0]))
      if (x && x[0] !== ".") out.add(x).add(x.split(".")[0]);
  return out;
}
/** What each name stands for that an import has made: np is numpy, nn is torch.nn. */
export function bound(text: string) {
  const out = new Map<string, string>();
  for (const [, from, list, plain] of text.matchAll(
    /^(?:from[ \t]+([\w.]+)[ \t]+import[ \t]*(\([^)]*\)|[^\n#(]+)|import[ \t]+([^\n#]+))/gm,
  ))
    // prettier-ignore
    for (const part of (list ?? plain).replace(/[()\\]/g, " ").replace(/#[^\n]*/g, "").split(",")) {
      const [, name, as] = /^\s*([\w.]+)(?:\s+as\s+(\w+))?\s*$/.exec(part) ?? [];
      if (!name) continue;
      if (from) out.set(as ?? name, `${from}.${name}`);
      else if (as) out.set(as, name);
      else out.set(name.split(".")[0], name.split(".")[0]);
    }
  return out;
}
/** The line that brings it, as one would write it. */
export const line = (o: Offer) =>
  o.module ? `from ${o.module} import ${o.name}` : o.as && o.as !== o.name ? `import ${o.as} as ${o.name}` : `import ${o.name}`; // prettier-ignore

/** Where that line goes: into one that takes from the same place already, else below the others; at the top when there are none.
 *  `cell`: the lines of the cell one is in, where there are cells. What stands in another may not have been run. */
export function bring(o: Offer, text: string, cell?: [from: number, to: number]): Edit[] {
  const all = text.split("\n");
  const [from, to] = cell ?? [0, all.length];
  const put = (line: number, character: number, newText: string): Edit[] => [
    { range: { start: { line, character }, end: { line, character } }, newText },
  ];
  let after = -1;
  let start = from;
  let quote = "";
  for (let n = from; n < to; n++) {
    const l = all[n];
    if (quote) {
      if (l.includes(quote)) quote = "";
      if (after < 0) start = n + 1;
      continue;
    }
    const said = /^[rbuRBU]{0,2}("""|''')/.exec(l);
    if (said) {
      if (!l.slice(said[0].length).includes(said[1])) quote = said[1];
      if (after < 0) start = n + 1;
      continue;
    }
    const taken = /^from\s+([\w.]+)\s+import\s+(\()?/.exec(l);
    if (taken || /^import\s/.test(l)) {
      let end = n;
      if (taken?.[2]) while (end < to - 1 && !all[end].includes(")")) end++;
      else while (end < to - 1 && all[end].endsWith("\\")) end++;
      if (taken && taken[1] === o.module && !/import\s+\*/.test(l)) {
        const close = taken[2] ? all[end].indexOf(")") : all[end].replace(/\s*(#.*)?$/, "").length;
        // In a list with a name on each line it gets a line of its own.
        if (taken[2] && end > n && !all[end].slice(0, close).trim()) {
          const last = all[end - 1];
          const comma = /,\s*(#.*)?$/.test(last) ? "" : ",";
          const code = last.replace(/\s*(#.*)?$/, "").length;
          return [...(comma ? put(end - 1, code, ",") : []), ...put(end, 0, `${/^\s*/.exec(last)![0]}${o.name},\n`)];
        }
        const before = all[end].slice(0, close).trimEnd();
        return put(end, before.length, `${before.endsWith(",") ? " " : ", "}${o.name}`);
      }
      after = n = end;
      continue;
    }
    if (/^(#|\s*$|%)/.test(l)) {
      // A comment at the very top belongs to the file, one further down to what follows it.
      if (after < 0 && l.trim() && n === start) start = n + 1;
      continue;
    }
    if (/^(if|try|with|else|except|finally)\b/.test(l) || /^\s/.test(l)) continue; // imports may depend on something
    if (after >= 0 || n > from + 400) break;
    // Code before any import: that is where it goes.
    break;
  }
  if (after >= 0) return put(Math.min(after + 1, all.length), 0, `${after + 1 >= all.length ? "\n" : ""}${line(o)}\n`);
  const next = all[start] ?? "";
  const gap = /^(def|class|async|@)/.test(next) ? "\n\n" : next.trim() ? "\n" : "";
  return put(Math.min(start, all.length - 1), 0, `${line(o)}\n${cell ? "" : gap}`);
}
