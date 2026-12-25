// Compilers, language servers and debuggers, fetched the first time something needs them. Nothing for the owner to install.
//
//   const { path, version } = await app.use<Tools>("tools").ensure("clangd");
//   const python = await app.use<Tools>("tools").python(folder);
//
// A copy the machine already has is used when it is recent enough. Otherwise the pinned one (pins.ts) goes to
// ~/.cache/ocsr/tools/<name>/<version>, whole or not at all. Windows hear about it through the "tool" event.
import { spawn, type ChildProcess } from "node:child_process";
import { createHash } from "node:crypto";
import {
  accessSync,
  chmodSync,
  constants,
  createReadStream,
  createWriteStream,
  existsSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  renameSync,
  rmSync,
  statSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import { homedir } from "node:os";
import { dirname, join, sep } from "node:path";
import { Readable, Transform } from "node:stream";
import { pipeline } from "node:stream/promises";
import { setTimeout as sleep } from "node:timers/promises";
import { createGunzip, inflateRawSync } from "node:zlib";
import type { App } from "./app.ts";
import { cache, home } from "./config.ts";
import { Fail, inside } from "./http.ts";
import { pins as pinned, python as wanted, type Arch, type Pack, type Tool } from "./pins.ts";
import { ran } from "./ran.ts";
import { bins } from "./libs.ts";

/** `path` is the program to run. For servers written in JavaScript it is the script to give to Node; for debugpy, the folder for PYTHONPATH. */
export type Found = { path: string; version: string };
export type ToolEvent = {
  name: string;
  what: string;
  phase: "downloading" | "installing" | "ready" | "failed";
  loaded: number;
  total: number;
  message?: string;
};

// A service starts with a short PATH. These are where people's own tools usually are.
export const searchPath = [
  ...new Set([
    ...(process.env.PATH || "/usr/bin:/bin").split(":"),
    join(homedir(), ".local/bin"),
    join(homedir(), ".cargo/bin"),
    join(homedir(), "go/bin"),
    "/usr/local/go/bin",
    "/usr/local/bin",
    ...bins,
  ]),
].filter(Boolean);
export function which(cmd: string) {
  for (const d of searchPath) {
    const p = join(d, cmd);
    try {
      accessSync(p, constants.X_OK);
      if (statSync(p).isFile()) return p;
    } catch {
      /* not here */
    }
  }
  return null;
}
const spaces = join(home, "workspaces") + sep;
/** The environment a Python program lives in: the one in its folder, or in a folder above it, up to its workspace. One that came with
 *  somebody's files is a program of theirs, and counts only when the reader has run something there. */
export function venv(dir: string) {
  if (dir.startsWith(spaces) && !ran(join(spaces, dir.slice(spaces.length).split(sep)[0]))) return;
  for (let d = dir; ; d = dirname(d)) {
    const p = [".venv", "venv"].map((v) => join(d, v, "bin/python")).find((p) => existsSync(p));
    if (p || !dirname(d).startsWith(join(home, "workspaces") + sep)) return p;
  }
}
const numbers = (v: string) => (/\d+(\.\d+)*/.exec(v)?.[0] || "0").split(".").map(Number);
export function compare(a: string, b: string) {
  const x = numbers(a);
  const y = numbers(b);
  for (let i = 0; i < Math.max(x.length, y.length); i++)
    if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) - (y[i] || 0);
  return 0;
}
const megabytes = (n: number) => `${Math.max(1, Math.round(n / 1e6))} MB`;

export class Tools {
  private dir: string;
  private emit: (e: ToolEvent) => void;
  private pins: Record<string, Tool>;
  private own: boolean;
  private arch = process.arch as Arch;
  private ready = new Map<string, Found>();
  private going = new Map<string, Promise<Found>>();
  private children = new Set<ChildProcess>();
  private stop = new AbortController();
  private py?: Promise<string>;
  private best?: string;
  /** What is happening now, for a window that opens in the middle of it. */
  busy = new Map<string, ToolEvent>();

