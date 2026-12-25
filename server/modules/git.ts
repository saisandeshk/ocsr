// What git says about the files of a workspace, and the few things one does with it every day: choosing what the next commit
// takes, committing, taking something back, changing branches, sending and fetching. A workspace may be a repository itself or
// hold a few cloned ones. Everything else is a command in the terminal, and nothing here gets in its way.
import { execFile, spawn } from "node:child_process";
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { join, resolve } from "node:path";
import { conflicts } from "../../shared/conflicts.ts";
import type { Before, Change, Commit, GitState, Letter, Repo } from "../../shared/git.ts";
import type { App } from "../app.ts";
import { Fail, inside } from "../http.ts";
import { decode, skip, type Files } from "./files.ts";
import { KEEP, type History } from "./history.ts";
import type { Workspaces } from "./workspaces.ts";

/** Longer lists than this are a build folder that nobody told git to ignore. */
const MOST = 1500;
const SHOWN = 2 << 20;

// Reading: no locks (the owner's own git comes first), no helpers a repository may have configured.
const git = (cwd: string, ...args: string[]) =>
  new Promise<Buffer | null>((done) =>
    execFile(
      "git",
      ["-c", "core.fsmonitor=false", "-c", "core.quotepath=false", ...args],
      {
        cwd,
        encoding: "buffer",
        timeout: 8000,
        maxBuffer: 32 << 20,
        env: { ...process.env, GIT_OPTIONAL_LOCKS: "0", GIT_TERMINAL_PROMPT: "0" },
      },
      (e, out) => done(e ? null : out),
    ),
  );
const ask = async (cwd: string, ...args: string[]) => (await git(cwd, ...args))?.toString("utf8") ?? "";

