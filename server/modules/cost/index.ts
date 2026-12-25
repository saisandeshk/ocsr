// Runs a program so that every line of it is counted: under valgrind when it was compiled, with Python's own monitoring when it is
// Python. It starts and ends like any run (server/modules/run); here is what stands between it and its counter, and the result.
import { randomUUID } from "node:crypto";
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join, relative, resolve } from "node:path";
import { none, plain, plus, type Cost, type Sum } from "../../../shared/cost.ts";
import type { RunOptions } from "../../../shared/types.ts";
import type { App } from "../../app.ts";
import { cache } from "../../config.ts";
import { Fail } from "../../http.ts";
import type { Libs } from "../../libs.ts";
import { keepNewest } from "../../newest.ts";
import { which } from "../run/guard.ts";
import { place, read as counted } from "./callgrind.ts";
import { behind } from "./spots.ts";

export type Counting = {
  file: string;
  /** With the arguments of the program. */ args: string[];
  /** Reads what was counted, once the program has ended by whatever way. Null when there is nothing. */
  done(): Promise<string | null>;
  /** Why the counter could not do its work, in a sentence. */ trouble(): string;
};
type Program = {
  /** The compiled program, or Python with what it is given. */ file: string;
  args: string[];
  /** How many of these are for Python itself. */ own: number;
  lang: string;
  path: string;
  cwd: string;
  dir: string;
  options: RunOptions;
};
/** The cache of a textbook. Small programs with little data show there what large ones show on a real machine. */
const BOOK = ["--I1=32768,8,64", "--D1=32768,8,64", "--LL=1048576,16,64"];

export class Counter {
  private app: App;
  readonly folder = join(cache, "run", "cost");
  constructor(app: App) {
    this.app = app;
  }
  private file = (id: string) => join(this.folder, `${id}.json`);
  /** A program as it is to be started for counting. `say`: something has to be fetched first. */
  async wrap(p: Program, say: (text: string) => void): Promise<Counting> {
    mkdirSync(this.folder, { recursive: true });
    const id = randomUUID().slice(0, 12);
    const [raw, log] = [join(this.folder, `${id}.out`), join(this.folder, `${id}.log`)];
    const python = p.lang === "python";
    const own = (file: string) => {
      const at = resolve(p.cwd, file);
      const path = relative(p.dir, at);
      return path.startsWith("..") || path.startsWith("/") || !existsSync(at) ? null : path;
    };
    const keep = (c: Omit<Cost, "id" | "path" | "lang">) => {
      writeFileSync(this.file(id), JSON.stringify({ id, path: p.path, lang: p.lang, ...c } satisfies Cost));
      keepNewest(this.folder, 60);
      return id;
    };
    const read = (f: string) => {
      try {
        return readFileSync(f, "utf8");
      } catch {
        return "";
      }
    };
    /** Also what valgrind keeps of a program that has crashed. */
    const tidy = () => {
      for (const f of readdirSync(this.folder))
        if (f.startsWith(id) && !f.endsWith(".json")) rmSync(join(this.folder, f), { force: true });
    };
    const done = async () => {
      const text = read(raw);
      if (!text.trim()) return null; // `trouble` still has to read why
      tidy();
      const made = python ? times(JSON.parse(text), own) : await this.compiled(text, p.file, own);
      if (!made.total[0]) return null;
      // A function is where its name stands. The first line that costs something is a brace, or further down.
      const sources = new Map<string, string[]>();
      for (const f of python ? [] : made.fns)
        if (f.path && f.line) {
          let source = sources.get(f.path);
          if (!source) sources.set(f.path, (source = read(join(p.dir, f.path)).split("\n")));
          f.line = head(source, f.name, f.line);
        }
      return keep({ kind: python ? "times" : "counts", ...(python ? {} : { opt: p.options.opt || "-O0" }), ...made });
    };
    if (python)
      return {
        file: p.file,
        args: [...p.args.slice(0, p.own), join(import.meta.dirname, "lines.py"), raw, p.dir, ...p.args.slice(p.own)],
        done,
        trouble: () => "",
      };
    const valgrind = which("valgrind") || (await this.fetch(say));
    return {
      file: valgrind,
      args: [
        "-q",
        `--log-file=${log}`,
        "--tool=callgrind",
        "--cache-sim=yes",
        "--branch-sim=yes",
        "--dump-instr=yes",
        ...(p.options.count === "book" ? BOOK : []),
        `--callgrind-out-file=${raw}`,
        p.file,
        ...p.args,
      ],
      done,
      trouble: () => {
        const said = read(log);
        tidy();
        return /unhandled instruction|Unrecognised instruction/.test(said)
          ? "valgrind does not know an instruction in this program. It was built for this very processor: count it without -march=native."
          : "";
      },
    };
  }
  /** Each instruction goes to the line that is to blame for it, also where the compiler has put functions into each other. */
  private async compiled(text: string, program: string, own: (file: string) => string | null) {
    const raw = counted(text);
    const at = new Set(raw.cells.filter((c) => c.object === program).map((c) => c.at));
    return place(raw, own, await behind(program, [...at]));
  }
  private async fetch(say: (text: string) => void) {
    const libs = this.app.use<Libs>("libs");
    if (!libs.able) throw new Fail(400, "Counting needs valgrind, which is not on this machine.");
    say("Getting valgrind");
    await libs.add(":valgrind");
    const at = which("valgrind");
    if (!at) throw new Fail(500, "valgrind was fetched, but cannot be found.");
    return at;
  }
  get(id: string): Cost {
    if (!/^[\da-f-]+$/.test(id) || !existsSync(this.file(id))) throw new Fail(404, "This count is no longer here.");
    return JSON.parse(readFileSync(this.file(id), "utf8"));
  }
}

