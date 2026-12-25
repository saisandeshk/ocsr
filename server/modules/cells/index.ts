// Cells of Python files and notebooks, run one by one in a session that lives here: /ws/cells/:workspace?path=….
import { existsSync, readFileSync, statSync } from "node:fs";
import { relative } from "node:path";
import { cut, isNotebook, keyOf, sourceOf } from "../../../shared/cells.ts";
import { addressOf, notebookAt } from "../../../shared/notebooks.ts";
import { langOf } from "../../../shared/syntax.ts";
import type { App } from "../../app.ts";
import { Fail, inside } from "../../http.ts";
import { imports } from "../../../shared/python.ts";
import type { Pythons } from "../../python.ts";
import type { Files } from "../files.ts";
import type { Workspaces } from "../workspaces.ts";
import { Book, type Host } from "./book.ts";
import { framed } from "./frame.ts";
import { Notebook } from "./notebook.ts";
import { Store } from "./store.ts";
import { copyOf, free, note, renamed, taken } from "./taken.ts";
import { WebNotebooks } from "./web.ts";

const IDLE = 10 * 60_000; // a file without a session is forgotten when nobody has looked at it for so long

export class Books {
  store = new Store();
  web = new WebNotebooks(this.store);
  private all = new Map<string, Book>();
  private spaces: Workspaces;
  private files: Files;
  private host: Host;
  private soon = new Map<Book, NodeJS.Timeout>();
  constructor(app: App) {
    this.spaces = app.use<Workspaces>("workspaces");
    this.files = app.use<Files>("files");
    const pythons = () => app.use<Pythons>("pythons");
    this.host = {
      store: this.store,
      tidy: () => this.store.sweep([...this.web.refs(), ...[...this.all.values()].flatMap((b) => [...b.refs()])]),
      python: async (dir, top, text) =>
        (await pythons().pick(dir, imports(text.replace(/^[^\0]*\0[^\0]*\0/gm, "")), top)).python,
      pip: (exe, version) => pythons().pip(exe, version),
      packages: (paths) => app.emit("packages", { paths }),
      path: (workspace, paths) => app.emit("path", { workspace, paths }),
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
    if (!b) {
      const book = (b = new Book(workspace, dir, path, this.host));
      this.all.set(this.key(workspace, path), book);
      if (isNotebook(path)) {
        const from = taken(dir)[path];
        book.from = from && notebookAt(addressOf(from))?.raw;
        this.look(book);
        book.onResults = () => this.later(book);
      }
    }
    return b;
  }

  /* A notebook's results live in its file. They go into it a moment after they came, and come from it when somebody else
     has changed it. The text of its cells belongs to the windows: they save it as any other. */

  /** Reads the results again, when the file is not as it was left here. */
  look(b: Book) {
    const at = statSync(b.file, { throwIfNoEntry: false })?.mtimeMs;
    if (!at || at === b.at) return;
    b.at = at;
    try {
      b.fill(new Notebook(readFileSync(b.file)));
    } catch (e) {
      if (!(e instanceof Fail)) throw e; // the window shows what is wrong with it
    }
  }
  private later(b: Book, ms = 500) {
    if (!this.soon.has(b))
      this.soon.set(
        b,
        setTimeout(() => this.keep(b), ms),
      );
  }
  private keep(b: Book) {
    clearTimeout(this.soon.get(b));
    this.soon.delete(b);
    try {
      const was = statSync(b.file).mtimeMs;
      const data = readFileSync(b.file);
      const nb = new Notebook(data);
      const { by, done } = b.results(nb.cells.map((c) => c.key));
      const next = Buffer.from(nb.filled(by));
      if (!next.equals(data)) {
        const { at } = this.files.put(b.workspace, b.path, next, { still: true });
        b.wrote.set(was, at);
        if (b.at === was) b.at = at;
        b.tell({ at: [was, at] });
      }
      done();
    } catch (e: any) {
      if (!(e instanceof Fail) && e.code !== "ENOENT") throw e;
      // Gone, broken by somebody, or a full disk: the results wait for the next time the file is written.
    }
  }
  /** A text goes into the file, with everything that was run since. */
  write(text: string, now: Buffer | null, { workspace, path }: { workspace: string; path: string }) {
    let nb: Notebook;
    try {
      nb = new Notebook(now ?? "");
    } catch {
      nb = new Notebook(""); // the owner chose this text over what is there
    }
    const b = this.get(workspace, path);
    if (!b) return { data: Buffer.from(nb.with(text)) };
    const lines = text.split(/\r\n?|\n/);
    const { by, done } = b.results(cut(lines, true).map((c) => keyOf({ ...c, source: sourceOf(lines, c, true) })));
    return {
      data: Buffer.from(nb.with(text, by)),
      done: (at: number) => {
        done();
        b.at = at;
      },
    };
  }
  same({ workspace, path }: { workspace: string; path: string }, from: number, to: number) {
    const b = this.get(workspace, path);
    let at: number | undefined = from;
    while (at !== undefined && at !== to) at = b?.wrote.get(at);
    return at === to;
  }
  /** A notebook of the web becomes a file of the reader's. If it is one already, that one is meant. */
  async take(workspace: string, ref: string) {
    const dir = this.spaces.dir(workspace);
    const had = copyOf(dir, ref);
    if (had) return had;
    const at = notebookAt(addressOf(ref));
    if (!at) throw new Fail(404, "That is not the address of a notebook.");
    const doc = await this.web.doc(ref);
    const path = free(dir, doc.notebook!.name);
    this.files.put(workspace, path, (await this.web.file(at)).data);
    note(dir, path, ref);
    return path;
  }
  /** A file or a folder got another name: what is in it goes along. */
  moved(workspace: string, from: string, to: string) {
    renamed(this.spaces.dir(workspace), from, to);
    for (const [key, b] of [...this.all]) {
      if (b.workspace !== workspace || !(b.path === from || b.path.startsWith(from + "/"))) continue;
      this.all.delete(key);
      b.path = to + b.path.slice(from.length);
      this.all.set(this.key(workspace, b.path), b);
    }
  }
  /** Files changed on the disk. */
  changed(workspace: string) {
    for (const b of this.all.values()) if (b.workspace === workspace && isNotebook(b.path)) this.look(b);
  }
  drop(test: (b: Book) => boolean, why?: string) {
    for (const [key, b] of [...this.all])
      if (test(b)) {
        b.rest();
        if (this.soon.has(b)) this.keep(b);
        this.all.delete(key);
        b.close(why);
      }
  }
}

export default function (app: App) {
  const books = new Books(app);
  const spaces = app.use<Workspaces>("workspaces");
  app.offer("cells", books);
  app.use<Files>("files").guises.push({
    name: "notebook",
    is: isNotebook,
    most: 300 << 20,
    read(data) {
      const nb = new Notebook(data);
      return { text: nb.text, ...(nb.foreign ? { lang: langOf("x" + nb.foreign) } : {}) };
    },
    write: (text, now, at) => books.write(text, now, at),
    same: (at, from, to) => books.same(at, from, to),
  });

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
  app.on("files", (e) => books.changed(e.workspace));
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
  // A notebook on the web: whether an address leads to one that can be read, and the reader's own copy of it.
  app.route("GET", "/api/cells/web", async (c) => {
    const at = notebookAt(c.query("url"));
    if (!at) throw new Fail(404, "That is not the address of a notebook.");
    const { ref, title, courseTitle } = await books.web.doc(at.ref);
    return { ref, title, by: courseTitle, url: at.page };
  });
  app.route("GET", "/api/cells/taken/:workspace", (c) => ({
    path: copyOf(spaces.dir(c.params.workspace), c.query("ref")),
  }));
  app.route("POST", "/api/cells/take/:workspace", async (c) => ({
    path: await books.take(c.params.workspace, String((await c.json()).ref ?? "")),
  }));
  app.route("GET", "/api/cells/page/:workspace", async (c) => {
    const b = books.get(c.params.workspace, c.query("path"));
    if (!b) throw new Fail(410, "The session it lived in has ended.");
    const from = Math.max(0, Number(c.query("from")) || 0);
    return b.page(c.query("of"), from, Math.min(1000, Number(c.query("count")) || 200));
  });
}
