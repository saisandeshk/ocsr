// Where the material comes from. A checkout on this machine is read in place and never changed; without one,
// the few folders we need are cloned into the cache. A branch that is not checked out is read from git itself.
import { execFile, execFileSync, spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { promisify } from "node:util";
import { threadId } from "node:worker_threads";
import { expand, root, type SourceRepo } from "../../config.ts";
import { keepNewest } from "../../newest.ts";

export type Spec = {
  id: string;
  title: string;
  repo: string;
  ref?: string;
  local: string[];
  keep: string[];
  gives: string;
  hidden?: string[];
  licence?: string;
  credit?: string;
  home?: string;
  /** Set in config.json: the only place to look. */ path?: string;
};
/** A folder of a repository, read only. Paths are relative and use slashes. */
export interface Tree {
  where: string;
  has(path: string): boolean;
  list(prefix: string): string[];
  bytes(path: string): Buffer;
  read(path: string): string;
  many(paths: string[]): Map<string, string>;
  /** Changes when the text of the source changes. Cheap enough to ask often. */
  stamp(): string;
}

const TEXT = /\.(md|ya?ml|json|js|py)$/;
const ASIDE = new Set(["assets", "code", "plan", "node_modules", ".git"]);

export class Folder implements Tree {
  where: string;
  private keep: string[];
  /** Few files: what is in them counts, and not their dates, which every copy has of its own. */
  private few: boolean;
  constructor(where: string, keep: string[], few = false) {
    this.where = where;
    this.keep = keep;
    this.few = few;
  }
  has(path: string) {
    return existsSync(join(this.where, path));
  }
  list(prefix: string) {
    const dir = join(this.where, prefix);
    if (!existsSync(dir)) return [];
    return readdirSync(dir, { recursive: true, withFileTypes: true })
      .filter((e) => e.isFile())
      .map((e) => join(e.parentPath, e.name).slice(this.where.length + 1));
  }
  bytes(path: string) {
    return readFileSync(join(this.where, path));
  }
  read(path: string) {
    return readFileSync(join(this.where, path), "utf8");
  }
  many(paths: string[]) {
    return new Map(paths.filter((p) => this.has(p)).map((p) => [p, this.read(p)]));
  }
  stamp() {
    const h = createHash("sha1");
    const visit = (path: string) => {
      const full = join(this.where, path);
      const s = statSync(full, { throwIfNoEntry: false });
      if (!s) return;
      if (s.isFile()) h.update(`${path}\0${s.size}\0`).update(this.few ? readFileSync(full) : `${s.mtimeMs}\n`);
      else
        for (const e of readdirSync(full, { withFileTypes: true }))
          if (e.isDirectory() ? !ASIDE.has(e.name) : TEXT.test(e.name)) visit(join(path, e.name));
          // Of a course's code only the pages of its labs are read here.
          else if (e.name === "code" && existsSync(join(full, "code/labs")))
            for (const l of readdirSync(join(full, "code/labs")))
              for (const f of ["lab.toml", "README.md"]) visit(join(path, "code/labs", l, f));
    };
    for (const k of this.keep) visit(k.replace(/\/$/, ""));
    return h.digest("hex").slice(0, 16);
  }
}

/** A tree in whose texts a few words are put right: for a file, what stands there and what should. */
export class Mended implements Tree {
  where: string;
  private tree: Tree;
  private words: Map<string, [string, string][]>;
  constructor(tree: Tree, words: { in: string; from: string; to: string }[]) {
    this.where = tree.where;
    this.tree = tree;
    this.words = Map.groupBy(words, (w) => w.in) as any;
    for (const [k, v] of this.words)
      this.words.set(
        k,
        (v as any[]).map((w) => [w.from, w.to]),
      );
  }
  private right(path: string, text: string) {
    for (const [from, to] of this.words.get(path) ?? []) text = text.replace(from, () => to);
    return text;
  }
  has(path: string) {
    return this.tree.has(path);
  }
  list(prefix: string) {
    return this.tree.list(prefix);
  }
  bytes(path: string) {
    return this.tree.bytes(path);
  }
  read(path: string) {
    return this.right(path, this.tree.read(path));
  }
  many(paths: string[]) {
    return new Map([...this.tree.many(paths)].map(([p, text]) => [p, this.right(p, text)]));
  }
  stamp() {
    return this.tree.stamp();
  }
}

/** One branch of a local repository, whatever is checked out. */
export class Branch implements Tree {
  where: string;
  private ref: string;
  private keep: string[];
  private aside: string;
  private at = "";
  private files = new Set<string>();
  private copy: Folder | null = null;
  constructor(where: string, ref: string, keep: string[], aside: string) {
    this.where = where;
    this.ref = ref;
    this.keep = keep;
    this.aside = aside;
    this.stamp();
  }
  private git(args: string[]) {
    return execFileSync("git", ["-C", this.where, ...args], {
      maxBuffer: 1 << 30,
      stdio: ["ignore", "pipe", "ignore"],
    });
  }
  stamp() {
    const now = this.git(["rev-parse", this.ref + "^{commit}"])
      .toString()
      .trim();
    if (now !== this.at) {
      this.files = new Set(
        this.git(["ls-tree", "-r", "-z", "--name-only", now, "--", ...this.keep])
          .toString()
          .split("\0")
          .filter(Boolean),
      );
      this.at = now;
      this.copy = null;
    }
    return now.slice(0, 16);
  }
  /** The files of the commit, unpacked once: starting git for each of them would take ten times as long as reading it. */
  private unpacked() {
    if (this.copy && existsSync(this.copy.where)) return this.copy;
    const dir = join(this.aside, this.at.slice(0, 16));
    const tmp = `${dir}.${process.pid}.${threadId}`;
    if (!existsSync(dir)) {
      mkdirSync(tmp, { recursive: true });
      const have = this.keep.filter((k) =>
        [...this.files].some((f) => f === k || f.startsWith(k.replace(/\/?$/, "/"))),
      );
      execFileSync("tar", ["-x", "-C", tmp], {
        input: this.git(["archive", "--format=tar", this.at, "--", ...have]),
        stdio: ["pipe", "ignore", "ignore"],
      });
      // Another thread may have been quicker. Copies of commits nobody has used for a week go.
      try {
        renameSync(tmp, dir);
      } catch {
        rmSync(tmp, { recursive: true, force: true });
      }
      keepNewest(dirname(dir), 1, 7 * 864e5);
    }
    return (this.copy = new Folder(dir, this.keep));
  }
  has(path: string) {
    return this.files.has(path);
  }
  list(prefix: string) {
    return [...this.files].filter((f) => f.startsWith(prefix));
  }
  bytes(path: string) {
    return this.unpacked().bytes(path);
  }
  read(path: string) {
    return this.unpacked().read(path);
  }
  many(paths: string[]) {
    return this.unpacked().many(paths);
  }
}

export function specs(own: Record<string, Partial<SourceRepo>> = {}): Spec[] {
  return (JSON.parse(readFileSync(join(root, "content/sources.json"), "utf8")) as Spec[]).map((s) => ({
    ...s,
    ...own[s.id],
  }));
}

const run = (cwd: string, args: string[], failed = "") => {
  try {
    return execFileSync("git", ["-C", cwd, ...args], {
      stdio: ["ignore", "pipe", "ignore"],
      env: { ...process.env, GIT_OPTIONAL_LOCKS: "0", GIT_NO_LAZY_FETCH: "1" },
    })
      .toString()
      .trim();
  } catch {
    return failed;
  }
};
/** Whether every file of a copy of ours is there and as it came. A full disk or a power cut can leave half of one. */
const whole = (dir: string) => !run(dir, ["status", "--porcelain", "--untracked-files=no"], "no repository");
const holds = (dir: string, s: Spec) => existsSync(join(dir, s.keep[0]));

/** The source as it is on this machine, or null when it has to be fetched first. */
export function find(s: Spec, cache: string): Tree | null {
  for (const at of s.path ? [s.path] : s.local) {
    const dir = expand(at);
    if (!existsSync(dir)) continue;
    // The branch we want may not be the one checked out. Then read it from the repository, newest first.
    if (s.ref && existsSync(join(dir, ".git")) && run(dir, ["branch", "--show-current"]) !== s.ref) {
      const ref = [`origin/${s.ref}`, s.ref].find((r) => run(dir, ["rev-parse", "--verify", "-q", r]));
      if (ref) return new Branch(dir, ref, s.keep, join(cache, "branches", s.id));
    }
    if (holds(dir, s)) return new Folder(dir, s.keep);
  }
  const own = join(cache, s.id);
  return !s.path && existsSync(own) && holds(own, s) && whole(own) ? new Folder(own, s.keep) : null;
}

const quiet = {
  ...process.env,
  GIT_TERMINAL_PROMPT: "0",
  GIT_SSH_COMMAND: "ssh -o BatchMode=yes -o ConnectTimeout=15",
  LC_ALL: "C",
};
function git(args: string[], signal: AbortSignal, progress: (share: number) => void) {
  return new Promise<void>((done, fail) => {
    const p = spawn("git", args, { env: quiet, signal, stdio: ["ignore", "ignore", "pipe"] });
    let tail = "";
    p.stderr.on("data", (d) => {
      tail = (tail + d).slice(-2000);
      const m = [...String(d).matchAll(/(?:Receiving objects|Updating files|Resolving deltas):\s+(\d+)%/g)].pop();
      if (m) progress(Number(m[1]) / 100);
    });
    p.on("error", fail);
    p.on("close", (code) =>
      code === 0
        ? done()
        : fail(new Error(/^(?:fatal|error): .*$/m.exec(tail)?.[0].replace(/^\w+: /, "") || `git ended with ${code}`)),
    );
  });
}
/** What git's last words mean for someone who wants to read. */
export const why = (s: Spec, said: string) =>
  /read from remote|not found|permission denied|authentication|could not read username|prompts disabled/i.test(said)
    ? `This machine may not read ${s.repo}. If it is private, sign in there with: gh auth login. Or copy the folder over and name it in config.json.`
    : /resolve host|timed out|unreachable|connect to/i.test(said)
      ? "This machine cannot reach it right now."
      : said;
const GRACE = 10_000;
const address = (s: Spec, ssh = false) =>
  /^[\w.-]+\/[\w.-]+$/.test(s.repo)
    ? ssh
      ? `git@github.com:${s.repo}.git`
      : `https://github.com/${s.repo}.git`
    : s.repo;

/** Puts a finished copy in the place of the one before. Whoever reads just then finds either of them, and never a half. */
function publish(from: string, to: string) {
  const head = (dir: string) => run(dir, ["rev-parse", "HEAD"]);
  const good = existsSync(to) && whole(to);
  // Another desk had the same idea and was quicker: there it is.
  if (good && head(to) === head(from)) return rmSync(from, { recursive: true, force: true });
  const old = `${from}.old`;
  try {
    renameSync(to, old);
  } catch {
    // There was none, or another desk is exchanging it just now.
  }
  try {
    renameSync(from, to);
  } catch (e) {
    // Another desk on this machine may have been quicker. Then there is one, and it is as good.
    rmSync(from, { recursive: true, force: true });
    if (!existsSync(to)) throw e;
  }
  // Whoever has begun to read the old one may finish. What is left when the desk ends before goes with the next fetch.
  const drop = () => rmSync(old, { recursive: true, force: true });
  if (good) setTimeout(drop, GRACE).unref();
  else drop();
}
/** Clones the folders we need, without history. The copy appears only when it is complete. */
export async function fetchSource(s: Spec, cache: string, signal: AbortSignal, progress: (share: number) => void) {
  const dest = join(cache, s.id);
  // Two desks may be at it at once: while one is updated, the new version is tried beside the old one.
  const tmp = `${dest}.${process.pid}-${Date.now().toString(36)}.new`;
  const own = !/:|^\//.test(s.repo);
  mkdirSync(cache, { recursive: true });
  for (const f of readdirSync(cache))
    if (f.startsWith(s.id + ".") && /\.(new|old)$/.test(f))
      if (
        Date.now() - (statSync(join(cache, f), { throwIfNoEntry: false })?.ctimeMs ?? Infinity) >
        (f.endsWith("old") ? 6 * GRACE : 864e5)
      )
        rmSync(join(cache, f), { recursive: true, force: true });
  // The owner's own repositories may be private; over ssh their key opens them.
  for (const url of own ? [address(s), address(s, true)] : [address(s)])
    try {
      rmSync(tmp, { recursive: true, force: true });
      await git(
        [
          "clone",
          "--progress",
          "--depth",
          "1",
          "--filter=blob:none",
          "--no-checkout",
          ...(s.ref ? ["--branch", s.ref] : []),
          "--",
          url,
          tmp,
        ],
        signal,
        (x) => progress(x * 0.1),
      );
      await git(["-C", tmp, "sparse-checkout", "set", "--no-cone", ...s.keep.map((k) => "/" + k)], signal, () => {});
      await git(["-C", tmp, "checkout", "--progress"], signal, (x) => progress(0.1 + x * 0.9));
      if (!holds(tmp, s)) throw new Error(`${s.repo} does not hold ${s.keep[0]}`);
      publish(tmp, dest);
      return;
    } catch (e) {
      rmSync(tmp, { recursive: true, force: true });
      if (signal.aborted || url === address(s, own)) throw e;
    }
}

/** Brings our own copy up to date: a new one takes its place. A checkout that belongs to the reader is theirs to update. */
export async function refreshSource(s: Spec, cache: string, signal: AbortSignal, progress: (share: number) => void) {
  const dir = join(cache, s.id);
  const { stdout } = await promisify(execFile)("git", ["-C", dir, "ls-remote", "origin", s.ref || "HEAD"], {
    env: quiet,
    signal,
  });
  const there = stdout.split(/\s/)[0];
  if (!there) throw new Error(`${s.repo} has no ${s.ref || "commits"}`);
  if (there === run(dir, ["rev-parse", "HEAD"])) return false;
  await fetchSource(s, cache, signal, progress);
  return true;
}
