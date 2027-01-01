// The files of a workspace: read, write, move, watch. Every change leaves the version before it in the history.
import { isUtf8 } from "node:buffer";
import { randomBytes } from "node:crypto";
import {
  accessSync,
  closeSync,
  constants,
  createReadStream,
  existsSync,
  fdatasyncSync,
  mkdirSync,
  openSync,
  readdirSync,
  readFileSync,
  readSync,
  realpathSync,
  renameSync,
  rmSync,
  statSync,
  writeFileSync,
  writeSync,
  type Dirent,
} from "node:fs";
import { cp } from "node:fs/promises";
import { basename, dirname, join, relative } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import type { Entry } from "../../shared/types.ts";
import { langOf } from "../../shared/syntax.ts";
import type { App } from "../app.ts";
import { Fail, full, inside, sendFile } from "../http.ts";
import { odd, wipe } from "../plain.ts";
import { watchTree } from "../watch.ts";
import type { History } from "./history.ts";
import type { Workspaces } from "./workspaces.ts";

/** Folders nobody wants to see, search or keep: they are rebuilt. */
export const skip = new Set([
  ".ocsr",
  ".git",
  "node_modules",
  ".venv",
  "venv",
  "__pycache__",
  "target",
  ".zig-cache",
  ".pytest_cache",
  ".cache",
]);
/** So many entries are listed at once, the top levels first. More than that is a kernel, and nobody reads all of it. */
const LIMIT = 6000;
const FOLDER = 50_000;
const TEXT = 8 << 20;

const order = new Intl.Collator("en", { numeric: true });
/** A workspace's files as a tree. In a very large one the folders below its edge only say that they hold a `rest`: they are read
    when `open` names them, or something inside them. */
export function tree(dir: string, open: string[] = []): Entry[] {
  const want = new Set(open.flatMap((p) => p.split("/").map((_, i, all) => all.slice(0, i + 1).join("/"))));
  const top: Entry[] = [];
  const queue: { path: string; into: Entry[]; folder?: Entry }[] = [{ path: "", into: top }];
  let left = LIMIT;
  for (const { path, into, folder } of queue) {
    if (folder && left <= 0 && !want.has(path)) {
      delete folder.children;
      folder.rest = true;
      continue;
    }
    let all: Dirent[] = [];
    try {
      all = readdirSync(join(dir, path), { withFileTypes: true });
    } catch (e) {
      if (!path) throw e;
      continue; // gone meanwhile, or not ours to read
    }
    all = all
      .filter((e) => !skip.has(e.name) && !e.isSymbolicLink())
      .sort((a, b) => Number(b.isDirectory()) - Number(a.isDirectory()) || order.compare(a.name, b.name));
    const more = all.length - FOLDER;
    left -= Math.min(all.length, FOLDER);
    let odd = 0;
    for (const e of all.slice(0, FOLDER)) {
      const at = path ? `${path}/${e.name}` : e.name;
      const s = statSync(join(dir, at), { throwIfNoEntry: false });
      // Bytes that are no text are lost on the way here, and with them the way back to the file.
      if (!s && e.name.includes("\ufffd")) odd++;
      if (!s) continue;
      const x: Entry = { name: e.name, path: at, dir: e.isDirectory(), size: s.size, at: s.mtimeMs };
      into.push(x);
      if (x.dir) queue.push({ path: at, into: (x.children = []), folder: x });
    }
    if (odd)
      into.push({
        name: odd > 1 ? `${odd} more, with names that are no text` : "1 more, with a name that is no text",
        path: `${path}/\0odd`,
        dir: false,
        size: 0,
        at: 0,
        odd,
      });
    if (more > 0)
      into.push({ name: `${more.toLocaleString("en")} more`, path: `${path}/\0`, dir: false, size: 0, at: 0, more });
  }
  return top;
}
/** Every file by its path, the top levels first. */
export function names(dir: string, limit = 20_000): string[] {
  const out: string[] = [];
  const queue = [""];
  for (const path of queue) {
    if (out.length >= limit) break;
    try {
      for (const e of readdirSync(join(dir, path), { withFileTypes: true }))
        if (!skip.has(e.name) && (e.isDirectory() || e.isFile()))
          (e.isDirectory() ? queue : out).push(path ? `${path}/${e.name}` : e.name);
    } catch {}
  }
  return out.slice(0, limit);
}
/** For a text too long to be loaded: where every 500th line begins, from a place where one is known to begin. If none does any more, from the start. */
async function lines(file: string, from: number) {
  if (from) {
    const fd = openSync(file, "r");
    const b = Buffer.alloc(1);
    if (!readSync(fd, b, 0, 1, from - 1) || b[0] !== LF) from = 0;
    closeSync(fd);
  }
  const at: number[] = [];
  let n = 0;
  let end = from;
  let last = LF;
  for await (const b of createReadStream(file, { start: from, highWaterMark: 1 << 20 }) as AsyncIterable<Buffer>) {
    for (let i = b.indexOf(LF); i >= 0; i = b.indexOf(LF, i + 1)) if (++n % 500 === 0) at.push(end + i + 1);
    end += b.length;
    last = b[b.length - 1];
  }
  return { from, at, rest: (n % 500) + (last === LF ? 0 : 1), end };
}
const LF = 10;

