// Python: the recorder runs inside the program's own interpreter (record.py) and writes a line of JSON for each step.
import { spawn } from "node:child_process";
import { closeSync, mkdirSync, openSync, readFileSync, realpathSync, unlinkSync } from "node:fs";
import { dirname, join } from "node:path";
import type { Readable, Writable } from "node:stream";
import { cache } from "../../config.ts";

const recorder = join(import.meta.dirname, "record.py");
let count = 0;

/** Starts a program under the recorder. What it records comes through `data`, as text. */
export function recordPython(o: {
  python: string;
  dir: string;
  path: string;
  args?: string[];
  stdin?: string;
  limit?: number;
  env?: Record<string, string>;
  cwd?: string;
  /** One test of pytest's instead of the program itself. */ test?: { folder: string; id: string };
}) {
  const root = realpathSync(o.dir) + "/";
  const program = join(root, o.path);
  const at = join(cache, "trace");
  const name = join(at, `out-${process.pid}-${++count}`);
  mkdirSync(at, { recursive: true });
  // Its output goes to files, which the recorder reads back between two steps: so it is known which line printed what.
  const files = [name + ".1", name + ".2"].map((f) => {
    const fd = openSync(f, "w+");
    unlinkSync(f);
    return fd;
  });
  const env = { ...process.env, PYTHONDONTWRITEBYTECODE: "1", PYTHONUTF8: "1", ...o.env };
  const what = o.test ? ["--test", program, o.test.folder, o.test.id] : [program, ...(o.args ?? [])];
  const p = spawn(o.python, ["-u", recorder, root, String(o.limit ?? 20_000), ...what], {
    cwd: o.cwd ?? dirname(program),
    stdio: ["pipe", files[0], files[1], "pipe", "pipe"],
    detached: true,
    env,
  });
  files.forEach((fd) => closeSync(fd));
  p.stdin!.on("error", () => {});
  p.stdin!.end(o.stdin ?? "");
  const data = p.stdio[3] as Readable;
  const control = p.stdio[4] as Writable;
  control.on("error", () => {});
  return {
    process: p,
    data,
    more: () => control.write("m"),
    stop: () => {
      try {
        process.kill(-p.pid!, "SIGKILL");
      } catch {
        /* it has ended */
      }
    },
  };
}

/** Cuts what arrives into whole lines. */
export function* lines(state: { rest: string }, chunk: string) {
  const at = chunk.lastIndexOf("\n");
  if (at < 0) return void (state.rest += chunk);
  yield state.rest + chunk.slice(0, at + 1);
  state.rest = chunk.slice(at + 1);
}

/** The program's files that take part, as they are now. */
export const textOf = (dir: string, paths: string[]) =>
  Object.fromEntries(
    paths.flatMap((p) => {
      try {
        return [[p, readFileSync(join(dir, p), "utf8")]];
      } catch {
        return [];
      }
    }),
  );
