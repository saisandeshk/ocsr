// The reader's own copy of a notebook from the web: the same notebook as a file of the workspace, where it can be changed and
// run. A cell on the page leads to the same cell there.
import type { Doc, NotebookCell } from "../../../../shared/types";
import { api } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { fail } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";

export class Copy {
  /** Where it is, once it was made. */ path = $state<string | null>(null);
  /** Which cell is on its way to the editor; "" for the whole. */ busy = $state<string | null>(null);
  private doc: Doc;
  private off: () => void;
  constructor(doc: Doc) {
    this.doc = doc;
    void this.look();
    // Deleted, or given another name.
    this.off = on("files", (e) => e.workspace === desk.ws?.id && e.tree && void this.look());
  }
  close() {
    this.off();
  }
  private async look() {
    const r = await api
      .get<{ path: string | null }>(`/cells/taken/${desk.ws!.id}?ref=${encodeURIComponent(this.doc.ref)}`)
      .catch(() => null);
    if (r) this.path = r.path;
  }
  /** Opens the copy, which is made now if there is none: at a cell, and with everything up to it run. */
  async open(cell?: NotebookCell, run = false) {
    if (this.busy !== null) return;
    this.busy = cell?.id ?? "";
    try {
      const { path } = await api.post<{ path: string }>("/cells/take/" + desk.ws!.id, { ref: this.doc.ref });
      this.path = path;
      if (!ide.known.has(path)) await ide.refresh();
      if (!cell) return void (await ide.open(path));
      const { front } = await import("../cells/front.svelte");
      await front.reach(path, { i: this.doc.notebook!.cells.indexOf(cell), source: cell.source }, run);
    } catch (e) {
      fail(e);
    } finally {
      this.busy = null;
    }
  }
}
