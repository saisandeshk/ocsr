// What git says about the files of a workspace: which changed, which it ignores, and what the last commit had.
// Reads only. A workspace may be a repository itself or hold a few cloned ones.
import { execFile } from "node:child_process";
import { existsSync, readdirSync } from "node:fs";
import { join } from "node:path";
import type { App } from "../app.ts";
import { inside } from "../http.ts";
import { decode, skip } from "./files.ts";
import type { Workspaces } from "./workspaces.ts";

/** M changed, A new and staged, U new and unknown to git, D deleted, R renamed, C in conflict. */
export type GitState = {
  repos: { root: string; branch: string }[];
  changes: Record<string, "M" | "A" | "U" | "D" | "R" | "C">;
  ignored: string[];
};

// No locks (the owner's own git comes first), no helpers a repository may have configured.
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

export default function (app: App) {
  const spaces = app.use<Workspaces>("workspaces");
  const repos = (dir: string) =>
    existsSync(join(dir, ".git"))
      ? [""]
      : readdirSync(dir, { withFileTypes: true })
          .filter((e) => e.isDirectory() && !skip.has(e.name) && existsSync(join(dir, e.name, ".git")))
          .map((e) => e.name)
          .slice(0, 8);

  app.route("GET", "/api/workspaces/:id/git", async (c) => {
    const dir = spaces.dir(c.params.id);
    const out: GitState = { repos: [], changes: {}, ignored: [] };
    await Promise.all(
      repos(dir).map(async (root) => {
        const text = (
          await git(
            join(dir, root),
            "status",
            "--porcelain=v1",
            "--branch",
            "-z",
            "--untracked-files=all",
            "--ignored=matching",
          )
        )?.toString("utf8");
        if (text === undefined) return;
        const parts = text.split("\0");
        const under = (p: string) => (root ? root + "/" : "") + p.replace(/\/$/, "");
        for (let i = 0; i < parts.length; i++) {
          const s = parts[i].slice(0, 2);
          const p = parts[i].slice(3);
          if (!p) continue;
          if (s === "##") out.repos.push({ root, branch: p.replace(/^No commits yet on /, "").split("...")[0] });
          else if (s === "!!") out.ignored.push(under(p));
          else if (s === "??") out.changes[under(p)] = "U";
          else {
            if (/[RC]/.test(s[0])) i++;
            out.changes[under(p)] = /U|AA|DD/.test(s)
              ? "C"
              : s[0] === "R"
                ? "R"
                : s.includes("D")
                  ? "D"
                  : s[0] === "A"
                    ? "A"
                    : "M";
          }
        }
      }),
    );
    return out;
  });
  app.route("GET", "/api/workspaces/:id/git/head/*path", async (c) => {
    const dir = spaces.dir(c.params.id);
    const path = c.params.path;
    const root = repos(dir).find((r) => !r || path.startsWith(r + "/"));
    inside(dir, path);
    const b =
      root === undefined
        ? null
        : await git(join(dir, root), "show", "HEAD:./" + path.slice(root ? root.length + 1 : 0));
    return { text: b && b.length < 8 << 20 ? (decode(b)?.text ?? null) : null };
  });
}
