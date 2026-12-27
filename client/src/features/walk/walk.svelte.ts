// "Show me around": which code there is to be shown around in, and the lines of a stop, marked in the editor.
import { lastName, titleOf, whereNow, type Stop, type Walk, type WalkLine } from "../../../../shared/walk";
import { repoAt } from "../../../../shared/take";
import type { Source, WorkspaceCard } from "../../../../shared/types";
import { api } from "../../core/api";
import { desk, make } from "../../core/desk.svelte";
import { emit, on } from "../../core/events.svelte";
import { newest } from "../../core/newest";
import { go } from "../../core/router.svelte";
import { git } from "../../ide/git.svelte";
import { ide } from "../../ide/ide.svelte";
import { asking } from "../ask/ask.svelte";
import { take } from "../take/take.svelte";

/** Said at a stop whose lines are gone. */
export const CHANGED = "These lines have changed since, and are not to be found any more.";
const OWNER = "walk";
const WORD = "walk-word";
const spot = (s: Stop) => `${s.path} ${s.from}`;
class Walks {
  /** What was made in this workspace, the newest first. */
  lines = $state.raw<WalkLine[]>([]);
  private of = "";
  private timer = 0;
  private coming = Promise.resolve();

  listen() {
    on("walk", (e: { id: string; workspace: string; seen?: number }) => {
      if (this.of !== e.workspace) return;
      if (e.seen !== undefined)
        return void (this.lines = this.lines.map((l) => (l.id === e.id ? { ...l, seen: l.seen + 1 } : l)));
      clearTimeout(this.timer);
      this.timer = window.setTimeout(() => void this.load(true), 250);
    });
  }
  load(again = false) {
    const ws = desk.ws?.id;
    if (!ws || (this.of === ws && !again)) return this.coming;
    if (this.of !== ws) this.lines = [];
    this.of = ws;
    return (this.coming = this.ask());
  }
  private ask = newest(async () => {
    const ws = this.of;
    const lines = await api.get<WalkLine[]>("/walks/" + ws).catch(() => null);
    if (lines && this.of === ws) this.lines = lines;
  });

  /** The repositories that lie in this workspace. */
  get programs(): string[] {
    return git.repos.map((r) => r.root).filter(Boolean);
  }
  /** The folders one can be shown around in, the one at hand first; "" is all that is here. */
  get roots(): string[] {
    const repos = this.programs;
    const dirs = ide.tree.filter((e) => e.dir && !e.name.startsWith(".")).map((e) => e.path);
    const all = [...new Set([...repos, ...dirs])];
    // One folder and nothing beside it: that is the program. Otherwise what lies on top may belong together.
    const files = ide.tree.some((e) => !e.dir && !e.name.startsWith("."));
    const here = all.find((r) => ide.active?.startsWith(r + "/"));
    const roots = !all.length || git.repos.some((r) => !r.root) ? ["", ...all] : files ? [...all, ""] : all;
    return here ? [here, ...roots.filter((r) => r !== here)] : roots;
  }
  name = (root: string) => lastName(root) || desk.ws?.name || "";

  /** A walk through a folder or a file. One that was made before is gone on with. */
  async start(root: string, wish = "") {
    const ws = desk.ws;
    if (!ws || !(await asking.helped())) return;
    emit("hush"); // a video that plays waits
    const w = await api.post<Walk>("/walks/" + ws.id, { root, wish });
    if (desk.ws?.id === ws.id) this.open(w);
  }
  open(w: Pick<Walk, "id" | "root" | "wish">) {
    if (asking.open) asking.hide();
    desk.add({
      kind: "walk",
      ref: w.id,
      title: titleOf(w, desk.ws!.name),
      ...(w.wish ? { by: this.name(w.root) } : {}),
    });
  }

