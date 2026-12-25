// Brings what a page offers into the workspace: archives, taken apart; datasets and other files; the code of repositories.
// It arrives in a folder nobody sees, <workspace>/.ocsr/take-…, and is moved to its place when it is complete. Nothing that is
// there already is ever written over.
import { randomBytes } from "node:crypto";
import {
  closeSync,
  createWriteStream,
  existsSync,
  mkdirSync,
  openSync,
  readdirSync,
  readFileSync,
  readSync,
  renameSync,
  rmSync,
  statfsSync,
  statSync,
} from "node:fs";
import { basename, dirname, extname, join, relative } from "node:path";
import type { Readable } from "node:stream";
import { lastOf } from "../../../shared/pdf.ts";
import { fileAt, isPacked, offerOf, unpacked, type Offer, type Taken, type Taking } from "../../../shared/take.ts";
import type { App } from "../../app.ts";
import { Fail, full, inside } from "../../http.ts";
import type { Files } from "../files.ts";
import { get, said } from "../library/download.ts";
import { nameIn } from "../web.ts";
import type { Workspaces } from "../workspaces.ts";
import { begins, kindOf, safe, unpack } from "./archive.ts";
import { gist, isCopy, lift, part, whole, type How } from "./code.ts";

/** From here on somebody should have said that it may be this large. */
const LARGE = 300 << 20;
const MOST = 40 * 2 ** 30;
/** What is always left free on the disk. */
const SPARE = 512 << 20;
const DAY = 86_400_000;

class Large extends Error {
  size: number;
  constructor(size: number) {
    super("large");
    this.size = size;
  }
}
/** The site did not give the file. */
class Shut extends Error {}
type Work = How & { opening(): void };

const room = (dir: string) => {
  const s = statfsSync(dir);
  return Math.max(0, s.bavail * s.bsize - SPARE);
};
/** A folder's name that says what is in it. Many courses call theirs the same every week. */
const says =
  /^(?!(students?|src|sources?|code|files?|handouts?|starter([-_ ]?code)?|templates?|release|dist|projects?|assignments?|homework|hw|labs?|public|downloads?|archive|out|new folder)$)/i;
const readme = /^read[ _-]?me(\.(md|markdown|rst|txt))?$/i;

/** Whether everything in `a` is in `b` as well, byte for byte. */
function within(a: string, b: string): boolean {
  const [x, y] = [a, b].map((f) => statSync(f, { throwIfNoEntry: false }));
  if (!x || !y || x.isDirectory() !== y.isDirectory()) return !x;
  if (x.isDirectory()) return readdirSync(a).every((n) => within(join(a, n), join(b, n)));
  if (x.size !== y.size) return false;
  if (x.size <= 16 << 20) return readFileSync(a).equals(readFileSync(b));
  // Of a large file, its beginning, its end and its size say enough.
  return [0, x.size - (1 << 20)].every((at) => {
    const [p, q] = [a, b].map((f) => {
      const d = Buffer.alloc(1 << 20);
      const fd = openSync(f, "r");
      readSync(fd, d, 0, d.length, at);
      closeSync(fd);
      return d;
    });
    return p.equals(q);
  });
}

/** Puts what has arrived into its place in `folder`, under `name` or, when that is taken, beside it. */
export function settle(from: string, folder: string, name: string): { at: string; same?: boolean; beside?: string } {
  const at = join(folder, name);
  if (!existsSync(at)) {
    mkdirSync(folder, { recursive: true });
    renameSync(from, at);
    return { at };
  }
  if (within(from, at)) return { at, same: true };
  const end = statSync(from).isDirectory() ? "" : extname(name);
  const stem = end ? name.slice(0, -end.length) : name;
  for (let n = 2; ; n++) {
    const next = join(folder, `${stem}-${n}${end}`);
    if (existsSync(next)) {
      if (within(from, next)) return { at: next, same: true };
      continue;
    }
    renameSync(from, next);
    return { at: next, beside: name };
  }
}

/** Reads what a server sends, or what the window gives, into a file. */
async function receive(from: Readable, file: string, o: How & { total: number; sure?: boolean; most: number }) {
  if (o.total > o.most) throw new Fail(507, "There is not enough room on the disk for this.");
  if (o.total > LARGE && !o.sure) throw new Large(o.total);
  const out = createWriteStream(file, { flags: "wx" });
  let failed: Error | undefined;
  out.on("error", (e) => from.destroy((failed = e)));
  let got = 0;
  try {
    for await (const d of from as AsyncIterable<Buffer>) {
      got += d.length;
      if (got > o.most) throw new Fail(507, "There is not enough room on the disk for this.");
      if (got > LARGE && !o.sure && !o.total) throw new Large(got);
      if (!out.write(d)) await new Promise((go) => out.once("drain", go).once("close", go));
      o.told(got, o.total);
    }
    await new Promise<void>((done, no) => out.on("error", no).end(() => done()));
  } catch (e) {
    throw failed ?? e;
  } finally {
    out.destroy();
  }
  if (o.total && got < o.total) throw new Error("short");
}

