// Python: the recorder runs inside the program's own interpreter (record.py) and writes a line of JSON for each step.
import { closeSync, fstatSync, mkdirSync, openSync, readFileSync, readSync, realpathSync, unlinkSync } from "node:fs";
import { dirname, join } from "node:path";
import type { Readable, Writable } from "node:stream";
import { cache } from "../../config.ts";
import { start } from "./start.ts";

const recorder = join(import.meta.dirname, "record.py");
let count = 0;

/** Starts a program under the recorder. What it records comes through `data`, as text. */
export async function recordPython(o: {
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
  // Its output goes to the end of a file, which the recorder reads back between two steps: so it is known which line
  // printed what. Both streams go to the same one, so the order is right too.
  const files = ["a+", "a+", "r"].map((how) => openSync(name, how));
  const [, , reader] = files;
  unlinkSync(name);
  const what = o.test ? ["--test", program, o.test.folder, o.test.id] : [program, ...(o.args ?? [])];
  const { process: p, ...r } = await start(o.python, ["-u", recorder, root, String(o.limit ?? 20_000), ...what], {
    dir: o.dir,
    cwd: o.cwd ?? dirname(program),
    stdin: o.stdin,
    env: { PYTHONDONTWRITEBYTECODE: "1", PYTHONUTF8: "1", ...o.env },
    stdio: ["ignore", files[0], files[1], "pipe", "pipe", reader],
  }).finally(() => files.slice(0, 2).forEach((fd) => closeSync(fd)));
  const data = p.stdio[3] as Readable;
  const control = p.stdio[4] as Writable;
  control.on("error", () => {});
  return {
    process: p,
    ...r,
    data,
    more: () => control.write("m"),
    /** What it printed on its way to a sudden end. The recorder reads with the same place in the file, so this goes on there. */
    rest: () => {
      const text = Buffer.alloc(Math.min(fstatSync(reader).size, 1 << 20));
      const n = readSync(reader, text, 0, text.length, null);
      closeSync(reader);
      return n ? JSON.stringify(["o", 1, text.toString("utf8", 0, n)]) + "\n" : "";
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
