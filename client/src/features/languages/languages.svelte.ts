// Which files are open, which language servers they need, and how those are doing.
import type * as M from "monaco-editor/editor/editor.api.js";
import { serversFor, type DocsPage, type ServerState } from "../../../../shared/lsp";
import { langOf } from "../../../../shared/syntax";
import { api } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { emit, on } from "../../core/events.svelte";
import { prefs } from "../../core/prefs.svelte";
import { fail, toast } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import { kinds } from "../../ide/symbols";
import { Connection } from "./connection";
import { at, edit, marker, problem } from "./convert";
import { apply, fromServer } from "./edits";
import { teach } from "./places";
import { provide } from "./providers";
import { math, shown } from "./shown";

/** A name somewhere on the machine. `path` is what `ide.open` takes; `own` when it is a file of the workspace. */
export type Name = {
  name: string;
  kind: string;
  of?: string;
  path: string;
  own: boolean;
  line: number;
  column: number;
};
export type Tool = {
  name: string;
  what: string;
  phase: "downloading" | "installing" | "ready" | "failed";
  loaded: number;
  total: number;
  message?: string;
};
type Server = Omit<ServerState, "caps"> & { work?: string };

class Languages {
  servers = $state<Record<string, Server>>({});
  tools = $state<Record<string, Tool>>({});
  private links = new Map<string, Connection>();
  private offers = new Map<string, ReturnType<typeof provide>>();
  private started = false;
  /** Where something was typed last. */
  private typed?: { e: M.editor.ICodeEditor; at: number };

  /** Called when a workspace is on screen. From then on, opening a file is enough. */
  start() {
    if (this.started) return;
    this.started = true;
    const m = ide.monaco!;
    teach(m);
    shown();
    this.documentation(m);
    // Every editor has this event; its public type does not say so.
    const hear = (e: M.editor.ICodeEditor) => {
      (e as any).onDidType?.((text: string) => {
        this.typed = { e, at: Date.now() };
        if (text === " ") this.importing(e);
      });
      e.onKeyDown((k) => k.keyCode === m.KeyCode.Escape && (this.typed = undefined)); // nor does one come later
    };
    m.editor.getEditors().forEach(hear);
    m.editor.onDidCreateEditor(hear);
    this.commands(m);
    m.editor.getModels().forEach((x) => this.follow(x));
    m.editor.onDidCreateModel((x) => this.follow(x));
    m.editor.onWillDisposeModel((x) => {
      for (const c of this.links.values())
        if (c.docs.has(x)) {
          c.remove(x);
          this.rest(c);
        }
    });
    on("saved", ({ path }) => {
      const model = ide.model(path);
      if (model)
        for (const c of this.links.values())
          if (c.docs.has(model)) c.say("textDocument/didSave", { textDocument: { uri: model.uri.toString() } });
    });
    const look = () =>
      void api.get<Tool[]>("/tools").then(
        (list) => (this.tools = Object.fromEntries(list.map((t) => [t.name, t]))),
        () => {},
      );
    on("tool", (t) => {
      if (t.phase === "ready") delete this.tools[t.name];
      else this.tools[t.name] = t;
    });
    on("reconnected", () => {
      look();
      this.links.forEach((c) => c.wake());
    });
    look();
    ide.beforeSave((path) => (prefs.formatOnSave ? this.format(path) : undefined));
    ide.beforeMove((from, to) => this.moved(from, to));
  }

  /** `from torch import `: now comes one of its names, so they are shown before the first letter. */
  private importing(e: M.editor.ICodeEditor) {
    const at = e.getPosition();
    const m = e.getModel();
    if (!m || !at || m.getLanguageId() !== "python") return;
    const before = m.getLineContent(at.lineNumber).slice(0, at.column - 1);
    if (/^\s*(import|from|from\s+[\w.]+\s+import|import\s+[\w.]+\s+as)\s$/.test(before))
      e.trigger("import", "editor.action.triggerSuggest", { auto: true });
  }
  private follow(model: M.editor.ITextModel) {
    if (model.uri.scheme !== "file") return;
    const lang = langOf(model.uri.path);
    const go = () => (serversFor[lang] || []).forEach((name) => this.link(name)?.add(model));
    if (lang !== "notebook") return go();
    // One written for R, or one that cannot be read, is not Python. Whose text this is, is known a moment later.
    queueMicrotask(() => {
      if (!model.isDisposed() && [...ide.docs.all.values()].some((d) => d.model === model && d.lang === lang)) go();
    });
  }
  private link(name: string) {
    const id = desk.ws?.id;
    const old = this.links.get(name);
    if (!id || old?.workspace === id) return old;
    this.cut(name);
    this.servers[name] = { phase: "starting" };
    const c: Connection = new Connection(name, id, (method, p) => this.heard(c, method, p));
    this.links.set(name, c);
    return c;
  }
  private cut(name: string) {
    this.links.get(name)?.close();
    this.links.delete(name);
    this.offers.get(name)?.dispose();
    this.offers.delete(name);
    delete this.servers[name];
  }
  /** A server nobody has needed for a minute may go. It starts again in a moment. */
  private rest(c: Connection) {
    if (!c.docs.size)
      setTimeout(() => {
        if (!c.docs.size && this.links.get(c.name) === c) this.cut(c.name);
      }, 60_000);
  }
  /** The server that looks after a file, if it is ready. */
  main(model: M.editor.ITextModel | null | undefined) {
    const c = model && this.links.get(serversFor[langOf(model.uri.path)]?.[0]);
    return c?.caps ? c : undefined;
  }

