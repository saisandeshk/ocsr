// Python, through debugpy. It speaks the standard protocol, so a stop is put together here from its many small answers.
import { spawn, type ChildProcess } from "node:child_process";
import { readFileSync } from "node:fs";
import { basename, join } from "node:path";
import type { Go, Point, PointState, Thread, Value, View } from "../../../shared/debug.ts";
import { Dap } from "./dap.ts";
import { cannot, type Engine, type Hooks, type Look, type Seen, type Spot, type Start } from "./engine.ts";
import type { Tools } from "./session.ts";

const PAGE = 100;
const shell = (s: string) => `'${s.replaceAll("'", "'\\''")}'`;
/** "Order object" says as much as "<__main__.Order object at 0x7f…>". */
const tidy = (s: string) =>
  s
    .replace(/<(?:[\w.]+\.)?(\w+) object at 0x[0-9a-f]+>/g, "$1 object")
    .replace(/<(function|generator object|built-in function|bound method) ([\w.<>]+)[^>]*>/g, "$1 $2");

export class Python implements Engine {
  always = "uncaught";
  can = {
    data: false,
    jump: true,
    memory: false,
    registers: false,
    signals: false,
    commands: false,
    exceptions: [{ name: "raised", label: "When any exception is raised, caught or not" }],
  };
  private p?: ChildProcess;
  private dap!: Dap;
  private hooks: Hooks;
  private tools: Tools;
  private process?: number;
  private over = false;
  private dir = "";
  private code: number | null = null;
  private frames = new Map<string, number>();
  private files = new Set<string>();
  private set_: Point[] = [];
  private ids = new Map<number, string>();
  private lines = new Map<string, string[]>();
  private entry = false;
  constructor(hooks: Hooks, tools: Tools) {
    this.hooks = hooks;
    this.tools = tools;
  }

