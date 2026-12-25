// Which cells are in front. The parts that draw them are fetched when a file with cells is opened for the first time.
import type * as M from "monaco-editor/editor/editor.api.js";
import { hasCells } from "../../../../shared/cells";
import { desk } from "../../core/desk.svelte";
import { fail } from "../../core/toast.svelte";
import type { Doc } from "../../ide/docs.svelte";
import { ide, type Group } from "../../ide/ide.svelte";
import type { Book } from "./book.svelte";
import type { Stage } from "./stage.svelte";

type Parts = { Book: typeof Book; Stage: typeof Stage };
let parts: Parts | null = null;
let coming: Promise<unknown> | null = null;
const load = () =>
  (coming ??= Promise.all([import("./book.svelte"), import("./stage.svelte"), import("./know")]).then(
    ([b, s, k]) => {
      k.teach((model) => front.bookOn(model));
      parts = { Book: b.Book, Stage: s.Stage };
    },
    (e) => {
      coming = null;
      throw e;
    },
  ));

class Front {
  /** One for each group that shows a file with cells. */
  private stages = $state.raw(new Map<Group, Stage>());
  private books = new Map<Doc, Book>();
  /** The one that has the focus. */
  stage = $derived(this.stages.get(ide.group) ?? null);
  book = $derived(this.stage?.book ?? null);

  bookAt(path: string) {
    for (const [d, b] of this.books) if (d.path === path) return b;
  }
  bookOn(model: M.editor.ITextModel) {
    for (const [d, b] of this.books) if (d.model === model) return b;
  }
  /** Follows an editor from text to text. */
  attach(g: Group, ed: M.editor.IStandaloneCodeEditor) {
    let typed: M.IDisposable | undefined;
    const show = () => {
      typed?.dispose();
      const old = this.stages.get(g);
      const model = ed.getModel();
      if (old && old.book.doc.model === model) return;
      if (old) {
        old.close();
        const rest = new Map(this.stages);
        rest.delete(g);
        this.stages = rest;
      }
      const doc = model && [...ide.docs.all.values()].find((d) => d.model === model);
      if (!doc || doc.virtual || doc.broken || !desk.ws) return;
      const begin = () => {
        if (!parts) return void load().then(() => ed.getModel() === model && show(), fail);
        this.stages = new Map(this.stages).set(g, new parts.Stage(ed as Stage["ed"], this.bookOf(doc)));
      };
      if (hasCells(doc.path, model.getValue())) begin();
      else if (/\.py$/i.test(doc.path))
        // The first mark can be typed at any time.
        typed = model.onDidChangeContent((e) => {
          if (!e.changes.some((c) => /[%\]]/.test(c.text)) || !hasCells(doc.path, model.getValue())) return;
          typed?.dispose();
          // Not in the middle of the edit that others still hear of.
          queueMicrotask(() => ed.getModel() === model && begin());
        });
    };
    ed.onDidChangeModel(show);
    ed.onDidDispose(() => this.leave(g));
    show();
  }
  /** Opens a file at one of its cells: the one of that number, unless it has moved. With `run`, what it needs is run before it. */
  async reach(path: string, cell: { i: number; source: string }, run = false) {
    await ide.open(path, { focus: !run });
    let s: Stage | null = null;
    for (const end = Date.now() + 8000; Date.now() < end; await new Promise((r) => setTimeout(r, 30))) {
      s = this.stage;
      if (s?.book.path === path && s.book.ready && s.book.cells.length) break;
      s = null;
    }
    if (!s) return;
    const all = s.book.cells;
    const c =
      all[cell.i]?.source === cell.source ? all[cell.i] : (all.find((c) => c.source === cell.source) ?? all[cell.i]);
    if (!c) return;
    s.bring(c, !run);
    if (run) s.start(all.slice(0, all.indexOf(c) + 1).filter((x) => x === c || !x.done(s.book.session)));
  }
  private leave(g: Group) {
    this.stages.get(g)?.close();
    const rest = new Map(this.stages);
    if (rest.delete(g)) this.stages = rest;
  }
  /** The cells of a text are known for as long as it is open, in front or not. */
  private bookOf(doc: Doc) {
    let b = this.books.get(doc);
    if (!b) {
      this.books.set(doc, (b = new parts!.Book(doc, desk.ws!.id)));
      doc.model.onWillDispose(() => {
        this.books.get(doc)?.close();
        this.books.delete(doc);
      });
    }
    return b;
  }
}
export const front = new Front();
