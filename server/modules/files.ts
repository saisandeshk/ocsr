// The files of a workspace: read, write, move, watch.
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, statSync, watch, writeFileSync, type FSWatcher } from "node:fs";
import { dirname, join, relative } from "node:path";
import type { Entry } from "../../shared/types.ts";
import type { App } from "../app.ts";
import { Fail, inside, sendFile } from "../http.ts";
import type { Workspaces } from "./workspaces.ts";

const skip = new Set([".ocsr", ".git", "node_modules", "__pycache__", "target", ".zig-cache", ".pytest_cache", ".cache"]);
const LIMIT = 5000;

export function tree(dir: string, base = dir, count = { n: 0 }): Entry[] {
  return readdirSync(dir, { withFileTypes: true }).filter((e) => !skip.has(e.name) && !e.isSymbolicLink()).sort((a, b) => Number(b.isDirectory()) - Number(a.isDirectory()) || a.name.localeCompare(b.name, "en", { numeric: true })).flatMap((e) => {
    if (count.n++ > LIMIT) return [];
    const full = join(dir, e.name), s = statSync(full, { throwIfNoEntry: false }); if (!s) return [];
    return [{ name: e.name, path: relative(base, full), dir: e.isDirectory(), size: s.size, at: s.mtimeMs, ...(e.isDirectory() ? { children: tree(full, base, count) } : {}) }];
  });
}
const binary = (b: Buffer) => b.subarray(0, 8000).includes(0);

export default function (app: App) {
  const spaces = app.use<Workspaces>("workspaces"), at = (id: string, path: string) => inside(spaces.dir(id), path);
  const watchers = new Map<string, { w: FSWatcher; idle: NodeJS.Timeout }>();

  // Watch a workspace while someone looks at it. The client asks again every few minutes.
  function observe(id: string) {
    const old = watchers.get(id), stop = () => { watchers.get(id)?.w.close(); watchers.delete(id); };
    if (old) { clearTimeout(old.idle); old.idle = setTimeout(stop, 15 * 60_000).unref(); return; }
    const dir = spaces.dir(id), changed = new Set<string>(); let timer: NodeJS.Timeout | undefined;
    try {
      const w = watch(dir, { recursive: true }, (_, name) => {
        const path = String(name || ""); if (!path || path.split("/").some((p) => skip.has(p))) return;
        changed.add(path); timer ??= setTimeout(() => { timer = undefined; app.emit("files", { workspace: id, paths: [...changed] }); changed.clear(); }, 60);
      });
      w.on("error", stop); watchers.set(id, { w, idle: setTimeout(stop, 15 * 60_000).unref() });
    } catch (e) { app.log("Cannot watch", dir, e); }
  }
  app.onClose(() => watchers.forEach(({ w }) => w.close()));

  app.route("GET", "/api/workspaces/:id/tree", (c) => { observe(c.params.id); return tree(spaces.dir(c.params.id)); });
  // `?new=1`: a file that is not there yet reads as an empty one.
  app.route("GET", "/api/workspaces/:id/file/*path", (c) => {
    const f = at(c.params.id, c.params.path); if (c.query("raw")) return sendFile(c, f, c.query("download") ? { "Content-Disposition": "attachment" } : {});
    if (!existsSync(f)) { if (c.query("new")) return { text: "", size: 0, at: 0 }; throw new Fail(404, "That file no longer exists."); } const s = statSync(f); if (s.isDirectory()) throw new Fail(400, "That is a folder.");
    if (s.size > 8 << 20) return { binary: true, size: s.size, at: s.mtimeMs };
    const b = readFileSync(f); return binary(b) ? { binary: true, size: s.size, at: s.mtimeMs } : { text: b.toString("utf8"), size: s.size, at: s.mtimeMs };
  });
  // `at` is the version the editor started from (0: there was no file yet). If the file changed on disk since then, the editor decides what to do.
  app.route("PUT", "/api/workspaces/:id/file/*path", async (c) => {
    const f = at(c.params.id, c.params.path), { text, at: seen, force } = await c.json(), now = statSync(f, { throwIfNoEntry: false });
    if (typeof text !== "string") throw new Fail(400, "Expected text.");
    if (now?.isDirectory()) throw new Fail(400, "That is a folder.");
    if (now && seen !== undefined && !force && Math.abs(now.mtimeMs - seen) > 1 && readFileSync(f, "utf8") !== text) throw new Fail(409, "This file changed on disk.");
    mkdirSync(dirname(f), { recursive: true }); writeFileSync(f, text); return { at: statSync(f).mtimeMs };
  });
  app.route("POST", "/api/workspaces/:id/files", async (c) => {
    const o = await c.json<{ do: "folder" | "move" | "copy" | "delete" | "write"; path: string; to?: string; files?: Record<string, string>; keep?: boolean }>(), f = at(c.params.id, o.path || "");
    if (o.do === "folder") mkdirSync(f, { recursive: true });
    else if (o.do === "delete") { if (f === spaces.dir(c.params.id)) throw new Fail(400, "Choose something inside the workspace."); rmSync(f, { recursive: true, force: true }); }
    else if (o.do === "write") { for (const [name, text] of Object.entries(o.files || {})) { const t = at(c.params.id, join(o.path || "", name)); if (o.keep && existsSync(t)) continue; mkdirSync(dirname(t), { recursive: true }); writeFileSync(t, text); } }
    else { const t = at(c.params.id, o.to || ""); if (existsSync(t)) throw new Fail(409, "Something with that name is already there."); mkdirSync(dirname(t), { recursive: true }); if (o.do === "move") renameSync(f, t); else cpSync(f, t, { recursive: true }); }
    return { ok: true };
  });
  app.route("POST", "/api/workspaces/:id/upload/*path", async (c) => { const f = at(c.params.id, c.params.path); mkdirSync(dirname(f), { recursive: true }); writeFileSync(f, await c.bytes(512 << 20)); return { ok: true }; });
}