  async start(o: Start) {
    const {
      python,
      env,
      package: of,
    } = await this.tools.python(o.built.program, o.dir, o.built.module ? [o.built.module] : []);
    const where = await this.tools.debugpy(python);
    this.dir = o.dir;
    this.entry = o.first;
    this.p = spawn(python, ["-m", "debugpy.adapter"], {
      cwd: o.dir,
      env: { ...process.env, PYTHONPATH: where, OCSR_DEBUG: o.env.OCSR_DEBUG },
      stdio: ["pipe", "pipe", "ignore"],
      detached: true,
    });
    const dap = (this.dap = new Dap(this.p.stdout!, this.p.stdin!));
    this.p.on("error", () => {});
    this.p.on("exit", () => {
      dap.close("The debugger ended.");
      this.finish(null);
    });
    // debugpy asks us to start the program, so that it runs in a terminal of its own.
    dap.asked = async (command, a) => {
      if (command !== "runInTerminal") return {};
      const line = o.stdin ? ["sh", "-c", `exec "$@" < ${shell(o.stdin)}`, "sh", ...a.args] : a.args;
      return {
        processId: o.screen.spawn(line, a.cwd || o.dir, {
          ...o.env,
          ...Object.fromEntries(Object.entries(a.env ?? {}).filter(([, v]) => v !== null)),
        } as Record<string, string>).pid,
      };
    };
    dap
      .on("stopped", (b) => void this.stopped(b))
      .on("process", (b) => (this.process = b.systemProcessId))
      .on("exited", (b) => (this.code = b.exitCode))
      .on("terminated", () => this.finish(this.code))
      .on("output", (b) => {
        if (/^(stdout|console|important)$/.test(b.category ?? "console") && b.output?.trim())
          this.hooks.log(String(b.output).replace(/\n$/, ""), "log");
      });
    const ready = new Promise<void>((done) => dap.on("initialized", () => done()));
    await dap.request("initialize", {
      clientID: "ocsr",
      adapterID: "debugpy",
      linesStartAt1: true,
      columnsStartAt1: true,
      pathFormat: "path",
      supportsRunInTerminalRequest: true,
      supportsVariableType: true,
    });
    const launched = dap.request("launch", {
      type: "python",
      request: "launch",
      console: "integratedTerminal",
      ...(o.built.module
        ? { module: o.built.module }
        : of
          ? { module: of + "." + basename(o.built.program, ".py") }
          : { program: o.built.program }),
      args: words(o.built.args),
      cwd: o.built.cwd,
      python: [python, "-X", "frozen_modules=off"],
      justMyCode: !o.library,
      stopOnEntry: o.first,
      showReturnValue: true,
      redirectOutput: false,
      subProcess: false,
      variablePresentation: { special: "hide", function: "hide", class: "hide", protected: "inline" },
      env: {
        PYDEVD_DISABLE_FILE_VALIDATION: "1",
        PYTHONDONTWRITEBYTECODE: "1",
        PYTHONPATH: [join(import.meta.dirname, "python"), env.PYTHONPATH ?? o.env.PYTHONPATH].filter(Boolean).join(":"),
      },
    });
    await Promise.race([ready, launched]);
    await ready;
    this.hooks.points(await this.points(o.points));
    await dap.request("configurationDone");
    await launched;
  }
  private finish(code: number | null) {
    if (this.over) return;
    this.over = true;
    this.hooks.ended(
      code !== null && code < 0 ? { code: null, signal: signals[-code] ?? `signal ${-code}` } : { code },
    );
  }
  private async stopped(b: any) {
    const thread = b.threadId as number;
    const first = this.entry;
    this.entry = false;
    if (first && b.reason !== "exception") return this.hooks.stopped({ kind: "start", thread });
    if (b.reason === "exception") {
      const i = await this.dap.request("exceptionInfo", { threadId: thread }).catch(() => null);
      return this.hooks.stopped({
        kind: "exception",
        thread,
        name: (i?.exceptionId ?? b.description ?? "Exception").split(".").pop(),
        message: i?.description || b.text,
      });
    }
    if (b.reason === "pause") return this.hooks.stopped({ kind: "pause", thread });
    if (b.reason === "goto") return this.hooks.stopped({ kind: "jump", thread });
    if (!/breakpoint/.test(b.reason)) return this.hooks.stopped({ kind: "step", thread });
    const top = (
      await this.dap.request("stackTrace", { threadId: thread, levels: 1 }).catch(() => ({ stackFrames: [] }))
    ).stackFrames[0];
    const hit = (b.hitBreakpointIds ?? []).map((n: number) => this.ids.get(n)).filter(Boolean);
    this.hooks.stopped({
      kind: "point",
      thread,
      points: hit.length
        ? hit
        : this.set_
            .filter((p) =>
              p.kind === "function"
                ? p.name === top?.name
                : p.line === top?.line && join(this.dir, p.path ?? "") === top?.source?.path,
            )
            .map((p) => p.id),
    });
  }

  async points(list: Point[]): Promise<PointState[]> {
    const on = list.filter((p) => !p.off);
    const out: PointState[] = [];
    this.set_ = on;
    const byFile = new Map<string, Point[]>([...this.files].map((f) => [f, []]));
    for (const p of on) if (p.kind === "line") byFile.set(p.path!, [...(byFile.get(p.path!) ?? []), p]);
    const more = (p: Point) => ({
      condition: p.if || undefined,
      hitCondition: p.hits ? (/^\s*\d+\s*$/.test(p.hits) ? ">= " + p.hits.trim() : p.hits) : undefined,
      logMessage: p.log || undefined,
    });
    const take = (p: Point, b: any) => {
      if (b.id !== undefined) this.ids.set(b.id, p.id);
      out.push({
        id: p.id,
        ok: b.verified !== false,
        line: b.line,
        why: b.verified === false ? b.message || "There is no code on this line." : undefined,
      });
    };
    for (const [path, points] of byFile) {
      const r = await this.dap.request("setBreakpoints", {
        source: { path: join(this.dir, path) },
        breakpoints: points.map((p) => ({ line: p.line, ...more(p) })),
      });
      points.forEach((p, i) => take(p, r.breakpoints[i] ?? {}));
      if (points.length) this.files.add(path);
      else this.files.delete(path);
    }
    const functions = on.filter((p) => p.kind === "function");
    const f = await this.dap.request("setFunctionBreakpoints", {
      breakpoints: functions.map((p) => ({ name: p.name, ...more(p) })),
    });
    functions.forEach((p, i) => take(p, f.breakpoints?.[i] ?? {}));
    const thrown = on.filter((p) => p.kind === "exception");
    await this.dap.request("setExceptionBreakpoints", { filters: thrown.map((p) => p.name) });
    thrown.forEach((p) => out.push({ id: p.id, ok: true }));
    return out;
  }
  go(how: Go, thread?: number) {
    return this.dap.request({ continue: "continue", over: "next", into: "stepIn", out: "stepOut" }[how], {
      threadId: thread,
    });
  }
  async pause() {
    const t = (await this.dap.request("threads")).threads[0];
    await this.dap.request("pause", { threadId: t?.id ?? 1 });
  }