  constructor(o: { dir?: string; emit?: (e: ToolEvent) => void; pins?: Record<string, Tool>; own?: boolean } = {}) {
    this.dir = o.dir || join(cache, "tools");
    this.emit = o.emit || (() => {});
    this.pins = o.pins || pinned;
    this.own = o.own ?? true;
  }

  /** Has it without waiting: installed before, or found on this machine by an earlier `ensure`. */
  has(name: string) {
    const f = this.ready.get(name);
    return !!(f && existsSync(f.path)) || existsSync(this.at(name));
  }
  /** The folders of the programs it has fetched, for a shell. They come after the machine's own, which win. */
  get bins() {
    const all = Object.keys(this.pins).map((n) => this.at(n));
    return [...new Set(all.filter((p) => existsSync(p) && statSync(p).isFile()).map((p) => dirname(p)))];
  }
  private at(name: string) {
    const t = this.pins[name];
    return join(this.dir, name, t.version, t.bin);
  }

  async ensure(name: string): Promise<Found> {
    const t = this.pins[name];
    if (!t) throw new Fail(404, `ocsr has no tool called ${name}.`);
    const known = this.ready.get(name);
    if (known && existsSync(known.path)) return known;
    let p = this.going.get(name);
    if (!p) {
      p = this.find(name, t)
        .then((f) => {
          this.ready.set(name, f);
          return f;
        })
        .finally(() => this.going.delete(name));
      this.going.set(name, p);
    }
    return p;
  }
  private async find(name: string, t: Tool): Promise<Found> {
    for (const n of t.needs || []) await this.ensure(n);
    const here = { path: this.at(name), version: t.version };
    if (existsSync(here.path)) return here;
    const mine = this.own && t.own && which(t.own.cmd);
    if (mine) {
      const v = await this.run(mine, t.own!.args || ["--version"], { ms: 8000 }).then(
        (s) => numbers(s).join("."),
        () => "",
      );
      if (v && compare(v, t.own!.from) >= 0 && (!t.own!.below || compare(v, t.own!.below) < 0))
        return { path: mine, version: v };
    }
    try {
      await this.install(name, t);
    } catch (e: any) {
      const message = this.explain(t, e);
      this.tell({ name, what: t.what, phase: "failed", loaded: 0, total: 0, message });
      throw new Fail(503, message);
    }
    this.tell({ name, what: t.what, phase: "ready", loaded: 0, total: 0 });
    return here;
  }
  private tell(e: ToolEvent) {
    if (e.phase === "ready" || e.phase === "failed") this.busy.delete(e.name);
    else this.busy.set(e.name, e);
    this.emit(e);
  }
  private explain(t: Tool, e: any) {
    const what = t.what[0].toUpperCase() + t.what.slice(1);
    const code = e?.cause?.code || e?.code || "";
    if (e instanceof Fail) return `${what} could not be installed. ${e.message}`;
    if (code === "ENOSPC")
      return `${what} could not be installed: the disk is full. It needs about ${megabytes(t.size * 4)}.`;
    if (
      [
        "ENOTFOUND",
        "EAI_AGAIN",
        "ENETUNREACH",
        "ECONNREFUSED",
        "ECONNRESET",
        "ETIMEDOUT",
        "EHOSTUNREACH",
        "UND_ERR_CONNECT_TIMEOUT",
        "UND_ERR_SOCKET",
      ].includes(code) ||
      e?.name === "AbortError" ||
      e?.message === "terminated"
    )
      return `${what} could not be downloaded: this machine cannot reach the internet. What has arrived is kept, and it continues the next time it is needed.`;
    return `${what} could not be installed: ${String(e?.message || e).split("\n")[0]}`;
  }

