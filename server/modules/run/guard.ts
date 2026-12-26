// Starting a program under guard.c, and reading what it reports.
import { spawn, type ChildProcess } from "node:child_process";
import { createHash, randomUUID } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, renameSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { freemem, homedir } from "node:os";
import { basename, delimiter, dirname, join } from "node:path";
import { cache } from "../../config.ts";
import { bins } from "../../libs.ts";

/** What guard.c wrote. `why`: "" it ended by itself, "stopped" we asked, "memory" it took too much, "start" it could not be started. */
export type Report = {
  code: number;
  signal: number;
  why: "" | "stopped" | "memory" | "start";
  errno: number;
  ms: number;
  cpuMs: number;
  peakKb: number;
  sicode: number;
  addr: string;
  where?: Where;
};
/** What where.py saw: the frames of a program that stands at its crash. */
export type Where = {
  frames: {
    name: string;
    file: string | null;
    line: number;
    depth: number;
    values: { name: string; arg: boolean; text: string; null?: boolean; later?: boolean }[];
  }[];
  depth: number;
  more?: boolean;
  sp: number;
  stackEnd: number | null;
  /** The instruction it stands at. */ insn?: string;
  thread?: boolean;
  divisor?: { expr: string; value: string };
  nulls?: string[];
  outside?: { expr: string; name: string; index: number; length: number }[];
};

// A service starts with a bare PATH. These are where people's own tools live.
const extra = [".cargo/bin", ".local/bin", "go/bin", ".zig", ".local/share/mise/shims"]
  .map((d) => join(homedir(), d))
  .concat("/usr/local/bin", "/usr/local/go/bin", "/usr/bin", "/bin", "/snap/bin", bins);
export const PATH = [...new Set([...(process.env.PATH || "").split(delimiter), ...extra])]
  .filter(Boolean)
  .join(delimiter);
const found = new Map<string, string>();
/** Where a command is, or "". */
export function which(name: string) {
  const old = found.get(name);
  if (old && existsSync(old)) return old;
  const p =
    PATH.split(delimiter)
      .map((d) => join(d, name))
      .find((f) => existsSync(f)) || "";
  if (p) found.set(name, p);
  return p;
}

const CRASH =
  /internal compiler error|terminated program (?:cc1\w*|as|collect2|ld)|PLEASE (?:submit|ATTACH) .*bug report|compiler unexpectedly panicked/i;
/** Starts a compiler. When it is the compiler that falls over, and not the program that is wrong, it gets a second try: there may
 *  have been no memory for a moment, and what is wrong with a compiler is seldom wrong twice. */
export async function steady<R extends { code: number | null; late?: boolean }>(
  name: string,
  start: () => Promise<R>,
  said: (r: R) => string,
  signal?: AbortSignal,
): Promise<R> {
  const r = await start();
  const fell = r.code === null || r.code < 0 || (r.code !== 0 && CRASH.test(said(r)));
  if (!fell || r.late || signal?.aborted) return r;
  console.error(`${name} crashed and is started once more. It said:\n${said(r).slice(0, 2000)}`);
  return start();
}

export type Out = { code: number; out: string; err: string; ms: number };
type How = { cwd?: string; env?: Record<string, string>; input?: string; signal?: AbortSignal; limit?: number };
/** Runs a tool to its end. Killed with its children when `signal` fires. */
export const tool = (file: string, args: string[], o: How = {}) =>
  steady(
    basename(file),
    () => once(file, args, o),
    (r) => r.err,
    o.signal,
  );