export default function (app: App) {
  const spaces = app.use<Workspaces>("workspaces");
  const files = app.use<Files>("files");
  const jobs = new Map<string, AbortController>();
  app.onClose(() => jobs.forEach((j) => j.abort()));

  /** One thing on its way: a folder of its own, what is said meanwhile, an end that somebody may ask for. */
  async function job<T>(id: string, name: string, work: (tmp: string, how: Work) => Promise<T>) {
    const own = join(spaces.dir(id), ".ocsr");
    mkdirSync(own, { recursive: true });
    for (const n of readdirSync(own))
      if (n.startsWith("take-") && Date.now() - (statSync(join(own, n), { throwIfNoEntry: false })?.mtimeMs ?? 0) > DAY)
        rmSync(join(own, n), { recursive: true, force: true });
    const tmp = join(own, "take-" + randomBytes(5).toString("hex"));
    mkdirSync(tmp);
    const stop = new AbortController();
    if (jobs.has(name)) throw new Fail(409, "That is on its way already.");
    jobs.set(name, stop);
    let last = 0;
    const say = (x: Partial<Taking>) =>
      app.emit("take", { workspace: id, job: name, got: 0, total: 0, ...x } satisfies Taking);
    try {
      return await work(tmp, {
        signal: stop.signal,
        told(got, total) {
          const now = Date.now();
          if (now - last < 150) return;
          last = now;
          say({ got, total });
        },
        opening: () => say({ opening: true }),
      });
    } catch (e: any) {
      if (stop.signal.aborted) throw new Fail(499, "Stopped.");
      if (full(e)) throw new Fail(507, "The disk is full, so this was not kept.");
      throw e;
    } finally {
      jobs.delete(name);
      rmSync(tmp, { recursive: true, force: true });
    }
  }
  /** Something that is complete, into the workspace. */
  function place(id: string, from: string, folder: string, name: string, more: Partial<Taken> = {}): Taken {
    const dir = spaces.dir(id);
    const isDir = statSync(from).isDirectory();
    // A text gets its first version in the history, as if it had been written here.
    const to = join(dir, folder);
    if (!isDir && !existsSync(join(to, name)) && statSync(from).size < 4 << 20) {
      files.put(id, join(folder, name), readFileSync(from));
      return { path: join(folder, name), dir: false, open: join(folder, name), ...more };
    }
    const { at, same, beside } = settle(from, to, name);
    const path = relative(dir, at);
    const first = isDir ? readdirSync(at).find((n) => readme.test(n)) : undefined;
    return {
      path,
      dir: isDir,
      ...(isDir ? (first ? { open: join(path, first) } : {}) : { open: path }),
      ...(same ? { same } : {}),
      ...(beside ? { beside } : {}),
      ...more,
    };
  }
  /** What an archive holds, into the workspace. Null when it is one file made smaller, and no archive. */
  async function apart(id: string, file: string, name: string, folder: string, tmp: string, how: Work) {
    how.opening();
    const out = join(tmp, "out");
    mkdirSync(out);
    const what = await unpack(file, out, {
      bytes: Math.min(MOST, room(tmp)),
      files: 400_000,
      signal: how.signal,
    });
    if (!what) return null;
    const all = readdirSync(out);
    if (!all.length) throw new Fail(422, "There is nothing in this archive.");
    const left = what.left ? { left: what.left } : {};
    const own = unpacked(name) || "archive";
    if (all.length > 1) return place(id, out, folder, own, left);
    // "student" or "code" could be any of them. "a1.zip" says which.
    const called = says.test(all[0]) || !statSync(join(out, all[0])).isDirectory() ? all[0] : own;
    return place(id, join(out, all[0]), folder, called, left);
  }
  /** A file that has come: an archive is taken apart, anything else stays as it is. */
  async function arrived(id: string, file: string, name: string, tmp: string, how: Work) {
    const packed = isPacked(name) || !/\.\w+$/.test(name) ? kindOf(begins(file)) : null;
    if (!packed && isPacked(name)) throw new Shut();
    return (packed && (await apart(id, file, name, "", tmp, how))) || place(id, file, "", name);
  }
  /** What a server or an address calls a file: its last part, and nothing that would hide it, make it an option of a command, or
   *  let it read backwards, as "evil gpj.sh" can look like a picture. */
  const nameOf = (s: string) =>
    safe(s.split(/[\\/]/).at(-1)!)
      .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069]/g, "")
      .replace(/^[-.]+/, "") || "file";

  async function file(id: string, o: Offer, tmp: string, how: Work, sure?: boolean): Promise<Taken> {
    const at = join(tmp, "file");
    let name = nameOf(o.name);
    try {
      const { res, url } = await get(o.raw ?? o.url, how.signal, "*/*");
      const type = String(res.headers["content-type"] ?? "")
        .split(";")[0]
        .trim()
        .toLowerCase();
      const says = nameIn(res.headers);
      // Instead of a file, a page: it asks who we are, or says that there is nothing.
      if (type === "text/html" && !says && !/\.x?html?$/i.test(name)) {
        res.destroy();
        throw new Shut();
      }
      name = nameOf(says || o.name || lastOf(url));
      res.setTimeout(60_000, () => res.destroy(new Fail(504, `${url.hostname} stopped sending.`)));
      await receive(res, at, {
        ...how,
        total: Number(res.headers["content-length"]) || 0,
        sure,
        most: Math.min(MOST, room(tmp)),
      });
    } catch (e: any) {
      if (e instanceof Shut || e instanceof Large || how.signal.aborted || full(e)) throw e;
      if (e instanceof Fail && e.status === 403) throw new Shut();
      throw said(e, o.url);
    }
    return await arrived(id, at, name, tmp, how);
  }
  const answer = (work: Promise<Taken>) =>
    work.catch((e): Taken => {
      if (e instanceof Shut) return { ask: "sign-in" };
      if (e instanceof Large) return { ask: "size", size: e.size };
      throw e;
    });

  // `job` is a name the window gives it, to follow it and to stop it. `type`: what a browser says the address is.
  app.route("POST", "/api/workspaces/:id/take", async (c) => {
    const { url, type, name, sure, job: called = "" } = await c.json();
    const id = c.params.id;
    const dir = spaces.dir(id);
    const seen = offerOf(String(url), type || undefined) ?? fileAt(String(url));
    // Somebody pressed "Download": then it is a file, whatever it is called.
    const o: Offer | undefined =
      seen ?? (name !== undefined && URL.canParse(url) ? { kind: "file", name, url, what: "file" } : undefined);
    if (!o) throw new Fail(400, "There is nothing at that address to put into a workspace.");
    if (o.at?.startsWith("-")) throw new Fail(400, "That is not the name of a branch.");
    if (o.kind === "repo" && isCopy(join(dir, o.name), o))
      return { path: o.name, dir: true, same: true } satisfies Taken;
    return answer(
      job(id, called || randomBytes(6).toString("hex"), async (tmp, how) => {
        if (o.kind === "repo") {
          const to = join(tmp, nameOf(o.name));
          const { shallow, parts } = await whole(o, to, how);
          return place(id, to, "", nameOf(o.name), { ...(shallow ? { shallow } : {}), ...(parts ? { parts } : {}) });
        }
        if (o.kind === "gist") {
          const at = join(tmp, "gist");
          const called = await gist(o, at, how);
          const all = readdirSync(at);
          return all.length === 1 ? place(id, join(at, all[0]), "", all[0]) : place(id, at, "", nameOf(called));
        }
        if (o.raw)
          try {
            return await file(id, o, tmp, how, sure);
          } catch (e) {
            // Not open to everybody: git may know the owner.
            if (how.signal.aborted || !(e instanceof Shut || (e instanceof Fail && e.status === 502))) throw e;
          }
        if (o.kind === "part") {
          const from = lift(await part(o, join(tmp, "repo"), how), join(tmp, "part"));
          return place(id, from, "", nameOf(basename(from)));
        }
        return await file(id, o, tmp, how, sure);
      }),
    );
  });
  // The window fetched it, with the reader's own sign-in, or it was dropped there.
  app.route("POST", "/api/workspaces/:id/taken/:name", (c) =>
    answer(
      job(c.params.id, c.query("job") || randomBytes(6).toString("hex"), async (tmp, how) => {
        const at = join(tmp, "file");
        const total = Number(c.req.headers["content-length"]) || 0;
        await receive(c.req, at, { ...how, total, sure: true, most: Math.min(MOST, room(tmp)) });
        return await arrived(c.params.id, at, nameOf(c.params.name), tmp, how).catch((e) => {
          throw e instanceof Shut ? new Fail(415, "What the site gave is not an archive.") : e;
        });
      }),
    ),
  );
  // An archive that lies in the workspace: its content comes beside it.
  app.route("POST", "/api/workspaces/:id/unpack", async (c) => {
    const { path, job: called } = await c.json();
    const file = inside(spaces.dir(c.params.id), String(path || ""));
    if (!statSync(file, { throwIfNoEntry: false })?.isFile()) throw new Fail(404, "That file no longer exists.");
    const folder = dirname(String(path));
    return job(c.params.id, called || randomBytes(6).toString("hex"), async (tmp, how) => {
      const what = await apart(c.params.id, file, basename(file), folder === "." ? "" : folder, tmp, how);
      if (!what) throw new Fail(415, "This is one file made smaller, not an archive.");
      return what;
    });
  });
  app.route("DELETE", "/api/take/:job", (c) => {
    jobs.get(c.params.job)?.abort();
    return { ok: true };
  });
}