  async look(q: Look): Promise<Seen> {
    const { threads } = await this.dap.request("threads");
    const thread = q.thread ?? threads[0]?.id;
    const dir = this.dir + "/";
    const stack = async (id: number, levels: number) =>
      (await this.dap.request("stackTrace", { threadId: id, levels }).catch(() => ({ stackFrames: [] })))
        .stackFrames as any[];
    const raw = await stack(thread, q.depth + 1);
    const mine = (f: any) => !!f.source?.path?.startsWith(dir);
    const frames = raw.slice(0, q.depth).map((f, level) => ({
      level,
      name: named(f.name),
      mine: mine(f),
      path: f.source?.path,
      line: f.line,
      from: mine(f) ? this.head(f.source.path, f.line, f.name) : undefined,
    }));
    raw.forEach((f, level) => this.frames.set(`${thread}/${level}`, f.id));
    const frame =
      q.frame ??
      Math.max(
        0,
        frames.findIndex((f) => f.mine),
      );
    const id = raw[frame]?.id;
    const name = frames[frame]?.name ?? "";
    const views = { ...q.views["*"], ...q.views[name] };
    const others: Thread[] = await Promise.all(
      threads.slice(0, 50).map(async (t: any) => {
        const s = t.id === thread ? raw : await stack(t.id, 20);
        const f = s.find(mine) ?? s[0];
        return {
          id: t.id,
          name: t.name,
          main: t.name === "MainThread",
          top: s[0] && named(s[0].name),
          where: f && named(f.name),
          path: f?.source?.path,
          line: f?.line,
        };
      }),
    );
    const scopes = id === undefined ? [] : ((await this.dap.request("scopes", { frameId: id })).scopes as any[]);
    const ref = (hint: RegExp) => scopes.find((s) => hint.test(s.name))?.variablesReference;
    const all = ref(/^Locals/) ? await this.rows(ref(/^Locals/), "locals", views) : [];
    const back = all.filter((r) => r.name.startsWith("(return) "));
    const outside = async () => {
      const g = ref(/^Globals/);
      return g ? this.rows(g, "globals", views) : [];
    };
    return {
      thread,
      threads: others,
      frame,
      frames,
      deeper: raw.length > q.depth,
      language: "python",
      key: `${thread}/${raw.length - frame}/${name}`,
      locals: all.filter((r) => !back.includes(r)),
      returned: back.length ? { ...back.at(-1)!, name: back.at(-1)!.name.slice(9) } : undefined,
      watches: await Promise.all(
        q.watches.map((w) =>
          this.value(w, "watches/" + w, id, views, "watch").catch((e) => ({
            id: "watches/" + w,
            name: w,
            text: e.message.split("\n").filter(Boolean).pop() ?? "",
            remark: true,
            expr: w,
          })),
        ),
      ),
      globals: name === "top level" ? 0 : q.globals ? await outside() : ref(/^Globals/) ? 1 : 0,
    };
  }
  private head(path: string, line: number, name: string) {
    if (!this.lines.has(path))
      try {
        this.lines.set(path, readFileSync(path, "utf8").split("\n"));
      } catch {
        this.lines.set(path, []);
      }
    const l = this.lines.get(path)!;
    const own = new RegExp(`^\\s*(async\\s+)?def\\s+${name.replace(/\W/g, "\\$&")}\\b`);
    for (let i = line; i > 0; i--) if (own.test(l[i - 1] ?? "")) return i;
    return 1;
  }
  private async rows(ref: number, id: string, views: Record<string, View>): Promise<Value[]> {
    const look = views[id] ?? {};
    const limit = look.count ?? PAGE;
    const { variables } = await this.dap.request("variables", { variablesReference: ref });
    const all = (variables as any[]).filter(
      (v) => !/^(special|function|class|protected|private) variables$|^len\(\)$/.test(v.name),
    );
    const rows = await Promise.all(
      all.slice(0, limit).map((v) => this.row(v, `${id}/${v.name.replaceAll("/", "|")}`, views)),
    );
    if (all.length > limit && rows.length) rows.push({ id: id + "/…", name: "", text: "", more: true });
    return rows;
  }
  private async row(v: any, id: string, views: Record<string, View>): Promise<Value> {
    const r: Value = {
      id,
      name: v.name,
      text: tidy(v.value ?? v.result ?? ""),
      type: v.type,
      expr: v.evaluateName ?? undefined,
      kids: v.variablesReference ? 1 : 0,
      null: v.value === "None",
    };
    if (!(views[id]?.open && v.variablesReference)) return r;
    const inside = await this.rows(v.variablesReference, id, views);
    if (inside.at(-1)?.more) {
      inside.pop();
      r.more = true;
    }
    return { ...r, inside: inside.length ? inside : [{ id: id + "/!", name: "", text: "empty", remark: true }] };
  }
  private async value(
    expr: string,
    id: string,
    frameId: number | undefined,
    views: Record<string, View>,
    context: string,
  ): Promise<Value> {
    const v = await this.dap.request("evaluate", { expression: expr, frameId, context });
    return this.row({ ...v, name: expr, value: v.result, evaluateName: expr }, id, views);
  }
  private frame(at: Spot) {
    return this.frames.get(`${at.thread}/${at.frame ?? 0}`);
  }
  hover(expr: string, at: Spot, views: Record<string, View>) {
    return this.value(expr, "hover/" + expr, this.frame(at), views, "hover").catch((e) => {
      throw new Error(last(e.message));
    });
  }
  async set(id: string, value: string, at: Spot) {
    const expr = this.expr(id);
    await this.dap.request("setExpression", { expression: expr, value, frameId: this.frame(at) }).catch((e) => {
      throw new Error(last(e.message));
    });
  }
  // locals/orders/0/name was orders[0].name: ask by the row's own words when they were sent, else by its top name.
  private expr(id: string) {
    const [, top, ...rest] = id.split("/");
    return top + rest.map((k) => (/^\d+$/.test(k) || /^['"]/.test(k) ? `[${k}]` : "." + k)).join("");
  }
  async console(text: string, at: Spot, views: Record<string, View>) {
    const v = await this.dap
      .request("evaluate", { expression: text, frameId: this.frame(at), context: "repl" })
      .catch((e) => {
        throw new Error(last(e.message));
      });
    return v.result === "" || v.result === undefined || v.type === "NoneType"
      ? { text: "" }
      : { value: await this.row({ ...v, name: text, value: v.result, evaluateName: text }, "console", views) };
  }
  async jump(path: string, line: number, at: Spot) {
    const source = { path: join(this.dir, path) };
    const { targets } = await this.dap.request("gotoTargets", { source, line });
    if (!targets?.length) throw new Error("Only a line of this function can come next.");
    await this.dap.request("goto", { threadId: at.thread, targetId: targets[0].id }).catch(() => {
      throw new Error("Only a line of this function can come next, and not one inside another loop.");
    });
  }
  memory = cannot("Python does not show memory.");
  async library(on: boolean) {
    if (on) this.hooks.log("Python steps into libraries from the next start on.", "note");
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

const named = (s: string) => (s === "<module>" ? "top level" : s);
const last = (s: string) => s.trim().split("\n").pop()!;
const signals: Record<number, string> = {
  1: "SIGHUP",
  2: "SIGINT",
  6: "SIGABRT",
  8: "SIGFPE",
  9: "SIGKILL",
  11: "SIGSEGV",
  13: "SIGPIPE",
  14: "SIGALRM",
  15: "SIGTERM",
};
/** Splits a line of arguments the way a shell does. */
export function words(line: string) {
  return [...line.matchAll(/(?:[^\s"'\\]|\\.|"(?:[^"\\]|\\.)*"|'[^']*')+/g)].map(([w]) =>
    w.replace(/"((?:[^"\\]|\\.)*)"|'([^']*)'|\\(.)/g, (_, d, s, e) =>
      d !== undefined ? d.replace(/\\(["\\$`])/g, "$1") : (s ?? e),
    ),
  );
}
