// One language server for one workspace, shared by every window that has it open.
//
// Windows come and go: a second one, a reload, a dropped tunnel. The server stays. So it is introduced once, here, and
// every window's text of a document is kept apart. The server always holds the text of the window that spoke last, and
// its problems go to the windows that show exactly that text.
import { spawn, type ChildProcess } from "node:child_process";
import { readFileSync, statSync } from "node:fs";
import type { Readable } from "node:stream";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath, pathToFileURL } from "node:url";
import type { WebSocket } from "ws";
import type { ServerState } from "../../../shared/lsp.ts";
import { searchPath, type Tools } from "../../tools.ts";
import { capabilities } from "./capabilities.ts";
import { calls, signatures, specs, type Place, type Spec } from "./servers.ts";
import { offers } from "./slips.ts";

export type Message = {
  id?: number | string;
  method?: string;
  params?: any;
  result?: any;
  error?: { code: number; message: string };
};
type Doc = {
  text: string;
  /** What the server was given for it. */ given: string;
  version: number;
  lang: string;
  tail: string;
  /** Found by the compiler after a save, for each program the file belongs to. */ checked: Map<string, any[]>;
  /** The version it was at when the compiler read it. */ known?: number;
};
export type Window = { ws: WebSocket; texts: Map<string, string>; asked: Map<number | string, number> };
const link = (path: string) => pathToFileURL(path).href;
const place = (uri: string) => {
  try {
    return fileURLToPath(uri);
  } catch {
    return null;
  }
};

function offset(text: string, at: { line: number; character: number }) {
  let i = 0;
  for (let n = at.line; n > 0; n--) {
    const e = text.indexOf("\n", i);
    if (e < 0) return text.length;
    i = e + 1;
  }
  const e = text.indexOf("\n", i);
  return Math.min(i + at.character, e < 0 ? text.length : e);
}
/** A text after the editor's changes, which come in order, each on top of the one before. */
export function applied(text: string, changes: { range?: any; text: string }[]) {
  for (const c of changes)
    text = c.range
      ? text.slice(0, offset(text, c.range.start)) + c.text + text.slice(offset(text, c.range.end))
      : c.text;
  return text;
}

/** Where a complaint stands after changes elsewhere in the text. Nothing when they touch a line that it is about. */
export function moved(d: any, changes: { range?: any; text: string }[]) {
  d = structuredClone(d);
  const all = [d, ...(d.fixes ?? []).flatMap((f: any) => f.edits)];
  for (const { range: r, text } of changes) {
    if (!r) return;
    const by = text.split("\n").length - 1 - (r.end.line - r.start.line);
    // Whole lines that come or go leave the next one as it is.
    const whole = !r.end.character && (text.endsWith("\n") || (!text && !r.start.character));
    for (const x of all)
      if (x.range.start.line >= r.end.line + (whole ? 0 : 1))
        x.range = {
          start: { ...x.range.start, line: x.range.start.line + by },
          end: { ...x.range.end, line: x.range.end.line + by },
        };
      else if (x.range.end.line >= r.start.line) return;
  }
  return d;
}

/** How long a question waits for the server to know its surroundings. */
const PATIENCE = 6000;
const HOLD = 1500; // ms; that long a new server hears nothing of the texts, while it is found out what is around them
/** What a server calls the work of reading all files. */
const reads = /index|load|graph|scan|workspace/i;
/** Takes messages out of a stream. Large ones arrive in many pieces, which are joined once. */
function frames(stream: Readable, take: (m: Message) => void) {
  let parts: Buffer[] = [];
  let size = 0;
  let need = 0;
  stream.on("data", (d: Buffer) => {
    parts.push(d);
    size += d.length;
    if (size < need) return;
    let b = parts.length > 1 ? Buffer.concat(parts) : parts[0];
    need = 0;
    for (let h; (h = b.indexOf("\r\n\r\n")) >= 0;) {
      const end = h + 4 + Number(/content-length: *(\d+)/i.exec(b.toString("latin1", 0, h))?.[1] || 0);
      if (b.length < end) {
        need = end;
        break;
      }
      const body = b.toString("utf8", h + 4, end);
      b = b.subarray(end);
      if (body)
        try {
          take(JSON.parse(body));
        } catch (e) {
          console.error("A language server's message was not understood:", e);
        }
    }
    parts = b.length ? [b] : [];
    size = b.length;
  });
}

/** A text of the desk's own, in which it asks what the reader will ask. No file has this name. */
const ASIDE = "untitled:aside.py";

