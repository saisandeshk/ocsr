// Runs a program so that every line of it is counted: under valgrind when it was compiled, with Python's own monitoring when it is
// Python. It starts and ends like any run (server/modules/run); here is what stands between it and its counter, and the result.
import { randomUUID } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join, relative, resolve } from "node:path";
import { none, plus, type Cost, type Sum } from "../../../shared/cost.ts";
import type { RunOptions } from "../../../shared/types.ts";
import type { App } from "../../app.ts";
import { cache } from "../../config.ts";
import { Fail } from "../../http.ts";
import type { Libs } from "../../libs.ts";
import { keepNewest } from "../../newest.ts";
import { which } from "../run/guard.ts";
import { parse } from "./callgrind.ts";

export type Counting = {
  file: string;
  /** With the arguments of the program. */ args: string[];
  /** Reads what was counted, once the program has ended by whatever way. Null when there is nothing. */
  done(): string | null;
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
    const done = () => {
      const text = read(raw);
      if (!text.trim()) return null;
      const made = python ? times(JSON.parse(text), own) : parse(text, own);
      rmSync(raw, { force: true });
      if (!made.total[0]) return null;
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
        ...(p.options.count === "book" ? BOOK : []),
        `--callgrind-out-file=${raw}`,
        p.file,
        ...p.args,
      ],
      done,
      trouble: () => {
        const said = read(log);
        rmSync(log, { force: true });
        return /unhandled instruction|Unrecognised instruction/.test(said)
          ? "valgrind does not know an instruction in this program. It was built for this very processor: count it without -march=native."
          : "";
      },
    };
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