function once(file: string, args: string[], o: How): Promise<Out> {
  return new Promise((done, fail) => {
    const t = performance.now();
    const p = spawn(file, args, {
      cwd: o.cwd,
      env: { ...process.env, PATH, ...o.env },
      detached: true,
      stdio: [o.input === undefined ? "ignore" : "pipe", "pipe", "pipe"],
    });
    const parts: [Buffer[], Buffer[]] = [[], []];
    let size = 0;
    const stop = () => {
      try {
        process.kill(-p.pid!, "SIGKILL");
      } catch {}
    };
    [p.stdout!, p.stderr!].forEach((s, i) =>
      s.on("data", (b: Buffer) => {
        size += b.length;
        if (size <= (o.limit ?? 32 << 20)) parts[i].push(b);
        else stop();
      }),
    );
    if (o.signal?.aborted) stop();
    o.signal?.addEventListener("abort", stop);
    p.on("error", fail);
    if (o.input !== undefined) {
      p.stdin!.on("error", () => {});
      p.stdin!.end(o.input);
    }
    p.on("close", (code) => {
      o.signal?.removeEventListener("abort", stop);
      if (o.signal?.aborted) return fail(new DOMException("", "AbortError"));
      done({
        code: code ?? -1,
        out: Buffer.concat(parts[0]).toString(),
        err: Buffer.concat(parts[1]).toString(),
        ms: performance.now() - t,
      });
    });
  });
}

let ready: Promise<string> | undefined;
let made = "";
/** The compiled guard, or "" on a machine without a C compiler, where programs run without it. */
export const guard = () =>
  (ready ??= (async () => {
    const source = join(import.meta.dirname, "guard.c");
    const text = readFileSync(source);
    const dir = join(cache, "run");
    const exe = join(dir, "guard-" + createHash("sha1").update(text).digest("hex").slice(0, 10));
    if (existsSync(exe)) return (made = exe);
    const gcc = which("gcc") || which("cc") || which("clang");
    if (!gcc) return "";
    mkdirSync(dir, { recursive: true });
    const part = `${exe}.${process.pid}`;
    const r = await tool(gcc, ["-O2", "-o", part, source]);
    if (r.code) {
      console.error("The run guard did not compile:\n" + r.err);
      return "";
    }
    renameSync(part, exe);
    return (made = exe);
  })());
/** The command line of something that starts the reader's programs by itself, a debugger or a test runner: they cannot fork without
 *  end, or signal the desk and everybody else. */
export const held = (file: string, args: string[]): [string, string[]] =>
  made ? [made, ["-k", file, ...args]] : [file, args];
/** Why the guard stops a program with SIGSYS. */
/** The threads of PyTorch and numpy wait for each other by turning in circles. On a machine that has other work the one that is waited
 *  for gets no turn then: a network that trains in two seconds took forty beside twelve busy programs, and six when they sleep. On a
 *  quiet machine sleeping is no slower. */
export const CALM = { OMP_WAIT_POLICY: process.env.OMP_WAIT_POLICY || "PASSIVE" };
export const EVERYBODY =
  "It was about to signal every process you have on this machine, this desk and all that runs here (`kill` with -1). -1 is also what `fork` returns when it fails.";

export type Launch = { file: string; args: string[]; report: () => Report | null; env: Record<string, string> };
const word = (text: string) => {
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
};
/** The command line that runs `file` under the guard. `watch`: stay at a crash and look at it. */
export async function launch(
  file: string,
  args: string[],
  o: {
    stdin?: string;
    /** What the program is told it is called. */ name?: string;
    fixed?: boolean;
    watch?: boolean;
    env?: Record<string, string>;
    /** Nothing from the desk's own environment. */ clean?: boolean;
    /** A program or script of a lesson: the environment it was recorded in, so that its stack begins where it did then. */ exact?: string;
    dir: string;
  },
): Promise<Launch> {
  const g = await guard();
  const base = join(cache, "run", randomUUID().slice(0, 12));
  const report = base + ".json";
  const where = base + ".where.json";
  const input = base + ".in";
  mkdirSync(join(cache, "run"), { recursive: true });
  if (o.stdin !== undefined) writeFileSync(input, o.stdin);
  const env: Record<string, string> = {
    ...(o.clean ? {} : (process.env as Record<string, string>)),
    PATH,
    OCSR_WHERE: where,
    OCSR_DIR: o.dir,
    ...o.env,
  };
  for (const k of ["OCSR_HOME", "OCSR_CACHE", "OCSR_PORT", "TMUX", "TMUX_PANE", "STY", "NODE_OPTIONS"]) delete env[k];
  const alias = o.exact ? join("/tmp", `ocs-run-${randomUUID().slice(0, 8)}`) : "";
  if (alias)
    try {
      symlinkSync(o.exact!, alias);
    } catch {}
  const tidy = () => {
    for (const f of [report, where, input, ...(alias ? [alias] : [])]) rmSync(f, { force: true });
  };
  if (!g)
    return {
      file: "/bin/sh",
      args: ["-c", o.stdin === undefined ? 'exec "$@"' : 'exec "$@" < "$OCSR_IN"', "sh", file, ...args],
      env: { ...env, OCSR_IN: input },
      report: () => {
        tidy();
        return null;
      },
    };
  return {
    file: g,
    args: [
      "-o",
      report,
      "-m",
      String(room()),
      ...(o.name ? ["-n", o.name] : []),
      ...(alias ? ["-l", alias] : []),
      ...(o.fixed ? ["-s"] : []),
      ...(o.stdin === undefined ? [] : ["-i", input]),
      ...(o.watch && which("gdb") ? ["-w", join(import.meta.dirname, "where.py")] : []),
      file,
      ...args,
    ],
    env,
    report: () => {
      const r = existsSync(report) ? (word(readFileSync(report, "utf8")) as Report | null) : null;
      if (r && existsSync(where)) r.where = word(readFileSync(where, "utf8")) ?? undefined;
      tidy();
      return r;
    },
  };
}
/** The most that a program may take, in kilobytes: room for everything but the machine itself. Without it a list that grows without end
 *  takes all there is, and the system then ends whatever it likes: the desk, and what else its owner has running for days. */
