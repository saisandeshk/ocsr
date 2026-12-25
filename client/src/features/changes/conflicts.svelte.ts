// A merge leaves both versions in the file. Here each gets its color, and the choice stands above them.
import type * as M from "monaco-editor/editor/editor.api.js";
import { conflicts, kept, type Keep } from "../../../../shared/conflicts";
import { toast } from "../../core/toast.svelte";
import type { Doc } from "../../ide/docs.svelte";
import { git } from "../../ide/git.svelte";
import { ide, type Mark } from "../../ide/ide.svelte";
import { changes } from "./changes.svelte";
import "./marks.css";

/** Quick for the many files without any. */
const find = (m: M.editor.ITextModel) =>
  m.getValueLength() < 4e6 && m.findNextMatch("^<{7}( |$)", { lineNumber: 1, column: 1 }, true, true, null, false)
    ? conflicts(m.getLinesContent())
    : [];

/** Monaco forgets the choice when the editor loses the keyboard just before it is drawn. Said once more a little later, it is there. */
let remind = () => {};
function draw(d: Doc) {
  if (d.model.isDisposed()) return;
  const all = find(d.model);
  if (all.length) remind();
  const part = (a: number, b: number, which: string): Mark[] => [
    { line: a + 1, endLine: b, whole: true, class: `conflict ${which}` },
  ];
  ide.mark(
    "conflict",
    d.path,
    all.flatMap((c) => [...part(c.from, c.base ?? c.mid, "first"), ...part(c.mid + 1, c.to + 1, "second")]),
  );
}
function settle(m: M.editor.ITextModel, line: number, keep: Keep) {
  const lines = m.getLinesContent();
  const c = conflicts(lines).find((x) => x.from + 1 === line);
  if (!c) return;
  const text = kept(lines, c, keep);
  const last = c.to + 1 === m.getLineCount();
  const range = {
    startLineNumber: c.from + 1,
    startColumn: 1,
    endLineNumber: last ? c.to + 1 : c.to + 2,
    endColumn: last ? m.getLineMaxColumn(c.to + 1) : 1,
  };
  const edits = [{ range, text: text.map((l) => l + (last ? "" : m.getEOL())).join(last ? m.getEOL() : "") }];
  m.pushStackElement();
  if (ide.editor?.getModel() === m) ide.editor.executeEdits("conflict", edits);
  else m.pushEditOperations([], edits, () => null);
  m.pushStackElement();
  const path = ide.pathOf(m.uri);
  if (path && !conflicts(m.getLinesContent()).length && git.changes[path] === "C")
    toast(`Nothing is in conflict in ${path.split("/").pop()} any more`, {
      kind: "ok",
      ms: 12_000,
      action: { label: "Stage it", run: () => void changes.stage([path]) },
    });
}

export function teach(m: typeof M) {
  m.editor.registerCommand("ocsr.settle", (_, uri: M.Uri, line: number, keep: Keep) => {
    const model = m.editor.getModel(uri);
    if (model) settle(model, line, keep);
  });
  const changed = new m.Emitter<M.languages.CodeLensProvider>();
  let timer = 0;
  remind = () => {
    clearTimeout(timer);
    timer = window.setTimeout(() => changed.fire(lenses), 500);
  };
  const lenses: M.languages.CodeLensProvider = {
    onDidChange: changed.event,
    provideCodeLenses: (model) => ({
      dispose() {},
      lenses: find(model).flatMap((c) =>
        (
          [
            ["first", "Keep the first"],
            ["second", "Keep the second"],
            ["both", "Keep both"],
          ] as const
        ).map(([keep, title]) => ({
          range: { startLineNumber: c.from + 1, startColumn: 1, endLineNumber: c.from + 1, endColumn: 1 },
          command: { id: "ocsr.settle", title, arguments: [model.uri, c.from + 1, keep] },
        })),
      ),
    }),
  };
  m.languages.registerCodeLensProvider("*", lenses);
  const soon = new Map<string, number>();
  ide.onChange((path) => {
    clearTimeout(soon.get(path));
    soon.set(
      path,
      window.setTimeout(() => {
        soon.delete(path);
        const d = ide.docs.all.get(path);
        if (d && !d.virtual) draw(d);
      }, 80),
    );
  });
  $effect.root(() => {
    $effect(() => {
      for (const g of ide.groups) {
        const d = g.tab?.doc;
        if (d && !d.virtual) draw(d);
      }
    });
  });
}
