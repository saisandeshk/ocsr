// Which Python runs a program: the folder's own environment if it has one; else the first of the desk's, and the courses',
// that has everything the program imports. What is missing can be added to an environment of the desk's own.
import { execFile } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { basename, delimiter, dirname, join, relative, sep } from "node:path";
import type { App } from "./app.ts";
import { cache } from "./config.ts";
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
/** What a program imports, first names only. */
export const imports = (text: string) => [
  ...new Set(
    [...text.matchAll(/^[ \t]*(?:from[ \t]+(\w+)[\w.]*[ \t]+import\b|import[ \t]+([\w., \t]+))/gm)]
      .flatMap((m) => (m[1] ? [m[1]] : m[2].split(",").map((s) => s.trim().split(/[\s.]/)[0])))
      .filter(Boolean),
  ),
];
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
  /** `dir`: the folder of the program, whose own modules count as present, as do those of the folders above it up to `top`.
   *  `now`: somebody waits for this program. While the desk's Python is still being fetched, one that does not need its
   *  packages runs with the Python that is here. */
  async pick(dir: string, modules: string[] = [], top = dir, now = false): Promise<Pick> {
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
    const local = venv(dir);
    if (local) return look(local);
    const quick = now && !tools.settled && tools.quickPython();
    if (quick) {
      const it = await look(quick);
      if (!it.missing.length) {
        tools.python().catch(() => {}); // the next one may need them
        return it;
      }
    }
    const base = await tools.python();
    const content = (() => {
      try {
        return this.app.use("content");
      } catch {
        return null;
      }
    })();
    const courses: string[] = content
      ? [...content.courses.keys()]
          .map((c: string) => content.runner(c)?.python)
          .filter((p: string) => p?.startsWith("/"))
      : [];
    const all = [...new Set([...(this.own ? [this.own] : []), base, ...courses])];
    if (!modules.length) return { python: all[0], missing: [], above: [] };
    let best: Pick | undefined;
    for (const python of all) {
      const now = await look(python);
      if (!now.missing.length) return now;
      if (!best || now.missing.length < best.missing.length) best = now;
    }
    return best!;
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
    const local = venv(dir);
    const env = local ? relative(workspace, dirname(dirname(local))) : ".venv";
    if (local && !existsSync(join(dirname(local), "pip"))) return `uv pip install --python ${env} ${names}`;
    return `${local ? "" : `python3 -m venv --system-site-packages ${env} && `}${env}/bin/pip install ${names}`;
  }
  /** Adds packages to the environment of the program's folder, or to the desk's own, which sees everything the usual Python has. */
  add(modules: string[], dir?: string): Promise<void> {
    const names = modules.map((m) => {
      const p = KNOWN[m];
      if (!p) throw new Fail(400, `${m} is not a package the desk knows. If it is one, add it in a terminal.`);
      return p;
    });
    const tell = (o: object) => this.app.emit("python", { modules, ...o });
    const job = this.going
      .catch(() => {})
      .then(async () => {
        const tools = this.app.use<Tools>("tools");
        try {
          tell({ phase: "installing" });
          const uv = (await tools.ensure("uv")).path;
          const vars = { UV_CACHE_DIR: join(cache, "uv"), UV_NO_CONFIG: "1" };
          const local = dir && venv(dir);
          const python = local || (await this.make(uv, vars));
          await tools.run(
            uv,
            ["pip", "install", "--python", python, ...(card() ? [] : ["--torch-backend", "cpu"]), ...names],
            { env: vars },
          );
          tell({ phase: "ready" });
          // The folder's own environment is watched with the folder.
          if (!local) {
            const lib = join(this.env, "lib");
            const paths = readdirSync(lib).flatMap((v) => names.map((n) => join(lib, v, "site-packages", n)));
            this.app.emit("packages", { paths });
          }
        } catch (e: any) {
          tell({ phase: "failed", message: e.message });
          throw new Fail(502, `${names.join(" and ")} could not be installed. ${e.message}`);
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
    await all.add(modules, dirname(inside(dir, String(path))));
    return { ok: true };
  });
}
