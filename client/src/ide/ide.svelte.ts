// The IDE's state and the calls other features make on it. Run, language servers, the debugger, the time machine
// and practice all go through this object; none of them reaches into the editor's components.
import type * as M from "monaco-editor/editor/editor.api.js";
import type { Entry, Problem } from "../../../shared/types";
import { langOf } from "../../../shared/syntax";
import { api, enc } from "../core/api";
import { desk } from "../core/desk.svelte";
import { emit, on } from "../core/events.svelte";
import { prefs } from "../core/prefs.svelte";
import { panels } from "../core/registry";
import { fail, toast } from "../core/toast.svelte";

/** A line (or a stretch) other features draw on: the line being executed, a breakpoint, a value at the end of a line. */
export type Mark = { line: number; endLine?: number; column?: number; endColumn?: number; whole?: boolean; class?: string; glyph?: string; margin?: string; hover?: string; after?: string; afterClass?: string; ruler?: string };
export type Tab = { path: string; dirty: boolean; preview: boolean; /** Not a file of the workspace: a library header, a comparison, assembly. */ virtual?: { title: string; readonly: boolean }; gone?: boolean };
type Buffer = { model: M.editor.ITextModel; saved: number; at: number; timer: number; view?: M.editor.ICodeEditorViewState | null };

class Ide {
  monaco: typeof M | null = null;
  editor = $state.raw<M.editor.IStandaloneCodeEditor | null>(null);
  tabs = $state<Tab[]>([]);
  active = $state<string | null>(null);
  tree = $state.raw<Entry[]>([]);
  cursor = $state({ line: 1, column: 1, selected: 0 });
  problems = $state.raw<Problem[]>([]);
  panel = $state<string | null>(null);
  lang = $derived(this.active ? langOf(this.active) : "text");
  tab = $derived(this.tabs.find((t) => t.path === this.active) ?? null);
  /** The workspace the open buffers belong to. */
  private ws = ""; private dir = "";
  private buffers = new Map<string, Buffer>(); private byOwner = new Map<string, Problem[]>(); private marks = new Map<string, Map<string, M.editor.IEditorDecorationsCollection | { path: string; list: Mark[] }>>(); private drawn = new Map<string, string[]>();
  private held = new Map<string, number>(); private steps = { save: new Set<(path: string) => unknown>(), move: new Set<(path: string, to: string) => unknown>() };
  private changed = new Set<(path: string) => void>(); private gutter = new Set<(line: number, path: string) => boolean | void>();