export const room = () => Number(process.env.OCSR_ROOM) || Math.max(512 << 10, Math.round((available() * 0.6) / 1024));
/** What is free: on the machine, and of what the desk may take of it, where it is a service or in a container. */
function available() {
  let free: number;
  try {
    free = Number(/MemAvailable:\s+(\d+)/.exec(readFileSync("/proc/meminfo", "utf8"))![1]) * 1024;
  } catch {
    return freemem();
  }
  try {
    for (let at = /^0::(.*)$/m.exec(readFileSync("/proc/self/cgroup", "utf8"))![1]; ; at = dirname(at)) {
      const read = (f: string) => readFileSync(join("/sys/fs/cgroup", at, f), "utf8");
      const most = existsSync(join("/sys/fs/cgroup", at, "memory.max")) ? Number(read("memory.max")) : NaN; // or "max"
      if (most > 0) {
        // What it keeps of files counts as well, and is given back when somebody needs it.
        const files = [...read("memory.stat").matchAll(/^(?:in)?active_file (\d+)$/gm)];
        free = Math.min(free, most - Number(read("memory.current")) + files.reduce((n, m) => n + Number(m[1]), 0));
      }
      if (at === "/" || at === ".") break;
    }
  } catch {} // no such groups here
  return free;
}

/** The same without a terminal, for tests and checks: standard output and standard error apart, or `joined` in one pipe, in the order they were written. */
export function pipes(
  l: Launch,
  cwd: string,
  o: { out: (b: Buffer) => void; err: (b: Buffer) => void; exit: (code: number) => void; joined?: boolean },
): ChildProcess {
  const p = spawn(
    ...((o.joined ? ["/bin/sh", ["-c", 'exec "$@" 2>&1', "sh", l.file, ...l.args]] : [l.file, l.args]) as [
      string,
      string[],
    ]),
    { cwd, env: l.env, detached: true, stdio: ["ignore", "pipe", "pipe"] },
  );
  p.stdout!.on("data", o.out);
  p.stderr!.on("data", o.err);
  p.on("error", () => o.exit(127));
  p.on("close", (c) => o.exit(c ?? -1));
  return p;
}

/** Splits a line of arguments the way a shell does: quotes and backslashes, nothing else. */
export function words(line = ""): string[] {
  const out: string[] = [];
  let w = "";
  let any = false;
  let q = "";
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (q) {
      if (c === q) q = "";
      else if (c === "\\" && q === '"' && /["\\$`]/.test(line[i + 1] || "")) w += line[++i];
      else w += c;
    } else if (c === "'" || c === '"') {
      q = c;
      any = true;
    } else if (c === "\\" && i + 1 < line.length) {
      w += line[++i];
      any = true;
    } else if (/\s/.test(c)) {
      if (any || w) out.push(w);
      w = "";
      any = false;
    } else w += c;
  }
  if (any || w) out.push(w);
  return out;
}
