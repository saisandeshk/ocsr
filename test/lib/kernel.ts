// Runs a small program under strace the way the desk does, without a desk, and gives back what strace wrote.
import { spawn } from "node:child_process";
import { copyFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { scratch } from "./scratch.ts";
// The server reads where its cache is when it is loaded, so that has to be settled first.
process.env.OCSR_CACHE = process.env.OCSR_TEST_CACHE || join(homedir(), ".cache/ocsr-work/cache");
process.env.OCSR_HOME ||= scratch("ocsr-kernel-home");
const { pipe, strace, watched } = await import("../../server/modules/kernel/strace.ts");
const { tool } = await import("../../server/modules/run/guard.ts");

export const found = await strace();
/** Why the tests that need a program to be watched cannot run here. */
export const skip =
  typeof found === "string" &&
  (found === "missing" ? "strace is not here" : "this machine lets no program watch another");

/** Builds one of the programs in test/kernel, in a folder of its own. */
export async function build(name: string) {
  const dir = scratch("ocsr-kernel");
  copyFileSync(join(import.meta.dirname, "../kernel", name + ".c"), join(dir, name + ".c"));
  const r = await tool("gcc", ["-std=gnu17", "-g", "-O0", "-pthread", "-o", name, name + ".c"], { cwd: dir });
  if (r.code) throw new Error(r.err);
  return { dir, exe: join(dir, name) };
}
/** `most`: after so long it is ended, in milliseconds. */
export async function raw(command: string[], cwd: string, input = "", most = 10_000) {
  if (typeof found === "string") throw new Error(found);
  let text = "";
  const name = `test-${process.pid}-${Math.random().toString(36).slice(2, 8)}`;
  const p = await pipe(name, (d) => (text += d.toString("latin1")));
  const env = process.env as Record<string, string>;
  const how = watched(found, p.path, command[0], command.slice(1), env);
  const began = performance.now();
  let out = "";
  const code = await new Promise<number | null>((done) => {
    const c = spawn(how.file, how.args, {
      cwd,
      env: { ...env, ...how.env },
      stdio: ["pipe", "pipe", "pipe"],
      detached: true,
    });
    const late = setTimeout(() => process.kill(-c.pid!, "SIGKILL"), most);
    c.stdout.on("data", (d) => (out += d));
    c.stderr.on("data", (d) => (out += d));
    c.stdin.end(input);
    c.on("close", (n) => {
      clearTimeout(late);
      done(n);
    });
  });
  const ms = performance.now() - began;
  await p.end();
  return { text, out, code, ms };
}
