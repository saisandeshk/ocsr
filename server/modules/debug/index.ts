// The debugger: one session per window, kept for a minute when the window goes away without saying so (a reload, a dropped tunnel).
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import type { WebSocket } from "ws";
import type { Ask, Tell } from "../../../shared/debug.ts";
import type { App } from "../../app.ts";
import { cache } from "../../config.ts";
import { Fail } from "../../http.ts";
import type { Pythons } from "../../python.ts";
import { linked } from "../run/build.ts";
import type { Workspaces } from "../workspaces.ts";
import { tool, which } from "./build.ts";
import { Session, type Tools } from "./session.ts";

const DEBUGPY = "1.8.23";
const GRACE = 60_000;
type Window = { session: Session; sockets: Set<WebSocket>; leaving?: NodeJS.Timeout };

export default function (app: App) {
  const spaces = app.use<Workspaces>("workspaces");
  const windows = new Map<string, Window>();
  const other = (name: string) => {
    try {
      return app.use(name);
    } catch {
      return null;
    }
  };
  let fetching: Promise<string> | undefined;
  const tools: Tools = {
    python: (...of) => app.use<Pythons>("pythons").start(...of),
    linked: (systems: Iterable<string>) => linked(app, systems),
    zig: async () =>
      which("zig") ??
      (await other("tools")?.ensure?.("zig"))?.path ??
      Promise.reject(new Fail(400, "Zig is not installed on this machine. Get it from https://ziglang.org/download")),
    // Fetched the first time someone debugs Python: 4 MB, into the cache.
    debugpy: (python) =>
      (fetching ??= (async () => {
        const at = join(cache, "tools", "debugpy", DEBUGPY + "-ocsr");
        if (existsSync(join(at, "debugpy", "adapter"))) return at;
        mkdirSync(at, { recursive: true });
        const uv = which("uv");
        const what = ["--target", at, `debugpy==${DEBUGPY}`];
        const r = uv
          ? await tool(uv, ["pip", "install", "--python", python, ...what], cache)
          : await tool(python, ["-m", "pip", "install", "--no-input", "--disable-pip-version-check", ...what], cache);
        if (r.code)
          throw new Fail(400, `The Python debugger could not be downloaded. ${r.err.trim().split("\n").pop()}`);
        // It sends the length and the message apart, which costs 40 ms for each of its many answers (Nagle's algorithm). Together they take 1.
        const f = join(at, "debugpy/_vendored/pydevd/_pydevd_bundle/pydevd_net_command.py");
        const length = `("Content-Length: %s\\r\\n\\r\\n" % len(as_bytes)).encode("ascii")`;
        writeFileSync(f, readFileSync(f, "utf8").replace(`sock.sendall(${length})`, `as_bytes = ${length} + as_bytes`));
        return at;
      })().catch((e) => {
        fetching = undefined;
        throw e;
      })),
  };

  app.socket("/ws/debug/:workspace", (ws, c) => {
    const id = c.params.workspace;
    let dir: string;
    try {
      dir = spaces.dir(id);
    } catch {
      return ws.close(1008);
    }
    const key = `${id}/${c.query("window") || Math.random()}`;
    const send = (m: object) => {
      if (ws.readyState === 1) ws.send(JSON.stringify(m));
    };
    let w = windows.get(key);
    if (!w) {
      const sockets = new Set<WebSocket>();
      w = {
        sockets,
        session: new Session({
          workspace: id,
          dir,
          tools,
          tell: (m: Tell) => {
            const s = JSON.stringify(m);
            for (const x of sockets) if (x.readyState === 1) x.send(s);
          },
          busy: () => [...sockets].some((x) => x.bufferedAmount > 1 << 20),
        }),
      };
      windows.set(key, w);
    }
    const me = w;
    clearTimeout(me.leaving);
    me.sockets.add(ws);
    me.session.replay(send);
    ws.on("message", async (d) => {
      let m: Ask & { n?: number };
      try {
        m = JSON.parse(String(d));
      } catch {
        return;
      }
      try {
        const r = await me.session.handle(m);
        if (m.n) send({ re: m.n, ok: r ?? null });
      } catch (e: any) {
        if (m.n) send({ re: m.n, error: e?.message || "The debugger could not do that." });
        else send({ say: "log", text: e?.message, kind: "bad" });
      }
    });
    ws.on("close", () => {
      me.sockets.delete(ws);
      if (me.sockets.size) return;
      const end = () => {
        me.session.close();
        windows.delete(key);
      };
      if (me.session.live) me.leaving = setTimeout(end, GRACE).unref();
      else end();
    });
  });
  app.onClose(() => {
    for (const w of windows.values()) w.session.close();
  });
}