  private async install(name: string, t: Tool) {
    const home = join(this.dir, name);
    const final = join(home, t.version);
    const fresh = join(home, `.new-${process.pid}`);
    const parts = join(home, ".parts");
    mkdirSync(parts, { recursive: true });
    await this.alone(join(home, ".lock"), async () => {
      if (existsSync(join(final, t.bin))) return; // another ocsr finished it while we waited
      rmSync(fresh, { recursive: true, force: true });
      mkdirSync(fresh, { recursive: true });
      try {
        const packs = t.packs(this.arch);
        const sizes = new Map<Pack, { got: number; of: number }>();
        let told = 0;
        const progress = () => {
          if (Date.now() - told < 150) return;
          told = Date.now();
          const all = [...sizes.values()];
          const loaded = all.reduce((n, s) => n + s.got, 0);
          const known = all.reduce((n, s) => n + s.of, 0);
          this.tell({
            name,
            what: t.what,
            phase: "downloading",
            loaded,
            total: packs.length === 1 && known ? known : Math.max(t.size, known),
          });
        };
        if (packs.length) progress();
        // Eight at a time is plenty for the servers that come as many small packages.
        const queue = packs.map((p, i) => ({ p, file: join(parts, `${t.version}-${i}`) }));
        await Promise.all(
          Array.from({ length: 8 }, async () => {
            for (let q; (q = queue.shift());) {
              const { p, file } = q;
              await this.download(p, file, (got, of) => {
                sizes.set(p, { got, of });
                progress();
              });
              await this.unpack(p, file, p.into ? join(fresh, p.into) : fresh, t);
              rmSync(file, { force: true });
            }
          }),
        );
        this.tell({ name, what: t.what, phase: "installing", loaded: 0, total: 0 });
        await this.finish(name, t, fresh);
        if (t.bin && !existsSync(join(fresh, t.bin))) throw new Error("the download did not contain it.");
        rmSync(final, { recursive: true, force: true });
        renameSync(fresh, final);
      } finally {
        rmSync(fresh, { recursive: true, force: true });
      }
      for (const old of readdirSync(home))
        if (old !== t.version && !old.startsWith(".")) rmSync(join(home, old), { recursive: true, force: true });
      rmSync(parts, { recursive: true, force: true });
    });
  }
  /** One at a time, even when two copies of ocsr share a cache. A lock left by a process that is gone is taken over. */
  private async alone(lock: string, work: () => Promise<void>) {
    for (;;) {
      try {
        writeFileSync(lock, String(process.pid), { flag: "wx" });
        break;
      } catch (e: any) {
        if (e.code !== "EEXIST") throw e;
      }
      let alive = false;
      try {
        const pid = Number(readFileSync(lock, "utf8"));
        alive = pid !== process.pid && process.kill(pid, 0);
      } catch (e: any) {
        alive = e.code === "EPERM";
      }
      if (alive) await sleep(250, undefined, { signal: this.stop.signal });
      else rmSync(lock, { force: true });
    }
    try {
      await work();
    } finally {
      rmSync(lock, { force: true });
    }
  }

  private async download(p: Pack, file: string, tick: (got: number, of: number) => void) {
    for (let tries = 0, spoiled = false; ; tries++)
      try {
        let have = existsSync(file) ? statSync(file).size : 0;
        const quiet = new AbortController();
        let alarm = setTimeout(() => quiet.abort(), 30_000);
        try {
          const r = await fetch(p.url, {
            headers: have ? { Range: `bytes=${have}-` } : {},
            signal: AbortSignal.any([this.stop.signal, quiet.signal]),
          });
          if (r.status !== 416) {
            // 416: nothing is left to ask for
            if (!r.ok)
              throw Object.assign(new Error(`${new URL(p.url).hostname} answered ${r.status}.`), {
                final: r.status < 500 && r.status !== 429,
              });
            if (r.status !== 206) have = 0;
            const of = have + Number(r.headers.get("content-length") || 0);
            tick(have, of);
            await pipeline(
              Readable.fromWeb(r.body as any),
              new Transform({
                transform(d, _, next) {
                  clearTimeout(alarm);
                  alarm = setTimeout(() => quiet.abort(), 30_000);
                  have += d.length;
                  tick(have, of);
                  next(null, d);
                },
              }),
              createWriteStream(file, { flags: have ? "a" : "w" }),
            );
          }
        } finally {
          clearTimeout(alarm);
        }
        const hex = /^[0-9a-f]{64}$/.test(p.sum);
        const h = createHash(hex ? "sha256" : "sha512");
        for await (const d of createReadStream(file)) h.update(d);
        if (h.digest(hex ? "hex" : "base64") === p.sum) return;
        rmSync(file, { force: true });
        if (spoiled)
          throw Object.assign(new Error("what arrived is not what was published. Nothing was installed."), {
            final: true,
          });
        spoiled = true;
      } catch (e: any) {
        if (e.final || e.code === "ENOSPC" || this.stop.signal.aborted || tries >= 4) throw e;
        await sleep(400 * 2 ** tries, undefined, { signal: this.stop.signal });
      }
  }

