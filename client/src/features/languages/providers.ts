// What one language server can do, offered to the editor. Registered anew each time the server becomes ready, which also makes
// the editor ask again for everything it shows.
import type * as M from "monaco-editor/editor/editor.api.js";
import type { Connection } from "./connection";
import {
  at,
  beside,
  edit,
  legend,
  links,
  palette,
  place,
  prose,
  range,
  recolor,
  stretch,
  type Suggestion,
  suggestions,
  symbol,
} from "./convert";
import { toast } from "../../core/toast.svelte";
import { dense } from "../../ide/docs.svelte";
import { calm, onLeave } from "../../ide/hints.svelte";
import { offerSnippets, snippetWords } from "../../ide/snippets";
import { fromServer } from "./edits";

type Lib = typeof M;
/** Files longer than this get their colors for the visible part only, where the server can do that. */
const LONG = 3000;

export function provide(m: Lib, c: Connection, langs: string[]) {
  const l = m.languages;
  // Not the old side of a comparison and other texts without a file: the server knows only files.
  const files = langs.map((language) => ({ language, scheme: "file" }));
  const caps = c.caps;
  const all: M.IDisposable[] = [];
  const uri = (u: string) => m.Uri.parse(u);
  const changed = new m.Emitter<void>();
  const can = (name: string) => caps[name + "Provider"] ?? false;
  /** For what the editor asks by itself: no answer is as good as an empty one. */
  const ask = (method: string, params: any, token?: M.CancellationToken) =>
    c.ask("textDocument/" + method, params, token).catch(() => null);
  /** Whether somebody who writes here has gone on to another word since. */
  const further = (model: M.editor.ITextModel, p: M.IPosition) => {
    const e = m.editor.getEditors().find((e) => e.getModel() === model && e.hasTextFocus());
    const now = e?.getPosition();
    const word = (at: M.IPosition) => model.getWordUntilPosition(at).startColumn;
    return !!now && now.lineNumber === p.lineNumber && now.column > p.column && word(now) > word(p);
  };
  const commands = new Set<string>(caps.executeCommandProvider?.commands || []);
  const command = (x: any): M.languages.Command | undefined =>
    /triggerParameterHints$/.test(x.command)
      ? { id: "editor.action.triggerParameterHints", title: x.title }
      : /triggerSuggest$/.test(x.command)
        ? { id: "editor.action.triggerSuggest", title: x.title }
        : commands.has(x.command)
          ? { id: "ocsr.server", title: x.title, arguments: [c.name, x.command, x.arguments] }
          : // What the desk itself does: getting a package that a file lacks (run/editor.ts).
            /^ocsr\./.test(x.command)
            ? { id: x.command, title: x.title, arguments: x.arguments }
            : undefined;

  // A space is no reason to open a list, whatever TypeScript says.
  if (can("completion"))
    all.push(
      offerSnippets(m, files),
      l.registerCompletionItemProvider(files, {
        triggerCharacters: (can("completion").triggerCharacters || []).filter((x: string) => x !== " "),
        async provideCompletionItems(model, p, context, token) {
          const said = await ask(
            "completion",
            {
              ...at(model, p),
              context: { triggerKind: context.triggerKind + 1, triggerCharacter: context.triggerCharacter },
            },
            token,
          );
          // Its workspace was left meanwhile, or the line is gone. Or one is at the next word already, and Monaco would look for that
          // among these: with nothing from us it asks again.
          if (model.isDisposed() || p.lineNumber > model.getLineCount() || further(model, p)) return null;
          const r = suggestions(said, model, p, command);
          const lang = model.getLanguageId();
          const ours = snippetWords(lang);
          return {
            ...r,
            suggestions: r.suggestions.filter((s) => {
              const name = typeof s.label === "string" ? s.label : s.label.label;
              // Our "for" and clangd's would stand there twice. And what it learned from C++ files is no help in C.
              return (
                !(s.kind === l.CompletionItemKind.Snippet && ours.has(s.filterText ?? name)) &&
                !(lang === "c" && name.includes("::"))
              );
            }),
          };
        },
        resolveCompletionItem: can("completion").resolveProvider
          ? async (item, token) => {
              const r = await c.ask("completionItem/resolve", (item as Suggestion).lsp, token).catch(() => null);
              return r
                ? {
                    ...item,
                    documentation: beside({ ...(item as Suggestion).lsp, ...r }, (item as Suggestion).lang),
                    additionalTextEdits: r.additionalTextEdits?.map(edit) ?? item.additionalTextEdits,
                  }
                : item;
            }
          : undefined,
      }),
    );
  if (can("hover"))
    all.push(
      l.registerHoverProvider(files, {
        async provideHover(model, p, token) {
          const r = await ask("hover", at(model, p), token);
          const text = r && prose(r.contents, model.getLanguageId());
          return text?.value ? { contents: [text], range: r.range && range(r.range) } : null;
        },
      }),
    );
  if (can("signatureHelp"))
    all.push(
      l.registerSignatureHelpProvider(files, {
        signatureHelpTriggerCharacters: can("signatureHelp").triggerCharacters,
        signatureHelpRetriggerCharacters: can("signatureHelp").retriggerCharacters,
        async provideSignatureHelp(model, p, token, context) {
          const r = await ask(
            "signatureHelp",
            {
              ...at(model, p),
              context: {
                triggerKind: context.triggerKind,
                triggerCharacter: context.triggerCharacter,
                isRetrigger: context.isRetrigger,
              },
            },
            token,
          );
          const doc = (d: any) => (d?.value || typeof d === "string" ? prose(d, model.getLanguageId()) : undefined);
          return r?.signatures?.length
            ? {
                dispose() {},
                value: {
                  activeSignature: r.activeSignature || 0,
                  activeParameter: r.activeParameter ?? 0,
                  signatures: r.signatures.map((s: any) => ({
                    label: s.label,
                    documentation: doc(s.documentation),
                    activeParameter: s.activeParameter ?? undefined,
                    parameters: (s.parameters || []).map((x: any) => ({
                      label: x.label,
                      documentation: doc(x.documentation),
                    })),
                  })),
                },
              }
            : null;
        },
      }),
    );

  const go = (method: string) => async (model: M.editor.ITextModel, p: M.Position, token: M.CancellationToken) =>
    links(await ask(method, at(model, p), token), uri);
  if (can("definition")) all.push(l.registerDefinitionProvider(files, { provideDefinition: go("definition") }));
  if (can("declaration")) all.push(l.registerDeclarationProvider(files, { provideDeclaration: go("declaration") }));
  if (can("typeDefinition"))
    all.push(l.registerTypeDefinitionProvider(files, { provideTypeDefinition: go("typeDefinition") }));
  if (can("implementation"))
    all.push(l.registerImplementationProvider(files, { provideImplementation: go("implementation") }));
  if (can("references"))
    all.push(
      l.registerReferenceProvider(files, {
        async provideReferences(model, p, context, token) {
          return links(await ask("references", { ...at(model, p), context }, token), uri) as M.languages.Location[];
        },
      }),
    );
  if (can("documentHighlight"))
    all.push(
      l.registerDocumentHighlightProvider(files, {
        async provideDocumentHighlights(model, p, token) {
          return (await ask("documentHighlight", at(model, p), token))?.map((h: any) => ({
            range: range(h.range),
            kind: (h.kind || 1) - 1,
          }));
        },
      }),
    );
  if (can("documentSymbol"))
    all.push(
      l.registerDocumentSymbolProvider(files, {
        async provideDocumentSymbols(model, token) {
          return ((await ask("documentSymbol", { textDocument: { uri: model.uri.toString() } }, token)) || []).map(
            symbol,
          );
        },
      }),
    );
  if (can("foldingRange"))
    all.push(
      l.registerFoldingRangeProvider(files, {
        onDidChange: changed.event as any,
        async provideFoldingRanges(model, _, token) {
          return (await ask("foldingRange", { textDocument: { uri: model.uri.toString() } }, token))?.map((f: any) => ({
            start: f.startLine + 1,
            end: f.endLine + 1,
            kind: f.kind && l.FoldingRangeKind.fromValue(f.kind),
          }));
        },
      }),
    );
  if (can("selectionRange"))
    all.push(
      l.registerSelectionRangeProvider(files, {
        async provideSelectionRanges(model, ps, token) {
          return (
            (await ask(
              "selectionRange",
              { textDocument: { uri: model.uri.toString() }, positions: ps.map(place) },
              token,
            )) || []
          ).map((r: any) => {
            const out: M.languages.SelectionRange[] = [];
            for (; r; r = r.parent) out.push({ range: range(r.range) });
            return out;
          });
        },
      }),
    );

  if (can("rename"))
    all.push(
      l.registerRenameProvider(files, {
        async provideRenameEdits(model, p, newName, token) {
          const slow = setTimeout(
            () => toast("Reading all files first, so that the new name reaches every one of them"),
            1500,
          );
          try {
            const r = await c.ask("textDocument/rename", { ...at(model, p), newName }, token);
            return r ? fromServer(m, r) : { edits: [], rejectReason: "Nothing here can be renamed." };
          } catch (e: any) {
            return { edits: [], rejectReason: e.message };
          } finally {
            clearTimeout(slow);
          }
        },
        async resolveRenameLocation(model, p, token) {
          const w = model.getWordAtPosition(p);
          const word = w && {
            range: {
              startLineNumber: p.lineNumber,
              startColumn: w.startColumn,
              endLineNumber: p.lineNumber,
              endColumn: w.endColumn,
            },
            text: w.word,
          };
          const no = (why: string) => ({ range: m.Range.fromPositions(p), text: "", rejectReason: why });
          if (!can("rename").prepareProvider) return word || no("Put the cursor on a name first.");
          try {
            const r = await c.ask("textDocument/prepareRename", at(model, p), token);
            if (!r) return no("Nothing here can be renamed.");
            if (r.defaultBehavior) return word || no("Put the cursor on a name first.");
            const box = range(r.range || r);
            return { range: box, text: r.placeholder ?? model.getValueInRange(box) };
          } catch (e: any) {
            return no(e.message);
          }
        },
      }),
    );
  if (can("codeAction"))
    all.push(
      l.registerCodeActionProvider(
        files,
        {
          async provideCodeActions(model, where, context, token) {
            const box = stretch(where);
            const diagnostics = (c.problems.get(model.uri.toString()) || []).filter((d) =>
              m.Range.areIntersectingOrTouching(range(d.at || d.range), where),
            );
            const list: any[] =
              (await ask(
                "codeAction",
                {
                  textDocument: { uri: model.uri.toString() },
                  range: box,
                  context: {
                    diagnostics,
                    only: context.only ? [context.only] : undefined,
                    triggerKind: context.trigger,
                  },
                },
                token,
              )) || [];
            return {
              dispose() {},
              actions: list.flatMap((a) => {
                const bare = typeof a.command === "string";
                const run = bare ? a : a.command;
                const cmd = run && command(run);
                return bare && !cmd
                  ? []
                  : [
                      {
                        lsp: a,
                        title: a.title,
                        kind: a.kind || "quickfix",
                        isPreferred: a.isPreferred,
                        diagnostics: a.diagnostics?.length ? [] : undefined,
                        edit: a.edit && fromServer(m, a.edit),
                        command: cmd,
                      } as M.languages.CodeAction,
                    ];
              }),
            };
          },
          resolveCodeAction: can("codeAction").resolveProvider
            ? async (a, token) => {
                const r = a.edit ? null : await c.ask("codeAction/resolve", (a as any).lsp, token).catch(() => null);
                if (r?.edit) a.edit = fromServer(m, r.edit);
                return a;
              }
            : undefined,
        },
        { providedCodeActionKinds: can("codeAction").codeActionKinds?.filter(Boolean) },
      ),
    );

  const style = (o: M.languages.FormattingOptions) => ({
    tabSize: o.tabSize,
    insertSpaces: o.insertSpaces,
    trimTrailingWhitespace: true,
    insertFinalNewline: true,
  });
  if (can("documentFormatting"))
    all.push(
      l.registerDocumentFormattingEditProvider(files, {
        displayName: c.name,
        async provideDocumentFormattingEdits(model, o, token) {
          return (
            await ask("formatting", { textDocument: { uri: model.uri.toString() }, options: style(o) }, token)
          )?.map(edit);
        },
      }),
    );
  if (can("documentRangeFormatting"))
    all.push(
      l.registerDocumentRangeFormattingEditProvider(files, {
        displayName: c.name,
        async provideDocumentRangeFormattingEdits(model, r, o, token) {
          return (
            await ask(
              "rangeFormatting",
              { textDocument: { uri: model.uri.toString() }, range: stretch(r), options: style(o) },
              token,
            )
          )?.map(edit);
        },
      }),
    );

  if (can("inlayHint"))
    all.push(
      onLeave(m, () => changed.fire()),
      l.registerInlayHintsProvider(files, {
        onDidChangeInlayHints: changed.event,
        async provideInlayHints(model, r, token) {
          if (dense.has(model)) return { hints: [], dispose() {} };
          const list =
            (await ask("inlayHint", { textDocument: { uri: model.uri.toString() }, range: stretch(r) }, token)) || [];
          return {
            dispose() {},
            hints: calm(
              m,
              model,
              list.map((h: any) => ({
                lsp: h,
                label:
                  typeof h.label === "string"
                    ? h.label
                    : h.label.map((x: any) => ({
                        label: x.value,
                        location: x.location && { uri: uri(x.location.uri), range: range(x.location.range) },
                      })),
                position: { lineNumber: h.position.line + 1, column: h.position.character + 1 },
                kind: h.kind,
                paddingLeft: h.paddingLeft,
                paddingRight: h.paddingRight,
                tooltip: h.tooltip && prose(h.tooltip, model.getLanguageId()),
                textEdits: h.textEdits?.map(edit),
              })),
            ),
          };
        },
        resolveInlayHint: can("inlayHint").resolveProvider
          ? async (h, token) => {
              const r = await c.ask("inlayHint/resolve", (h as any).lsp, token).catch(() => null);
              return r
                ? {
                    ...h,
                    tooltip: r.tooltip && prose(r.tooltip, langs[0]),
                    textEdits: r.textEdits?.map(edit) ?? h.textEdits,
                    label:
                      typeof r.label === "string"
                        ? r.label
                        : r.label.map((x: any) => ({
                            label: x.value,
                            tooltip: x.tooltip && prose(x.tooltip, langs[0]),
                            location: x.location && { uri: uri(x.location.uri), range: range(x.location.range) },
                          })),
                  }
                : h;
            }
          : undefined,
      }),
    );

  const tokens = can("semanticTokens");
  if (tokens) {
    const map = palette(tokens.legend.tokenTypes, c.name);
    const short = (model: M.editor.ITextModel) => !tokens.range || model.getLineCount() <= LONG;
    const last = new WeakMap<M.editor.ITextModel, { id: string; data: number[] }>();
    // "busy" is Monaco's word for: keep the colors there are and ask again.
    const busy = (e: any) => {
      if (e.code === -32801 || e.code === -32800) throw new Error("busy");
      return null; // nobody asked for these by hand, and the file may just have been closed
    };
    if (tokens.full)
      all.push(
        l.registerDocumentSemanticTokensProvider(files, {
          onDidChange: changed.event,
          getLegend: () => legend,
          releaseDocumentSemanticTokens() {},
          async provideDocumentSemanticTokens(model, _, token) {
            if (!short(model) || dense.has(model)) return null;
            const old = last.get(model);
            const version = model.getVersionId();
            const textDocument = { uri: model.uri.toString() };
            const r = await c
              .ask(
                "textDocument/semanticTokens/full" + (old && tokens.full.delta ? "/delta" : ""),
                { textDocument, previousResultId: old?.id },
                token,
              )
              .catch(busy);
            if (!r) return null;
            let data: number[] = r.data;
            if (r.edits) {
              data = old!.data;
              for (const e of [...r.edits].sort((a, b) => b.start - a.start))
                data = [...data.slice(0, e.start), ...(e.data || []), ...data.slice(e.start + e.deleteCount)];
            }
            if (r.resultId) last.set(model, { id: r.resultId, data });
            if (model.isDisposed()) return null;
            if (model.getVersionId() !== version) throw new Error("busy"); // these are the places of an older text
            return { data: recolor(data, map) };
          },
        }),
      );
    if (tokens.range)
      all.push(
        l.registerDocumentRangeSemanticTokensProvider(files, {
          onDidChange: changed.event,
          getLegend: () => legend,
          async provideDocumentRangeSemanticTokens(model, r, token) {
            if (dense.has(model)) return null;
            if (tokens.full && short(model)) return null;
            const x = await c
              .ask(
                "textDocument/semanticTokens/range",
                { textDocument: { uri: model.uri.toString() }, range: stretch(r) },
                token,
              )
              .catch(busy);
            return x && { data: recolor(x.data, map) };
          },
        }),
      );
  }
  return {
    refresh: () => changed.fire(),
    dispose() {
      all.forEach((d) => d.dispose());
      changed.dispose();
    },
  };
}
