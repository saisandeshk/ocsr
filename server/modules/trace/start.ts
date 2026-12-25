// Starts a recorder the way Run starts a program: under the guard, in the same surroundings. Nothing the program starts
// outlives the recording, whatever session it moves to, and it cannot take all the memory.
import { spawn, type StdioOptions } from "node:child_process";
import { constants } from "node:os";
import { launch } from "../run/guard.ts";
import { size } from "../run/tty.ts";

/** How a recording ended. `why`: in words, when it was ended from outside. */
export type End = { code: number | null; signal: string | null; why?: string };
const names = Object.fromEntries(Object.entries(constants.signals).map(([name, n]) => [n, name]));

export async function start(
  file: string,
  args: string[],
  o: { dir: string; cwd: string; stdin?: string; env?: Record<string, string>; stdio: StdioOptions },
) {
  const l = await launch(file, args, { stdin: o.stdin ?? "", dir: o.dir, env: o.env });
  const p = spawn(l.file, l.args, { cwd: o.cwd, stdio: o.stdio, detached: true, env: l.env });
  const ended = new Promise<End>((done) =>
    p.on("close", (code, signal) => {
      const r = l.report();
      if (r?.why === "memory")
        done({ code: null, signal: null, why: `Stopped: it held ${size(r.peakKb * 1024)} of memory` });
      else if (r) done({ code: r.signal ? null : r.code, signal: names[r.signal] ?? null });
      else done({ code, signal });
    }),
  );
  return {
    process: p,
    ended,
    /** The guard answers a hang-up by ending everything at once. Without one there is only the program's group. */
    stop: () => {
      try {
        process.kill(-p.pid!, l.file === "/bin/sh" ? "SIGKILL" : "SIGHUP");
      } catch {
        /* it has ended */
      }
    },
  };
}
