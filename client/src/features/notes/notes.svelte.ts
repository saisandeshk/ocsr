// Whether the notes show, and what the rest of the app asks of them. The editor itself is heavy, so it is a file of its
// own (engine.ts), fetched while nothing else is going on: opening the notes then waits for nothing.
import { tick } from "svelte";
import type { Capture } from "../../../../shared/notes";
import { can, run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { fail, toast } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import type { Trouble } from "./pad";

/** The editor, once something has needed it. */
export let loaded: typeof import("./engine") | null = null;
export const engine = async () => (loaded = await import("./engine"));
class Notes {
  /** Why what is on the screen is not on disk yet. Empty nearly always. */
  trouble = $state<Trouble>("");
  /** The cursor is in the notes; `picked` says some words are selected. Asked when a key is pressed, so they are never late. */
  get focused() {
    return !!loaded?.view.hasFocus;
  }
  get picked() {
    return !!loaded && !loaded.view.state.selection.main.empty;
  }
  tab = $derived(desk.source?.kind === "notes");
  drawer = $derived(desk.ws?.sizes.notes === 1 && !this.tab);
  showing = $derived(!!desk.ws && desk.ws.view !== "code" && (this.tab || this.drawer));
  private back: HTMLElement | null = null;

  /** Shows the notes, with the cursor where it was left. */
  async show(o: { focus?: boolean; line?: number } = {}) {
    if (!desk.ws) return;
    if (!this.showing) {
      if (!this.tab) desk.resize("notes", 1);
      if (desk.ws.view === "code") desk.setView("both");
    }
    const from = document.activeElement as HTMLElement | null;
    const e = await engine();
    await e.open(desk.ws.id);
    if (o.focus === false) return;
    if (from && from !== document.body && !e.view.dom.contains(from)) this.back = from;
    await tick();
    await e.visible();
    if (o.line) await e.openAt(o.line);
    else e.view.focus();
  }
  hide() {
    if (this.tab) return;
    if (desk.ws) desk.resize("notes", 0);
  }
  /** Closed: opens them. Open: goes there. There already: closes them, back to what you were doing. */
  toggle() {
    if (this.showing && this.focused) this.leave();
    else void this.show().catch(fail);
  }
  /** Back to where the cursor was before. The drawer closes; a tab stays. */
  leave() {
    this.hide();
    const to = this.back;
    this.back = null;
    if (to?.checkVisibility()) to.focus({ preventScroll: true });
    else if (ide.editor && ide.active) ide.editor.focus();
    else (document.activeElement as HTMLElement | null)?.blur();
  }
  openTab() {
    this.hide();
    desk.add({ kind: "notes", title: "Notes", ref: "notes.md" });
    void this.show().catch(fail);
  }

  /** What is selected, wherever that is: code in the editor, or words in something open on the reading side. */
  selection(): Capture | null {
    const s = getSelection();
    const words = s?.toString().trim();
    const node = s?.anchorNode;
    const el = node instanceof Element ? node : node?.parentElement;
    const source = desk.source;
    if (words && source && el?.closest(".views .on") && !el.closest(".notes-editor"))
      return {
        kind: source.kind,
        title: source.title,
        text: words,
        url: source.url,
        ref: source.ref,
        at: $state.snapshot(source.at),
        page: source.at?.page,
      };
    const path = ide.active;
    const pick = ide.selection();
    const model = ide.model();
    if (!path || !pick || !model) return null;
    const line = !pick.text.trim();
    // The line of the cursor is meant only by someone who is in the code, not by someone at the video beside it.
    if (line && desk.ws?.side === "read") return null;
    const last = pick.endLine > pick.startLine && pick.text.endsWith("\n") ? pick.endLine - 1 : pick.endLine;
    const name = path.split("/").pop()!;
    // Whole lines, so that code keeps its shape; a few words inside one line stay as they are.
    const text =
      line || last > pick.startLine
        ? Array.from({ length: last - pick.startLine + 1 }, (_, i) => model.getLineContent(pick.startLine + i)).join(
            "\n",
          )
        : pick.text;
    if (!text.trim()) return null;
    return {
      kind: "code",
      title: name,
      ref: path,
      lang: ide.lang === "text" ? "" : ide.lang,
      text,
      at: { line: pick.startLine, endLine: last },
    };
  }
  async addSelection() {
    const c = this.selection();
    // Nothing is selected in the desk itself, but perhaps in the website beside the code: it is asked, and answers with a
    // capture. At a video, its moment is what there is to note.
    if (!c) {
      const other = ["site.note", "video.note"].find(can);
      return other ? void run(other) : void toast("Select something first, then add it to the notes.");
    }
    if (ide.tab?.virtual && c.kind === "code") {
      c.ref = undefined;
      c.kind = "output";
    }
    await (await engine()).capture(c);
  }
}
export const notes = new Notes();
