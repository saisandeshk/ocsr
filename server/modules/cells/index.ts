// Cells of Python files and notebooks, run one by one in a session that lives here: /ws/cells/:workspace?path=….
import { existsSync } from "node:fs";
import { relative } from "node:path";
import type { App } from "../../app.ts";
import { Fail, inside } from "../../http.ts";
import { imports, type Pythons } from "../../python.ts";
import type { Workspaces } from "../workspaces.ts";
import { Book, type Host } from "./book.ts";
import { framed } from "./frame.ts";
import { Store } from "./store.ts";

const IDLE = 10 * 60_000; // a file without a session is forgotten when nobody has looked at it for so long

export class Books {
  store = new Store();
  private all = new Map<string, Book>();
  private spaces: Workspaces;
  private host: Host;
  constructor(app: App) {
    this.spaces = app.use<Workspaces>("workspaces");
    const pythons = () => app.use<Pythons>("pythons");
    this.host = {
      store: this.store,
      tidy: () => this.store.sweep([...this.all.values()].flatMap((b) => [...b.outputs()])),
      python: async (dir, text) => (await pythons().pick(dir, imports(text.replace(/^[^\0]*\0[^\0]*\0/gm, "")))).python,
      pip: (exe, version) => pythons().pip(exe, version),
      offers: (m) => pythons().offers(m),
      site: (version) => pythons().site(version),
    };
  }
  private key = (workspace: string, path: string) => `${workspace}/${path}`;
  get(workspace: string, path: string) {
    return this.all.get(this.key(workspace, path));
  }
  open(workspace: string, path: string): Book {
    const dir = this.spaces.dir(workspace);
    path = relative(dir, inside(dir, path));
    let b = this.get(workspace, path);
    if (!b) this.all.set(this.key(workspace, path), (b = new Book(workspace, dir, path, this.host)));
    return b;
  }
  /** A file or a folder got another name: what is in it goes along. */
  moved(workspace: string, from: string, to: string) {
    for (const [key, b] of [...this.all]) {
      if (b.workspace !== workspace || !(b.path === from || b.path.startsWith(from + "/"))) continue;
      this.all.delete(key);
      b.path = to + b.path.slice(from.length);
      this.all.set(this.key(workspace, b.path), b);
    }
  }
  drop(test: (b: Book) => boolean, why?: string) {
    for (const [key, b] of [...this.all])
      if (test(b)) {
        this.all.delete(key);
        b.close(why);
      }
  }
}

export default function (app: App) {
  const books = new Books(app);
  const spaces = app.use<Workspaces>("workspaces");
  app.offer("cells", books);

  const sockets = new Set<{ ws: import("ws").WebSocket; alive: boolean }>();
  app.socket("/ws/cells/:workspace", (ws, c) => {
    const s = { ws, alive: true };
    try {
      books.open(c.params.workspace, c.query("path")).watch(ws);
    } catch (e: any) {
      return ws.close(4004, String(e.message).slice(0, 100));
    }
    sockets.add(s);
    ws.on("pong", () => (s.alive = true));
    ws.on("close", () => sockets.delete(s));
  });
  const pulse = setInterval(() => {
    // A laptop that went to sleep does not say goodbye.
    for (const s of sockets) {
      if (!s.alive) s.ws.terminate();
      s.alive = false;
      s.ws.ping();
    }
    books.drop((b) => !b.alive && !b.watched && Date.now() - b.used > IDLE);
  }, 30_000).unref();

  app.on("moved", (e) => books.moved(e.workspace, e.from, e.to));
  app.on("workspaces", () =>
    books.drop((b) => {
      try {
        return !existsSync(spaces.dir(b.workspace));
      } catch {
        return true;
      }
    }, "The workspace is gone."),
  );
  app.onClose(() => {
    clearInterval(pulse);
    books.drop(() => true, "The desk has stopped.");
  });

  const kept = (ref: string) => {
    const k = books.store.get(ref);
    if (!k) throw new Fail(404, "This result is no longer kept. Run the cell again.");
    return k;
  };
  app.route("GET", "/api/cells/data/:ref", ({ params, req, res }) => {
    const k = kept(params.ref);
    // It never changes: its name is made of what is in it. And it may be anything, so it gets no rights of ours.
    const head = {
      "Content-Type": k.type.startsWith("text/") ? "text/plain; charset=utf-8" : k.type,
      "Cache-Control": "private, max-age=31536000, immutable",
      "Content-Security-Policy": "sandbox",
      "X-Content-Type-Options": "nosniff",
      ETag: `"${params.ref}"`,
    };
    if (req.headers["if-none-match"] === head.ETag) return void res.writeHead(304, head).end();
    res.writeHead(200, { ...head, "Content-Length": k.body.length }).end(k.body);
  });
  // A page of its own for what runs scripts: it may do that, and nothing here.
  app.route("GET", "/api/cells/frame/:ref", ({ params, res }) => {
    const k = kept(params.ref);
    res
      .writeHead(200, {
        "Content-Type": "text/html; charset=utf-8",
        "Cache-Control": "private, max-age=31536000, immutable",
        "Content-Security-Policy": "sandbox allow-scripts allow-popups allow-popups-to-escape-sandbox allow-downloads",
        "X-Content-Type-Options": "nosniff",
      })
      .end(framed(k.type, k.body.toString()));
  });
  app.route("GET", "/api/cells/page/:workspace", async (c) => {
    const b = books.get(c.params.workspace, c.query("path"));
    if (!b) throw new Fail(410, "The session it lived in has ended.");
    const from = Math.max(0, Number(c.query("from")) || 0);
    return b.page(c.query("of"), from, Math.min(1000, Number(c.query("count")) || 200));
  });
}