  private turn = 0;
  /** Opens the place of a stop and marks its lines. Says why when that is not possible, and null when its text has not come: the line
   *  is gone, and that has been said. `still`: for somebody who has not moved, so
   *  another file that is in front stays there; `here`: whether it is still wanted when the file has come. */
  async show(s: Stop, o: { still: boolean; here: () => boolean }): Promise<string | null> {
    const turn = ++this.turn;
    if (!ide.known.has(s.path)) {
      const there = await this.there(s.path);
      if (!o.here()) return "";
      if (!there) return `${s.path} is not here any more.`;
    }
    // Who comes back to it finds the lines again, unless they have gone on to another file since.
    const follow = !o.still || ide.active === s.path;
    // In a text that is in front already it glides there. One that has only just come is still being laid out, and would stop half way.
    const how = !o.still && desk.ws?.view !== "read" && ide.active === s.path && this.linesOf(s) ? 0 : 1;
    const open = { preview: !o.still, focus: false, still: o.still };
    if (follow) await ide.open(s.path, open);
    if (turn !== this.turn || !o.here()) return "";
    const lines = this.linesOf(s);
    const at = lines && whereNow(lines, s);
    this.leave();
    if (!at) return lines ? CHANGED : follow ? null : "";
    this.mark(s, at);
    if (!follow || ide.active !== s.path) return "";
    // Where they are now is known only from the text. When the editor itself is still on its way, it goes there as soon as it comes.
    await ide.open(s.path, { ...open, line: at.from });
    const e = ide.editor;
    if (!e || turn !== this.turn || !o.here() || ide.active !== s.path) return "";
    // All of them are to be seen, if there is room; else they begin near the top.
    const room = e.getLayoutInfo().height / (e.getTopForLineNumber(2) - e.getTopForLineNumber(1) || 20);
    if (at.to - at.from + 3 < room) e.revealLinesInCenter(at.from, at.to, how);
    else e.revealRangeNearTop({ startLineNumber: at.from, startColumn: 1, endLineNumber: at.to, endColumn: 1 }, how);
    return "";
  }
  private async there(path: string) {
    const ws = desk.ws?.id;
    await ide.refresh().catch(() => {});
    if (!ws || ide.known.has(path)) return !!ws;
    // A folder that has never been opened is not known yet.
    return api.get(`/workspaces/${ws}/names`).then(
      (all: string[]) => all.includes(path),
      () => true, // nobody could say; whoever opens it hears why
    );
  }
  /** The stop whose lines are marked. */
  private marked = "";
  private mark(s: Stop, at: { from: number; to: number }) {
    this.marked = spot(s);
    ide.mark(OWNER, s.path, [{ line: at.from, endLine: at.to, whole: true, class: "walk-lines", margin: "walk-edge" }]);
  }
  /** Where the lines of a stop are now, if its file is open. What is marked moves along while somebody writes. */
  place(s: Stop): { from: number; to: number } | null {
    const lines = this.linesOf(s);
    if (!lines) return null;
    if (this.marked !== spot(s)) return whereNow(lines, s);
    const [r] = ide.marked(OWNER, s.path);
    const left = r && !r.isEmpty() && lines.slice(r.startLineNumber - 1, r.endLineNumber).some((l) => l.trim());
    return left ? { from: r.startLineNumber, to: r.endLineNumber } : null;
  }
  /** Somebody has written in the file of the stop in front. Lines that were thrown away are marked again when they come back. */
  follow(s: Stop) {
    const at = this.place(s);
    if (!at) this.leave();
    else if (this.marked !== spot(s)) this.mark(s, at);
    return at;
  }
  private linesOf = (s: Stop) => ide.docs.all.get(s.path)?.model.getLinesContent();
  leave = () => {
    this.marked = "";
    ide.unmark(OWNER);
    ide.unmark(WORD);
  };
  /** Where words of the text stand in the lines of a stop. "x = f(...)" is found by what comes before the dots. */
  word(s: Stop, said: string): { line: number; column: number; endColumn: number } | null {
    const w = said.split(/\s*(?:\.{3}|…)/)[0].trim();
    const lines = this.linesOf(s);
    const at = this.place(s);
    if (!at || !w) return null;
    // A name is not found inside of another. One that stands alone comes before one that belongs to something, as in `self.x`.
    const it = w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + (/\w$/.test(w) ? "(?!\\w)" : "");
    for (const before of ["(?<![\\w.])", "(?<!\\w)"]) {
      const whole = new RegExp((/^\w/.test(w) ? before : "") + it);
      for (let n = at.from; n <= at.to; n++) {
        // What is said in a comment is not the thing itself.
        const m = whole.exec(lines![n - 1].replace(/(^|\s)(#(?!include|define)|\/\/).*$/, ""));
        if (m) return { line: n, column: m.index + 1, endColumn: m.index + 1 + w.length };
      }
    }
    return null;
  }
  /** Shows them there while the pointer rests on them, and with a click brings them into view. */
  point(s: Stop | undefined, said: string, go = false) {
    const at = s && said ? this.word(s, said) : null;
    if (!at) return ide.unmark(WORD);
    ide.mark(WORD, s!.path, [{ ...at, endLine: at.line, whole: false, class: "walk-word" }]);
    if (go && ide.active === s!.path) ide.editor?.revealLineInCenterIfOutsideViewport(at.line, 0);
  }
  /** The tab a walk has now, after it was written anew or while it is open. */
  tab = (id: string): Source | undefined => desk.sources.find((s) => s.kind === "walk" && s.ref === id);
}
export const walks = new Walks();

/** The files of a workspace come a moment after it. */
export const files = (id = desk.ws?.id) =>
  new Promise<void>((done) => {
    if (desk.ws?.id === id && ide.ready) return done();
    const off = on("ide", (e: { id: string }) => e.id === id && (off(), done()));
  });
/** From the address of a repository: its code comes into the workspace that is open, or into one of its own, and the walk begins. */
export async function around(url: string, wish = "") {
  const what = repoAt(url);
  // Whom to ask is settled before anything is fetched.
  if (!what || !(await asking.helped())) return;
  if (!desk.ws) {
    const had = (await api.get<WorkspaceCard[]>("/workspaces")).find((w) => w.name === what.name);
    const w = had ? { id: had.id, again: false } : await make({ name: what.name });
    if (w.again) return;
    const there = files(w.id);
    go("/w/" + w.id);
    await there;
  }
  const path = await take(url, { known: true });
  if (path) await walks.start(path, wish);
}
