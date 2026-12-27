// JavaScript and TypeScript, through the inspector that is part of Node. Types are stripped in place, so every line and
// column is the one in the file and no source maps are needed.
import { join } from "node:path";
import { createServer } from "node:net";
import { fileURLToPath, pathToFileURL } from "node:url";
import WebSocket from "ws";
import type { Go, Point, PointState, Value, View } from "../../../shared/debug.ts";
import { cannot, type Engine, type Hooks, type Look, type Seen, type Spot, type Start } from "./engine.ts";
import { words } from "./python.ts";

const PAGE = 100;
const free = () =>
  new Promise<number>((done) => {
    const s = createServer().listen(0, "127.0.0.1", () => {
      const p = (s.address() as any).port;
      s.close(() => done(p));
    });
  });
const shell = (s: string) => `'${s.replaceAll("'", "'\\''")}'`;
const HIDDEN = ["node:*", "/node_modules/"];

export class Node implements Engine {
  always = "uncaught";
  can = {
    data: false,
    jump: false,
    memory: false,
    registers: false,
    signals: false,
    commands: false,
    exceptions: [{ name: "all", label: "When any error is thrown, caught or not" }],
  };
  private hooks: Hooks;
  private ws?: WebSocket;
  private seq = 1;
  private waiting = new Map<number, { done: (v: any) => void; fail: (e: Error) => void }>();
  private process?: number;
  private over = false;
  private dir = "";
  private scripts = new Map<string, string>();
  private set_ = new Map<string, { key: string; breakpoint: string }>();
  private asked: Point[] = [];
  private frames: any[] = [];
  private entry = false;
  private first = false;
  private values = new Map<string, { object?: string; scope?: { frame: string; number: number }; name: string }>();
  private library_ = false;
  private kill?: () => void;
  constructor(hooks: Hooks) {
    this.hooks = hooks;
  }