  private async unpack(p: Pack, file: string, to: string, t: Tool) {
    mkdirSync(to, { recursive: true });
    if (p.as === "zip") unzip(file, to);
    else if (p.as === "tgz" || p.as === "txz") {
      if (p.as === "txz" && !which("xz"))
        throw new Fail(503, "This machine needs xz to unpack it: sudo apt install xz-utils");
      await this.run("tar", [
        "-x",
        p.as === "tgz" ? "-z" : "-J",
        "-f",
        file,
        "-C",
        to,
        "--no-same-owner",
        `--strip-components=${p.strip || 0}`,
      ]);
    } else {
      const out = join(to, t.bin);
      mkdirSync(dirname(out), { recursive: true });
      await pipeline([
        createReadStream(file),
        ...(p.as === "gz" ? [createGunzip()] : []),
        createWriteStream(out),
      ] as any);
      chmodSync(out, 0o755);
    }
  }
  /** What is left to do for the two tools that are not simply unpacked. */
  private async finish(name: string, t: Tool, dir: string) {
    if (name === "gopls") {
      const go = await this.ensure("go");
      const work = join(this.dir, "gopls", ".build");
      try {
        await this.run(go.path, ["install", `golang.org/x/tools/gopls@v${t.version}`], {
          env: { GOBIN: dir, GOPATH: work, GOCACHE: join(work, "cache"), GOFLAGS: "-modcacherw", GOTOOLCHAIN: "local" },
          cwd: dir,
        });
      } finally {
        rmSync(work, { recursive: true, force: true });
      }
    }
    if (name === "rust") {
      const init = join(dir, "rustup-init");
      renameSync(join(dir, t.bin), init);
      chmodSync(init, 0o755);
      await this.run(
        init,
        [
          "-y",
          "--no-modify-path",
          "--profile",
          "minimal",
          "-c",
          "rust-src",
          "-c",
          "rustfmt",
          "-c",
          "clippy",
          "--default-toolchain",
          t.version,
        ],
        {
          env: { RUSTUP_HOME: join(dir, "rustup"), CARGO_HOME: join(dir, "cargo"), RUSTUP_INIT_SKIP_PATH_CHECK: "yes" },
        },
      );
      // The toolchain's own programs, not rustup's stand-ins: those need to know where rustup lives.
      rmSync(join(dir, "cargo"), { recursive: true, force: true });
      mkdirSync(join(dir, "cargo"));
      const [tc] = readdirSync(join(dir, "rustup/toolchains"));
      symlinkSync(`../rustup/toolchains/${tc}/bin`, join(dir, "cargo/bin"));
      rmSync(init);
    }
  }

