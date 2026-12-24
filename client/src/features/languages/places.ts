// Going somewhere from the editor: to a definition in another file, into a library, to a page about a function. The editor itself knows the way back.
import type * as M from "monaco-editor/editor/editor.api.js";
import { IBulkEditService } from "monaco-editor/editor/browser/services/bulkEditService.js";
import { ITextModelService } from "monaco-editor/editor/common/services/resolverService.js";
import { StandaloneServices } from "monaco-editor/editor/standalone/browser/standaloneServices.js";
import { openLink } from "../../core/desk.svelte";
import { fail } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import { apply } from "./edits";

const pathOf = (u: M.Uri) => ide.pathOf(u) ?? u.path;
/** Monaco alone knows only the file it shows. These three teach it the rest of the disk. */
export function teach(m: typeof M) {
  m.editor.registerEditorOpener({
    async openCodeEditor(_, uri, at) {
      if (/^https?$/.test(uri.scheme)) return openLink(encodeURI(uri.toString(true)));
      if (uri.scheme !== "file") return false;
      const p =
        at &&
        ("lineNumber" in at
          ? { line: at.lineNumber, column: at.column }
          : { line: at.startLineNumber, column: at.startColumn });
      await ide.open(pathOf(uri), { ...p });
      return true;
    },
  });
  m.editor.registerLinkOpener({
    async open(uri) {
      if (uri.scheme === "file") {
        await ide.open(pathOf(uri), { line: Number(/\d+/.exec(uri.fragment)?.[0]) || undefined });
        return true;
      }
      return /^https?$/.test(uri.scheme) && openLink(encodeURI(uri.toString(true)));
    },
  });

  // A peek shows files that are not open.
  const models = StandaloneServices.get(ITextModelService);
  const plain = models.createModelReference.bind(models);
  models.createModelReference = async (uri: M.Uri) => {
    if (uri.scheme !== "file") return plain(uri);
    const b = await ide.hold(pathOf(uri));
    try {
      const r = await plain(uri);
      return {
        object: r.object,
        dispose() {
          r.dispose();
          b.done();
        },
      };
    } catch (e) {
      b.done();
      throw e;
    }
  };
  // A rename changes files that are not open.
  StandaloneServices.get(IBulkEditService).apply = async (edits: any) => {
    try {
      const n = await apply(edits);
      return { ariaSummary: n === 1 ? "Changed 1 file" : `Changed ${n} files`, isApplied: n > 0 };
    } catch (e) {
      fail(e);
      return { ariaSummary: "", isApplied: false };
    }
  };
}
