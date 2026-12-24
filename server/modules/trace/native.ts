// C, C++ and Rust: build with debug information, read it, and run the program under the recorder.
import { execFile, spawn, type ChildProcess } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readdirSync, readFileSync, realpathSync, renameSync, rmSync, statSync, utimesSync, writeFileSync } from "node:fs";
import { basename, dirname, extname, join, relative } from "node:path";
import { describe } from "../../../shared/trace/dwarf.ts";
import type { Program } from "../../../shared/trace/program.ts";
import { cache, root } from "../../config.ts";

const run = (file: string, args: string[], o: { cwd?: string; signal?: AbortSignal } = {}) => new Promise<{ code: number; log: string }>((done) => execFile(file, args, { ...o, maxBuffer: 16 << 20, env: { ...process.env, LC_ALL: "C.UTF-8" } }, (e: any, out, err) => done({ code: e ? (typeof e.code === "number" ? e.code : -1) : 0, log: e?.code === "ENOENT" ? `${file} is not installed on this machine.` : out + err })));
const hash = (...parts: (string | Buffer)[]) => { const h = createHash("sha256"); for (const p of parts) h.update(p).update("\0"); return h.digest("hex").slice(0, 20); };
/** A failure the reader can act on. `log` is what the compiler said. */
export class TraceError extends Error { log?: string; constructor(message: string, log?: string) { super(message); this.log = log; } }

let tools: Promise<{ recorder: string; shim: string }> | undefined;
/** The recorder is C, built here the first time, for exactly this processor. */
export const recorderTools = () => (tools ??= (async () => {
  if (process.arch !== "x64" || process.platform !== "linux") throw new TraceError("The time machine records compiled programs on x86-64 Linux only.");
  const from = join(root, "native"), files = ["recorder.c", "x86_64.h", "shim.c", "log.h"], dir = join(cache, "trace", "tools-" + hash(...files.map((f) => readFileSync(join(from, f))))), recorder = join(dir, "recorder"), shim = join(dir, "shim.so");
  if (!existsSync(recorder) || !existsSync(shim)) {
    mkdirSync(dir, { recursive: true }); const mine = "." + process.pid;
    for (const [out, args] of [[recorder, ["-O2", "-march=native", join(from, "recorder.c")]], [shim, ["-O2", "-fno-builtin", "-fPIC", "-shared", join(from, "shim.c")]]] as const) { const r = await run("gcc", ["-std=gnu17", "-Wall", "-Wextra", ...args, "-o", out + mine]); if (r.code) throw new TraceError("The recorder could not be built.", r.log); renameSync(out + mine, out); }
  }
  return { recorder, shim };
})().catch((e) => { tools = undefined; throw e; }));