  /** Rust's own library as source, for the compiler this machine has, so that its insides can be read. */
  async rustSource(): Promise<string> {
    const rustc = await this.ensure("rust");
    const sysroot = (await this.run(rustc.path, ["--print", "sysroot"])).trim();
    const own = join(sysroot, "lib/rustlib/src/rust/library");
    if (existsSync(own)) return own;
    const url = `https://static.rust-lang.org/dist/rust-src-${rustc.version}.tar.gz`;
    const name = "rust-src";
    this.pins[name] ??= {
      version: rustc.version,
      what: "the source of Rust's library",
      bin: "lib/rustlib/src/rust/library",
      size: 9_500_000,
      packs: () => [],
    };
    // Its checksum is published beside it; it cannot be pinned here because the version is the machine's.
    if (!existsSync(this.at(name))) {
      const sum = (
        await fetch(url + ".sha256", { signal: this.stop.signal }).then((r) => (r.ok ? r.text() : ""))
      ).slice(0, 64);
      if (!sum) throw new Fail(503, "Rust does not publish the source of this compiler version.");
      this.pins[name] = { ...this.pins[name], packs: () => [{ url, sum, as: "tgz", strip: 2 }] };
    }
    return (await this.ensure(name)).path;
  }

  /** Whether `python` answers at once. The first time it may have packages to fetch. */
  get settled() {
    return !!this.best;
  }
  /** What can run Python this moment: the folder's own environment, ours if it is finished, or the system's. */
  quickPython(dir?: string) {
    return (
      (dir && venv(dir)) ||
      this.best ||
      (existsSync(join(this.env, ".ready")) ? join(this.env, "bin/python") : which("python3"))
    );
  }
  private get env() {
    return join(this.dir, "python", wanted.version);
  }
  /** The Python to run programs with: the folder's own environment, the system's when it has numpy and friends, or one we make. */
  async python(dir?: string): Promise<string> {
    const local = dir && venv(dir);
    if (local) return local;
    this.py ??= this.choosePython();
    try {
      return (this.best = await this.py);
    } catch (e) {
      this.py = undefined;
      const plain = which("python3");
      if (plain) return plain;
      throw e;
    }
  }
  private async choosePython() {
    const system = this.own ? which("python3") : null;
    const env = this.env;
    const python = join(env, "bin/python");
    const tell = (phase: ToolEvent["phase"], message?: string) =>
      this.tell({ name: "python", what: "Python with numpy, pandas and friends", phase, loaded: 0, total: 0, message });
    const missing: string[] | null =
      system &&
      (await this.run(
        system,
        [
          "-c",
          `import sys, json, importlib.util as u; print(json.dumps([m for m in ${JSON.stringify(wanted.imports)} if not u.find_spec(m)] if sys.version_info >= (3, 10) else None))`,
        ],
        { ms: 20_000 },
      ).then(JSON.parse, () => null));
    if (missing && !missing.length) return system!;
    if (existsSync(join(env, ".ready"))) return python;
    try {
      const uv = (await this.ensure("uv")).path;
      const vars = {
        UV_CACHE_DIR: join(cache, "uv"),
        UV_PYTHON_INSTALL_DIR: join(this.dir, "python", ".base"),
        UV_NO_CONFIG: "1",
      };
      tell("installing");
      mkdirSync(dirname(env), { recursive: true });
      await this.alone(join(dirname(env), ".lock"), async () => {
        if (existsSync(join(env, ".ready"))) return;
        rmSync(env, { recursive: true, force: true });
        // The system's numpy stays in use when it is there; only what is missing is added, beside it and not into it.
        if (missing && !missing.includes("numpy")) {
          await this.run(uv, ["venv", "--seed", "--system-site-packages", "--python", system!, env], { env: vars });
          await this.run(python, [
            "-m",
            "pip",
            "install",
            "--quiet",
            ...wanted.packages.filter((_, i) => missing.includes(wanted.imports[i])),
          ]);
        } else {
          await this.run(uv, ["venv", "--seed", "--managed-python", "--python", wanted.version, env], { env: vars });
          await this.run(
            uv,
            ["pip", "install", "--python", python, "--exclude-newer", wanted.before, ...wanted.packages],
            { env: vars },
          );
        }
        writeFileSync(join(env, ".ready"), "");
      });
      tell("ready");
      return python;
    } catch (e) {
      tell("failed", "Python's packages could not be installed. Programs that do not need numpy still run.");
      throw e;
    }
  }