export class Session {
  readonly name: string;
  readonly dir: string;
  state: ServerState = { phase: "starting" };
  windows = new Set<Window>();
  place: Place;
  log: string[] = [];
  private spec: Spec;
  private tools: Tools;
  private docs = new Map<string, Doc>();
  private problems = new Map<string, any[]>();
  private showing = new Set<string>();
  private list?: string[];
  private child?: ChildProcess;
  private live = false;
  /** Whether it has been asked for the first time what takes longest then. */
  private begun = false;
  private launching = false;
  private turn = 0;
  private next = 1;
  private waiting = new Map<number, (m: Message) => void>();
  private asking = new Map<string, (m: Message) => void>();
  private actor?: Window;
  private crashes = 0;
  private since = 0;
  private told = "";
  private work = new Map<string, string>();
  /** When it was last given files to read, and when it last had read them all. */
  private fed = 0;
  private went = 0;
  /** It was told of files that came or went, and has not been given its nudge since (`nudge` in servers.ts). */
  private owed = false;
  private timers = new Map<string, NodeJS.Timeout>();
  private ended?: () => void;
  /** Whether it knows its surroundings: which Python, and what that has. Until then it would say that there is nothing. */
  private settled: Promise<unknown> = Promise.resolve();
  private wanted = new Set<string>();
  /** The file that was opened or written in last. */
  private last = "";
  private unsure = false;
  /** Files of libraries, as the server has them. */
  private lent = new Map<string, string>();
  /** What the server has found, before anything was made of it. */
  private raw = new Map<string, any[]>();
  /** The last lists of suggestions, as the server gave them. The window gets a number for each, and asks for the rest by it. */
  private lists = new Map<number, any[]>();

  constructor(
    o: Pick<Place, "dir" | "tools" | "packages" | "libs" | "python" | "offers" | "byHand" | "files"> & {
      name: string;
      ended?: () => void;
    },
  ) {
    this.name = o.name;
    this.dir = o.dir;
    this.tools = o.tools;
    this.spec = specs[o.name];
    this.ended = o.ended;
    this.place = {
      dir: o.dir,
      tools: o.tools,
      packages: o.packages,
      libs: o.libs,
      python: o.python,
      offers: o.offers,
      byHand: o.byHand,
      memo: {},
      files: () => (this.list ??= o.files()),
      open: () => [...this.docs.keys()],
      texts: () => [...this.docs.values()].map((d) => d.text),
      front: () => this.docs.get(this.last)?.text ?? "",
      follow: () => this.follow(),
      again: () => this.again(),
      tell: (what) => {
        if (what) this.work.set("desk", what);
        else this.work.delete("desk");
        this.every({ method: "ocsr/work", params: { message: this.busy } });
      },
    };
  }
  /** Finds out what is around the texts, which may be other than it was. */
  private settle(more = false) {
    const { later } = this.spec;
    if (!later) return;
    const turn = this.turn;
    const mine = (this.settled = (more ? this.settled : Promise.resolve())
      .then(() => later(this.place, more))
      .then(
        () => {
          if (turn !== this.turn) return;
          this.follow();
          this.lend();
        },
        (e) => this.note(e.message),
      )
      .then(() => {
        if (this.settled !== mine) return;
        this.unsure = false;
        this.again();
      })
      // Every question waits for this, and would fail with it.
      .catch((e) => this.note(e.stack ?? e.message)));
  }
  /** Gives the server some files of the libraries in another form, as if somebody had them open. */
  private lend() {
    if (!this.live) return;
    const now = this.spec.lent?.(this.place, [...this.wanted]) ?? new Map<string, string>();
    const say = (method: string, params: any) => this.write(this.child, { method, params }, true);
    for (const path of this.lent.keys())
      if (!now.has(path)) {
        this.lent.delete(path);
        if (!this.docs.has(path)) say("textDocument/didClose", { textDocument: { uri: link(path) } });
      }
    for (const [path, text] of now) {
      if (this.lent.get(path) === text) continue;
      this.lent.set(path, text);
      const textDocument = { uri: link(path), languageId: "python", version: this.next++, text };
      say("textDocument/didOpen", { textDocument });
    }
  }
  private again() {
    for (const [path, list] of this.raw) if (this.docs.has(path)) this.found(path, list);
  }
  /** `import torch` was written: that may need another Python. While it is being typed there are `t`, `to` and `tor` too. */
  private wants(text: string, now = true) {
    const more = this.spec.wants?.(text).filter((m) => !this.wanted.has(m)) ?? [];
    for (const m of more) this.wanted.add(m);
    if (!more.length) return;
    this.lend(); // before it reads the text that needs them
    // Until it is clear whether another has it, nobody is told that it is not here.
    this.unsure = !!this.spec.later;
    if (now) this.soon("wants", this.held ? 0 : 150, () => this.live && this.settle(true));
  }
  /** One timer per purpose; setting it again moves it. */
  private soon(what: string, ms: number, f: () => unknown) {
    clearTimeout(this.timers.get(what));
    this.timers.set(
      what,
      setTimeout(() => {
        this.timers.delete(what);
        void f();
      }, ms),
    );
  }
  note(line: string) {
    this.log.push(`${new Date().toTimeString().slice(0, 8)}  ${line.trimEnd()}`);
    if (this.log.length > 800) this.log.splice(0, 200);
  }