/** Git's own words as a sentence, and where only a terminal can help, what to type there. */
export function sentence(said: string, what: string) {
  const t = said.replace(/\x1b\[[0-9;]*m/g, "").replace(/^(hint|remote): ?.*\n?/gm, "");
  if (/tell me who you are|empty ident name|auto-detect email/i.test(t))
    return new Fail(
      409,
      "Git does not know yet whose commits these are.",
      'git config --global user.name "Your Name" && git config --global user.email "you@example.com"',
    );
  if (/index\.lock/.test(t)) return new Fail(409, "Another git is at work here. Try again when it is done.");
  if (
    /Authentication failed|could not read (Username|Password)|Permission denied|Host key verification|unable to read askpass/i.test(
      t,
    )
  )
    return new Fail(401, "Git could not sign in there. Do it once in the terminal, where it can ask.", `git ${what}`);
  if (/Repository not found|does not appear to be a git repository|repository '.*' not found/i.test(t))
    return new Fail(404, "There is no such repository, or it is not open to you.");
  if (
    /Could not resolve host|unable to access|Connection (timed out|refused|closed)|Network is unreachable|Operation timed out/i.test(
      t,
    )
  )
    return new Fail(502, "The other side cannot be reached.");
  if (/fast-forward|\(fetch first\)|divergent/i.test(t))
    return what.startsWith("push")
      ? new Fail(409, "There are commits on the other side that you do not have yet. Pull them first.")
      : new Fail(409, "Both sides have new commits. Put yours on top of theirs in the terminal.", "git pull --rebase");
  if (/unresolved conflict|unmerged files|needs merge|not concluded your merge/i.test(t))
    return new Fail(409, "Some files are still in conflict. Settle them and stage them first.");
  const lost = /would be overwritten by (?:merge|checkout):\n((?:\t.*\n)+)/.exec(t);
  if (lost) {
    const names = lost[1].trim().split(/\s*\n\s*/);
    const which = names.slice(0, 3).join(", ") + (names.length > 3 ? ` and ${names.length - 3} more` : "");
    return new Fail(409, `This would lose what you changed in ${which}. Commit it first.`);
  }
  const first = t
    .split("\n")
    .map((l) => l.replace(/^(fatal|error|warning): /, "").trim())
    .find(Boolean);
  return new Fail(409, first ? `Git says: ${first.slice(0, 300)}` : "Git could not do that.");
}

// Changing something: with the owner's own settings, hooks and keys, as in their terminal. What would ask a question there
// has nobody to ask here, and says so at once.
export const act = (
  cwd: string,
  args: string[],
  o: { input?: string; ms?: number; signal?: AbortSignal; heard?: (said: string) => void } = {},
) =>
  new Promise<string>((done, lost) => {
    const p = spawn("git", args, {
      cwd,
      detached: true,
      stdio: "pipe",
      env: {
        ...process.env,
        LC_ALL: "C.UTF-8",
        GIT_TERMINAL_PROMPT: "0",
        GIT_EDITOR: "true",
        GIT_ASKPASS: "false",
        SSH_ASKPASS: "false",
        SSH_ASKPASS_REQUIRE: "force",
        GIT_LITERAL_PATHSPECS: "1",
      },
    });
    let out = "";
    let err = "";
    let late = false;
    const stop = () => {
      try {
        process.kill(-p.pid!, "SIGTERM");
      } catch {}
    };
    const end = setTimeout(() => {
      late = true;
      stop();
    }, o.ms ?? 30_000);
    o.signal?.addEventListener("abort", stop, { once: true });
    p.stdout.on("data", (b) => out.length < 1e5 && (out += b));
    p.stderr.on("data", (b) => {
      if (o.heard) o.heard(String(b));
      // How far it is, said again and again on one line, is not what went wrong.
      err = (err + b).replace(/[^\r\n]*\r(?!\n)/g, "").slice(-1e5);
    });
    p.on("error", () => (clearTimeout(end), lost(new Fail(500, "Git cannot be started on this machine."))));
    p.on("close", (code) => {
      clearTimeout(end);
      o.signal?.removeEventListener("abort", stop);
      if (o.signal?.aborted) return lost(o.signal.reason);
      if (!code && !late) return done(out);
      lost(
        late
          ? new Fail(504, "Git did not come to an end. It may wait for something it asks only in a terminal.")
          : sentence(err + "\n" + out, args.join(" ")),
      );
    });
    p.stdin.on("error", () => {});
    p.stdin.end(o.input ?? "");
  });
const LIST = ["--pathspec-from-file=-", "--pathspec-file-nul"];

/** What `git status --porcelain=v2 -z` says, taken apart. */
function read(text: string) {
  const head: Record<string, string> = {};
  const files: { x: string; y: string; path: string; from?: string }[] = [];
  const parts = text.split("\0");
  for (let i = 0; i < parts.length; i++) {
    const p = parts[i];
    if (p[0] === "#") {
      const at = p.indexOf(" ", 2);
      head[p.slice(2, at)] = p.slice(at + 1);
    } else if (p[0] === "?" || p[0] === "!") files.push({ x: p[0], y: p[0], path: p.slice(2) });
    else if (/^[12u] /.test(p)) {
      const f = p.split(" ");
      const n = p[0] === "1" ? 8 : p[0] === "2" ? 9 : 10;
      const path = f.slice(n).join(" ");
      if (p[0] === "u") files.push({ x: "U", y: "U", path });
      else files.push({ x: f[1][0], y: f[1][1], path, ...(p[0] === "2" ? { from: parts[++i] } : {}) });
    }
  }
  const [, ahead, behind] = /^\+(\d+) -(\d+)$/.exec(head["branch.ab"] ?? "") ?? [];
  return {
    branch: head["branch.head"] === "(detached)" ? "" : (head["branch.head"] ?? ""),
    upstream: head["branch.upstream"] ?? "",
    first: head["branch.oid"] === "(initial)",
    ahead: Number(ahead ?? 0),
    behind: Number(behind ?? 0),
    files,
  };
}
/** All that a commit did, to read. */
async function commit(cwd: string, hash: string) {
  const format = "--format=commit %H%nAuthor: %an%nDate:   %ad%n%n%B";
  const b = await git(cwd, "show", "--stat", "--patch", "--src-prefix=a/", "--dst-prefix=b/", format, hash);
  if (!b) throw new Fail(404, "That commit is not here.");
  return b.subarray(0, SHOWN).toString("utf8") + (b.length > SHOWN ? "\n\n(cut here: it is longer)\n" : "");
}
/** Where in that text line `n` of a file stands. */
function written(text: string, path: string, n: number) {
  const all = text.split("\n");
  const from = all.findIndex((l) => l.trimEnd() === "+++ b/" + path); // a tab follows a name with a space in it
  if (from < 0) return;
  for (let i = from + 1, now = 0; i < all.length && !all[i].startsWith("diff "); i++) {
    const h = /^@@ -\S+ \+(\d+)/.exec(all[i]);
    if (h) now = Number(h[1]);
    else if (/^[ +]/.test(all[i]) && now++ === n) return i + 1;
  }
}
const status = (cwd: string, ...more: string[]) =>
  ask(cwd, "status", "--porcelain=v2", "--branch", "-z", "--untracked-files=all", ...more);
/** Lines that came and went, by path. */
function sizes(text: string) {
  const out = new Map<string, { added?: number; removed?: number }>();
  const parts = text.split("\0");
  for (let i = 0; i < parts.length; i++) {
    const [a, r, path] = parts[i].split("\t");
    if (path === undefined) continue;
    const to = path || parts[(i += 2)];
    if (a !== "-") out.set(to, { added: Number(a), removed: Number(r) });
  }
  return out;
}

export default function (app: App) {
  const spaces = app.use<Workspaces>("workspaces");
  const files = () => app.use<Files>("files");
  const history = () => app.use<History>("history");
  const repos = (dir: string) =>
    existsSync(join(dir, ".git"))
      ? [""]
      : readdirSync(dir, { withFileTypes: true })
          .filter((e) => e.isDirectory() && !skip.has(e.name) && existsSync(join(dir, e.name, ".git")))
          .map((e) => e.name)
          .slice(0, 8);
  const find = (id: string, root: string) => {
    const dir = spaces.dir(id);
    if (!repos(dir).includes(root)) throw new Fail(404, "There is no repository there any more.");
    return { dir, at: join(dir, root), under: (p: string) => (root ? root + "/" : "") + p };
  };

  app.route("GET", "/api/workspaces/:id/git", async (c) => {
    const dir = spaces.dir(c.params.id);
    const out: GitState = { repos: [], changes: {}, ignored: [] };
    await Promise.all(
      repos(dir).map(async (root) => {
        const text = await status(join(dir, root), "--ignored=matching");
        if (!text) return;
        const s = read(text);
        const under = (p: string) => (root ? root + "/" : "") + p.replace(/\/$/, "");
        out.repos.push({ root, branch: s.branch, ahead: s.ahead, behind: s.behind });
        for (const { x, y, path } of s.files)
          if (x === "!") out.ignored.push(under(path));
          else
            out.changes[under(path)] =
              x === "?"
                ? "U"
                : x === "U"
                  ? "C"
                  : x === "R"
                    ? "R"
                    : x === "D" || y === "D"
                      ? "D"
                      : x === "A"
                        ? "A"
                        : "M";
      }),
    );
    out.repos.sort((a, b) => a.root.localeCompare(b.root));
    return out;
  });
  /** The repository that a file belongs to, and its name in there. */
  const holder = (id: string, path: string) => {
    const dir = spaces.dir(id);
    const root = repos(dir).find((r) => !r || path.startsWith(r + "/"));
    inside(dir, path);
    return root === undefined ? null : { at: join(dir, root), name: path.slice(root ? root.length + 1 : 0) };
  };
  // A file as it was in the last commit, or as the next one takes it.
  for (const [name, ref] of [
    ["head", "HEAD:./"],
    ["staged", ":./"],
  ])
    app.route("GET", `/api/workspaces/:id/git/${name}/*path`, async (c) => {
      const path = c.params.path;
      const of = holder(c.params.id, path);
      const b = of && (await git(of.at, "show", ref + of.name));
      const { most } = app.use<Files>("files").guise(path) ?? { most: 8 << 20 };
      return { text: b && b.length < most ? (app.use<Files>("files").read(path, b)?.text ?? null) : null };
    });
  // The commit that a line comes from, opened where it wrote it. New spaces before a line do not count as writing it.
  app.route("GET", "/api/workspaces/:id/git/origin/*path", async (c) => {
    const of = holder(c.params.id, c.params.path);
    const line = Number(c.query("line")) || 1;
    const said = of && (await ask(of.at, "blame", "-w", "--porcelain", `-L${line},${line}`, "--", of.name));
    const [, hash, was] = /^(\w+) (\d+)/.exec(said || "") ?? [];
    if (!hash || /^0+$/.test(hash)) return { hash: null };
    const part = (key: string) => new RegExp(`^${key} (.*)`, "m").exec(said!)?.[1] ?? "";
    const text = await commit(of!.at, hash);
    return { hash, title: part("summary"), text, line: written(text, part("filename"), Number(was)) };
  });

  async function look(id: string, root: string): Promise<Repo> {
    const { at, under } = find(id, root);
    const [text, cached, work, log, remotes, own] = await Promise.all([
      status(at),
      ask(at, "diff", "--cached", "--numstat", "-z"),
      ask(at, "diff", "--numstat", "-z"),
      ask(at, "log", "-n", "80", "--format=%H%x1f%at%x1f%an%x1f%s%x1e"),
      ask(at, "remote"),
      ask(at, "rev-parse", "--git-dir"),
    ]);
    const s = read(text);
    const staged: Change[] = [];
    const open: Change[] = [];
    const add = (to: Change[], n: Map<string, object>, path: string, state: Letter, from?: string) =>
      to.push({ path: under(path), state, ...(from ? { from: under(from) } : {}), ...n.get(path) });
    const [a, b] = [sizes(cached), sizes(work)];
    for (const f of s.files) {
      if (f.x === "?") add(open, b, f.path, "U");
      else if (f.x === "U") add(open, new Map(), f.path, "C");
      else {
        if (f.x !== ".") add(staged, a, f.path, f.x === "C" ? "A" : f.x === "T" ? "M" : (f.x as Letter), f.from);
        if (f.y !== ".") add(open, b, f.path, f.y === "D" ? "D" : f.y === "A" ? "U" : "M");
      }
    }
    // Those in conflict first: nothing else can go on before them.
    open.sort((x, y) => Number(y.state === "C") - Number(x.state === "C") || x.path.localeCompare(y.path));
    const list = remotes.split("\n").filter(Boolean);
    const only = list.length ? await ask(at, "rev-list", "--max-count=200", "HEAD", "--not", "--remotes") : "";
    const unsent = new Set(only.split("\n"));
    const inner = resolve(at, own.trim());
    const has = (f: string) => existsSync(join(inner, f));
    const what =
      has("rebase-merge") || has("rebase-apply")
        ? "rebase"
        : has("MERGE_HEAD")
          ? "merge"
          : has("CHERRY_PICK_HEAD")
            ? "cherry-pick"
            : has("REVERT_HEAD")
              ? "revert"
              : null;
    return {
      root,
      branch: s.branch,
      upstream: s.upstream,
      ahead: s.ahead,
      behind: s.behind,
      remote: list.includes("origin") ? "origin" : (list[0] ?? ""),
      staged: staged.slice(0, MOST),
      open: open.slice(0, MOST),
      more: Math.max(0, staged.length - MOST) + Math.max(0, open.length - MOST),
      commits: log
        .split("\x1e")
        .map((l) => l.trim().split("\x1f"))
        .filter((l) => l.length > 3)
        .map(([hash, when, who, ...title]): Commit => ({
          hash,
          at: Number(when) * 1000,
          who,
          title: title.join(" "),
          ...(unsent.has(hash) ? { unsent: true } : {}),
        })),
      ...(what
        ? {
            under: {
              what,
              message: has("MERGE_MSG")
                ? readFileSync(join(inner, "MERGE_MSG"), "utf8")
                    .replace(/^#.*\n?/gm, "")
                    .trim()
                : "",
            },
          }
        : {}),
    };
  }
  app.route("GET", "/api/workspaces/:id/git/repo", (c) => look(c.params.id, c.query("root")));
  app.route("GET", "/api/workspaces/:id/git/commit/:hash", async (c) => {
    const { at } = find(c.params.id, c.query("root"));
    if (!/^[0-9a-f]{7,64}$/.test(c.params.hash)) throw new Fail(400, "That is no commit.");
    return { text: await commit(at, c.params.hash) };
  });
  app.route("GET", "/api/workspaces/:id/git/branches", async (c) => {
    const { at } = find(c.params.id, c.query("root"));
    const text = await ask(
      at,
      "for-each-ref",
      "--sort=-committerdate",
      "--count=400",
      "--format=%(refname)%1f%(committerdate:unix)%1f%(HEAD)",
      "refs/heads",
      "refs/remotes",
    );
    const all = text
      .split("\n")
      .filter(Boolean)
      .map((l) => l.split("\x1f"))
      .map(([ref, when, on]) => ({ ref, at: Number(when) * 1000, on: on === "*" }));
    const mine = all.filter((b) => b.ref.startsWith("refs/heads/")).map((b) => ({ ...b, name: b.ref.slice(11) }));
    const have = new Set(mine.map((b) => b.name));
    // A branch that is only on the other side gets its place here when it is chosen.
    const theirs = all
      .filter((b) => b.ref.startsWith("refs/remotes/") && !b.ref.endsWith("/HEAD"))
      .map((b) => ({ ...b, name: b.ref.slice(13).replace(/^[^/]+\//, ""), away: b.ref.slice(13).split("/")[0] }))
      .filter((b) => !have.has(b.name) && have.add(b.name));
    return [...mine, ...theirs].map(({ name, at, on, ...r }) => ({
      name,
      at,
      on,
      ...("away" in r ? { away: r.away } : {}),
    }));
  });

  // One at a time in each repository: git itself refuses a second one.
  const turns = new Map<string, Promise<unknown>>();
  const turn = <T>(at: string, f: () => Promise<T>) => {
    const next = (turns.get(at) ?? Promise.resolve()).then(f, f);
    const settled = next.catch(() => {});
    turns.set(at, settled);
    void settled.then(() => turns.get(at) === settled && turns.delete(at));
    return next;
  };
  /** Git takes a file with both versions of a conflict in it without a word. Nobody wants that in a commit. */
  async function settled(id: string, root: string, paths?: string[]) {
    const dir = spaces.dir(id);
    const still = (await look(id, root)).open
      .filter((f) => f.state === "C" && (!paths || paths.includes(f.path)))
      .map((f) => f.path)
      .filter((p) => {
        const f = inside(dir, p);
        const is = statSync(f, { throwIfNoEntry: false });
        return is?.isFile() && is.size < 8 << 20 && conflicts(readFileSync(f, "utf8").split(/\r?\n/)).length;
      });
    if (still.length)
      throw new Fail(
        409,
        still.length === 1
          ? `Both versions are still in ${still[0]}. Choose between them first.`
          : `Both versions are still in ${still.length} files: ${still.slice(0, 3).join(", ")}. Choose between them first.`,
      );
  }
  type Do = {
    root: string;
    paths?: string[];
    message?: string;
    all?: boolean;
    hash?: string;
    name?: string;
    make?: boolean;
  };
  /** What to do, by name. Each answers with the repository as it is afterwards. */
  const does: Record<string, (w: { id: string; at: string; root: string }, o: Do) => Promise<object | void>> = {
    async stage({ id, at, root }, o) {
      await settled(id, root, o.paths);
      if (!o.paths) return void (await act(at, ["add", "-A"]));
      await act(at, ["add", "-A", ...LIST], { input: names(root, o.paths) });
    },
    async unstage({ at, root }, o) {
      await act(at, ["reset", "-q", ...(o.paths ? LIST : [])], { input: o.paths ? names(root, o.paths) : "" });
    },
    // Back to what is staged, or to the last commit. What is given up goes into the history first, so that it can come back.
    async discard({ id, at, root }, o) {
      const now = new Map((await look(id, root)).open.filter((f) => f.state !== "C").map((f) => [f.path, f]));
      const want = [...new Set(o.paths ?? now.keys())].filter((p) => now.has(p));
      const dir = spaces.dir(id);
      const before = want.map((path): Before => {
        const is = statSync(inside(dir, path), { throwIfNoEntry: false });
        if (!is) return { path, version: null };
        const version = is.size <= KEEP && history().keep(id, path, { why: "Before going back" });
        if (!version) throw new Fail(413, `No copy of ${path} can be kept here. Put it back in the terminal.`);
        return { path, version };
      });
      const known = want.filter((p) => now.get(p)!.state !== "U");
      if (known.length) await act(at, ["restore", "--worktree", ...LIST], { input: names(root, known) });
      for (const p of want) if (now.get(p)!.state === "U") files().remove(id, p);
      return { before };
    },
    async commit({ id, at, root }, o) {
      const message = String(o.message ?? "").trim();
      if (!message) throw new Fail(400, "Say in a few words what you changed.");
      if (o.all) {
        await settled(id, root);
        await act(at, ["add", "-A"]);
      }
      try {
        await act(at, ["commit", "-q", "-F", "-"], { input: message + "\n", ms: 180_000 });
      } catch (e) {
        if (o.all) await act(at, ["reset", "-q"]).catch(() => {});
        throw e;
      }
      return { made: (await ask(at, "rev-parse", "HEAD")).trim() };
    },
    async uncommit({ id, at, root }, o) {
      const { commits, remote } = await look(id, root);
      if (commits[0]?.hash !== o.hash) throw new Fail(409, "There are newer commits. Take those back first.");
      if (remote && !commits[0]!.unsent)
        throw new Fail(409, "That commit has been sent. It cannot be taken back here.");
      await act(at, commits[1] ? ["reset", "--soft", "-q", "HEAD~1"] : ["update-ref", "-d", "HEAD"]);
      if (o.all) await act(at, ["reset", "-q"]);
    },
    async push({ id, at, root }) {
      const r = await look(id, root);
      if (!r.branch) throw new Fail(409, "No branch is checked out. Make one for these commits first.");
      if (!r.remote) throw new Fail(409, "This repository knows no other place yet.");
      await act(at, r.upstream ? ["push"] : ["push", "-u", "--", r.remote, r.branch], { ms: 180_000 });
    },
    async pull({ at }) {
      await act(at, ["pull", "--ff-only"], { ms: 180_000 });
    },
    async switch({ at }, o) {
      const name = String(o.name ?? "").trim();
      if (!name || name[0] === "-") throw new Fail(400, "A branch needs a name.");
      if (o.make) await act(at, ["switch", "-q", "-c", name]);
      else await act(at, ["switch", "-q", name]);
    },
  };
  const names = (root: string, paths: string[]) => paths.map((p) => (root ? p.slice(root.length + 1) : p)).join("\0");

  app.route("POST", "/api/workspaces/:id/git", async (c) => {
    const id = c.params.id;
    const dir = spaces.dir(id);
    if (existsSync(join(dir, ".git"))) throw new Fail(409, "This workspace is a repository already.");
    await act(dir, ["init", "-q", "-b", "main"]);
    app.emit("git", { workspace: id });
    return look(id, "");
  });
  app.route("POST", "/api/workspaces/:id/git/:do", async (c) => {
    const o = await c.json<Do>(4 << 20);
    const id = c.params.id;
    const job = Object.hasOwn(does, c.params.do) ? does[c.params.do] : undefined;
    if (!job) throw new Fail(404, "Git is not asked for that here.");
    const root = String(o.root ?? "");
    const { dir, at } = find(id, root);
    for (const p of o.paths ?? []) {
      inside(dir, p);
      if (root && !p.startsWith(root + "/")) throw new Fail(400, "That file is in another repository.");
    }
    return turn(at, async () => {
      const said = await job({ id, at, root }, o);
      return { ...(await look(id, root)), ...said };
    });
  });
}