export type Encoding = "utf-8" | "utf-8-bom" | "utf-16le" | "utf-16be" | "latin1";
/** The text in a file, or null when it holds something else. The encoding comes along so that saving does not change it. */
export function decode(b: Buffer): { text: string; encoding: Encoding } | null {
  if (b[0] === 0xff && b[1] === 0xfe) return { text: b.subarray(2).toString("utf16le"), encoding: "utf-16le" };
  if (b[0] === 0xfe && b[1] === 0xff && b.length % 2 === 0)
    return { text: Buffer.from(b.subarray(2)).swap16().toString("utf16le"), encoding: "utf-16be" };
  if (b.subarray(0, 8000).includes(0)) return null;
  if (b[0] === 0xef && b[1] === 0xbb && b[2] === 0xbf)
    return { text: b.subarray(3).toString("utf8"), encoding: "utf-8-bom" };
  return isUtf8(b)
    ? { text: b.toString("utf8"), encoding: "utf-8" }
    : { text: b.toString("latin1"), encoding: "latin1" };
}
export function encode(text: string, as: Encoding = "utf-8") {
  if (as === "utf-16le" || as === "utf-16be") {
    const b = Buffer.from("\ufeff" + text, "utf16le");
    return as === "utf-16le" ? b : b.swap16();
  }
  if (as === "latin1" && !/[^\0-\xff]/.test(text)) return Buffer.from(text, "latin1");
  return Buffer.from((as === "utf-8-bom" ? "\ufeff" : "") + text, "utf8");
}

/** A kind of file that is worked on as another text, as a notebook is on its cells. */
export type Guise = {
  /** What its encoding is called. */ name: string;
  is(path: string): boolean;
  /** Larger ones are not read. */ most: number;
  /** `lang`: its language, when that is not what the name says. Throws a Fail that says why it cannot be read; then it is
   *  shown as it is. */
  read(data: Buffer): { text: string; lang?: string };
  /** The file with this text in it. `done` hears when that is on the disk. */
  write(
    text: string,
    now: Buffer | null,
    at: { workspace: string; path: string },
  ): { data: Buffer; done?: (at: number) => void };
  /** Whether between these two times only that has changed which the text does not show. */
  same(at: { workspace: string; path: string }, from: number, to: number): boolean;
};

/** Writes a file whole or not at all: a crash halfway leaves the old one. */
function replace(file: string, data: Buffer, scratch: string) {
  const old = statSync(file, { throwIfNoEntry: false });
  if (old?.isDirectory()) throw new Fail(400, "That is a folder.");
  if (old && !old.isFile()) throw new Fail(400, `${basename(file)} is ${odd(file)}, and not a file.`);
  try {
    if (old) accessSync(file, constants.W_OK);
    else mkdirSync(dirname(file), { recursive: true });
    // A file with other names (hard links) keeps them only when it is written in place.
    if (old && old.nlink > 1) return writeFileSync(file, data);
    const real = old ? realpathSync(file) : file;
    const part = join(scratch, "part-" + randomBytes(6).toString("hex"));
    mkdirSync(scratch, { recursive: true });
    const fd = openSync(part, "wx", old ? old.mode & 0o777 : 0o666);
    try {
      for (let n = 0; n < data.length;) n += writeSync(fd, data, n);
      fdatasyncSync(fd);
    } finally {
      closeSync(fd);
    }
    try {
      renameSync(part, real);
    } catch (e: any) {
      rmSync(part, { force: true });
      if (e.code !== "EXDEV") throw e;
      writeFileSync(real, data);
    }
  } catch (e: any) {
    const name = basename(file);
    if (full(e)) throw new Fail(507, `The disk is full, so ${name} was not saved.`);
    if (["EACCES", "EPERM", "EROFS"].includes(e.code))
      throw new Fail(403, `${name} is read-only on disk, so it was not saved.`);
    if (["ENOTDIR", "EEXIST"].includes(e.code)) throw new Fail(409, `A file is in the way of ${name}.`);
    throw e;
  }
}

