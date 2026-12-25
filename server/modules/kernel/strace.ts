// strace: whether this machine has it and lets it watch, how it is started, and the pipe its notes come through. A pipe and not a
// file, because a program that asks the kernel for ever would fill the disk; this way it waits until its notes are read.
import { createHash } from "node:crypto";
import { closeSync, constants, existsSync, mkdirSync, openSync, readFileSync, renameSync, rmSync } from "node:fs";
import { Socket } from "node:net";
import { join } from "node:path";
import { cache } from "../../config.ts";
import { tool, which } from "../run/guard.ts";

/** What stands in the way: no strace here, or a system that lets no program watch another. */
export type Bar = "missing" | "forbidden";
/** `names`: it can tell a program what it is called. `ends`: it can take the program with it when it is killed. `nameless`: what
 *  nameless.c became, or "". */
export type Strace = { path: string; names: boolean; ends: boolean; nameless: string };
let known: Promise<Strace> | undefined;
export async function strace(): Promise<Strace | Bar> {
  const path = which("strace");
  if (!path) return "missing";
  known ??= (async () => {
    const [help, tried, nameless] = await Promise.all([
      tool(path, ["-h"]),
      tool(path, ["-f", "-o", "/dev/null", which("true") || "/bin/true"]),
      compiled(),
    ]);
    if (tried.code) throw new Error(tried.err);
    const can = (option: string) => help.out.includes(option);
    return { path, names: can("--argv0"), ends: can("--kill-on-exit"), nameless };
  })();
  try {
    return await known;
  } catch {
    known = undefined; // it may be allowed the next time
    return "forbidden";
  }
}
/** nameless.c, built once. Without a compiler strace is slower, and says the same. */
async function compiled() {
  const source = join(import.meta.dirname, "nameless.c");
  const dir = join(cache, "run");
  const made = join(dir, `nameless-${createHash("sha1").update(readFileSync(source)).digest("hex").slice(0, 10)}.so`);
  if (existsSync(made)) return made;
  const gcc = which("gcc") || which("cc") || which("clang");
  if (!gcc) return "";
  mkdirSync(dir, { recursive: true });
  const part = `${made}.${process.pid}`;
  const r = await tool(gcc, ["-O2", "-shared", "-fPIC", "-o", part, source]);
  if (r.code) {
    console.error("What makes strace quick did not compile:\n" + r.err);
    return "";
  }
  renameSync(part, made);
  return made;
}

/** The command that runs a program and writes to `to` every call with its time, how long it took, what its descriptors stand for,
 *  and the functions that led to it. `env` is what the program is to have. What comes back changes that for strace, and strace
 *  gives the program its own again. */
export function watched(
  s: Strace,
  to: string,
  file: string,
  args: string[],
  env: Record<string, string>,
  name?: string,
) {
  const change: Record<string, string> = {
    ...(s.nameless ? { LD_PRELOAD: s.nameless } : {}),
    // With an address for symbols, strace would ask there for every library it meets.
    DEBUGINFOD_URLS: "",
  };
  return {
    file: s.path,
    args: [
      ...["-f", "-k", "-yy", "-T", "-ttt", "-a1", "-s", "256", "-o", to],
      ...Object.keys(change).flatMap((k) => ["-E", env[k] === undefined ? k : `${k}=${env[k]}`]),
      ...(s.ends ? ["--kill-on-exit"] : []),
      ...(name && s.names ? ["--argv0", name] : []),
      file,
      ...args,
    ],
    env: change,
  };
}

/** A pipe with a name, for strace to write to. `end` once the program is gone: resolves when the last of it was heard. */
export async function pipe(name: string, hear: (d: Buffer) => void) {
  const dir = join(cache, "run");
  mkdirSync(dir, { recursive: true });
  const path = join(dir, name + ".calls");
  const made = await tool("mkfifo", ["-m", "600", path]);
  if (made.code) throw new Error(made.err);
  const from = new Socket({ fd: openSync(path, constants.O_RDONLY | constants.O_NONBLOCK), writable: false });
  // Without a writer the pipe would count as finished before strace has opened it.
  const held = openSync(path, constants.O_WRONLY | constants.O_NONBLOCK);
  const over = new Promise<void>((done) => from.once("close", () => done()));
  from.on("data", hear);
  from.on("error", () => {});
  return {
    path,
    async end() {
      closeSync(held);
      rmSync(path, { force: true });
      await over;
    },
  };
}
