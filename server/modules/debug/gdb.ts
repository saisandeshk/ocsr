// C, C++, Rust, Zig and assembly, through gdb's debug adapter and the requests desk_gdb.py adds to it.
import { spawn, type ChildProcess } from "node:child_process";
import { join } from "node:path";
import type { Go, Memory, Point, PointState, Value, View } from "../../../shared/debug.ts";
import { Fail } from "../../http.ts";
import { tool, which } from "./build.ts";
import { Dap } from "./dap.ts";
import type { Engine, Hooks, Look, Seen, Spot, Start } from "./engine.ts";

let checked: Promise<string> | undefined;
/** gdb speaks the debug adapter protocol since version 14. */
const gdb = () =>
  (checked ??= (async () => {
    const path = which("gdb");
    const version = path ? +(/ (\d+)\.\d+/.exec((await tool(path, ["--version"], "/")).out)?.[1] ?? 0) : 0;
    if (version < 14) {
      checked = undefined;
      throw new Fail(
        400,
        path
          ? `The debugger needs gdb 14 or newer, and this machine has gdb ${version}.`
          : "The debugger needs gdb. Install it with: sudo apt install gdb",
      );
    }
    return path!;
  })());

export class Gdb implements Engine {
  can = {
    data: true,
    jump: true,
    memory: true,
    registers: true,
    signals: true,
    commands: true,
    exceptions: [] as { name: string; label: string }[],
  };
  private p?: ChildProcess;
  private dap!: Dap;
  private hooks: Hooks;
  private process?: number;
  private over = false;
  private dir = "";
  constructor(hooks: Hooks, lang: string) {
    this.hooks = hooks;
    this.can.exceptions =
      lang === "rust"
        ? [{ name: "panic", label: "When it panics" }]
        : lang === "cpp"
          ? [
              { name: "throw", label: "When an exception is thrown" },
              { name: "catch", label: "When an exception is caught" },
            ]
          : [];
  }