/** The line that names a function: the one its code begins at, or one above it. */
export function head(source: string[], name: string, from: number): number {
  const word = /[\w$~]+$/.exec(plain(name))?.[0];
  if (!word) return from;
  const it = new RegExp(
    `(?<![\\w.>~$])${word.replace(/\$/g, "\\$")}\\s*(?:<[^()]*>\\s*)?\\(|^${word.replace(/\$/g, "\\$")}:`,
  );
  for (let n = from; n > 0 && n > from - 40; n--) {
    const l = source[n - 1] ?? "";
    if (it.test(l) && !/;\s*$/.test(l)) return n;
  }
  return from;
}

type Times = {
  files: Record<string, [number, number, number][]>;
  fns: [name: string, file: string, line: number, calls: number, own: number, all: number][];
  calls: [from: number, to: number, line: number, count: number, time: number][];
};
/** What lines.py has written, in the same form as the counts. */
function times(t: Times, own: (file: string) => string | null): Omit<Cost, "id" | "path" | "lang" | "kind"> {
  const of = (count: number, time: number): Sum => [count, time, 0, 0, 0, 0];
  const total = none();
  const files: Cost["files"] = {};
  for (const [file, lines] of Object.entries(t.files)) {
    const path = own(file);
    if (path === null) continue;
    files[path] = lines.map(([line, count, time]) => {
      const s = of(count, time);
      plus(total, s);
      return [line, s];
    });
  }
  return {
    total,
    outside: none(),
    files,
    fns: t.fns.map(([name, file, line, calls, self, all]) => ({
      name: name === "<module>" ? "the file itself" : name,
      path: own(file) ?? undefined,
      line,
      calls,
      self: of(calls, self),
      all: of(calls, all),
    })),
    calls: t.calls.map(([from, to, line, count, time]) => ({ from, to, line, count, all: of(count, time) })),
  };
}

export default function (app: App) {
  const counter = new Counter(app);
  app.offer("cost", counter);
  app.route("GET", "/api/cost/:id", (c) => counter.get(c.params.id));
}