  /* ── The server's life ───────────────────────────────────────────────── */

  async start() {
    const turn = ++this.turn;
    clearTimeout(this.timers.get("again"));
    this.timers.delete("again");
    this.launching = true;
    try {
      this.tell({ phase: "starting", message: this.state.message });
      const l = await this.spec.launch(this.place);
      if (turn !== this.turn) return;
      const p = spawn(l.cmd, l.args, {
        cwd: this.dir,
        env: { ...process.env, PATH: searchPath.join(":"), ...l.env },
        detached: true,
        stdio: ["pipe", "pipe", "pipe"],
      });
      this.child = p;
      this.went = 0;
      this.launching = false;
      this.note(`Started ${l.cmd}`);
      const over = (why: string) => {
        if (this.child === p && turn === this.turn) this.fell(why);
      };
      p.on("error", (e) => over(e.message));
      p.on("exit", (code, signal) => over(signal ? `ended by ${signal}` : `ended with ${code}`));
      p.stdin.on("error", () => {});
      p.stderr.on("data", (d) =>
        String(d)
          .split("\n")
          .filter((x) => x.trim())
          .forEach((x) => this.note(x)),
      );
      frames(p.stdout, (m) => this.child === p && this.heard(m));
      // What is around the texts is found out while it starts.
      for (const d of this.docs.values()) this.wants(d.text, false);
      this.settle();
      const r = await Promise.race([
        this.ask("initialize", {
          processId: process.pid,
          clientInfo: { name: "ocsr" },
          rootPath: this.dir,
          rootUri: link(this.dir),
          workspaceFolders: [{ uri: link(this.dir), name: this.dir.split("/").pop() }],
          capabilities: capabilities(!!this.spec.pull),
          initializationOptions: l.init,
        }),
        sleep(60_000, null, { ref: false }),
      ]);
      if (turn !== this.turn || this.child !== p) return;
      if (!r?.result) {
        this.note(r?.error?.message || "It did not answer within a minute.");
        return this.kill(p);
      }
      this.say("initialized", {});
      this.live = true;
      this.since = this.fed = Date.now();
      this.told = "";
      this.follow();
      if (this.spec.later) {
        this.held = [];
        const until = Date.now() + HOLD;
        void (async () => {
          for (let s; s !== this.settled && turn === this.turn;)
            await Promise.race([(s = this.settled), sleep(until - Date.now(), null, { ref: false })]);
          if (turn === this.turn) this.release();
        })();
      }
      for (const d of this.docs.values()) this.wants(d.text);
      for (const [path, d] of this.docs) this.open(path, d);
      this.tell({
        phase: "ready",
        version: (await this.tools.ensure(this.spec.tool)).version,
        caps: r.result.capabilities,
      });
    } catch (e: any) {
      if (turn !== this.turn) return;
      this.launching = false;
      this.note(e.message);
      this.tell({ phase: "failed", message: e.message });
      this.soon("again", 60_000, () => this.windows.size && this.start()); // the network may be back
    }
  }
  /** It ended without being asked to. Starts again, waiting longer each time it happens quickly. */
  private fell(why: string) {
    const p = this.child;
    this.down();
    if (p) this.kill(p);
    this.note(`${this.name} ${why}`);
    if (Date.now() - this.since > 120_000) this.crashes = 0;
    const wait = [300, 1500, 5000, 15_000, 30_000][this.crashes++];
    if (wait === undefined)
      return this.tell({ phase: "failed", message: `${this.name} keeps stopping. Its log may say why.` });
    this.tell({ phase: "starting", message: `${this.name} stopped and is starting again` });
    if (this.windows.size) this.soon("again", wait, () => this.start());
  }
  private down() {
    this.live = false;
    this.owed = false;
    this.begun = false;
    this.held = undefined;
    this.asideText = "";
    this.lent.clear();
    this.child = undefined;
    this.showing.clear();
    this.work.clear();
    for (const f of this.waiting.values()) f({ result: null });
    this.waiting.clear();
    for (const d of this.docs.values()) d.checked.clear();
  }
  private kill(p: ChildProcess) {
    try {
      process.kill(-p.pid!, "SIGKILL");
    } catch {
      /* already gone */
    }
  }
  async stop() {
    this.turn++;
    this.launching = false;
    for (const t of this.timers.values()) clearTimeout(t);
    this.timers.clear();
    const p = this.child;
    const polite = this.live;
    if (!p) return;
    this.live = false;
    if (polite) {
      const gone = new Promise((r) => p.once("exit", r));
      await Promise.race([this.ask("shutdown"), gone, sleep(700, null, { ref: false })]);
      this.write(p, { method: "exit" });
      await Promise.race([gone, sleep(400, null, { ref: false })]);
    }
    if (this.child === p) this.down();
    this.kill(p);
  }
  async restart() {
    this.crashes = 0;
    await this.stop();
    this.note("Restarted by you");
    this.state = { phase: "starting" };
    await this.start();
  }