  private heard(c: Connection, method: string, p: any) {
    const m = ide.monaco!;
    if (this.links.get(c.name) !== c) return;
    if (method === "ocsr/state") {
      const { caps, ...state } = p as ServerState;
      this.servers[c.name] = state;
      this.offers.get(c.name)?.dispose();
      this.offers.delete(c.name);
      c.caps = caps || null;
      if (caps) {
        this.offers.set(
          c.name,
          provide(
            m,
            c,
            Object.keys(serversFor).filter((l) => serversFor[l].includes(c.name)),
          ),
        );
        this.late(c);
        if (c.name === "basedpyright") void math();
      }
    } else if (method === "ocsr/work") {
      if (this.servers[c.name]) this.servers[c.name].work = p.message;
    } else if (method === "textDocument/publishDiagnostics") {
      const uri = m.Uri.parse(p.uri);
      const model = m.editor.getModel(uri);
      const path = ide.pathOf(uri);
      const pathOf = (u: string) => ide.pathOf(m.Uri.parse(u)) ?? m.Uri.parse(u).path;
      const first = !c.problems.has(uri.toString());
      c.problems.set(uri.toString(), p.diagnostics);
      // Now it has read the file with its headers. What it was asked before that, it answered without them.
      if (first) this.late(c);
      if (model)
        m.editor.setModelMarkers(
          model,
          c.name,
          p.diagnostics.map((d: any) => marker(d, (u) => m.Uri.parse(u))),
        );
      if (path)
        ide.setProblems(
          c.name,
          p.diagnostics.filter((d: any) => (d.severity || 1) < 4).map((d: any) => problem(d, path, c.name, pathOf)),
          path,
        );
    } else if (method === "workspace/applyEdit")
      return apply(fromServer(m, p.edit)).then(
        () => ({ applied: true }),
        (e) => {
          fail(e);
          return { applied: false };
        },
      );
    else if (/^workspace\/\w+\/refresh$/.test(method)) this.offers.get(c.name)?.refresh();
  }
  /** Whoever was quicker than the server gets now what the last letters would have shown. */
  private late(c: Connection) {
    const { e, at } = this.typed ?? {};
    const model = e?.getModel();
    const p = e?.getPosition();
    if (!e || !model || !p || Date.now() - at! > 30_000 || !e.hasTextFocus() || !c.docs.has(model)) return;
    const before = model.getLineContent(p.lineNumber).slice(0, p.column - 1);
    const shows = (what: string) => !!e.getDomNode()?.querySelector(`.${what}.visible`);
    if (/[(,]\s*$/.test(before)) {
      if (!shows("parameter-hints-widget")) e.trigger("late", "editor.action.triggerParameterHints", {});
    } else if (/[\w.]$/.test(before) && !shows("suggest-widget"))
      e.trigger("late", "editor.action.triggerSuggest", { auto: true });
  }
  restart(name: string) {
    this.links.get(name)?.say("ocsr/restart");
  }
  async log(name: string) {
    const { text } = await api.get(`/lsp/${desk.ws!.id}/${name}/log`);
    await ide.openVirtual("log:" + name, { title: `${name} log`, text, lang: "text" });
  }

  async format(path: string) {
    const e = ide.editor;
    const m = ide.model(path);
    if (e && m && e.getModel() === m) await e.getAction("editor.action.formatDocument")?.run();
  }
  /** Files that import a file follow it when it moves. */
  private async moved(from: string, to: string) {
    for (const c of this.links.values())
      if (c.caps?.workspace?.fileOperations?.willRename) {
        const r = await c
          .ask("workspace/willRenameFiles", {
            files: [{ oldUri: ide.uri(from).toString(), newUri: ide.uri(to).toString() }],
          })
          .catch(() => null);
        if (r) await apply(fromServer(ide.monaco!, r));
      }
  }

  /** Names in all files, as far as the servers of the languages that are open know them. */
  async names(query: string): Promise<Name[]> {
    const lists = await Promise.all(
      [...this.links.values()]
        .filter((c) => c.caps?.workspaceSymbolProvider)
        .map((c) => c.ask("workspace/symbol", { query }).catch(() => null)),
    );
    return lists.flatMap((l: any[] | null) =>
      (l ?? [])
        .filter((s) => s.location.range)
        .map((s) => ({
          name: s.name,
          kind: kinds[s.kind - 1] ?? "",
          of: s.containerName || undefined,
          ...this.place(s.location),
        })),
    );
  }
  place(l: { uri: string; range: any }) {
    const uri = ide.monaco!.Uri.parse(l.uri);
    const path = ide.pathOf(uri);
    return {
      path: path ?? uri.path,
      own: path !== null,
      line: l.range.start.line + 1,
      column: l.range.start.character + 1,
    };
  }
  /** From a header to its source, and back. */
  async twin() {
    const m = ide.editor?.getModel();
    const uri = m && (await this.main(m)?.ask("textDocument/switchSourceHeader", { uri: m.uri.toString() }));
    if (uri) await ide.open(ide.pathOf(ide.monaco!.Uri.parse(uri)) ?? ide.monaco!.Uri.parse(uri).path);
    else toast(`Nothing found that goes with ${ide.active?.split("/").pop()}`);
  }

  /* ── Documentation ───────────────────────────────────────────────────── */

  private page(model: M.editor.ITextModel, p: M.IPosition, token?: M.CancellationToken): Promise<DocsPage | null> {
    return (
      this.main(model)
        ?.ask("ocsr/docs", at(model, p), token)
        .catch(() => null) ?? Promise.resolve(null)
    );
  }
  /** One more line under what the server says about a name. Registered first, so it comes last. */
  private documentation(m: typeof M) {
    m.languages.registerHoverProvider(Object.keys(serversFor), {
      provideHover: async (model, p, token) => {
        const d = await this.page(model, p, token);
        return (
          d && {
            contents: [
              {
                value: `[${d.title.replace(/[[\]_*]/g, "\\$&")}](${d.url.replace(/[()]/g, (c) => (c === "(" ? "%28" : "%29"))}) on ${d.site}`,
              },
            ],
          }
        );
      },
    });
  }
  /** Adds the imports that are missing, takes out those that nobody uses, and sorts the rest. For Python the desk knows how; in other
   *  languages their server does. */
  async imports() {
    const e = ide.editor;
    const model = e?.getModel();
    const c = this.main(model);
    if (!e || !model || !c) return void toast("The language server is still starting. Try again in a moment.");
    if (model.getLanguageId() !== "python") return void e.getAction("editor.action.organizeImports")?.run();
    const v = model.getVersionId();
    const r: { edits: any[]; said: string } = await c.ask("ocsr/imports", {
      textDocument: { uri: model.uri.toString() },
    });
    if (!r || model.isDisposed() || model.getVersionId() !== v) return;
    e.pushUndoStop();
    e.executeEdits("imports", r.edits.map(edit));
    e.pushUndoStop();
    toast(r.said);
  }
  /** Opens the page about the name under the cursor beside the code. */
  async lookUp() {
    const e = ide.editor;
    const m = e?.getModel();
    const p = e?.getPosition();
    if (!m || !p) return;
    const word = m.getWordAtPosition(p)?.word;
    if (!word) return void toast("Put the cursor on a name first");
    if (!this.main(m))
      return void toast(
        serversFor[ide.lang]
          ? "The language server is still starting. Try again in a moment."
          : "There is no documentation to look up for this kind of file.",
      );
    const d = await this.page(m, p);
    if (d) desk.add({ kind: "site", title: d.title, url: d.url });
    else
      toast(`There is no page about ${word}`, {
        action: {
          label: "Search the web",
          run: () =>
            void desk.add({
              kind: "site",
              title: word,
              url: "https://duckduckgo.com/?q=" + encodeURIComponent(`${word} ${ide.lang}`),
            }),
        },
      });
  }
  private commands(m: typeof M) {
    m.editor.registerCommand("ocsr.server", (_, name: string, command: string, args: any[]) =>
      this.links.get(name)?.ask("workspace/executeCommand", { command, arguments: args }).catch(fail),
    );
    emit("languages");
  }
}
export const languages = new Languages();
