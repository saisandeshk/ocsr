// Which Python runs a program: the one that the reader chose for the workspace, or the folder's own environment; else the first of
// the desk's, the courses' and those made on this machine with conda and the like that has everything the program imports.
// What is missing can be added to an environment of the desk's own.
import { execFile } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { basename, delimiter, dirname, join, relative, sep } from "node:path";
import { imports, type Known, type Which } from "../shared/python.ts";
import type { App } from "./app.ts";
import { cache, home } from "./config.ts";
import { environments, versionOf } from "./environments.ts";
import { Fail, inside } from "./http.ts";
import type { Workspaces } from "./modules/workspaces.ts";
import { venv, type Tools } from "./tools.ts";

/** Modules we offer to install, with the name of their package where it differs. Anything else may be a slip of the finger, or worse. */
const KNOWN: Record<string, string> = Object.fromEntries(
  "numpy scipy pandas matplotlib sklearn=scikit-learn pytest hypothesis torch torchvision torchaudio polars pyarrow duckdb statsmodels seaborn plotly sympy networkx numba jax flax optax einops transformers datasets tokenizers accelerate peft safetensors sentence_transformers=sentence-transformers huggingface_hub=huggingface-hub timm tiktoken sentencepiece xgboost lightgbm catboost shap faiss=faiss-cpu cv2=opencv-python-headless PIL=pillow skimage=scikit-image imageio requests httpx aiohttp flask fastapi uvicorn starlette pydantic sqlalchemy psycopg redis yaml=pyyaml toml tomli rich typer click tqdm bs4=beautifulsoup4 lxml regex nltk spacy gensim gymnasium stable_baselines3=stable-baselines3 pygame websockets cryptography dotenv=python-dotenv jinja2 markdown openpyxl tabulate more_itertools=more-itertools sortedcontainers cachetools joblib dask ray cython=Cython cffi pybind11 onnx onnxruntime tensorboard wandb mlflow lightning pytorch_lightning=pytorch-lightning triton umap=umap-learn hdbscan ipywidgets tree_sitter=tree-sitter z3=z3-solver simpy pulp ortools cvxpy nbformat anthropic openai langchain chromadb"
    .split(" ")
    .map((x) => {
      const [m, p = m] = x.split("=");
      return [m, p];
    }),
);
/** Without a graphics card, PyTorch's usual package brings two gigabytes of drivers nobody can use. */
const card = () => existsSync("/proc/driver/nvidia/version");
/** What a file imports, and what the files beside it do that it imports. Nothing if it cannot be read. */
export function importsOf(file: string) {
  const all = new Set<string>();
  const read = new Set([file]);
  // A set may grow while it is walked.
  for (const f of read)
    try {
      for (const m of imports(readFileSync(f, "utf8"))) {
        all.add(m);
        const beside = join(dirname(file), m + ".py");
        if (existsSync(beside)) read.add(beside);
      }
    } catch {}
  return [...all];
}
/** The folder that holds a module, at a program's or above it: a project's own package, as its tests and its parts see it. */
function holder(module: string, dir: string, top: string) {
  for (let d = dir; ; d = dirname(d)) {
    for (const at of [d, join(d, "src")]) {
      if (existsSync(join(at, module + ".py"))) return at;
      const inside = join(at, module);
      if (statSync(inside, { throwIfNoEntry: false })?.isDirectory())
        if (readdirSync(inside).some((f) => f.endsWith(".py"))) return at;
    }
    if (d === top || !d.startsWith(top + sep)) return;
  }
}
/** A file that speaks to its package with dots (`from . import x`) runs only as a part of it: the package, and the folder that holds it. */
function part(file: string, top: string) {
  try {
    if (!/^[ \t]*from[ \t]+\./m.test(readFileSync(file, "utf8"))) return;
  } catch {
    return;
  }
  const names: string[] = [];
  let d = dirname(file);
  do {
    if (d === top || !/^[A-Za-z_]\w*$/.test(basename(d))) return;
    names.unshift(basename(d));
    d = dirname(d);
  } while (existsSync(join(d, "__init__.py")));
  return { package: names.join("."), from: d };
}
/** `above`: folders to look into for modules as well, which hold some of the project's own. */
export type Pick = { python: string; missing: string[]; above: string[] };
/** How a program starts. `package`: what it is a part of. */
export type Start = { python: string; env: Record<string, string>; package?: string };
/** Tells a Python to look into these as well. */
export const looking = (dirs: string[]): Record<string, string> =>
  dirs.length ? { PYTHONPATH: [...dirs, process.env.PYTHONPATH].filter(Boolean).join(delimiter) } : {};

