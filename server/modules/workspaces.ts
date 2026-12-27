// A workspace is a folder: your files, and .ocsr/workspace.json with what was open. Nothing about it is hidden or special.
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { nextOf } from "../../shared/next.ts";
import type { Source, Workspace, WorkspaceCard } from "../../shared/types.ts";
import { along } from "../along.ts";
import type { App } from "../app.ts";
import { home } from "../config.ts";
import { Fail } from "../http.ts";

const base = join(home, "workspaces");
const trash = join(home, "trash");
const slug = (s: string) =>
  s
    .normalize("NFKD")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 60)
    .replace(/-+$/, "") || "workspace";

export class Workspaces {
  private made = 0;
  /** Called when something in it stands in front of the reader, and again while they go on in it. */
  onShow: (w: Workspace) => void = () => {};
  dir(id: string) {
    if (!/^[a-z0-9][a-z0-9-]*$/.test(id)) throw new Fail(400, "That is not a workspace.");
    const d = join(base, id);
    if (!existsSync(d)) throw new Fail(404, "That workspace no longer exists.");
    return d;
  }
  private file(id: string) {
    return join(base, id, ".ocsr", "workspace.json");
  }
  get(id: string): Workspace {
    const d = this.dir(id);
    const f = this.file(id);
    const info = statSync(d);
    const blank: Workspace = {
      id,
      name: id.replaceAll("-", " ").replace(/^./, (c) => c.toUpperCase()),
      created: info.birthtimeMs,
      opened: info.mtimeMs,
      sources: [],
      active: null,
      view: "both",
      ide: { tabs: [], active: null },
      sizes: {},
    };
    // A folder someone made by hand, or one whose file was damaged, still opens.
    try {
      return existsSync(f) ? { ...blank, ...JSON.parse(readFileSync(f, "utf8")), id } : blank;
    } catch {
      return blank;
    }
  }
  save(w: Workspace) {
    const f = this.file(w.id);
    const own = join(base, w.id, ".ocsr");
    mkdirSync(own, { recursive: true });
    // It leaves itself out of any repository the owner makes here, as .venv does.
    if (!existsSync(join(own, ".gitignore")))
      writeFileSync(join(own, ".gitignore"), "# What ocsr keeps for itself. It is no part of your repository.\n*\n");
    writeFileSync(f + ".new", JSON.stringify(w, null, 1));
    renameSync(f + ".new", f);
    return w;
  }
  /** Unnamed, with nothing in it: what a slip on “New workspace” leaves. It is not listed, and the next new one is this one. */
  private blank(w: Workspace) {
    return w.name === "Untitled" && !w.sources.length && readdirSync(join(base, w.id)).every((f) => f === ".ocsr");
  }
  private all() {
    return readdirSync(base, { withFileTypes: true })
      .filter((e) => e.isDirectory() && !e.name.startsWith("."))
      .map((e) => this.get(e.name));
  }
  list(): WorkspaceCard[] {
    return this.all()
      .filter((w) => !this.blank(w))
      .map((w) => {
        const files = readdirSync(join(base, w.id), { withFileTypes: true })
          .filter((f) => f.isFile() && !f.name.startsWith("."))
          .map((f) => f.name)
          .slice(0, 8);
        return {
          id: w.id,
          name: w.name,
          created: w.created,
          opened: w.opened,
          topic: w.topic,
          route: w.route,
          path: w.path,
          labs: w.labs,
          active: w.active,
          file: w.ide.active,
          sources: w.sources.map(({ id, kind, title, url, ref, at, by }) => ({ id, kind, title, url, ref, at, by })),
          files,
        };
      })
      .sort((a, b) => b.opened - a.opened);
  }
  create(o: { name: string; topic?: string; route?: string; path?: string; sources?: Source[] }) {
    const name =
      String(o.name || "")
        .trim()
        .slice(0, 120) || "Untitled";
    const blank = name === "Untitled" && !o.sources?.length && this.all().find((w) => this.blank(w));
    if (blank) return blank;
    const stem = slug(name);
    // One that lies in the trash keeps its name too: its questions, walks and results are kept under it, and it can come back.
    const gone = new Set((existsSync(trash) ? readdirSync(trash) : []).map((f) => f.replace(/--\d+$/, "")));
    let id = stem;
    for (let n = 2; existsSync(join(base, id)) || gone.has(id); n++) id = `${stem}-${n}`;
    mkdirSync(join(base, id), { recursive: true });
    // No two are made at the same moment: the history knows a workspace by it.
    const now = (this.made = Math.max(Date.now(), this.made + 1));
    const sources = o.sources || [];
    return this.save({
      id,
      name,
      created: now,
      opened: now,
      topic: o.topic,
      route: o.route,
      path: o.path,
      sources,
      active: sources[0]?.id ?? null,
      view: "both",
      ide: { tabs: [], active: null },
      sizes: {},
    });
  }
}

export default function (app: App) {
  const all = new Workspaces();
  app.offer("workspaces", all);
  app.route("GET", "/api/workspaces", () => all.list());
  // A topic has one workspace, and so has a route: asking for it again gives back the one you have.
  app.route("POST", "/api/workspaces", async (c) => {
    const o = await c.json();
    const had =
      (o.topic || o.route) && all.list().find((w) => (o.topic ? w.topic === o.topic : !w.topic && w.route === o.route));
    if (had) return all.get(had.id);
    const w = all.create(o);
    app.emit("workspaces");
    return w;
  });
  app.route("GET", "/api/workspaces/:id", async (c) => {
    const w = all.get(c.params.id);
    w.opened = Date.now();
    all.onShow(w);
    const now = { ...all.save(w), dir: all.dir(w.id) };
    return c.query("along") ? { ...now, along: await along(app.http, nextOf(now, c.query("along") === "2")) } : now;
  });
  // Two windows on one workspace: the last change to a field wins, and the other window hears about it.
  app.route("PATCH", "/api/workspaces/:id", async (c) => {
    const { id: _, created: __, dir: ___, ...change } = await c.json();
    const w = all.save({ ...all.get(c.params.id), ...change });
    if (change.name) app.emit("workspaces");
    if (change.sources || change.active) all.onShow(w);
    return { ok: true, name: w.name };
  });
  // Deleting moves the folder to ~/ocsr/trash, where it stays until you empty it.
  app.route("DELETE", "/api/workspaces/:id", (c) => {
    const d = all.dir(c.params.id);
    mkdirSync(trash, { recursive: true });
    const kept = `${c.params.id}--${Date.now()}`;
    renameSync(d, join(trash, kept));
    app.emit("workspaces");
    return { trash: kept };
  });
  app.route("POST", "/api/trash/:name/restore", (c) => {
    const m = /^([a-z0-9-]+)--\d+$/.exec(c.params.name);
    const from = join(trash, c.params.name);
    if (!m || !existsSync(from)) throw new Fail(404, "It is no longer in the trash.");
    let id = m[1];
    for (let n = 2; existsSync(join(base, id)); n++) id = `${m[1]}-${n}`;
    renameSync(from, join(base, id));
    app.emit("workspaces");
    return { id };
  });
  app.route("DELETE", "/api/trash", () => {
    rmSync(trash, { recursive: true, force: true });
    return { ok: true };
  });
}