const kinds: Record<string, "c" | "cpp" | "rust" | "zig"> = { ".c": "c", ".cc": "cpp", ".cpp": "cpp", ".cxx": "cpp", ".C": "cpp", ".rs": "rust", ".zig": "zig" };
export const isNative = (path: string) => extname(path) in kinds;
/** Options that make sense while recording: no optimization, no sanitizers, and debug information always. */
const keep = (flags: string) => (flags.match(/(?:[^\s"']+|"[^"]*"|'[^']*')+/g) || []).map((f) => f.replace(/["']/g, "")).filter((f) => !/^-(O|g|f(sanitize|lto|omit-frame|profile)|s$|flto)/.test(f));
const main = /^[^\S\n]*(?:(?:extern|static|int|void|auto|signed)\s+)*main\s*\(/m;

/** The other files of the folder that belong with this one: everything that has no `main` of its own. */
function companions(dir: string, path: string, kind: "c" | "cpp") {
  const folder = join(dir, dirname(path)), own = basename(path); if (!main.test(readFileSync(join(dir, path), "utf8"))) return [];
  const others = readdirSync(folder).filter((f) => f !== own && (kinds[extname(f)] === kind || (kind === "cpp" && kinds[extname(f)] === "c"))); if (!others.length) return [];
  // Only the ones this program can reach, through the headers it includes.
  const names = new Set<string>(), look = (f: string) => { let s; try { s = readFileSync(f, "utf8"); } catch { return; } for (const m of s.matchAll(/^\s*#\s*include\s*"([^"]+)"/gm)) { const h = join(dirname(f), m[1]); if (!names.has(h)) { names.add(h); look(h); } } }; look(join(dir, path));
  const stems = new Set([...names].map((h) => basename(h, extname(h)))), wanted = others.filter((f) => stems.has(basename(f, extname(f))) || [...names].some((h) => basename(h) === f)); for (const f of wanted) look(join(folder, f));
  const all = new Set([...names].map((h) => basename(h, extname(h)))); return others.filter((f) => all.has(basename(f, extname(f))) && ![...names].some((h) => basename(h) === f) && !main.test(readFileSync(join(folder, f), "utf8")));
}

/** Builds the program for recording, unless exactly this one was built before. */
export async function buildNative(dir: string, path: string, options: Record<string, any> = {}, signal?: AbortSignal): Promise<string> {
  const kind = kinds[extname(path)], source = join(dir, path), flags = keep(String(options.flags || "")); let command: string, args: string[], inputs = [source];
  if (kind === "rust") { command = "rustc"; args = ["--edition", String(options.std || "2024").replace(/\D/g, "") || "2024", "-g", "-C", "opt-level=0", "-C", "force-frame-pointers=yes", source]; }
  else if (kind === "zig") { command = "zig"; args = ["build-exe", "-ODebug", "-lc", source]; }
  else {
    const more = companions(dir, path, kind); inputs = [source, ...more.map((f) => join(dir, dirname(path), f))]; command = kind === "c" ? "gcc" : "g++";
    args = [`-std=${options.std || (kind === "c" ? "c17" : "c++23")}`, "-g", "-O0", "-fno-omit-frame-pointer", ...inputs, ...flags, "-lm", "-pthread"];
  }
  const near = readdirSync(join(dir, dirname(path))).filter((f) => /\.(h|hh|hpp|hxx|inc|c|cc|cpp|rs|zig)$/.test(f)).map((f) => join(dir, dirname(path), f)), key = hash(command, ...args, ...near.flatMap((f) => [f, readFileSync(f)])), builds = join(cache, "trace", "builds"), exe = join(builds, key, basename(path, extname(path)));
  if (existsSync(exe)) { utimesSync(join(builds, key), new Date(), new Date()); return exe; }
  mkdirSync(join(builds, key), { recursive: true }); const fresh = exe + "." + process.pid, r = await run(command, kind === "zig" ? [...args, "-femit-bin=" + fresh] : [...args, "-o", fresh], { cwd: dir, signal });
  if (r.code) { rmSync(join(builds, key), { recursive: true, force: true }); throw new TraceError(r.log.includes("is not installed") ? r.log : "It does not compile yet.", r.log.replaceAll(dir + "/", "")); }
  renameSync(fresh, exe);
  // Keep the latest builds, and any that may still be running.
  for (const old of readdirSync(builds).map((f) => ({ f, at: statSync(join(builds, f), { throwIfNoEntry: false })?.mtimeMs ?? 0 })).sort((a, b) => b.at - a.at).slice(40)) if (Date.now() - old.at > 3600_000) rmSync(join(builds, old.f), { recursive: true, force: true });
  return exe;
}

const described = new Map<string, { program: Program; plan: string }>();
/** Reads the debug information and starts the recorder. Its output comes through `data`, in whole records. */
export async function recordNative(o: { exe: string; dir: string; cwd?: string; args?: string[]; stdin?: string; limit?: number; env?: Record<string, string> }) {
  const { recorder, shim } = await recorderTools(), home = realpathSync(o.dir), own = (p: string) => { const r = relative(home, p); return r && !r.startsWith("..") ? r : null; }, key = o.exe + home + (o.limit ?? "");
  let d = described.get(key); if (!d) { try { d = describe(readFileSync(o.exe), own, o.limit); } catch (e: any) { throw new TraceError(e.message); } described.set(key, d); if (described.size > 20) described.delete(described.keys().next().value!); writeFileSync(o.exe + ".plan", d.plan); }
  const p: ChildProcess = spawn(recorder, [o.exe + ".plan", shim, o.exe, ...(o.args || [])], { cwd: o.cwd || o.dir, stdio: ["pipe", "pipe", "pipe", "pipe"], detached: true, env: { ...process.env, ...o.env } });
  p.stdin!.on("error", () => {}); p.stdin!.end(o.stdin || ""); let problem = ""; p.stderr!.on("data", (b) => (problem = (problem + b).slice(-2000)));
  const control = p.stdio[3] as import("node:stream").Writable; control.on("error", () => {});
  return { program: d.program, process: p, more: () => control.write("m"), stop: () => { try { process.kill(-p.pid!, "SIGKILL"); } catch {} }, problem: () => problem.trim() };
}
/** Splits what the recorder writes into its records: a length, then that many bytes. */
export function* packets(state: { rest: Buffer }, chunk: Buffer) { let b = state.rest.length ? Buffer.concat([state.rest, chunk]) : chunk; while (b.length >= 4) { const n = b.readUInt32LE(0); if (b.length < 4 + n) break; yield b.subarray(4, 4 + n); b = b.subarray(4 + n); } state.rest = b; }