  private async lib() { if (!this.monaco) { const m = await import("./monaco"); this.monaco = m.monaco as any; this.ensure = m.ensureLang; } return this.monaco!; }
  private ensure: (lang: string) => Promise<void> = async () => {};
  /** A full path ("/usr/include/stdio.h") is a file outside the workspace. It opens like any other, to read. */
  uri(path: string) { return this.monaco!.Uri.file(path[0] === "/" ? path : this.dir + "/" + path); }
  /** The workspace path of an address, or null when it lies outside (a system header, say). */
  pathOf(uri: M.Uri | string) { const p = typeof uri === "string" ? decodeURIComponent(uri.replace(/^file:\/\//, "")) : uri.path; return this.dir && p.startsWith(this.dir + "/") ? p.slice(this.dir.length + 1) : null; }
  isOpen(path: string) { return this.tabs.some((t) => t.path === path); }

  /** Called when a workspace opens. Brings back its tabs. */
  async load() {
    const w = desk.ws; if (!w || this.ws === w.id) return; await this.saveAll(); this.reset(); this.ws = w.id; this.dir = w.dir || ""; await this.lib(); await this.refresh();
    if (this.ws !== w.id) return; this.panel = w.ide.panel ?? null; const here = new Set(this.files().map((f) => f.path));
    this.tabs = w.ide.tabs.filter((p) => here.has(p)).map((path) => ({ path, dirty: false, preview: false })); const first = w.ide.active && here.has(w.ide.active) ? w.ide.active : this.tabs[0]?.path; if (first) await this.open(first, { focus: false });
    emit("ide", { id: w.id });
  }
  private reset() { for (const b of this.buffers.values()) { clearTimeout(b.timer); b.model.dispose(); } this.buffers.clear(); this.held.clear(); this.byOwner.clear(); this.problems = []; this.marks.clear(); this.drawn.clear(); this.tabs = []; this.active = null; this.tree = []; this.editor?.setModel(null); }
  files(list = this.tree): Entry[] { return list.flatMap((e) => (e.dir ? this.files(e.children || []) : [e])); }
  async refresh() { if (this.ws) this.tree = await api.get<Entry[]>(`/workspaces/${this.ws}/tree`).catch(() => this.tree); }
  private keep() { if (desk.ws?.id === this.ws) desk.set({ ide: { ...desk.ws.ide, tabs: this.tabs.filter((t) => !t.virtual && !t.preview).map((t) => t.path), active: this.tab?.virtual ? desk.ws.ide.active : this.active, panel: this.panel } }); }

  private async buffer(path: string) {
    const old = this.buffers.get(path); if (old) return old; const id = this.ws, f = await api.get<{ text?: string; binary?: boolean; at?: number }>(path[0] === "/" ? `/source?path=${encodeURIComponent(path)}` : `/workspaces/${id}/file/${enc(path)}`); if (f.binary) throw new Error(`${path} is not a text file.`); if (id !== this.ws) throw new DOMException("", "AbortError");
    const m = await this.lib(), lang = langOf(path); void this.ensure(lang).then(() => { const b = this.buffers.get(path); if (b && m.languages.getLanguages().some((l) => l.id === lang)) m.editor.setModelLanguage(b.model, lang); });
    const again = this.buffers.get(path); if (again) return again; const model = m.editor.createModel(f.text!, lang, this.uri(path)); model.updateOptions({ tabSize: prefs.tabSize, insertSpaces: lang !== "make" && lang !== "go" });
    return this.adopt(path, model, f.at ?? 0);
  }
  private adopt(path: string, model: M.editor.ITextModel, at: number) {
    const b: Buffer = { model, saved: model.getAlternativeVersionId(), at, timer: 0 }; this.buffers.set(path, b);
    model.onDidChangeContent(() => { const t = this.tabs.find((x) => x.path === path), dirty = model.getAlternativeVersionId() !== b.saved; if (t && !t.virtual) { if (t.dirty !== dirty) t.dirty = dirty; t.preview = false; if (dirty) { clearTimeout(b.timer); b.timer = window.setTimeout(() => void this.save(path).catch(fail), 700); } } this.changed.forEach((f) => f(path)); });
    return b;
  }
  /** The text of a file as it is now, saved or not. */
  async text(path = this.active || "") { const b = this.buffers.get(path); return b ? b.model.getValue() : ((await api.get(`/workspaces/${this.ws}/file/${enc(path)}`)).text ?? ""); }
  model(path = this.active || "") { return this.buffers.get(path)?.model ?? null; }
  /** A file's model without a tab, for a peek. Call `release` when you are done with it. */
  async borrow(path: string) {
    this.held.set(path, (this.held.get(path) || 0) + 1); const release = () => { const n = (this.held.get(path) || 1) - 1; if (n) this.held.set(path, n); else { this.held.delete(path); if (!this.isOpen(path)) this.drop(path); } };
    try { return { model: (await this.buffer(path)).model, release }; } catch (e) { release(); throw e; }
  }

  async open(path: string, o: { line?: number; column?: number; endLine?: number; endColumn?: number; preview?: boolean; focus?: boolean } = {}) {
    try {
      const b = await this.buffer(path); let t = this.tabs.find((x) => x.path === path);
      if (!t) { t = { path, dirty: false, preview: !!o.preview, ...(path[0] === "/" ? { virtual: { title: path.split("/").pop()!, readonly: true } } : {}) }; const i = this.tabs.findIndex((x) => x.preview); if (o.preview && i >= 0) { const gone = this.tabs[i].path; this.tabs.splice(i, 1, t); this.drop(gone); } else this.tabs.splice(this.tabs.findIndex((x) => x.path === this.active) + 1 || this.tabs.length, 0, t); } else if (!o.preview) t.preview = false;
      this.front(path); if (desk.ws?.view === "read") desk.setView("both");
      if (o.line) this.reveal(o.line, o.column, o.endLine, o.endColumn); else if (b.view) this.editor?.restoreViewState(b.view); if (o.focus !== false) requestAnimationFrame(() => this.editor?.focus()); this.keep();
    } catch (e) { fail(e); }
  }
  /** A tab that is not a file: `id` names it, and opening it again replaces its text. */
  async openVirtual(id: string, o: { title: string; text: string; lang?: string; readonly?: boolean; line?: number; beside?: boolean }) {
    const m = await this.lib(), lang = o.lang || langOf(o.title); await this.ensure(lang); const old = this.buffers.get(id); if (old) { if (old.model.getValue() !== o.text) old.model.setValue(o.text); } else this.adopt(id, m.editor.createModel(o.text, lang, m.Uri.parse("ocsr:/" + encodeURIComponent(id))), 0);
    if (!this.isOpen(id)) this.tabs.push({ path: id, dirty: false, preview: false, virtual: { title: o.title, readonly: o.readonly !== false } }); this.front(id); if (o.line) this.reveal(o.line);
  }
  private front(path: string) {
    const from = this.active && this.buffers.get(this.active); if (from && this.editor?.getModel() === from.model) from.view = this.editor.saveViewState(); this.active = path; const b = this.buffers.get(path); if (!b || !this.editor) return;
    if (this.editor.getModel() !== b.model) { this.editor.setModel(b.model); this.redraw(path); } this.editor.updateOptions({ readOnly: !!this.tabs.find((t) => t.path === path)?.virtual?.readonly });
  }
  reveal(line: number, column = 1, endLine?: number, endColumn?: number) { const e = this.editor; if (!e) return; e.setSelection(endLine ? { startLineNumber: line, startColumn: column, endLineNumber: endLine, endColumn: endColumn ?? 1 } : { startLineNumber: line, startColumn: column, endLineNumber: line, endColumn: column }); e.revealLineInCenterIfOutsideViewport(line); }
  /** The editor component calls this when it is ready to show something. */
  attach(e: M.editor.IStandaloneCodeEditor | null) { this.editor = e; if (e && this.active) { const p = this.active; this.active = null; this.front(p); } }
  private drop(path: string) { const b = this.buffers.get(path); if (b && !this.held.has(path)) { clearTimeout(b.timer); b.model.dispose(); this.buffers.delete(path); this.drawn.delete(path); } }
  async close(path: string) {
    const i = this.tabs.findIndex((t) => t.path === path); if (i < 0) return; if (this.tabs[i].dirty) await this.save(path).catch(fail); this.tabs.splice(i, 1);
    if (this.active === path) { this.active = null; const n = this.tabs[Math.min(i, this.tabs.length - 1)]; if (n) this.front(n.path); else this.editor?.setModel(null); } this.drop(path); this.keep();
  }

  async save(path = this.active || "", force = false): Promise<void> {
    const b = this.buffers.get(path), t = this.tabs.find((x) => x.path === path); if (!b || !t || t.virtual) return; clearTimeout(b.timer); const v = b.model.getAlternativeVersionId(); if (v === b.saved && !force) return;
    try { const r = await api.put(`/workspaces/${this.ws}/file/${enc(path)}`, { text: b.model.getValue(), at: b.at, force }); b.at = r.at; b.saved = v; t.dirty = b.model.getAlternativeVersionId() !== v; emit("saved", { path }); }
    catch (e: any) { if (e.status !== 409) throw e; toast(`${path} also changed on disk.`, { kind: "bad", ms: 20000, action: { label: "Keep mine", run: () => void this.save(path, true).catch(fail) } }); }
  }
  /** Lets a feature act first: format before a save someone asked for, mend imports before a file moves. It has two seconds. */
  before<K extends "save" | "move">(what: K, f: K extends "save" ? (path: string) => unknown : (path: string, to: string) => unknown) { this.steps[what].add(f as any); return () => void this.steps[what].delete(f as any); }
  private async first(what: "save" | "move", ...args: [string, string?]) { for (const f of this.steps[what]) await Promise.race([(async () => (f as any)(...args))().catch(fail), new Promise((r) => setTimeout(r, 2000))]); }
  /** A save someone asked for, unlike the one that follows typing. */
  async saveNow(path = this.active || "") { await this.first("save", path); await this.save(path); }
  async saveAll() { await Promise.all(this.tabs.filter((t) => t.dirty).map((t) => this.save(t.path).catch(fail))); }
  /** Creates files (existing ones are left alone unless `over`), then opens the first. */
  async write(files: Record<string, string>, o: { open?: boolean | string; over?: boolean } = {}) { await api.post(`/workspaces/${this.ws}/files`, { do: "write", path: "", files, keep: !o.over }); await this.refresh(); if (o.over) for (const p of Object.keys(files)) await this.reload(p); if (o.open !== false) await this.open(typeof o.open === "string" ? o.open : Object.keys(files)[0]); }
  async act(o: { do: "folder" | "move" | "copy" | "delete"; path: string; to?: string }) {
    if (o.do === "move") await this.first("move", o.path, o.to); await this.saveAll(); await api.post(`/workspaces/${this.ws}/files`, o); const under = (p: string) => p === o.path || p.startsWith(o.path + "/");
    if (o.do === "delete") for (const t of this.tabs.filter((t) => under(t.path))) { t.dirty = false; await this.close(t.path); }
    if (o.do === "move") { const was = this.active; for (const t of this.tabs.filter((t) => under(t.path))) { const to = o.to + t.path.slice(o.path.length); this.drop(t.path); t.path = to; } if (was && under(was)) { this.active = null; await this.open(o.to + was.slice(o.path.length)); } this.keep(); }
    await this.refresh();
  }
  private async reload(path: string) { const b = this.buffers.get(path); if (!b) return; const f = await api.get(`/workspaces/${this.ws}/file/${enc(path)}`).catch(() => null), t = this.tabs.find((x) => x.path === path); if (!f) { if (t) t.gone = true; return; } if (t) t.gone = false; b.at = f.at; if (f.text !== b.model.getValue()) { b.model.pushEditOperations([], [{ range: b.model.getFullModelRange(), text: f.text }], () => null); } b.saved = b.model.getAlternativeVersionId(); clearTimeout(b.timer); if (t) t.dirty = false; }

  insert(text: string) { const e = this.editor; if (!e) return; e.executeEdits("ocsr", [{ range: e.getSelection()!, text, forceMoveMarkers: true }]); e.focus(); }
  selection() { const e = this.editor, s = e?.getSelection(), m = e?.getModel(); return s && m ? { text: m.getValueInRange(s), startLine: s.startLineNumber, endLine: s.endLineNumber } : null; }
  onChange(f: (path: string) => void) { this.changed.add(f); return () => void this.changed.delete(f); }
  /** A click in the margin. Return true to say it was yours. */
  onGutter(f: (line: number, path: string) => boolean | void) { this.gutter.add(f); return () => void this.gutter.delete(f); }
  clickedGutter(line: number) { if (this.active) for (const f of this.gutter) if (f(line, this.active)) return; }

  /** Problems from one source ("clangd", "gcc", …) replace the ones it gave before. `path` limits that to one file. */
  setProblems(owner: string, list: Problem[], path?: string) { const rest = path ? (this.byOwner.get(owner) || []).filter((p) => p.path !== path) : []; this.byOwner.set(owner, [...rest, ...list]); const rank = { error: 0, warning: 1, info: 2, hint: 3 }; this.problems = [...this.byOwner.values()].flat().sort((a, b) => rank[a.severity] - rank[b.severity] || a.path.localeCompare(b.path) || a.line - b.line); }
  /** Drawings by one feature on one file. An empty list removes them. */
  mark(owner: string, path: string, list: Mark[]) { if (!this.marks.has(owner)) this.marks.set(owner, new Map()); this.marks.get(owner)!.set(path, { path, list }); if (path === this.active) this.redraw(path); }
  unmark(owner: string) { const m = this.marks.get(owner); if (!m) return; this.marks.delete(owner); if (this.active) this.redraw(this.active); }
  private redraw(path: string) {
    const model = this.buffers.get(path)?.model; if (!model) return; const all = [...this.marks.values()].flatMap((m) => ((m.get(path) as any)?.list || []) as Mark[]).filter((m) => m.line >= 1 && m.line <= model.getLineCount());
    this.drawn.set(path, model.deltaDecorations(this.drawn.get(path) || [], all.map((m) => ({ range: { startLineNumber: m.line, startColumn: m.column ?? 1, endLineNumber: m.endLine ?? m.line, endColumn: m.endColumn ?? (m.after !== undefined || !m.column ? model.getLineMaxColumn(m.endLine ?? m.line) : m.column + 1) }, options: { isWholeLine: m.whole ?? (!m.column && m.after === undefined), className: m.after === undefined ? m.class : undefined, glyphMarginClassName: m.glyph, linesDecorationsClassName: m.margin, hoverMessage: m.hover ? { value: m.hover } : undefined, glyphMarginHoverMessage: m.hover && m.glyph ? { value: m.hover } : undefined, after: m.after !== undefined ? { content: m.after, inlineClassName: m.afterClass || "after", cursorStops: 3 as any } : undefined, showIfCollapsed: true, stickiness: 1, overviewRuler: m.ruler ? { color: m.ruler, position: 4 } : undefined } }))));
  }

  show(panel: string) { this.panel = panel; if (desk.ws?.view === "read") desk.setView("both"); this.keep(); }
  hide() { this.panel = null; this.keep(); }
  toggle(panel?: string) { const p = panel || this.panel || panels.find((x) => x.when?.() ?? true)?.id; if (this.panel && (!panel || this.panel === panel)) this.hide(); else if (p) this.show(p); }

  listen() {
    on("files", async (e) => { if (e.workspace !== this.ws) return; await this.refresh(); for (const p of e.paths as string[]) { const t = this.tabs.find((x) => x.path === p); if (t && !t.dirty && !t.virtual) await this.reload(p); } });
    on("reconnected", () => void this.refresh()); on("desk", () => void this.load().catch(fail)); addEventListener("beforeunload", () => void this.saveAll());
  }
}
export const ide = new Ide();
