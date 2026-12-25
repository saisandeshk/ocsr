// Language servers for the editor. A window opens /ws/lsp/<workspace>/<server> and speaks the language server protocol,
// without the introductions: those are made here, once, however many windows there are (session.ts).
import { existsSync, readFileSync, statSync } from "node:fs";
import { basename, dirname, isAbsolute, join } from "node:path";
import type { Entry } from "../../../shared/types.ts";
import type { App } from "../../app.ts";
import { Fail } from "../../http.ts";
import type { Libs } from "../../libs.ts";
import type { Packages } from "../../packages.ts";
import type { Pythons } from "../../python.ts";
import { onFirstRun } from "../../ran.ts";
import { venv, type Tools } from "../../tools.ts";
import { apart, format } from "../cells/checks.ts";
import { names } from "../files.ts";
import type { Workspaces } from "../workspaces.ts";
import { lookUp } from "./docs.ts";
import { ordered, undefineds } from "./python/imports.ts";
import { forget, modules } from "./python/index.ts";
import { ahead } from "./python/names.ts";
import { specs } from "./servers.ts";
import { Session } from "./session.ts";

export default function (app: App) {
  const spaces = app.use<Workspaces>("workspaces");
  const tools = app.use<Tools>("tools");
  const sessions = new Map<string, Session>();
  function session(workspace: string, name: string) {
    const key = `${workspace}/${name}`;
    const dir = spaces.dir(workspace);
    const old = sessions.get(key);
    if (old) return old;
    if (!specs[name]) throw new Fail(404, "There is no such language server.");
    const s = new Session({
      name,
      dir,
      tools,
      packages: app.use<Packages>("packages"),
      libs: app.use<Libs>("libs"),
      async python({ front, open, all, folders }, now) {
        const pythons = app.use<Pythons>("pythons");
        const lacks = async (modules: string[], one?: string) => {
          const p = await pythons.pick(dir, modules, dir, false, one);
          return { python: p.python, n: p.missing.filter((m) => !folders.has(m)).length };
        };
        // One for the whole workspace, if there is one that has it all. Else the file in front decides, as it does for Run.
        for (const modules of [all, open, front]) {
          const best = await lacks(modules);
          if (!best.n || modules === front) return now && (await lacks(modules, now)).n <= best.n ? now : best.python;
        }
        throw new Error("There is always a file in front.");
      },
      offers: (module) => app.use<Pythons>("pythons").offers(module),
      byHand: (module, path) => app.use<Pythons>("pythons").command([module], dirname(path), dir),
      files: () => names(dir).map((p) => join(dir, p)),
      ended: () => sessions.get(key) === s && sessions.delete(key),
    });
    sessions.set(key, s);
    s.own["ocsr/docs"] = (path, p) =>
      lookUp({
        server: name,
        path,
        at: p.position,
        text: s.text(path) ?? "",
        dir,
        tools,
        ask: (method, params) => s.ask(method, params),
      });
    if (name === "basedpyright")
      s.own["ocsr/imports"] = async (path) => {
        const { names } = modules(s.place.memo.python || "python3");
        const lost = undefineds(s.said(path));
        return ordered({
          text: s.text(path) ?? "",
          lost,
          path,
          top: dir,
          names,
          ruff: (await tools.ensure("ruff")).path,
        });
      };
    if (name === "ruff")
      for (const method of ["textDocument/formatting", "textDocument/rangeFormatting"])
        s.own[method] = async (path, p) => {
          const text = s.text(path) ?? "";
          if (!apart(text, path)) return (await s.ask(method, p)).result;
          return format((await tools.ensure("ruff")).path, { text, path, dir, range: p.range });
        };
    return s;
  }
  const sockets = new Set<{ alive: boolean; ws: import("ws").WebSocket }>();
  app.socket("/ws/lsp/:workspace/:server", (ws, c) => {
    let s: Session;
    try {
      s = session(c.params.workspace, c.params.server);
    } catch (e: any) {
      return ws.close(4004, e.message.slice(0, 100));
    }
    const one = { alive: true, ws };
    sockets.add(one);
    ws.on("pong", () => (one.alive = true));
    ws.on("close", () => sockets.delete(one));
    s.join(ws);
  });
  // A laptop that went to sleep does not say goodbye.
  const pulse = setInterval(() => {
    for (const s of sockets) {
      if (!s.alive) s.ws.terminate();
      s.alive = false;
      s.ws.ping();
    }
  }, 30_000).unref();

  app.on("files", (e) => {
    for (const [key, s] of sessions)
      if (key.startsWith(e.workspace + "/")) s.files(e.many ? null : (e.paths as string[]).map((p) => join(s.dir, p)));
  });
  // Without a workspace, it is the desk's own Python, which is anybody's, or its own project for single files in Rust or Go.
  const whose: Record<string, string> = { node: "typescript", rust: "rust-analyzer", go: "gopls" };
  app.on("packages", (e) => {
    for (const [key, s] of sessions)
      if (s.name === (whose[e.kind] ?? "basedpyright") && (!e.workspace || key.startsWith(e.workspace + "/")))
        void s.packages(e.paths);
  });
  // What came with the files may be used from now on. A Python of its own has other modules, and all is looked up again; without one
  // nothing is, and whoever runs their first program keeps an editor that knows its libraries. Build scripts are a matter of settings.
  onFirstRun((dir) => {
    const workspace = basename(dir);
    if (venv(dir)) app.emit("packages", { workspace, paths: [dir] });
    for (const [key, s] of sessions) if (key.startsWith(workspace + "/")) s.allowed();
  });
  // clangd learns from its environment where headers are, the shell's which programs there are, and only when they start.
  app.on("libs", (e) => {
    if (e.phase !== "ready") return;
    for (const s of sessions.values()) if (/^(clangd|bash-language-server)$/.test(s.name)) void s.restart();
  });
  app.on("path", (e) => {
    for (const [key, s] of sessions) if (key.startsWith(e.workspace + "/")) s.path(e.paths);
  });
  // After an update, and when packages have changed. A test has better things to do.
  const over = new AbortController();
  const early = () => void ahead(app.use<Pythons>("pythons").every(), over.signal);
  if (process.env.OCSR_FETCH !== "later") setTimeout(early, 20_000).unref();
  const drop = (gone: (s: Session) => boolean) =>
    Promise.all(
      [...sessions]
        .filter(([, s]) => gone(s))
        .map(([key, s]) => {
          sessions.delete(key);
          for (const w of s.windows) w.ws.close(4004, "The workspace is gone.");
          return s.stop();
        }),
    );
  app.on("workspaces", () => void drop((s) => !existsSync(s.dir)));
  app.onClose(async () => {
    clearInterval(pulse);
    over.abort();
    forget();
    await drop(() => true);
  });

  app.route("GET", "/api/lsp/:workspace/:server/log", (c) => ({
    text: sessions.get(`${c.params.workspace}/${c.params.server}`)?.log.join("\n") || "Nothing has been written yet.",
  }));
  // The source of a library, for reading. It lies outside the workspace, so the usual file routes do not reach it.
  app.route("GET", "/api/source", (c) => {
    const path = c.query("path");
    if (!isAbsolute(path) || !existsSync(path) || !statSync(path).isFile())
      throw new Fail(404, "That file no longer exists.");
    if (statSync(path).size > 8 << 20) throw new Fail(413, "That file is too large to show.");
    const b = readFileSync(path);
    if (b.subarray(0, 8000).includes(0)) throw new Fail(415, "That is not a text file.");
    return { text: b.toString("utf8") };
  });
}
