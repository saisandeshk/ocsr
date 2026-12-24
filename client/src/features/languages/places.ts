// Going somewhere from the editor: to a definition in another file, into a library, to a page about a function. And back again.
import type * as M from "monaco-editor/editor/editor.api.js";
import { IBulkEditService } from "monaco-editor/editor/browser/services/bulkEditService.js";
import { ITextModelService } from "monaco-editor/editor/common/services/resolverService.js";
import { StandaloneServices } from "monaco-editor/editor/standalone/browser/standaloneServices.js";
import { openLink } from "../../core/desk.svelte";
import { fail } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import { apply } from "./edits";

type Spot = { path: string; line: number; column: number };
const past: Spot[] = [], ahead: Spot[] = [];
const here = (): Spot | null => (ide.active ? { path: ide.active, line: ide.cursor.line, column: ide.cursor.column } : null);
/** Remembers where you are before you leave it. */
function leave() { const h = here(), l = past.at(-1); if (h && !(l && l.path === h.path && l.line === h.line)) past.push(h); if (past.length > 100) past.shift(); ahead.length = 0; }
async function step(from: Spot[], to: Spot[]) { const s = from.pop(), h = here(); if (!s) return; if (h) to.push(h); await ide.open(s.path, s); }
export const goBack = () => step(past, ahead), goForward = () => step(ahead, past);

const pathOf = (u: M.Uri) => ide.pathOf(u) ?? u.path;
/** Monaco alone knows only the file it shows. These three teach it the rest of the disk. */
export function teach(m: typeof M) {
  m.editor.registerEditorOpener({
    async openCodeEditor(_, uri, at) {
      if (/^https?$/.test(uri.scheme)) return openLink(encodeURI(uri.toString(true))); if (uri.scheme !== "file") return false;
      const p = at && ("lineNumber" in at ? { line: at.lineNumber, column: at.column } : { line: at.startLineNumber, column: at.startColumn }); leave(); await ide.open(pathOf(uri), { ...p }); return true;
    },
  });
  m.editor.registerLinkOpener({ async open(uri) { if (uri.scheme === "file") { leave(); await ide.open(pathOf(uri), { line: Number(/\d+/.exec(uri.fragment)?.[0]) || undefined }); return true; } return /^https?$/.test(uri.scheme) && openLink(encodeURI(uri.toString(true))); } });

  // A peek shows files that are not open.
  const models = StandaloneServices.get(ITextModelService), plain = models.createModelReference.bind(models);
  models.createModelReference = async (uri: M.Uri) => { if (uri.scheme !== "file") return plain(uri); const b = await ide.borrow(pathOf(uri)); try { const r = await plain(uri); return { object: r.object, dispose() { r.dispose(); b.release(); } }; } catch (e) { b.release(); throw e; } };
  // A rename changes files that are not open.
  StandaloneServices.get(IBulkEditService).apply = async (edits: any) => { try { const n = await apply(edits); return { ariaSummary: n === 1 ? "Changed 1 file" : `Changed ${n} files`, isApplied: n > 0 }; } catch (e) { fail(e); return { ariaSummary: "", isApplied: false }; } };
}