/** Why a folder cannot be kept when it is deleted, if it cannot: copying a whole kernel would take minutes and a gigabyte. */
function tooMuch(at: string) {
  if (!statSync(at, { throwIfNoEntry: false })?.isDirectory()) return "";
  if (existsSync(join(at, ".git"))) return "is a repository, and its history cannot be kept";
  let n = 0;
  let size = 0;
  for (const f of names(at, 3001)) {
    size += statSync(join(at, f), { throwIfNoEntry: false })?.size ?? 0;
    if (++n > 3000) return "holds thousands of files, too many to keep a copy of";
    if (size > 256 << 20) return "is too large to keep a copy of";
  }
  return "";
}
/** For other modules: change files through here, and what was there before stays in the history. */
export class Files {
  private spaces: Workspaces;
  private history: History;
  guises: Guise[] = [];
  constructor(spaces: Workspaces, history: History) {
    this.spaces = spaces;
    this.history = history;
    history.read = (path, data) => this.read(path, data);
    history.lean = (path, data) => {
      const t = this.guise(path) && this.read(path, data);
      return t && !t.broken ? Buffer.from(t.text) : data;
    };
  }
  guise(path: string) {
    return this.guises.find((g) => g.is(path));
  }
  /** What a file reads as, or null when it holds no text. `broken`: why it is not shown as what it should be. */
  read(path: string, data: Buffer): { text: string; encoding: string; lang?: string; broken?: string } | null {
    const g = this.guise(path);
    let broken: string | undefined;
    try {
      if (g) return { ...g.read(data), encoding: g.name };
    } catch (e: any) {
      if (!(e instanceof Fail)) throw e;
      broken = e.message;
    }
    const t = decode(data);
    return t && { ...t, ...(broken ? { broken } : {}) };
  }
  /** Puts a text into a file, as an editor has it: for some files that is not what stands on the disk. */
  write(id: string, path: string, text: string, o: { why?: string } = {}) {
    const g = this.guise(path);
    if (!g || /^\s*\{/.test(text)) return this.put(id, path, text, o);
    const f = inside(this.spaces.dir(id), path);
    const { data, done } = g.write(text, existsSync(f) ? readFileSync(f) : null, { workspace: id, path });
    const r = this.put(id, path, data, o);
    done?.(r.at);
    return r;
  }
  // Losing a version must never stop someone from saving.
  private past(f: () => unknown) {
    try {
      f();
    } catch (e) {
      if (e instanceof Fail) throw e;
      console.error("The history could not be written:", e);
    }
  }
  /** Files that somebody is writing in, by where they are. Each key is saved; the history and the other windows hear of it 0.7s after
   *  the last one, and every 3s of typing without a pause. */
  private typed = new Map<
    string,
    { id: string; path: string; data: Buffer; at: number; since: number; timer: NodeJS.Timeout }
  >();
  onSettled: (id: string, path: string) => unknown = () => {};
  typing = (file: string) => this.typed.has(file);
  /** Writes down what was typed until now: in one file, or in all of them. */
  settle(file?: string) {
    for (const [f, t] of file ? [[file, this.typed.get(file)] as const] : [...this.typed]) {
      if (!t) continue;
      clearTimeout(t.timer);
      this.typed.delete(f);
      this.past(() => this.history.keep(t.id, t.path, { data: t.data, at: Math.round(t.at) }));
      this.onSettled(t.id, t.path);
    }
  }
  /** `still`: nothing the history would show has changed. `typing`: one of many, while somebody writes. */
  put(id: string, path: string, data: Buffer | string, o: { why?: string; still?: boolean; typing?: boolean } = {}) {
    const dir = this.spaces.dir(id);
    const f = inside(dir, path);
    const b = typeof data === "string" ? Buffer.from(data) : data;
    if (f === dir) throw new Fail(400, "That file has no name.");
    const p = relative(dir, f);
    const was = this.typed.get(f);
    const now = o.typing && !o.why && statSync(f, { throwIfNoEntry: false });
    if (now) {
      // What stands there is kept first, unless it is what was typed a moment ago.
      if (was?.at !== now.mtimeMs) {
        this.settle(f);
        this.past(() => this.history.keep(id, p));
      }
      replace(f, b, join(dir, ".ocsr"));
      const at = statSync(f).mtimeMs;
      const since = this.typed.get(f)?.since ?? Date.now();
      clearTimeout(was?.timer);
      const timer = setTimeout(() => this.settle(f), Math.max(0, Math.min(700, since + 3000 - Date.now())));
      this.typed.set(f, { id, path: p, data: b, at, since, timer });
      return { at };
    }
    this.settle(f);
    if (!o.still)
      this.past(() => {
        this.history.keep(id, p, { why: o.why });
        this.history.keep(id, p, { data: b });
      });
    replace(f, b, join(dir, ".ocsr"));
    return { at: statSync(f).mtimeMs };
  }
  /** `sure`: also when it cannot be brought back. */
  remove(id: string, path: string, sure = false) {
    const dir = this.spaces.dir(id);
    const f = inside(dir, path);
    if (f === dir) throw new Fail(400, "Choose something inside the workspace.");
    this.settle();
    const much = !sure && tooMuch(f);
    if (much) throw new Fail(413, `${basename(f)} ${much}.`);
    if (!tooMuch(f)) this.past(() => this.history.gone(id, relative(dir, f)));
    rmSync(f, { recursive: true, force: true });
  }
}

export default function (app: App) {
  const spaces = app.use<Workspaces>("workspaces");
  const history = app.use<History>("history");
  const files = new Files(spaces, history);
  const at = (id: string, path: string) => inside(spaces.dir(id), path);
  app.offer("files", files);
  type Watched = {
    w: { close(): void };
    idle: NodeJS.Timeout;
    known: Set<string>;
    past: Map<string, NodeJS.Timeout>;
    touch(path: string): void;
  };
  const watchers = new Map<string, Watched>();
  /** What the tree lists. A folder stands there twice when its content is listed too: as itself and as "folder/". */
  const paths = (list: Entry[], into = new Set<string>(["/"])) => {
    for (const e of list) {
      into.add(e.path);
      if (e.children) paths(e.children, into.add(e.path + "/"));
    }
    return into;
  };

  // Watch a workspace while someone looks at it. The client asks again whenever it reads the tree.
  function observe(id: string, now: Entry[]) {
    const old = watchers.get(id);
    const stop = () => {
      const o = watchers.get(id);
      o?.w.close();
      o?.past.forEach(clearTimeout);
      watchers.delete(id);
    };
    const idle = () => setTimeout(stop, 15 * 60_000).unref();
    if (old) {
      clearTimeout(old.idle);
      old.idle = idle();
      old.known = paths(now);
      return;
    }
    const dir = spaces.dir(id);
    const changed = new Set<string>();
    const past = new Map<string, NodeJS.Timeout>();
    let timer: NodeJS.Timeout | undefined;
    let git: NodeJS.Timeout | undefined;
    let lately = 0;
    let quiet: NodeJS.Timeout | undefined;
    // A clone, an archive, another branch: hundreds of files within a moment are nobody's writing. The window hears once that much
    // has changed, and looks for itself. Nothing of it is copied into the history: whoever brought it can bring it again.
    const flood = (n: number) => {
      lately += n;
      setTimeout(() => (lately -= n), 3000).unref();
      if (lately <= 400) return false;
      past.forEach(clearTimeout);
      past.clear();
      const top = [...changed].filter((p) => !p.includes("/"));
      changed.clear();
      quiet ??= setTimeout(() => {
        quiet = undefined;
        if (!watchers.has(id)) return;
        const at = Object.fromEntries(
          top.map((p) => [p, statSync(join(dir, p), { throwIfNoEntry: false })?.mtimeMs ?? 0]),
        );
        app.emit("files", { workspace: id, paths: top, at, tree: true, many: true });
      }, 1200).unref();
      return true;
    };
    const tell = () => {
      timer = undefined;
      const me = watchers.get(id);
      if (!me) return;
      if (!existsSync(dir)) return stop();
      if (flood(changed.size)) return;
      // `at` tells a window whether it already has a change; `tree` whether files came or went.
      const seen = Object.fromEntries(
        [...changed].map((p) => [p, statSync(join(dir, p), { throwIfNoEntry: false })?.mtimeMs ?? 0]),
      );
      // Below the edge of the tree nobody sees that a file came or went.
      const listed = (p: string) => me.known.has(p.slice(0, p.lastIndexOf("/") + 1) || "/");
      const tree = Object.entries(seen).some(([p, t]) => listed(p) && me.known.has(p) !== !!t);
      changed.clear();
      app.emit("files", { workspace: id, paths: Object.keys(seen), at: seen, tree });
      // What another program wrote (vim in the terminal, git) belongs in the history too, though not every moment of it.
      for (const [p, t] of Object.entries(seen))
        if (t && langOf(p) !== "text" && !past.has(p))
          past.set(
            p,
            setTimeout(() => {
              past.delete(p);
              if (files.typing(join(dir, p))) return;
              try {
                const most = files.guise(p) ? 16 << 20 : 512 << 10; // of a notebook only the cells are kept
                if ((statSync(join(dir, p), { throwIfNoEntry: false })?.size ?? Infinity) < most) history.keep(id, p);
              } catch {}
            }, 2000).unref(),
          );
    };
    // Of a repository's own folder, only what says that a commit, a branch or the index has changed.
    const git_ = (path: string) => /(^|\/)\.git(\/|$)/.test(path);
    const telling = /(^|\/)\.git\/(index|HEAD|logs\/HEAD)$/;
    const worth = /(^|\/)\.git(\/(index|HEAD|logs(\/HEAD)?))?$/;
    // Of a Python environment, only that it is there, and which packages are in it.
    const env_ = /(^|\/)\.?venv(\/|$)/;
    const packages = /(^|\/)\.?venv(\/lib(\/python[\d.]+(\/site-packages(\/[^/]+)?)?)?)?$/;
    const installed = new Set<string>();
    const touch = (path: string) => {
      changed.add(path);
      timer ??= setTimeout(tell, 60);
    };
    let env: NodeJS.Timeout | undefined;
    try {
      const w = watchTree(
        dir,
        (path) => {
          if (git_(path)) {
            if (telling.test(path))
              git ??= setTimeout(() => {
                git = undefined;
                app.emit("git", { workspace: id });
              }, 200);
            return;
          }
          if (env_.test(path)) {
            installed.add(join(dir, path));
            clearTimeout(env);
            env = setTimeout(() => {
              app.emit("packages", { workspace: id, paths: [...installed] });
              installed.clear();
            }, 400);
            return;
          }
          if (!files.typing(join(dir, path))) touch(path);
        },
        {
          skip: (path) =>
            git_(path)
              ? !worth.test(path)
              : env_.test(path)
                ? !packages.test(path)
                : skip.has(path.slice(path.lastIndexOf("/") + 1)),
          gone: stop,
        },
      );
      watchers.set(id, { w, idle: idle(), known: paths(now), past, touch });
    } catch (e) {
      app.log("Cannot watch", dir, e);
    }
  }
  files.onSettled = (id, path) => watchers.get(id)?.touch(path);
  app.onClose(() => files.settle());
  app.onClose(() =>
    watchers.forEach((o) => {
      o.w.close();
      o.past.forEach(clearTimeout);
    }),
  );

  const look = (id: string, open?: string[]) => {
    const now = tree(spaces.dir(id), open);
    observe(id, now);
    return now;
  };
  // `?open=`: with the folders someone has opened below the edge of a very large one. They may be too many for an address.
  app.route("GET", "/api/workspaces/:id/tree", (c) => look(c.params.id, JSON.parse(c.query("open") || "[]")));
  app.route("POST", "/api/workspaces/:id/tree", async (c) => look(c.params.id, (await c.json()).open));
  app.route("GET", "/api/workspaces/:id/names", (c) => names(spaces.dir(c.params.id), 250_000));
  // `?new=1`: a file that is not there yet reads as an empty one.
  app.route("GET", "/api/workspaces/:id/file/*path", async (c) => {
    // Files of the workspace may be anything, a web page included: shown raw, they get no rights of ours.
    const f = at(c.params.id, c.params.path);
    if (c.query("raw"))
      return sendFile(c, f, {
        ...(c.query("download") ? { "Content-Disposition": "attachment" } : {}),
        ...(/\.pdf$/i.test(f) ? {} : { "Content-Security-Policy": "sandbox allow-scripts" }),
      });
    // Git and many editors take a file away and put the new one in its place. Between the two it is not gone, and a window that hears it
    // is would write back what it still has of the old one.
    for (let i = 0; i < 3 && !existsSync(f); i++) await sleep(20);
    if (!existsSync(f)) {
      if (c.query("new")) return { text: "", size: 0, at: 0 };
      throw new Fail(404, "That file no longer exists.");
    }
    const s = statSync(f);
    const info = { size: s.size, at: s.mtimeMs };
    if (s.isDirectory()) throw new Fail(400, "That is a folder.");
    if (c.query("lines")) return lines(f, Number(c.query("lines")) || 0);
    const anyway = !!c.query("text");
    const most = (anyway ? 4 : 1) * TEXT;
    if (s.size > Math.max(most, files.guise(f)?.most ?? 0)) return { binary: true, large: true, ...info };
    const b = readFileSync(f);
    const t = files.read(f, b);
    if (t?.broken && s.size > most) throw new Fail(422, t.broken);
    return t
      ? { ...t, ...info }
      : anyway
        ? { text: b.toString("latin1").replace(/[\0-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]/g, "·"), shown: true, ...info }
        : { binary: true, ...info };
  });
  // `at` is the version the editor started from (0: there was no file yet). If the file changed on disk since then, the editor decides what to do.
  app.route("PUT", "/api/workspaces/:id/file/*path", async (c) => {
    const { text, at: seen, force, encoding, why, typing } = await c.json();
    if (typeof text !== "string") throw new Fail(400, "Expected text.");
    const f = at(c.params.id, c.params.path);
    const now = statSync(f, { throwIfNoEntry: false });
    if (now?.isDirectory()) throw new Fail(400, "That is a folder.");
    const own = { workspace: c.params.id, path: c.params.path };
    const g = files.guise(f);
    const { data, done } =
      g && encoding === g.name ? g.write(text, now ? readFileSync(f) : null, own) : { data: encode(text, encoding) };
    if (now && now.mtimeMs !== seen) {
      const same = now.size === data.length && readFileSync(f).equals(data);
      if (same) return { at: now.mtimeMs };
      if (seen !== undefined && !force && !g?.same(own, seen, now.mtimeMs))
        throw new Fail(409, "This file changed on disk.");
    }
    const r = files.put(c.params.id, c.params.path, data, { why, typing: !!typing && !g });
    done?.(r.at);
    return r;
  });
  app.route("POST", "/api/workspaces/:id/files", async (c) => {
    const o = await c.json<{
      do: "folder" | "move" | "copy" | "delete" | "write";
      path: string;
      to?: string;
      files?: Record<string, string>;
      keep?: boolean;
      why?: string;
      sure?: boolean;
    }>();
    const id = c.params.id;
    const dir = spaces.dir(id);
    const f = at(id, o.path || "");
    if (o.do === "folder") mkdirSync(f, { recursive: true });
    else if (o.do === "delete") files.remove(id, o.path || "", o.sure);
    else if (o.do === "write") {
      for (const [name, text] of Object.entries(o.files || {})) {
        const p = join(o.path || "", name);
        if (o.keep && existsSync(at(id, p))) continue;
        files.write(id, p, text, { why: o.why });
      }
    } else {
      const t = at(id, o.to || "");
      if (!existsSync(f)) throw new Fail(404, "That file no longer exists.");
      if (f === dir || t === f || t.startsWith(f + "/")) throw new Fail(400, "It cannot go inside itself.");
      if (existsSync(t) && !(o.do === "move" && t.toLowerCase() === f.toLowerCase()))
        throw new Fail(409, `${basename(t)} is already there.`);
      mkdirSync(dirname(t), { recursive: true });
      files.settle();
      if (o.do === "move") {
        // A program that becomes a notebook, or the other way round, is written as that.
        const turns = /\.py$/i.test(files.guise(f) ? t : f) && !files.guise(f) !== !files.guise(t);
        const was = turns ? files.read(f, readFileSync(f)) : null;
        renameSync(f, t);
        history.moved(id, relative(dir, f), relative(dir, t));
        app.emit("moved", { workspace: id, from: relative(dir, f), to: relative(dir, t) });
        if (was && !was.broken) files.write(id, relative(dir, t), was.text);
        // Not cpSync: that ends the whole desk at a folder that nobody may read.
      } else
        await cp(f, t, { recursive: true, verbatimSymlinks: true }).catch((e) => {
          wipe(t); // half of it is worse than nothing
          throw e;
        });
    }
    return { ok: true };
  });
  app.route("POST", "/api/workspaces/:id/upload/*path", async (c) =>
    files.put(c.params.id, c.params.path, await c.bytes(512 << 20)),
  );
}
