// What this part adds to the editor itself: the fixes a compiler proposes, and what an instruction in an assembly file does.
import type * as M from "monaco-editor/editor/editor.api.js";
import { explain, type AsmLine } from "../../../../shared/asm";
import { api } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { change, dismiss, fail, toast } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import { get } from "./libraries";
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
const going = new Set<string>();
/** Gets packages that a file names and that are not there. The editor hears by itself when they are. */
async function install(m: typeof M, uri: string, names: string[]) {
  const path = ide.pathOf(m.Uri.parse(uri));
  const list = new Intl.ListFormat("en-GB");
  const all = list.format(names);
  if (!path || going.has(all)) return;
  going.add(all);
  const id = toast(`Installing ${all}`, { stay: true });
  // For Python there may be more to it: what else the program needs and has had from another Python until now.
  const more = on("python", (e) => {
    if (e.phase === "installing" && names.every((n) => e.modules.includes(n)))
      change(id, { text: `Installing ${list.format(e.modules)}` });
  });
  try {
    await api.post("/packages/add", { names, workspace: desk.ws!.id, path });
    toast(`${all} ${names.length > 1 ? "are" : "is"} here`, { kind: "ok" });
    runner.came(names);
  } catch (e) {
    fail(e);
  } finally {
    more();
    dismiss(id);
    going.delete(all);
  }
}
export function teach(m: typeof M) {
  // The fixes that a language server's part offers for what is not on this machine (server/modules/lsp/absent.ts).
  m.editor.registerCommand("ocsr.install", (_, uri: string, names: string[]) => install(m, uri, names));
  m.editor.registerCommand("ocsr.write", (_, command: string) => runner.byHand(command));
  m.editor.registerCommand("ocsr.library", async (_, what: string) => {
    if (await get(what)) runner.came([what]);
  });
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