  /* ── Talking to it ───────────────────────────────────────────────────── */

  /** What is said of texts before it is clear what is around them. A server that hears of them earlier reads them twice: with one
   *  Python and with another, all of a library and then the part that is needed. */
  private held?: Message[];
  private release() {
    const { held } = this;
    if (!held) return;
    this.held = undefined;
    this.follow();
    this.lend();
    for (const m of held) this.write(this.child, m);
  }
  private write(p: ChildProcess | undefined, m: Message, now = false) {
    if (!p?.stdin?.writable) return;
    if (this.held && !now && /^(textDocument|completionItem)\//.test(m.method ?? "")) return void this.held.push(m);
    const s = JSON.stringify({ jsonrpc: "2.0", ...m });
    p.stdin.write(`Content-Length: ${Buffer.byteLength(s)}\r\n\r\n${s}`);
  }
  say(method: string, params?: any) {
    this.write(this.child, { method, params });
  }
  /** Asks the server. The answer is a message with `result` or `error`; when the server dies, an empty result. */
  ask(method: string, params?: any, onId?: (id: number) => void) {
    return new Promise<Message>((done) => {
      const id = this.next++;
      onId?.(id);
      if (!this.child) return done({ result: null });
      this.waiting.set(id, done);
      this.write(this.child, { id, method, params });
    });
  }

  private heard(m: Message) {
    const p = m.params;
    if (m.method === undefined) {
      const f = this.waiting.get(m.id as number);
      this.waiting.delete(m.id as number);
      return f?.(m);
    }
    if (m.id !== undefined)
      return void this.answer(m).then((result) => this.write(this.child, { id: m.id, result: result ?? null }));
    if (m.method === "textDocument/publishDiagnostics") {
      const path = place(p.uri);
      if (path && this.lent.has(path) && !this.docs.has(path)) return; // nobody looks at it
      if (path && this.showing.has(path)) this.hide(path);
      else if (path && (!this.spec.shown || this.docs.has(path))) this.found(path, p.diagnostics);
      // It has read a text, and the reader is still looking at it.
      if (this.spec.first && !this.begun && path && this.docs.has(path)) {
        this.begun = true;
        const position = { line: 0, character: 0 };
        void this.ask(this.spec.first, { textDocument: { uri: p.uri }, position, context: { triggerKind: 1 } });
      }
    } else if (m.method === "$/progress") {
      const v = p.value || {};
      const title = v.title || this.work.get(p.token)?.split("\t")[0] || "";
      const more =
        v.percentage !== undefined ? `${Math.round(v.percentage)}%` : /^\d+\/\d+/.exec(v.message || "")?.[0] || "";
      if (v.kind === "end") {
        this.work.delete(p.token);
        if (reads.test(title)) {
          this.went = Date.now();
          if (this.owed) this.nudge(500);
        }
      } else this.work.set(p.token, `${title}\t${more}`);
      if (!this.timers.has("work"))
        this.soon("work", 300, () => this.every({ method: "ocsr/work", params: { message: this.busy } }));
    } else if (m.method === "window/logMessage" || m.method === "window/showMessage") {
      if (p.type <= 2) this.note(p.message);
    }
  }
  /** Where a name is used is known only when every file has been read. Asked sooner, clangd renames in some and leaves the others.
   *  Says whether they have been read. */
  private async read(most: number) {
    for (const end = Date.now() + most; this.live && Date.now() < end;) {
      const long = Date.now() - this.fed;
      // Quiet can also mean that a slow machine has not begun. One that always says when it is done is waited for, unless
      // it was only told of something that leaves it nothing to read.
      const done = this.spec.tells ? this.went >= this.fed || (this.went > 0 && long > 2000) : long > 300;
      if (done && !this.owed && ![...this.work.values()].some((w) => reads.test(w))) return true;
      await sleep(40);
    }
    return false;
  }
  get busy() {
    return [...this.work.values()].at(-1)?.replace("\t", " ").trim() || "";
  }
  private async answer(m: Message): Promise<any> {
    const p = m.params;
    if (m.method === "workspace/configuration") {
      const all = this.spec.settings?.(this.place) || {};
      return p.items.map((i: any) =>
        i.section ? (all[i.section] ?? i.section.split(".").reduce((o: any, k: string) => o?.[k], all) ?? null) : all,
      );
    }
    if (m.method === "workspace/workspaceFolders") return [{ uri: link(this.dir), name: this.dir.split("/").pop() }];
    if (m.method === "workspace/diagnostic/refresh") {
      for (const path of this.docs.keys()) this.pull(path, 50);
      return null;
    }
    if (/^workspace\/\w+\/refresh$/.test(m.method!)) {
      this.every({ method: m.method });
      return null;
    }
    if (m.method === "window/showDocument") return { success: false };
    // An edit the server wants to make goes to the window that asked for it.
    if (m.method === "workspace/applyEdit" && this.actor && this.windows.has(this.actor)) {
      const id = "s" + this.next++;
      const w = this.actor;
      const r = await Promise.race([
        new Promise<Message>((done) => {
          this.asking.set(id, done);
          this.send(w, { id, method: m.method, params: p });
        }),
        sleep(20_000, null, { ref: false }),
      ]);
      this.asking.delete(id);
      return r?.result ?? { applied: false };
    }
    return m.method === "workspace/applyEdit" ? { applied: false } : null;
  }

  /* ── Documents ───────────────────────────────────────────────────────── */

  private tail(text: string) {
    return this.spec.tail?.(this.place, text) || "";
  }
  private open(path: string, d: Doc) {
    this.hide(path);
    d.version = 1;
    d.given = this.lent.get(path) ?? this.spec.seen?.(d.text, path) ?? d.text;
    d.tail = this.tail(d.text);
    this.say("textDocument/didOpen", {
      textDocument: { uri: link(path), languageId: d.lang, version: 1, text: d.given + d.tail },
    });
    this.pull(path, 20);
    this.check(path);
    this.ahead(path, 0);
  }
  /** Lets the server find out now what it will be asked for soon. */
  private ahead(path: string, ms: number) {
    const { warm } = this.spec;
    if (!warm) return;
    this.soon("ahead" + path, ms, async () => {
      await this.settled;
      const text = this.docs.get(path)?.text;
      if (this.live && text !== undefined) await warm(this.place, this, text).catch((e) => this.note(e.message));
    });
  }
  private asides: Promise<Message | undefined> = Promise.resolve(undefined);
  private asideText = "";
  /** Asks about a text that is nobody's. One after the other: each takes the place of the one before. */
  aside(text: string, position: { line: number; character: number }, method: string) {
    return (this.asides = this.asides.then(() => {
      if (!this.live) return;
      const uri = ASIDE;
      const document = { uri, languageId: "python", version: this.next, text };
      if (!this.asideText) this.say("textDocument/didOpen", { textDocument: document });
      else if (this.asideText !== text)
        this.say("textDocument/didChange", {
          textDocument: { uri, version: this.next },
          contentChanges: [{ text }],
        });
      this.asideText = text;
      return this.ask("textDocument/" + method, { textDocument: { uri }, position });
    }));
  }
  /** Gives the server one window's text, unless it has it already. */
  private front(w: Window, path: string) {
    const mine = w.texts.get(path);
    const d = this.docs.get(path);
    if (!d || mine === undefined || d.text === mine) return;
    this.changed(path, d, mine, [{ text: mine }]);
  }
  private changed(path: string, d: Doc, text: string, contentChanges: any[]) {
    this.last = path;
    const same = d.given === d.text;
    d.text = text;
    d.version++;
    for (const [program, list] of d.checked)
      d.checked.set(
        program,
        list.flatMap((x) => moved(x, contentChanges) ?? []),
      );
    if (!this.live) return;
    d.given = this.lent.get(path) ?? this.spec.seen?.(text, path) ?? text;
    if (!same || d.given !== text) contentChanges = [{ text: d.given }];
    const tail = this.tail(text);
    if (tail !== d.tail || (tail && !contentChanges[0].range)) contentChanges = [{ text: text + (d.tail = tail) }];
    this.say("textDocument/didChange", { textDocument: { uri: link(path), version: d.version }, contentChanges });
    if (this.spec.pull) for (const other of this.docs.keys()) this.pull(other, other === path ? 120 : 500);
    this.wants(text);
    this.ahead(path, 600);
  }
  private leave(path: string) {
    if ([...this.windows].some((w) => w.texts.has(path))) return;
    if (this.spec.pull) this.found(path, []);
    this.docs.delete(path);
    this.problems.delete(path);
    this.raw.delete(path);
    if (this.live) {
      if (!this.lent.has(path)) this.say("textDocument/didClose", { textDocument: { uri: link(path) } });
      this.follow();
    }
  }
  private pull(path: string, ms: number) {
    if (this.spec.pull)
      this.soon("pull" + path, ms, async () => {
        const d = this.docs.get(path);
        if (!this.live || !d) return;
        const v = d.version;
        const list = await this.spec.pull!({ place: this.place, session: this, path, text: d.text });
        // While it looked, the text may have moved on, and then it is asked again.
        if (list && this.docs.get(path)?.version === v) this.found(path, list);
      });
  }
  private check(path: string) {
    if (this.spec.check && path.startsWith(this.dir + "/"))
      this.soon("check" + path, 50, async () => {
        const d = this.docs.get(path);
        const v = d?.version;
        const r = d && (await this.spec.check!(this.place, path).catch(() => undefined));
        if (!r || this.docs.get(path)?.version !== v) return;
        if (!r.partly) d.known = v;
        for (const [p, doc] of this.docs) {
          const mine = r.found.filter((x) => x.path === p);
          if (!mine.length && !doc.checked.has(r.program)) continue;
          doc.checked.set(r.program, mine);
          this.publish(p);
        }
      });
  }
  private found(path: string, list: any[]) {
    if (this.spec.doubtful) {
      this.raw.set(path, list);
      if (this.unsure) list = list.filter((d) => !this.spec.doubtful!(d));
    }
    const text = this.docs.get(path)?.text;
    // They may be about a text that was longer.
    const lines = text?.split("\n").length ?? Infinity;
    list = list.filter((d) => d.range.start.line < lines);
    if (this.spec.fitting && text !== undefined) list = this.spec.fitting(list, text, path, this.place);
    this.problems.set(
      path,
      this.spec.diagnose ? list.map((d) => this.spec.diagnose!(d, list, text ?? "")).filter(Boolean) : list,
    );
    this.publish(path);
  }
  private publish(path: string, only?: Window) {
    const d = this.docs.get(path);
    const checked = [...(d?.checked.values() ?? [])].flat();
    // What is wrong with the grammar the compiler says better, of the text that it has read.
    const broken = d?.known === d?.version && checked.some((x) => x.severity === 1);
    // So it does of anything that both have the same number for.
    const known = d?.known === d?.version;
    const numbers = new Set(checked.map((x) => known && /^E\d+$/.test(x.code) && `${x.range.start.line} ${x.code}`));
    const theirs = (this.problems.get(path) ?? []).filter(
      (x) =>
        !(broken && /^Syntax Error: /.test(x.said ?? "")) &&
        !numbers.has(`${x.range.start.line} ${x.code?.value ?? x.code}`),
    );
    // What is said twice of a line stands there once, as the more serious of the two: rust-analyzer sends a hint for the
    // macro and then the error for what stands in its brackets.
    const once = new Map<string, any>();
    for (const x of [...checked, ...theirs]) {
      const k = `${x.range.start.line} ${x.message}`;
      if (!((once.get(k)?.severity ?? 5) <= (x.severity ?? 1))) once.set(k, x);
    }
    const diagnostics = [...once.values()];
    for (const w of only ? [only] : this.windows)
      if (!d || w.texts.get(path) === d.text)
        this.send(w, { method: "textDocument/publishDiagnostics", params: { uri: link(path), diagnostics } });
  }
  /** Settings that depend on the files, sent when they are different from last time. */
  private follow() {
    const s = this.live && this.spec.settings?.(this.place);
    const now = JSON.stringify(s);
    if (!s || now === this.told) return false;
    this.told = now;
    this.fed = Date.now();
    this.say("workspace/didChangeConfiguration", { settings: s });
    return true;
  }
  /** Wakes a server that has read new files, and may not have taken them in. */
  private nudge(ms: number) {
    this.owed = true;
    this.soon("nudge", ms, () => {
      this.owed = false;
      if (!this.live) return;
      this.spec.nudge!(this.place);
      this.follow();
    });
  }
  /** Opens closed files until they are read, so that names are not looked up where they no longer are. One that is gone is shown empty. */
  private show(paths: string[]) {
    for (const path of paths.filter((p) => this.spec.shown?.test(p) && !this.docs.has(p)).slice(0, 200)) {
      let text = "";
      try {
        if (statSync(path).size > 1 << 20) continue;
        text = readFileSync(path, "utf8");
      } catch {}
      this.hide(path);
      this.showing.add(path);
      this.say("textDocument/didOpen", { textDocument: { uri: link(path), languageId: "", version: 0, text } });
    }
  }
  private hide(path: string) {
    if (this.showing.delete(path)) this.say("textDocument/didClose", { textDocument: { uri: link(path) } });
  }
  /** Files changed on disk, by us or by anything else. Null: so many at once that one has to look what came and went. */
  files(paths: string[] | null) {
    const known = new Set(this.list || []);
    this.list = undefined;
    if (!this.live) return;
    const now = new Set(this.place.files());
    const changes = (paths ?? [...now.symmetricDifference(known)].slice(0, 3000))
      .filter((p) => now.has(p) || known.has(p))
      // Of a text that is open it has every letter already. Told of a change on disk after each save, basedpyright forgets all
      // it has found out about the libraries, and the next `torch.` takes a second again.
      .filter((p) => !(this.docs.has(p) && now.has(p) && known.has(p)))
      .map((p) => ({ uri: link(p), type: !now.has(p) ? 3 : known.has(p) ? 2 : 1 }));
    const along = this.spec.along?.(changes.map((c) => place(c.uri)!)) ?? [];
    if (along.length) void this.packages(along);
    if (changes.length) this.say("workspace/didChangeWatchedFiles", { changes });
    // It may have nothing to read of what went, and would not say that it is done.
    if (this.follow() && this.spec.nudge) this.nudge(700);
    this.spec.files?.(this.place);
    this.show(changes.filter((c) => c.type > 1).map((c) => place(c.uri)!));
    if (this.spec.pull) for (const p of this.docs.keys()) this.pull(p, 200);
  }

  /** A program that runs has put more places on Python's path: its modules are known from there on. */
  path(paths: string[]) {
    this.place.memo.path = [...new Set([...(this.place.memo.path ?? []), ...paths])].slice(-20);
    if (this.live) this.follow();
  }
  /** The reader has run something here for the first time, and the server may do more than read. */
  allowed() {
    if (!this.live) return;
    this.follow();
    for (const p of this.docs.keys()) this.check(p);
  }
  /** Packages came or went, or a whole environment, which may change which Python this is. */
  async packages(paths: string[]) {
    if (!this.live) return;
    this.settle();
    await this.settled;
    this.say("workspace/didChangeWatchedFiles", { changes: paths.map((p) => ({ uri: link(p), type: 1 })) });
    // By itself it would wait five seconds for more of them. Settings, also those it has, make it look at once.
    this.told = "";
    this.follow();
    for (const p of this.docs.keys()) {
      this.pull(p, 100);
      this.check(p);
    }
  }

  /* ── Windows ─────────────────────────────────────────────────────────── */

  private send(w: Window, m: Message) {
    if (w.ws.readyState === 1) w.ws.send(JSON.stringify(m));
  }
  private every(m: Message) {
    for (const w of this.windows) this.send(w, m);
  }
  private tell(s: ServerState) {
    this.state = s;
    this.every({ method: "ocsr/state", params: s });
  }

  join(ws: WebSocket) {
    const w: Window = { ws, texts: new Map(), asked: new Map() };
    this.windows.add(w);
    clearTimeout(this.timers.get("idle"));
    this.send(w, { method: "ocsr/state", params: this.state });
    if (this.busy) this.send(w, { method: "ocsr/work", params: { message: this.busy } });
    for (const path of this.problems.keys()) if (!this.docs.has(path)) this.publish(path, w);
    if (!this.child && !this.launching && !this.timers.has("again")) void this.start();
    ws.on("message", (d) => {
      let m: Message;
      try {
        m = JSON.parse(String(d));
      } catch {
        return;
      }
      this.receive(w, m);
    });
    ws.on("close", () => {
      this.windows.delete(w);
      for (const id of w.asked.values()) this.say("$/cancelRequest", { id });
      // A reload or a dropped tunnel comes back within seconds and finds everything as it was.
      this.soon("tidy", 20_000, () => {
        for (const p of [...this.docs.keys()]) this.leave(p);
      });
      if (!this.windows.size) this.soon("idle", 3 * 60_000, () => this.end());
    });
    return w;
  }
  private async end() {
    await this.stop();
    this.ended?.();
  }

  /** Requests other parts of the server answer themselves, e.g. "ocsr/docs". */
  own: Record<string, (path: string, params: any) => Promise<any>> = {};
  private receive(w: Window, m: Message) {
    const p = m.params;
    const path = p?.textDocument?.uri ? place(p.textDocument.uri) : null;
    if (path) p.textDocument.uri = link(path);
    if (m.method === undefined) return this.asking.get(String(m.id))?.(m);
    if (m.method === "ocsr/restart") return void this.restart();
    if (m.method === "$/cancelRequest") {
      const id = w.asked.get(p.id);
      if (id !== undefined) this.say("$/cancelRequest", { id });
      return;
    }
    if (m.id === undefined) {
      if (!path) return;
      const d = this.docs.get(path);
      const old = w.texts.get(path);
      if (m.method === "textDocument/didOpen") {
        const { text, languageId } = p.textDocument;
        const alone = ![...this.windows].some((o) => o !== w && o.texts.has(path));
        w.texts.set(path, text);
        if (!d) {
          const n: Doc = { text, given: text, lang: languageId, version: 1, tail: "", checked: new Map() };
          this.docs.set(path, n);
          this.last = path;
          if (this.live) {
            this.wants(text);
            this.follow();
            this.open(path, n);
          }
        } else {
          if (alone) this.front(w, path);
          if (d.text === text) this.publish(path, w);
        }
      } else if (m.method === "textDocument/didChange" && d && old !== undefined) {
        const text = applied(old, p.contentChanges);
        w.texts.set(path, text);
        this.changed(path, d, text, d.text === old ? p.contentChanges : [{ text }]);
      } else if (m.method === "textDocument/didClose") {
        w.texts.delete(path);
        this.leave(path);
      } else if (m.method === "textDocument/didSave" && d) {
        this.front(w, path);
        if (this.live) this.say(m.method, { textDocument: { uri: link(path) } });
        this.check(path);
      }
      return;
    }
    if (path) this.front(w, path);
    if (m.method === "textDocument/codeAction") for (const d of p.context.diagnostics) if (d.said) d.message = d.said;
    this.actor = w;
    const mend = m.method === "textDocument/signatureHelp" ? signatures : this.spec.mend?.[m.method];
    const own = this.own[m.method];
    if (m.method === "completionItem/resolve") Object.assign(p, this.whole(p));
    const ours = m.method === "textDocument/codeAction" ? offers(p) : [];
    let answered = false;
    const reply = (r: Message) => {
      if (answered) return;
      answered = true;
      w.asked.delete(m.id!);
      let result = (mend && r.result ? mend(r.result, w.texts.get(path!) ?? "", p) : r.result) ?? null;
      if (m.method === "textDocument/completion") result = this.slim(calls(result));
      if (r.error && !ours.length) return this.send(w, { id: m.id, error: r.error });
      if (m.method !== "textDocument/codeAction") return this.send(w, { id: m.id, result });
      // Compiler and server may both know a way: it stands there once.
      const all = new Map<string, any>();
      for (const a of [...ours, ...(result ?? [])]) {
        const title = a.title[0].toUpperCase() + a.title.slice(1);
        if (!all.has(title)) all.set(title, { ...a, title });
      }
      this.send(w, { id: m.id, result: [...all.values()] });
    };
    // Of what is not on this machine no server knows more. One that is busy is not waited for: after half a second the editor
    // drops the question as soon as a mark changes, and shows nothing.
    if (ours.some((a) => a.command?.command.startsWith("ocsr."))) setTimeout(() => reply({ result: null }), 250);
    if (own)
      return void own(path!, p).then(
        (result) => reply({ result }),
        (e) => {
          this.note(e.message);
          reply({ result: null });
        },
      );
    // A list that is not complete is still a list. A name that was changed in some files only is a broken program.
    const rename = m.method === "textDocument/rename";
    const everywhere =
      rename || /^(textDocument\/(references|implementation)|\w+Hierarchy\/(incoming|sub)\w+)$/.test(m.method);
    void (everywhere ? this.read(rename ? 120_000 : 20_000) : Promise.resolve(true)).then((read) => {
      if (rename && !read && this.live)
        return reply({
          error: {
            code: 1,
            message: `${this.name} is still reading the other files. Nothing was changed. Try again when it is done.`,
          },
        });
      const ask = () => this.ask(m.method!, p, (id) => w.asked.set(m.id!, id));
      const around = this.spec.around?.[m.method!];
      if (!around) return ask().then(reply);
      const text = (path && w.texts.get(path)) || "";
      return Promise.race([this.settled, sleep(PATIENCE, null, { ref: false })])
        .then(() => around({ place: this.place, session: this, path: path ?? "", text, params: p, ask }))
        .then(reply, (e) => {
          this.note(e.stack ?? e.message);
          reply({ result: null });
        });
    });
  }
  /** A list as the window needs it to show it: a thousand names say many times where they are from, and that has to come through
   *  the tunnel with each letter. */
  private slim(list: any) {
    const items: any[] = Array.isArray(list) ? list : (list?.items ?? []);
    if (!items.length) return list;
    const n = this.next++;
    this.lists.set(n, items);
    if (this.lists.size > 8) this.lists.delete(this.lists.keys().next().value!);
    const out = items.map((x, i) => (x.data === undefined ? x : { ...x, data: [n, i] }));
    return Array.isArray(list) ? out : { ...list, items: out };
  }
  private whole(item: any) {
    const [n, i] = Array.isArray(item.data) ? item.data : [];
    return this.lists.get(n)?.[i] ?? {};
  }
  /** What the server has found in a document, before anything was made of it. */
  said(path: string): any[] {
    return this.raw.get(path) ?? [];
  }
  /** The text the server holds for a document. */
  text(path: string) {
    return this.docs.get(path)?.text;
  }
}