export class Pythons {
  private app: App;
  private has = new Map<string, Promise<string[]>>();
  private going: Promise<unknown> = Promise.resolve();
  constructor(app: App) {
    this.app = app;
  }
  private get env() {
    return join(cache, "tools", "python", "desk");
  }
  private get own() {
    const p = join(this.env, "bin/python");
    return existsSync(join(this.env, ".ready")) && existsSync(p) ? p : null;
  }
  /** The desk's own environment, made now if there is none. */
  private async make(uv: string, env: Record<string, string>) {
    if (!this.own) {
      const tools = this.app.use<Tools>("tools");
      mkdirSync(dirname(this.env), { recursive: true });
      await tools.run(
        uv,
        ["venv", "--clear", "--seed", "--system-site-packages", "--python", await tools.python(), this.env],
        { env },
      );
      writeFileSync(join(this.env, ".ready"), "");
    }
    return this.own!;
  }
  /** Where `pip` of a Python that runs belongs: its own environment, or the desk's, whose packages it finds in `site`. */
  async pip(exe: string, version: string) {
    const uv = (await this.app.use<Tools>("tools").ensure("uv")).path;
    const env = { UV_CACHE_DIR: join(cache, "uv"), UV_NO_CONFIG: "1", ...(card() ? {} : { UV_TORCH_BACKEND: "cpu" }) };
    const own = dirname(dirname(exe));
    if (existsSync(join(own, "pyvenv.cfg")) && !exe.startsWith(join(cache, "tools", "python") + "/")) {
      // On another disk its files cannot be shared with the cache. uv finds that out by itself, and makes a paragraph of it.
      const apart = statSync(own).dev !== statSync(cache).dev;
      return { uv, env: { ...env, ...(apart ? { UV_LINK_MODE: "copy" } : {}) }, python: exe };
    }
    const python = await this.make(uv, env);
    return { uv, env, python, site: python === exe ? undefined : this.site(version) };
  }
  /** What was added to the desk's own environment, for a Python of another place. */
  site(version: string) {
    const site = join(this.env, `lib/python${version.replace(/\.\d+$/, "")}/site-packages`);
    return this.own && existsSync(site) ? site : undefined;
  }
  private lacks(python: string, modules: string[], dir: string) {
    const key = [python, dir, ...modules].join("\0");
    let p = this.has.get(key);
    if (!p) {
      p = new Promise((done) =>
        execFile(
          python,
          [
            "-c",
            "import sys,json,importlib.util as u\nsys.path[0]=sys.argv[1];o=[]\nfor m in sys.argv[2:]:\n try:\n  if not u.find_spec(m): o.append(m)\n except Exception: o.append(m)\nprint(json.dumps(o))",
            dir,
            ...modules,
          ],
          { timeout: 15_000 },
          (e, out) => {
            try {
              done(e ? modules : JSON.parse(out));
            } catch {
              done(modules);
            }
          },
        ),
      );
      this.has.set(key, p);
      // What is missing now may be installed the next moment, here or in a terminal.
      void p.then((missing) => missing.length && this.has.delete(key));
      if (this.has.size > 500) this.has.clear();
    }
    return p;
  }
  /** The one that the reader chose for a workspace, while it is there. */
  private chosen(top: string) {
    if (dirname(top) !== join(home, "workspaces")) return;
    const { python } = this.app.use<Workspaces>("workspaces").get(basename(top));
    return python && existsSync(python) ? python : undefined;
  }
  private get courses(): Omit<Known, "version">[] {
    try {
      const content = this.app.use("content");
      return [...content.courses.values()]
        .map((c: any) => ({ python: content.runner(c.id)?.python, name: c.title, course: true }))
        .filter((c) => c.python?.startsWith("/"));
    } catch {
      return [];
    }
  }
  /** `dir`: the folder of the program, whose own modules count as present, as do those of the folders above it up to `top`,
   *  the workspace. `now`: somebody waits for this program. While the desk's Python is still being fetched, one that does not
   *  need its packages runs with the Python that is here. `one`: only this one is asked, unless the workspace has its own. */
  async pick(dir: string, modules: string[] = [], top = dir, now = false, one?: string): Promise<Pick> {
    const tools = this.app.use<Tools>("tools");
    const look = async (python: string): Promise<Pick> => {
      const dirs = new Set<string>();
      const missing = (await this.lacks(python, modules, dir)).filter((m) => {
        const at = holder(m, dir, top);
        if (at) dirs.add(at);
        return !at;
      });
      return { python, missing, above: [...dirs] };
    };
    const set = this.chosen(top) ?? venv(dir);
    if (set ?? one) return look((set ?? one)!);
    const quick = now && !tools.settled && tools.quickPython();
    if (quick) {
      const it = await look(quick);
      if (!it.missing.length) {
        tools.python().catch(() => {}); // the next one may need them
        return it;
      }
    }
    const base = await tools.python();
    const all = [...new Set([...(this.own ? [this.own] : []), base, ...this.courses.map((c) => c.python)])];
    if (!modules.length) return { python: all[0], missing: [], above: [] };
    const seen: Pick[] = [];
    for (const python of all) {
      const it = await look(python);
      if (!it.missing.length) return it;
      seen.push(it);
    }
    const others = environments().filter((e) => !all.includes(e.python));
    seen.push(...(await Promise.all(others.map((e) => look(e.python)))));
    return seen.reduce((best, it) => (it.missing.length < best.missing.length ? it : best));
  }
  /** All that a program could run with here: the desk's, those of the courses, and the reader's own. None is started for this. */
  every() {
    const first = [this.own, this.app.use<Tools>("tools").quickPython(), ...this.courses.map((c) => c.python)];
    return [...new Set([...first, ...environments().map((e) => e.python)])].filter(
      (p) => p && existsSync(p),
    ) as string[];
  }
  /** Which one runs a program of a workspace, in words. `all`: and every other, with what it lacks of the modules. */
  async which(dir: string, modules: string[], top: string, all: boolean): Promise<Which> {
    const tools = this.app.use<Tools>("tools");
    const { python, missing } = await this.pick(dir, modules, top);
    const base = await tools.python();
    const local = venv(dir);
    const desk = this.own ?? base;
    const list: Omit<Known, "version">[] = [
      ...(local ? [{ python: local, name: relative(top, dirname(dirname(local))) }] : []),
      { python: desk, name: desk.startsWith(cache + sep) ? "the desk's own" : "this machine's" },
      ...environments(),
      ...this.courses.filter((c) => c.python.startsWith("/")),
    ];
    const known = (k: Omit<Known, "version">): Known => ({ ...k, version: versionOf(k.python) });
    const it = list.find((k) => k.python === python) ?? {
      python,
      name: python === base ? "this machine's" : basename(dirname(dirname(python))),
    };
    const once = [...new Map(list.map((k) => [k.python, k])).values()];
    return {
      ...known(it),
      missing,
      chosen: this.chosen(top) === python,
      ...(all
        ? { all: await Promise.all(once.map(async (k) => ({ ...known(k), missing: (await this.lacks(k.python, modules, dir)).filter((m) => !holder(m, dir, top)) }))) }
        : {}),
    }; // prettier-ignore
  }
  /** For a program of a workspace, whose folder is `top`. */
  async start(file: string, top: string, also: string[] = []): Promise<Start> {
    const { python, above } = await this.pick(dirname(file), [...importsOf(file), ...also], top, true);
    const of = part(file, top);
    return { python, env: looking([...new Set([...(of ? [of.from] : []), ...above])]), package: of?.package };
  }
  offers(module: string) {
    return module in KNOWN;
  }
  /** For modules we do not offer: what one types in the workspace to install them, into an environment that may first be made. */
  command(modules: string[], dir: string, workspace: string) {
    const names = modules.map((m) => KNOWN[m] ?? m).join(" ");
    const chosen = this.chosen(workspace);
    if (chosen) return `${chosen} -m pip install ${names}`;
    const local = venv(dir);
    const env = local ? relative(workspace, dirname(dirname(local))) : ".venv";
    if (local && !existsSync(join(dirname(local), "pip"))) return `uv pip install --python ${env} ${names}`;
    return `${local ? "" : `python3 -m venv --system-site-packages ${env} && `}${env}/bin/pip install ${names}`;
  }
  /** Adds packages to the environment that was chosen or is in the program's folder, or to the desk's own, which sees everything the
   *  usual Python has. Into that one comes at once whatever else the program needs: it may have run with another until now. */
  add(modules: string[], file?: string, top = ""): Promise<void> {
    const unknown = modules.find((m) => !KNOWN[m]);
    if (unknown) throw new Fail(400, `${unknown} is not a package the desk knows. If it is one, add it in a terminal.`);
    const tell = (o: object) => this.app.emit("python", { modules, ...o });
    const job = this.going
      .catch(() => {})
      .then(async () => {
        const tools = this.app.use<Tools>("tools");
        try {
          const uv = (await tools.ensure("uv")).path;
          const vars = { UV_CACHE_DIR: join(cache, "uv"), UV_NO_CONFIG: "1" };
          const dir = file && dirname(file);
          const local = dir && (this.chosen(top) ?? venv(dir));
          const python = local || (await this.make(uv, vars));
          if (dir && !local) {
            const lacks = await this.lacks(python, importsOf(file), dir);
            modules = [...new Set([...modules, ...lacks.filter((m) => KNOWN[m] && !holder(m, dir, top || dir))])];
          }
          tell({ phase: "installing" });
          const names = modules.map((m) => KNOWN[m]);
          await tools.run(
            uv,
            ["pip", "install", "--python", python, ...(card() ? [] : ["--torch-backend", "cpu"]), ...names],
            { env: vars },
          );
          tell({ phase: "ready" });
          // The folder's own environment is watched with the folder.
          if (!local?.startsWith(top + sep)) {
            const lib = join(dirname(dirname(python)), "lib");
            const paths = readdirSync(lib).flatMap((v) => names.map((n) => join(lib, v, "site-packages", n)));
            this.app.emit("packages", { paths });
          }
        } catch (e: any) {
          tell({ phase: "failed", message: e.message });
          throw new Fail(502, `${modules.map((m) => KNOWN[m]).join(" and ")} could not be installed. ${e.message}`);
        }
      });
    this.going = job;
    return job;
  }
}

