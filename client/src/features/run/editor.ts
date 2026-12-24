// What this part adds to the editor itself: the fixes a compiler proposes, and what an instruction in an assembly file does.
import type * as M from "monaco-editor/editor/editor.api.js";
import { explain, type AsmLine } from "../../../../shared/asm";
import { ide } from "../../ide/ide.svelte";
import { runner } from "./run.svelte";

const lines = (m: M.editor.ITextModel): AsmLine[] =>
  m.getLinesContent().map((l) => {
    const s = l.replace(/(?:#|;|\/\/).*$/, "").trim();
    const label = /^([\w.$]+):/.exec(s);
    if (label) return { t: "label", text: label[1] };
    const op = /^((?:rep\w*|lock)\s+)?([a-z]\w*)\b\s*(.*)$/i.exec(s);
    return op
      ? { t: "op", op: ((op[1] || "") + op[2]).toLowerCase().replace(/\s+/g, " "), text: op[3] }
      : { t: "data", text: s };
  });
export function teach(m: typeof M) {
  m.languages.registerCodeActionProvider(
    "*",
    {
      provideCodeActions(model, range) {
        const path = ide.pathOf(model.uri);
        const hit = path
          ? runner.problems.filter(
              (p) =>
                p.path === path &&
                p.fixes?.length &&
                p.line <= range.endLineNumber &&
                (p.endLine ?? p.line) >= range.startLineNumber,
            )
          : [];
        return {
          dispose() {},
          actions: hit.flatMap((p) =>
            p.fixes!.map((f, i) => ({
              title: f.title,
              kind: "quickfix",
              isPreferred: i === 0,
              diagnostics: m.editor
                .getModelMarkers({ owner: "build", resource: model.uri })
                .filter((x) => x.startLineNumber === p.line && x.message === p.message),
              edit: {
                edits: f.edits.map((e) => ({
                  resource: ide.uri(e.path),
                  versionId: undefined,
                  textEdit: {
                    range: {
                      startLineNumber: e.line,
                      startColumn: e.column,
                      endLineNumber: e.endLine,
                      endColumn: e.endColumn,
                    },
                    text: e.text,
                  },
                })),
              },
            })),
          ),
        };
      },
    },
    { providedCodeActionKinds: ["quickfix"] },
  );
  m.languages.registerHoverProvider("asm", {
    provideHover(model, at) {
      const all = lines(model);
      const l = all[at.lineNumber - 1];
      const word = model.getWordAtPosition(at);
      const text = model.getLineContent(at.lineNumber);
      if (l?.t !== "op" || !word) return null;
      const start = text.search(/\S/);
      const end = start + l.op!.length;
      if (at.column - 1 > end) return null;
      const x = explain(all, at.lineNumber - 1, /\.intel_syntax/.test(model.getValue()) ? "intel" : "att");
      return (
        x && {
          range: new m.Range(at.lineNumber, start + 1, at.lineNumber, end + 1),
          contents: [{ value: `**${x.title}**` }, { value: x.text }],
        }
      );
    },
  });
}