  /** Runs a helper program to its end and gives back what it printed. */
  run(
    cmd: string,
    args: string[],
    o: {
      env?: Record<string, string>;
      cwd?: string;
      ms?: number;
      /** Everything it said, also when it fails: not its output alone, and not its last line. */ all?: boolean;
    } = {},
  ) {
    return new Promise<string>((done, fail) => {
      const p = spawn(cmd, args, {
        cwd: o.cwd,
        env: { ...process.env, PATH: searchPath.join(":"), ...o.env },
        detached: true,
        stdio: ["ignore", "pipe", "pipe"],
      });
      let out = "";
      let err = "";
      p.stdout.setEncoding("utf8");
      p.stderr.setEncoding("utf8");
      this.children.add(p);
      const late = o.ms ? setTimeout(() => this.kill(p), o.ms) : undefined;
      p.stdout.on("data", (d) => (out += d));
      p.stderr.on("data", (d) => (err = (err + d).slice(o.all ? -200_000 : -4000)));
      p.on("error", fail);
      p.on("close", (code) => {
        clearTimeout(late);
        this.children.delete(p);
        if (code === 0) done(o.all ? out + err : out);
        else fail(new Error((o.all ? err : err.trim().split("\n").pop()) || `${cmd} stopped with ${code}.`));
      });
    });
  }
  private kill(p: ChildProcess) {
    try {
      process.kill(-p.pid!, "SIGKILL");
    } catch {
      /* already gone */
    }
  }
  close() {
    this.stop.abort();
    for (const p of this.children) this.kill(p);
  }
}

/** Enough of the zip format for the archives we fetch: no encryption, no archives over 4 GB. */
function unzip(file: string, to: string) {
  const b = readFileSync(file);
  let end = b.length - 22;
  while (end >= 0 && b.readUInt32LE(end) !== 0x06054b50) end--;
  if (end < 0) throw new Error("the archive is damaged.");
  for (let i = 0, at = b.readUInt32LE(end + 16), n = b.readUInt16LE(end + 10); i < n; i++) {
    const how = b.readUInt16LE(at + 10);
    const packed = b.readUInt32LE(at + 20);
    const names = b.readUInt16LE(at + 28);
    const mode = b.readUInt32LE(at + 38) >>> 16;
    const local = b.readUInt32LE(at + 42);
    const name = b.toString("utf8", at + 46, at + 46 + names);
    const out = inside(to, name);
    at += 46 + names + b.readUInt16LE(at + 30) + b.readUInt16LE(at + 32);
    if (name.endsWith("/")) {
      mkdirSync(out, { recursive: true });
      continue;
    }
    const from = local + 30 + b.readUInt16LE(local + 26) + b.readUInt16LE(local + 28);
    const data = b.subarray(from, from + packed);
    mkdirSync(dirname(out), { recursive: true });
    writeFileSync(out, how === 8 ? inflateRawSync(data) : data, { mode: mode & 0o111 ? 0o755 : 0o644 });
  }
}

export default function (app: App) {
  const tools = new Tools({ emit: (e) => app.emit("tool", e) });
  app.offer("tools", tools);
  app.onClose(() => tools.close());
  // The first file someone opens should not wait for a download. What C and Python need comes right after the first start,
  // everything else when it is first needed.
  if (app.config.fetch !== "later" && process.env.OCSR_FETCH !== "later" && !existsSync(join(cache, "tools")))
    setTimeout(async () => {
      for (const name of ["clangd", "basedpyright", "ruff", "debugpy"]) await tools.ensure(name).catch(() => {});
      await tools.python().catch(() => {});
    }, 3000).unref();
  app.route("GET", "/api/tools", () => [...tools.busy.values()]);
}