export default function (app: App) {
  const all = new Pythons(app);
  app.offer("pythons", all);
  app.route("POST", "/api/python/add", async (c) => {
    const { modules, workspace, path } = await c.json();
    if (!Array.isArray(modules) || !modules.length || modules.length > 20 || modules.some((m) => typeof m !== "string"))
      throw new Fail(400, "Say which modules.");
    const dir = app.use<Workspaces>("workspaces").dir(String(workspace));
    await all.add(modules, inside(dir, String(path)), dir);
    return { ok: true };
  });
  app.route("GET", "/api/python/:workspace", async (c) => {
    const dir = app.use<Workspaces>("workspaces").dir(c.params.workspace);
    const modules = (c.query("modules") || "").split(",").filter((m) => /^\w+$/.test(m));
    return all.which(dirname(inside(dir, c.query("path") || "x")), modules, dir, !!c.query("all"));
  });
  // Nothing, or what is no longer there, is to let the desk choose again.
  app.route("PUT", "/api/python/:workspace", async (c) => {
    const { python } = await c.json();
    const spaces = app.use<Workspaces>("workspaces");
    const w = spaces.get(c.params.workspace);
    const dir = spaces.dir(w.id);
    if (python !== undefined && (typeof python !== "string" || !existsSync(python)))
      throw new Fail(404, "That Python is no longer there.");
    spaces.save({ ...w, python });
    app.emit("packages", { workspace: w.id, paths: [dir] });
    return { ok: true };
  });
}
