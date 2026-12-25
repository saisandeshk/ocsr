// C, C++, Rust and Zig: read the debug information of a program and run it under the recorder.
import { execFile, spawn, type ChildProcess } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, realpathSync, renameSync, writeFileSync } from "node:fs";
import { join, relative } from "node:path";
import { describe } from "../../../shared/trace/dwarf.ts";
import type { Program } from "../../../shared/trace/program.ts";
import { cache, root } from "../../config.ts";

const run = (file: string, args: string[], o: { cwd?: string; signal?: AbortSignal } = {}) =>
  new Promise<{ code: number; log: string }>((done) =>
    execFile(
      file,
      args,
      { ...o, maxBuffer: 16 << 20, env: { ...process.env, LC_ALL: "C.UTF-8" } },
      (e: any, out, err) =>
        done({
          code: e ? (typeof e.code === "number" ? e.code : -1) : 0,
          log: e?.code === "ENOENT" ? `${file} is not installed on this machine.` : out + err,
        }),
    ),
  );
const hash = (...parts: (string | Buffer)[]) => {
  const h = createHash("sha256");
  for (const p of parts) h.update(p).update("\0");
  return h.digest("hex").slice(0, 20);
};
/** A failure the reader can act on. `log` is what the compiler said. */
export class TraceError extends Error {
  log?: string;
  constructor(message: string, log?: string) {
    super(message);
    this.log = log;
  }
}

let tools: Promise<{ recorder: string; shim: string }> | undefined;
/** The recorder is C, built here the first time, for exactly this processor. */
export const recorderTools = () =>
  (tools ??= (async () => {
    if (process.arch !== "x64" || process.platform !== "linux")
      throw new TraceError("The time machine records compiled programs on x86-64 Linux only.");
    const from = join(root, "native");
    const files = ["recorder.c", "x86_64.h", "shim.c", "library.h", "log.h"];
    const dir = join(cache, "trace", "tools-" + hash(...files.map((f) => readFileSync(join(from, f)))));
    const recorder = join(dir, "recorder");
    const shim = join(dir, "shim.so");
    if (!existsSync(recorder) || !existsSync(shim)) {
      mkdirSync(dir, { recursive: true });
      const mine = "." + process.pid;
      for (const [out, args] of [
        [recorder, ["-O2", "-march=native", join(from, "recorder.c")]],
        [shim, ["-O2", "-fno-builtin", "-fPIC", "-shared", join(from, "shim.c")]],
      ] as const) {
        const r = await run("gcc", ["-std=gnu17", "-Wall", "-Wextra", ...args, "-o", out + mine]);
        if (r.code) throw new TraceError("The recorder could not be built.", r.log);
        renameSync(out + mine, out);
      }
    }
    return { recorder, shim };
  })().catch((e) => {
    tools = undefined;
    throw e;
  }));

/** The flags a program is built with to be recorded. Optimised code has no place for many a variable, and none for some of
 *  its lines. The sanitizers that watch its memory have a heap of their own and room between the variables, so neither would
 *  look the way it is. Zig's own backend describes programs in a dialect of its own. */
export const flagsFor = (lang: string, flags = "") =>
  flags
    .split(/\s+/)
    .map((f) => {
      const all = /^-fsanitize=(.*)$/.exec(f)?.[1].split(",");
      const kept = all?.filter((x) => !/address|thread|leak|memory|pointer/.test(x));
      return all ? (kept!.length ? "-fsanitize=" + kept : "") : /^-(O.*|s|static)$/.test(f) ? "" : f;
    })
    .concat(lang === "zig" ? "-fllvm" : [])
    .filter(Boolean)
    .join(" ");

const described = new Map<string, { program: Program; plan: string }>();
/** Reads the debug information and starts the recorder. Its output comes through `data`, in whole records. */
export async function recordNative(o: {
  exe: string;
  dir: string;
  cwd?: string;
  args?: string[];
  stdin?: string;
  limit?: number;
  env?: Record<string, string>;
}) {
  const { recorder, shim } = await recorderTools();
  const home = realpathSync(o.dir);
  const own = (p: string) => {
    const r = relative(home, p);
    return r && !r.startsWith("..") ? r : null;
  };
  const key = o.exe + home + (o.limit ?? "");
  let d = described.get(key);
  if (!d) {
    try {
      d = describe(readFileSync(o.exe), own, o.limit);
    } catch (e: any) {
      throw new TraceError(e.message);
    }
    described.set(key, d);
    if (described.size > 20) described.delete(described.keys().next().value!);
    writeFileSync(o.exe + ".plan", d.plan);
  }
  const p: ChildProcess = spawn(recorder, [o.exe + ".plan", shim, o.exe, ...(o.args || [])], {
    cwd: o.cwd || o.dir,
    stdio: ["pipe", "pipe", "pipe", "pipe"],
    detached: true,
    env: { ...process.env, ...o.env },
  });
  p.stdin!.on("error", () => {});
  p.stdin!.end(o.stdin || "");
  let problem = "";
  p.stderr!.on("data", (b) => (problem = (problem + b).slice(-2000)));
  const control = p.stdio[3] as import("node:stream").Writable;
  control.on("error", () => {});
  return {
    program: d.program,
    process: p,
    more: () => control.write("m"),
    stop: () => {
      try {
        process.kill(-p.pid!, "SIGKILL");
      } catch {}
    },
    problem: () => problem.trim(),
  };
}
/** Splits what the recorder writes into its records: a length, then that many bytes. */
export function* packets(state: { rest: Buffer }, chunk: Buffer) {
  let b = state.rest.length ? Buffer.concat([state.rest, chunk]) : chunk;
  while (b.length >= 4) {
    const n = b.readUInt32LE(0);
    if (b.length < 4 + n) break;
    yield b.subarray(4, 4 + n);
    b = b.subarray(4 + n);
  }
  state.rest = b;
}