  async start(o: Start) {
    this.dir = o.dir;
    this.first = o.first;
    this.library_ = o.library;
    const port = await free();
    const command = [
      process.execPath,
      `--inspect-brk=127.0.0.1:${port}`,
      // Whoever knows the inspector's address can run programs as the owner. Over HTTP everybody on this machine could ask for it.
      "--inspect-publish-uid=stderr",
      "--enable-source-maps",
      o.built.program,
      ...words(o.built.args),
    ];
    // So it says it to us alone, and those lines are taken out of what the program shows.
    let url = "";
    o.screen.onHide = (t) => {
      const m = /ws:\/\/\S+/.exec(t);
      if (m && !url) url = m[0];
    };
    o.screen.hide =
      /Debugger listening on ws:\/\/\S+\r?\n|For help, see: https:\/\/nodejs\.org[^\r\n]*\r?\n|Debugger attached\.\r?\n|Waiting for the debugger to disconnect\.\.\.\r?\n/g;
    o.screen.begin = [
      "Debugger listening on ws://",
      "For help, see: https://nodejs.org",
      "Debugger attached.",
      "Waiting for the debugger to disconnect...",
    ];
    const p = o.screen.spawn(
      o.stdin ? ["sh", "-c", `exec "$@" < ${shell(o.stdin)}`, "sh", ...command] : command,
      o.built.cwd,
      o.env,
    );
    this.process = p.pid;
    this.kill = () => p.kill("SIGKILL");
    p.onExit(({ exitCode, signal }) => {
      this.ws?.close();
      if (this.over) return;
      this.over = true;
      this.hooks.ended({ code: signal ? null : exitCode, signal: signal ? `signal ${signal}` : null });
    });
    for (let i = 0; i < 400 && !url && !this.over; i++) await new Promise((r) => setTimeout(r, 25));
    if (this.over) return;
    if (!url) throw new Error("Node did not open its inspector.");
    const ws = (this.ws = new WebSocket(url, { perMessageDeflate: false, maxPayload: 256 << 20 }));
    await new Promise<void>((done, fail) => {
      ws.once("open", () => done());
      ws.once("error", fail);
    });
    ws.on("error", () => {});
    ws.on("message", (d) => this.read(JSON.parse(String(d))));
    ws.on("close", () => {
      for (const w of this.waiting.values()) w.fail(new Error("The program ended."));
      this.waiting.clear();
    });
    await Promise.all([this.ask("Runtime.enable"), this.ask("Debugger.enable")]);
    await this.ask("Debugger.setAsyncCallStackDepth", { maxDepth: 8 });
    await this.library(o.library);
    this.hooks.points(await this.points(o.points));
    this.entry = true;
    await this.ask("Runtime.runIfWaitingForDebugger");
  }
  private ask(method: string, params: object = {}): Promise<any> {
    return new Promise((done, fail) => {
      if (this.ws?.readyState !== 1) return fail(new Error("The program ended."));
      const id = this.seq++;
      this.waiting.set(id, { done, fail });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  private read(m: any) {
    if (m.id) {
      const w = this.waiting.get(m.id);
      this.waiting.delete(m.id);
      return m.error ? w?.fail(new Error(m.error.message)) : w?.done(m.result);
    }
    if (m.method === "Debugger.scriptParsed") this.scripts.set(m.params.scriptId, m.params.url);
    else if (m.method === "Debugger.paused") this.paused(m.params);
    // The program is over; Node waits for us to let go.
    else if (m.method === "Runtime.executionContextDestroyed") this.ws?.close();
  }
  private paused(p: any) {
    this.frames = p.callFrames;
    this.values.clear();
    this.stale = false;
    const thread = 1;
    if (this.entry) {
      this.entry = false;
      if (!this.first && !p.hitBreakpoints?.length) return void this.ask("Debugger.resume").catch(() => {});
      if (this.first) return this.hooks.stopped({ kind: "start", thread });
    }
    if (/exception|promiseRejection/.test(p.reason)) {
      const [name, ...text] = String(p.data?.description ?? p.data?.value ?? "Error")
        .split("\n")[0]
        .split(": ");
      return this.hooks.stopped({ kind: "exception", thread, name, message: text.join(": ") || undefined });
    }
    const hit = (p.hitBreakpoints ?? []).flatMap((b: string) =>
      [...this.set_].filter(([, s]) => s.breakpoint === b).map(([id]) => id),
    );
    this.hooks.stopped(
      hit.length
        ? { kind: "point", thread, points: hit }
        : { kind: p.reason === "other" && this.pausing ? "pause" : "step", thread },
    );
    this.pausing = false;
  }
  private pausing = false;
  /** After something was set by hand: the inspector keeps showing the scopes as they were when it stopped. */
  private stale = false;

  async points(list: Point[]): Promise<PointState[]> {
    const on = list.filter((p) => !p.off && p.kind === "line");
    const out: PointState[] = [];
    this.asked = on;
    const key = (p: Point) => JSON.stringify([p.path, p.line, p.if, p.hits, p.log]);
    for (const [id, s] of [...this.set_])
      if (!on.some((p) => p.id === id && key(p) === s.key)) {
        this.set_.delete(id);
        await this.ask("Debugger.removeBreakpoint", { breakpointId: s.breakpoint }).catch(() => {});
      }
    for (const p of on) {
      if (this.set_.has(p.id)) {
        out.push({ id: p.id, ok: true });
        continue;
      }
      try {
        const r = await this.ask("Debugger.setBreakpointByUrl", {
          url: pathToFileURL(join(this.dir, p.path!)).href,
          lineNumber: p.line! - 1,
          condition: condition(p),
        });
        this.set_.set(p.id, { key: key(p), breakpoint: r.breakpointId });
        out.push({ id: p.id, ok: true, line: r.locations[0] && r.locations[0].lineNumber + 1 });
      } catch (e: any) {
        out.push({ id: p.id, ok: false, why: e.message });
      }
    }
    const thrown = list.filter((p) => !p.off && p.kind === "exception");
    await this.ask("Debugger.setPauseOnExceptions", {
      state: thrown.some((p) => p.name === "all") ? "all" : thrown.length ? "uncaught" : "none",
    });
    thrown.forEach((p) => out.push({ id: p.id, ok: true }));
    for (const p of list)
      if (!p.off && (p.kind === "function" || p.kind === "signal"))
        out.push({ id: p.id, ok: false, why: "JavaScript stops on lines and errors only." });
    return out;
  }
  go(how: Go) {
    return this.ask(`Debugger.${{ continue: "resume", over: "stepOver", into: "stepInto", out: "stepOut" }[how]}`);
  }
  pause() {
    this.pausing = true;
    return this.ask("Debugger.pause");
  }

  private path(f: any) {
    const u = f.url || this.scripts.get(f.location.scriptId) || "";
    return u.startsWith("file:") ? fileURLToPath(u) : u;
  }
  async look(q: Look): Promise<Seen> {
    const frames = this.frames.slice(0, q.depth).map((f, level) => {
      const path = this.path(f);
      const mine = path.startsWith(this.dir + "/") && !path.includes("/node_modules/");
      return {
        level,
        name: f.functionName || (level === this.frames.length - 1 ? "top level" : "(anonymous)"),
        mine,
        path: path.startsWith("/") ? path : undefined,
        library: path.startsWith("/") ? undefined : path,
        line: f.location.lineNumber + 1,
        from: mine && f.functionLocation ? f.functionLocation.lineNumber + 1 : undefined,
      };
    });
    const frame =
      q.frame ??
      Math.max(
        0,
        frames.findIndex((f) => f.mine),
      );
    const raw = this.frames[frame];
    const name = frames[frame]?.name ?? "";
    const views = { ...q.views["*"], ...q.views[name] };
    const locals: Value[] = [];
    const outer: Value[] = [];
    const used = new Set<string>();
    for (const [i, s] of ((raw?.scopeChain ?? []) as any[]).entries()) {
      if (s.type === "global" || (s.type === "closure" && !this.inFile(s))) continue;
      const inner =
        /^(local|block|catch|with|eval)$/.test(s.type) ||
        (s.type === "module" && name === "top level") ||
        (s.type === "script" && name === "top level");
      for (const r of await this.rows(s.object.objectId, inner ? "locals" : "globals", views, "", {
        frame: raw.callFrameId,
        number: i,
      })) {
        if (used.has(r.name)) continue;
        used.add(r.name);
        (inner ? locals : outer).push(r);
      }
    }
    if (
      raw?.this?.type === "object" &&
      raw.this.className !== "Object" &&
      !/^(global|Window)/.test(raw.this.className ?? "")
    )
      locals.unshift(await this.row("this", raw.this, "locals/this", views, "this"));
    return {
      thread: 1,
      threads: [
        {
          id: 1,
          name: "main",
          main: true,
          top: name,
          where: name,
          path: frames[frame]?.path,
          line: frames[frame]?.line,
        },
      ],
      frame,
      frames,
      deeper: this.frames.length > q.depth,
      language: "javascript",
      key: `${this.frames.length - frame}/${name}`,
      locals,
      globals: q.globals ? outer : outer.length,
      returned:
        raw?.returnValue && raw.returnValue.type !== "undefined"
          ? await this.row("this function", raw.returnValue, "returned/value", views, "")
          : undefined,
      watches: await Promise.all(
        q.watches.map((w) =>
          this.value(w, "watches/" + w, { frame }, views, true).catch((e) => ({
            id: "watches/" + w,
            name: w,
            text: e.message,
            remark: true,
            expr: w,
          })),
        ),
      ),
    };
  }
  private inFile(s: any) {
    return (
      !!s.startLocation && (this.scripts.get(s.startLocation.scriptId) ?? "").startsWith(pathToFileURL(this.dir).href)
    );
  }
  private async rows(
    object: string,
    id: string,
    views: Record<string, View>,
    expr: string,
    scope?: { frame: string; number: number },
  ): Promise<Value[]> {
    const r = await this.ask("Runtime.getProperties", { objectId: object, ownProperties: true, generatePreview: true });
    const look = views[id] ?? {};
    const limit = look.count ?? PAGE;
    const inner = (r.internalProperties ?? []).filter((p: any) =>
      /^\[\[(Entries|PromiseState|PromiseResult)\]\]$/.test(p.name),
    );
    const entries = inner.find((p: any) => p.name === "[[Entries]]");
    // A Map or Set: its entries, without the machinery around them.
    if (entries?.value?.objectId && !scope) {
      const list = (
        await this.ask("Runtime.getProperties", {
          objectId: entries.value.objectId,
          ownProperties: true,
          generatePreview: true,
        })
      ).result.filter((p: any) => /^\d+$/.test(p.name));
      return Promise.all(
        list.slice(0, limit).map(async (p: any) => {
          const pair = (
            await this.ask("Runtime.getProperties", {
              objectId: p.value.objectId,
              ownProperties: true,
              generatePreview: true,
            })
          ).result;
          const key = pair.find((x: any) => x.name === "key")?.value;
          const value = pair.find((x: any) => x.name === "value")?.value;
          const name = key ? `[${text(key)}]` : `[${p.name}]`;
          return this.row(name, value, `${id}/${name.replaceAll("/", "|")}`, views, "");
        }),
      );
    }
    const own = [...r.result, ...inner].filter(
      (p: any) =>
        p.value &&
        p.name !== "length" &&
        (p.enumerable !== false || scope) &&
        !(scope && /^(exports|require|module|__filename|__dirname|arguments)$/.test(p.name)) &&
        !(scope && p.value.type === "function"),
    );
    if (this.stale && scope)
      await Promise.all(
        own.map(async (p: any) => {
          const now = await this.ask("Debugger.evaluateOnCallFrame", {
            callFrameId: scope.frame,
            expression: p.name,
            throwOnSideEffect: true,
            generatePreview: true,
            silent: true,
          }).catch(() => null);
          if (now && !now.exceptionDetails) p.value = now.result;
        }),
      );
    const rows = await Promise.all(
      own.slice(0, limit).map((p: any) => {
        const key = `${id}/${p.name.replaceAll("/", "|")}`;
        this.values.set(key, scope ? { scope, name: p.name } : { object, name: p.name });
        return this.row(
          p.name,
          p.value,
          key,
          views,
          scope
            ? p.name
            : expr &&
                (/^\d+$/.test(p.name)
                  ? `${expr}[${p.name}]`
                  : /^[\w$]+$/.test(p.name)
                    ? `${expr}.${p.name}`
                    : `${expr}[${JSON.stringify(p.name)}]`),
        );
      }),
    );
    if (own.length > limit) rows.push({ id: id + "/…", name: "", text: "", more: true });
    return rows;
  }
  private async row(name: string, v: any, id: string, views: Record<string, View>, expr: string): Promise<Value> {
    const unset = v?.type === "undefined" || !v;
    const many =
      v?.subtype === "array" || v?.subtype === "typedarray"
        ? +(/\((\d+)\)/.exec(v.description ?? "")?.[1] ?? 0)
        : v?.subtype === "map" || v?.subtype === "set"
          ? +(/\((\d+)\)/.exec(v.description ?? "")?.[1] ?? 0)
          : undefined;
    const r: Value = {
      id,
      name,
      text: unset ? "undefined" : text(v),
      type: v?.className ?? v?.type,
      expr: expr || undefined,
      kids: v?.objectId && v.type === "object" ? 1 : 0,
      null: v?.subtype === "null",
      note:
        many !== undefined ? (many ? `${many.toLocaleString("en")} item${many === 1 ? "" : "s"}` : "empty") : undefined,
    };
    if (!(views[id]?.open && r.kids)) return r;
    const inside = await this.rows(v.objectId, id, views, expr);
    if (inside.at(-1)?.more) {
      inside.pop();
      r.more = true;
    }
    return { ...r, inside: inside.length ? inside : [{ id: id + "/!", name: "", text: "empty", remark: true }] };
  }
  private async value(expr: string, id: string, at: Spot, views: Record<string, View>, quiet: boolean) {
    const f = this.frames[at.frame ?? 0];
    const r = f
      ? await this.ask("Debugger.evaluateOnCallFrame", {
          callFrameId: f.callFrameId,
          expression: expr,
          throwOnSideEffect: quiet,
          generatePreview: true,
          silent: true,
        })
      : await this.ask("Runtime.evaluate", { expression: expr, generatePreview: true });
    if (r.exceptionDetails)
      throw new Error(
        (r.exceptionDetails.exception?.description ?? r.exceptionDetails.text)
          .split("\n")[0]
          .replace(
            "EvalError: Possible side-effect in debug-evaluate",
            "This would change something, so it is not evaluated here.",
          ),
      );
    return this.row(expr, r.result, id, views, expr);
  }
  hover(expr: string, at: Spot, views: Record<string, View>) {
    return this.value(expr, "hover/" + expr, at, views, true);
  }
  async console(expr: string, at: Spot, views: Record<string, View>) {
    this.stale = true;
    const value = await this.value(expr, "console", at, views, false);
    return value.text === "undefined" ? { text: "" } : { value };
  }
  async set(id: string, value: string, at: Spot) {
    const v = this.values.get(id);
    const f = this.frames[at.frame ?? 0];
    if (!v || !f) throw new Error("That value has moved on.");
    const r = await this.ask("Debugger.evaluateOnCallFrame", {
      callFrameId: f.callFrameId,
      expression: `(${value})`,
      silent: true,
    });
    if (r.exceptionDetails)
      throw new Error((r.exceptionDetails.exception?.description ?? "That is not a value.").split("\n")[0]);
    this.stale = true;
    const { type, value: plain, objectId, unserializableValue } = r.result;
    const given = objectId
      ? { objectId }
      : unserializableValue
        ? { unserializableValue }
        : type === "undefined"
          ? {}
          : { value: plain };
    if (v.scope)
      await this.ask("Debugger.setVariableValue", {
        scopeNumber: v.scope.number,
        variableName: v.name,
        newValue: given,
        callFrameId: v.scope.frame,
      });
    else
      await this.ask("Runtime.callFunctionOn", {
        objectId: v.object,
        functionDeclaration: "function (k, v) { this[k] = v; }",
        arguments: [{ value: v.name }, given],
      });
  }
  jump = cannot("JavaScript cannot skip lines.");
  memory = cannot("JavaScript does not show memory.");
  async library(on: boolean) {
    this.library_ = on;
    await this.ask("Debugger.setBlackboxPatterns", { patterns: on ? [] : ["^node:", "/node_modules/"] });
  }
  pid() {
    return this.process;
  }
  end() {
    this.over = true;
    this.ws?.terminate();
    this.kill?.();
  }
}

/** A breakpoint that prints or counts is a condition that does so and says no. */
function condition(p: Point) {
  const m = /^\s*(==|>=|>|%)?\s*(\d+)\s*$/.exec(p.hits ?? "");
  const count = `(globalThis.__desk ??= {})`;
  const k = JSON.stringify(p.id);
  const times =
    m &&
    `(${count}[${k}] = (${count}[${k}] ?? 0) + 1, ${m[1] === "%" ? `${count}[${k}] % ${m[2]} === 0` : `${count}[${k}] ${m[1] === "==" ? "===" : (m[1] ?? ">=")} ${m[2]}`})`;
  const say =
    p.log &&
    `(console.log(\`${p.log
      .replace(/[`\\]/g, "\\$&")
      .replace(/\$\{/g, "\\${")
      .replace(/\{([^{}]*)\}/g, "${$1}")}\`), false)`;
  return [p.if && `(${p.if})`, times, say].filter(Boolean).join(" && ");
}
/** One line for any value, from the preview the inspector sends along. */
function text(v: any): string {
  if (v.type === "string") return JSON.stringify(v.value);
  if (v.type === "function")
    return `function ${/^(?:async )?(?:function\*? ?|class )?([\w$]*)/.exec(v.description ?? "")?.[1] ?? ""}`.trim();
  if (v.subtype === "null") return "null";
  if (v.type !== "object") return v.unserializableValue ?? String(v.value ?? v.description ?? v.type);
  const p = v.preview;
  if (!p || /^(error|date|regexp)$/.test(v.subtype ?? ""))
    return String(v.description ?? v.className ?? "object").split("\n")[0];
  const one = (x: any) =>
    x.type === "string"
      ? JSON.stringify(x.value)
      : x.type === "object" && x.valuePreview
        ? text({ ...x.valuePreview, preview: x.valuePreview })
        : x.type === "accessor"
          ? "…"
          : x.type === "function"
            ? "function"
            : x.value;
  const dots = p.overflow ? ", …" : "";
  if (p.entries)
    return `{${p.entries.map((e: any) => (e.key ? `${text({ ...e.key, value: e.key.type === "string" ? e.key.description : e.key.value, preview: e.key })} → ` : "") + text({ ...e.value, value: e.value.type === "string" ? e.value.description : (e.value.value ?? e.value.description), preview: e.value })).join(", ")}${dots}}`;
  if (v.subtype === "array" || v.subtype === "typedarray") return `[${p.properties.map(one).join(", ")}${dots}]`;
  const name = v.className && v.className !== "Object" ? v.className + " " : "";
  return `${name}{${p.properties.map((x: any) => `${x.name}: ${one(x)}`).join(", ")}${dots}}`;
}