  async start(o: Start) {
    const path = await gdb();
    const { built } = o;
    const input = o.stdin ? ` < '${o.stdin.replaceAll("'", "'\\''")}'` : "";
    this.dir = o.dir;
    const pretty = built.pretty ? ["-iex", `add-auto-load-safe-path ${built.pretty}`, "-d", built.pretty] : [];
    this.p = spawn(
      path,
      ["-nx", "-q", "-i=dap", ...pretty, "-x", join(import.meta.dirname, "desk_gdb.py"), built.program],
      {
        cwd: built.cwd,
        env: {
          ...process.env,
          SHELL: "/bin/sh",
          LC_ALL: "C.UTF-8",
          OCSR_DEBUG: o.env.OCSR_DEBUG,
          ...(built.pretty ? { PYTHONPATH: built.pretty } : {}),
        },
        stdio: ["pipe", "pipe", "ignore"],
        detached: true,
      },
    );
    this.dap = new Dap(this.p.stdout!, this.p.stdin!);
    let gone = false;
    this.p.on("error", () => {});
    this.p.on("exit", () => {
      gone = true;
      this.dap.close("The debugger ended.");
      if (!this.over) {
        this.over = true;
        this.hooks.log("gdb ended unexpectedly.", "bad");
        this.hooks.ended({ code: null });
      }
    });
    this.dap
      .on("desk.stopped", (b) => this.stopped(b))
      .on("desk.ended", (b) => {
        if (this.over) return;
        this.over = true;
        this.hooks.ended(b);
      })
      .on("desk.log", (b) => this.hooks.log(b.text, "log", b.id))
      .on("output", (b) => this.said(String(b.output)));
    await this.dap.request("initialize", { linesStartAt1: true, columnsStartAt1: true });
    this.hooks.points(await this.points(o.points, {}));
    if (o.library) await this.library(true);
    if (gone) return;
    await this.dap.request("desk.run", {
      args: built.args + input,
      cwd: built.cwd,
      env: o.env,
      tty: o.screen.open().path,
      first: o.first,
      mine: o.dir,
      files: built.files,
    });
    this.process = (await this.dap.request("desk.pid").catch(() => ({ pid: 0 }))).pid || undefined;
  }
  // gdb talks a lot. These are the lines a reader would want to know about.
  private said(text: string) {
    const fork = /\[Detaching after v?fork from (?:child|parent) process (\d+)/.exec(text);
    const exec = /process \d+ is executing new program: (\S+)/.exec(text);
    const slow = /Watchpoint \d+: .*|Could not insert hardware watchpoint \d+/.exec(text);
    if (fork)
      this.hooks.log(`The program started process ${fork[1]}. It runs on its own; the debugger stays here.`, "note");
    if (exec) this.hooks.log(`The program became ${exec[1]}.`, "note");
    if (slow && !/^Hardware/.test(slow[0]))
      this.hooks.log(
        slow[0].startsWith("Could") ? "The processor can watch only a few places at a time. Remove one first." : "",
        "bad",
      );
  }
  private stopped(b: any) {
    const at = { thread: b.thread as number, points: b.points as string[] | undefined };
    if (b.caught) this.hooks.stopped({ kind: "exception", ...at, name: b.exception, message: b.message });
    else if (/watchpoint-trigger|watchpoint-scope/.test(b.reason))
      this.hooks.stopped({ kind: "data", ...at, old: b.old, new: b.new, gone: b.reason === "watchpoint-scope" });
    else if (b.reason === "signal-received")
      this.hooks.stopped(
        b.signal === "SIGINT"
          ? { kind: "pause", ...at }
          : { kind: "signal", ...at, signal: b.signal, address: b.address },
      );
    else if (b.reason === "breakpoint-hit") this.hooks.stopped({ kind: b.points?.length ? "point" : "start", ...at });
    else this.hooks.stopped({ kind: "step", ...at });
  }
  async points(list: Point[], at: Spot): Promise<PointState[]> {
    const on = list.filter((p) => !p.off);
    const signals = on.filter((p) => p.kind === "signal");
    await this.dap.request("desk.signals", { stop: signals.map((p) => p.name) });
    const all = on
      .filter((p) => p.kind !== "signal")
      .map((p) =>
        p.kind === "exception" && p.name === "panic"
          ? { id: p.id, kind: "panic" }
          : { ...p, ...(p.path ? { path: join(this.dir, p.path) } : {}) },
      );
    return [
      ...(await this.dap.request("desk.breakpoints", { list: all, ...at })).list.map((s: any) => ({
        id: s.id,
        ok: s.ok,
        line: s.line,
        hits: s.hits,
        why: s.why,
      })),
      ...signals.map((p) => ({ id: p.id, ok: true })),
    ];
  }
  go(how: Go, thread?: number, instruction = false) {
    return this.dap.request("desk.go", { how, thread, instruction });
  }
  pause() {
    return this.dap.request("desk.pause");
  }
  look(q: Look): Promise<Seen> {
    return this.dap.request("desk.look", q);
  }
  hover(expr: string, at: Spot, views: Record<string, View>): Promise<Value> {
    return this.dap.request("desk.hover", { expr, views, ...at });
  }
  set(id: string, value: string, at: Spot) {
    return this.dap.request("desk.set", { id, value, ...at });
  }
  console(text: string, at: Spot, views: Record<string, View>) {
    return this.dap.request("desk.console", { text, id: "console", views, ...at });
  }
  jump(path: string, line: number, at: Spot) {
    return this.dap.request("desk.jump", { path: join(this.dir, path), line, ...at });
  }
  memory(at: string, offset: number, count: number, spot: Spot): Promise<Memory> {
    return this.dap.request("desk.memory", { at, offset, count, ...spot });
  }
  library(on: boolean) {
    return this.dap.request("desk.library", { on });
  }
  pid() {
    return this.process;
  }
  end() {
    this.over = true;
    if (this.p?.pid)
      try {
        process.kill(-this.p.pid, "SIGKILL");
      } catch {
        /* already gone */
      }
  }
}
