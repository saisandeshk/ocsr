// What git knows about the open workspace: marks in the file tree, and in the margin what changed since the last commit.
import type { GitState } from "../../../shared/git";
import { compare, lines } from "../../../shared/merge";
import { api, enc } from "../core/api";
import { on } from "../core/events.svelte";
import { desk } from "../core/desk.svelte";
import type { Doc } from "./docs.svelte";
import { ide, type Mark } from "./ide.svelte";

class Git {
  repos = $state.raw<GitState["repos"]>([]);
  changes = $state.raw<GitState["changes"]>({});
  private ignored = $state.raw(new Set<string>());
  /** Folders with something changed in them. */
  folders = $derived(
    new Set(
      Object.keys(this.changes).flatMap((p) =>
        p
          .split("/")
          .slice(0, -1)
          .map((_, i, all) => all.slice(0, i + 1).join("/")),
      ),
    ),
  );
  private head = new Map<string, Promise<string | null>>();
  private timer = 0;
  private drawing = new Map<string, number>();
  dim(path: string) {
    if (!this.ignored.size) return false;
    for (let p = path; p; p = p.slice(0, Math.max(0, p.lastIndexOf("/")))) if (this.ignored.has(p)) return true;
    return false;
  }
  /** The file as it was in the last commit, or null when git does not know it. */
  committed(path: string) {
    if (!this.head.has(path))
      this.head.set(
        path,
        api.get(`/workspaces/${desk.ws!.id}/git/head/${enc(path)}`).then(
          (r) => r.text?.replace(/\r\n/g, "\n") ?? null,
          () => {
            this.head.delete(path);
            return null;
          },
        ),
      );
    return this.head.get(path)!;
  }
  async refresh() {
    const id = desk.ws?.id;
    if (!id) return;
    const g = await api.get<GitState>(`/workspaces/${id}/git`).catch(() => null);
    if (!g || desk.ws?.id !== id) return;
    this.repos = g.repos;
    this.changes = g.changes;
    this.ignored = new Set(g.ignored);
  }
  private soon(ms = 350) {
    clearTimeout(this.timer);
    this.timer = window.setTimeout(() => void this.refresh(), ms);
  }
  private async draw(d: Doc) {
    // This comes a moment after a change, and the workspace may have been left in it.
    if (!desk.ws || d.model.isDisposed()) return;
    const old = await this.committed(d.path);
    if (d.model.isDisposed()) return;
    if (old === null) return ide.mark("git", d.path, []);
    const now = d.text();
    ide.mark(
      "git",
      d.path,
      compare(lines(old), lines(now)).map((h): Mark =>
        h.b0 === h.b1
          ? { line: Math.max(1, h.b0), margin: h.b0 ? "git cut" : "git cut top" }
          : { line: h.b0 + 1, endLine: h.b1, margin: h.a0 === h.a1 ? "git add" : "git mod" },
      ),
    );
  }
  later(d: Doc) {
    clearTimeout(this.drawing.get(d.path));
    this.drawing.set(
      d.path,
      window.setTimeout(() => {
        this.drawing.delete(d.path);
        void this.draw(d);
      }, 250),
    );
  }
  listen() {
    on("desk", () => {
      this.repos = [];
      this.changes = {};
      this.ignored = new Set();
      this.head.clear();
    });
    on("ide", () => void this.refresh());
    on("saved", () => this.repos.length && this.soon());
    on("files", (e) => {
      if (e.workspace === desk.ws?.id && (this.repos.length || e.tree)) this.soon();
    });
    on("git", (e) => {
      if (e.workspace !== desk.ws?.id) return;
      this.head.clear();
      this.soon(50);
      for (const g of ide.groups) if (g.tab?.doc && !g.tab.virtual) this.later(g.tab.doc);
    });
    ide.onChange((path) => {
      const d = this.repos.length ? ide.docs.all.get(path) : null;
      if (d && !d.virtual) this.later(d);
    });
    $effect.root(() => {
      $effect(() => {
        if (!this.repos.length) return;
        for (const g of ide.groups) {
          const d = g.tab?.doc;
          if (d && !d.virtual) void this.draw(d);
        }
      });
    });
  }
}
export const git = new Git();
