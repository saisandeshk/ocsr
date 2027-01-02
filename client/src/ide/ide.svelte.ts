// The IDE's state and the calls other features make on it. Run, language servers, the debugger, the time machine
// and practice all go through this object; none of them reaches into the editor's components.
//
// Tabs live in one or two groups. `ide.editor`, `ide.active` and `ide.tab` always mean the group that has the focus.
import { tick, type Component } from "svelte";
import type * as M from "monaco-editor/editor/editor.api.js";
import type { Entry, Problem } from "../../../shared/types";
import { foldersOf, treeOf } from "../../../shared/next";
import { langOf } from "../../../shared/syntax";
import { api } from "../core/api";
import { given } from "../core/commands.svelte";
import { desk } from "../core/desk.svelte";
import { emit, on } from "../core/events.svelte";
import { panels } from "../core/registry";
import { fail, toast } from "../core/toast.svelte";
import type { Item } from "../ui/Menu.svelte";
import { Ahead } from "./ahead";
import { Doc, Docs } from "./docs.svelte";
import { drafts } from "./drafts";
import { bytesOf, viewOf } from "./views";

type Ed = M.editor.IStandaloneCodeEditor;
/** A line (or a stretch) other features draw on: the line being executed, a breakpoint, a value at the end of a line. */
export type Mark = {
  line: number;
  endLine?: number;
  column?: number;
  endColumn?: number;
  whole?: boolean;
  class?: string;
  glyph?: string;
  margin?: string;
  hover?: string;
  after?: string;
  afterClass?: string;
  ruler?: string;
};
/** A component that fills a tab instead of the text editor: a picture, a table, a comparison. */
export type Shows = {
  load: () => Promise<{ default: Component<any> }>;
  props?: Record<string, any>;
  /** The file can be read as text too. */ text?: boolean;
  /** What to call it where one goes from the text to this: "Page", "Table". */ name?: string;
};
export type Place = { line?: number; column?: number; endLine?: number; endColumn?: number };
/** Files that are to be in front in a workspace, the first of them foremost. */
type Wanted = {
  ws: string;
  files: string[];
  /** They are to be written in: where the cursor goes in the first, if nobody has been in it here. */ at?: (
    text: string,
  ) => Place;
  /** A file that may stay in front, should it be there. */ unless?: (active: string) => boolean;
};

/** What has the focus, and how many commands were given by now. */
const hands = () => ({ at: document.activeElement, given: given() });
export class Tab {
  path = $state("");
  preview = $state(false);
  pinned = $state(false);
  doc = $state.raw<Doc | null>(null);
  shows = $state.raw<Shows | null>(null);
  /** Whether it is read as text although it has a view of its own. Unset: as the last time this file was open. */
  text?: boolean;
  /** When the file behind a picture or a table last changed. */
  at = $state(0);
  /** Not a file of the workspace: a library header, a comparison, assembly. */
  virtual?: { title: string; readonly: boolean };
  constructor(path: string, o: Partial<Pick<Tab, "preview" | "pinned" | "virtual" | "shows" | "doc" | "text">> = {}) {
    this.path = path;
    Object.assign(this, o);
  }
  get title() {
    return this.virtual?.title ?? this.path.split("/").pop()!;
  }
  get dirty() {
    return !!this.doc?.dirty;
  }
  get gone() {
    return !!this.doc?.gone;
  }
}
export class Group {
  id = crypto.randomUUID().slice(0, 6);
  tabs = $state<Tab[]>([]);
  active = $state<string | null>(null);
  editor = $state.raw<Ed | null>(null);
  tab = $derived(this.tabs.find((t) => t.path === this.active) ?? null);
  /** Vim's line for its mode and commands, when Vim is on. */
  vim = $state.raw<HTMLElement | null>(null);
  /** Where the cursor and the scroll were in each text: exactly while the window lives, roughly (line, column, first line) after. */
  views = new Map<string, M.editor.ICodeEditorViewState | null>();
  places = new Map<string, number[]>();
  recent: string[] = [];
  after: (() => void) | null = null;
  has(path: string) {
    return this.tabs.some((t) => t.path === path);
  }
}

const GAP = "\u00a0".repeat(4);

class Ide {
  docs = new Docs();
  /** What is typed while a file is on its way. */
  ahead = new Ahead();
  groups = $state<Group[]>([new Group()]);
  /** Which group has the focus, and whether the second is below the first or beside it. */
  at = $state(0);
  down = $state(false);
  group = $derived(this.groups[this.at] ?? this.groups[0]);
  editor = $derived(this.group.editor);
  active = $derived(this.group.active);
  tab = $derived(this.group.tab);
  /** Every open tab. The same file may be in both groups. */
  tabs = $derived(this.groups.flatMap((g) => g.tabs));
  lang = $derived(this.tab?.doc?.lang ?? (this.active && !this.tab?.virtual ? langOf(this.active) : "text"));
  tree = $state.raw<Entry[]>([]);
  known = new Map<string, Entry>();
  /** The language of what is being read beside the code, if it has one. */
  suits = $state("");
  /** The tree does not hold everything: this is a kernel. Its lower folders are read when somebody opens them. */
  cut = $state(false);
  /** Those that were opened. */
  private deep = new Set<string>();
  /** Every file by its name, in a tree that does not hold them all. */
  private names = $state.raw<Entry[] | null>(null);
  private listed = $derived.by(() => {
    const flat = (l: Entry[]): Entry[] =>
      l.flatMap((e) => (e.dir ? flat(e.children || []) : e.more || e.odd ? [] : [e]));
    return this.names ?? flat(this.tree);
  });
  cursor = $state({ line: 1, column: 1, selected: 0, lines: 0, cursors: 1 });
  problems = $state.raw<Problem[]>([]);
  panel = $state<string | null>(null);
  /** The files and the tabs of this workspace are here. Until then nothing says that there are none. */
  ready = $state(false);
  /** Its tabs are open too, each at the place where it was left: who moves the text before that is overruled. */
  settled = $state(false);
  /** The workspace the open texts belong to. */
  private ws = "";
  private wanted: Wanted | null = null;
  private dir = "";
  private turns = 0;
  private loading = new Map<string, Promise<Doc | null>>();
  private closed: { path: string; index: number; pinned: boolean; place?: number[] }[] = [];
  private byOwner = new Map<string, Problem[]>();
  private marks = new Map<string, Map<string, Mark[]>>();
  /** What each feature has drawn on a text. */
  private drawn = new WeakMap<Doc, Map<string, string[]>>();
  private held = new Map<string, number>();
  private gutter = new Set<(line: number, path: string) => boolean | void>();
  private saving = new Set<(path: string) => unknown>();
  private offers = new Set<(at: { path: string; line: number; column: number }) => Item[]>();

  get monaco() {
    return this.docs.monaco;
  }
  private async lib() {
    if (!this.docs.monaco) {
      const m = await import("./monaco");
      this.docs.ensure = m.ensureLang;
      this.docs.monaco = m.monaco as any;
    }
    return this.docs.monaco!;
  }
  constructor() {
    // Typing in a preview keeps it.
    this.docs.onChange((path) => {
      for (const t of this.tabs) if (t.preview && t.path === path && t.dirty) t.preview = false;
    });
    this.docs.shown = (path) => this.isOpen(path) || this.held.has(path);
    this.docs.uri = (path) => this.uri(path);
    this.docs.anew = (d) => this.anew(d);
    this.docs.closing = (d) => this.settle(d);
    this.docs.cursors = (d) =>
      new Set(
        this.groups.flatMap((g) =>
          g.editor?.getModel() === d.model ? g.editor.getSelections()!.map((s) => s.positionLineNumber) : [],
        ),
      );
  }
  /** A full path ("/usr/include/stdio.h") is a file outside the workspace. It opens like any other, to read. */
  uri(path: string) {
    return this.monaco!.Uri.file(path[0] === "/" ? path : this.dir + "/" + path);
  }
  /** The workspace path of an address, or null when it lies outside (a system header, say). */
  pathOf(uri: M.Uri | string) {
    const p = typeof uri === "string" ? decodeURIComponent(uri.replace(/^file:\/\//, "")) : uri.path;
    return this.dir && p.startsWith(this.dir + "/") ? p.slice(this.dir.length + 1) : null;
  }
  isOpen(path: string) {
    return this.groups.some((g) => g.has(path));
  }

  /** Called when a workspace opens. Brings back its tabs, and whatever was typed and never arrived. */
  async load() {
    const w = desk.ws;
    if (!w) return;
    if (this.ws === w.id) {
      // Back from the map: everything is still here, but whoever left with the workspace has to hear that it is.
      void this.refresh();
      emit("ide", { id: w.id });
      if (this.settled) void this.bring();
      return;
    }
    const s = w.ide;
    this.ready = this.settled = false;
    this.panel = s.panel ?? null;
    this.down = !!s.down;
    this.plain = new Set(s.plain ?? []);
    await this.saveAll();
    this.reset();
    this.ws = this.docs.ws = w.id;
    drafts.begin();
    this.dir = w.dir || "";
    // Where its tabs and its open folders are, should the tree not reach that far down.
    const more = this.wanted?.ws === w.id ? this.wanted.files : [];
    this.deep = new Set(foldersOf({ ...s, tabs: [...(s.tabs ?? []), ...more] }));
    // The files are shown when there is an editor for them: one that is clicked before that would open in tabs that are thrown away.
    const files = this.askTree();
    await this.lib();
    const came = this.ws === w.id && (await this.refresh(files));
    if (this.ws !== w.id) return;
    if (!came) {
      // Without its files no tab can be told from a deleted one: nothing is opened, and so nothing is kept in place of what was.
      this.ws = this.docs.ws = "";
      const again = { label: "Try again", run: () => void this.load().catch(fail) };
      return void toast("The files of this workspace did not arrive.", { kind: "bad", action: again });
    }
    const here = (p: string) => this.known.has(p);
    const saved: any[] = (s.groups?.length ? s.groups : [{ tabs: s.tabs, active: s.active }]).slice(0, 2);
    const groups = saved
      .map((x) => {
        const g = new Group();
        g.tabs = (x.tabs || [])
          .filter(here)
          .map((p: string) => new Tab(p, { pinned: !!x.pinned?.includes(p), text: x.text?.[p] }));
        for (const [p, at] of Object.entries<number[]>(x.places || {})) g.places.set(p, at);
        g.active = here(x.active) ? x.active : (g.tabs[0]?.path ?? null);
        return g;
      })
      .filter((g, i) => !i || g.tabs.length);
    if (groups.length > 1 && !groups[0].tabs.length) groups.shift();
    this.groups = groups;
    this.at = Math.min(s.at ?? 0, groups.length - 1);
    const front = this.lay();
    this.ready = true;
    await Promise.all(
      this.groups.map(async (g) => {
        const at = g === front?.g ? await front.place() : {};
        if (g.active) await this.open(g.active, { focus: false, group: g, still: true, ...at });
      }),
    );
    if (this.ws === w.id) {
      await this.rescue();
      this.settled = true;
      emit("ide", { id: w.id });
      if (front) await this.open(front.first, { group: front.g });
      // What was asked for while it was on its way.
      await this.bring();
      setTimeout(() => this.ws === w.id && void this.fetchOthers(w.id), 1000);
      // With only the code showing there is one place for the keyboard. Beside something to read, that may want it.
      if (w.view === "code" && document.activeElement === document.body) this.offer();
    }
  }
  /** Puts files of a workspace in front, whether it is open, was open before in this window, or is the next one to open. Its other tabs
   *  stay. Whoever goes to a workspace for the sake of a file says so here, and nowhere else: what is kept of its tabs is the editor's. */
  async openIn(ws: string, files: string[], o: Omit<Wanted, "ws" | "files"> = {}) {
    this.wanted = files.length ? { ws, files, ...o } : null;
    if (desk.ws?.id === ws && this.settled) await this.bring();
  }
  private async bring() {
    const x = this.lay();
    const at = await x?.place();
    if (x && this.groups.includes(x.g)) await this.open(x.first, { group: x.g, ...at });
  }
  /** Tabs for what is wanted here, the first of them about to be in front of its group. */
  private lay() {
    const w = this.wanted;
    if (w?.ws !== this.ws) return;
    this.wanted = null;
    const now = this.tab?.virtual ? null : this.active;
    const first = now && w.unless?.(now) ? now : w.files[0];
    const g = this.seat(first);
    for (const p of new Set([first, ...w.files])) {
      if (this.isOpen(p)) continue;
      // One that could be looked at as a page comes as its text, whenever somebody turns to it.
      if (w.at && !g.places.has(p) && viewOf(p)) this.plain.add(p);
      g.tabs.push(new Tab(p));
    }
    const fresh = !!w.at && !g.views.has(first) && !g.places.has(first);
    // A workspace that is on its way begins with it. In one that is open the last text stands until this one is here.
    if (!this.settled) {
      this.at = this.groups.indexOf(g);
      g.active = first;
    }
    const text = () =>
      this.doc(first).then(
        (d) => d?.model.getValue() ?? "",
        () => "",
      );
    return { first, g, place: async () => (fresh ? { as: "text" as const, ...w.at!(await text()) } : {}) };
  }
  /** Back in a workspace where the code was being written: the cursor is in it again. */
  private resume() {
    if (desk.ws?.id === this.ws && desk.ws.side === "code" && desk.free && this.active) this.offer();
  }
  /** Nobody asked for the cursor. It comes only if the keyboard is still nobody's when the editor is there. */
  private offer() {
    this.enter(this.group, undefined, () => desk.free);
  }
  private reset() {
    for (const d of this.docs.all.values()) this.docs.drop(d);
    this.byOwner.clear();
    this.problems = [];
    this.marks.clear();
    this.closed = [];
    this.turns++;
    this.groups = [new Group()];
    this.at = 0;
    this.tree = [];
    this.known.clear();
    this.others.clear();
    this.names = null;
    this.naming = 0;
    this.loading.clear();
    this.docs.late = false;
    this.trail = [];
    this.step = -1;
  }
  /** What was typed and never reached the server: a closed lid, a crash, a tunnel that did not come back. */
  private rescuing: Promise<void> | null = null;
  private more = false;
  private rescue() {
    // Asked again while it is at work, it looks again afterwards: what came in between was not on its list.
    this.more = true;
    const all = async () => {
      while (this.more) {
        this.more = false;
        await this.giveBack();
      }
    };
    return (this.rescuing ??= all().finally(() => (this.rescuing = null)));
  }
  private later(ws: string) {
    setTimeout(() => this.ws === ws && void this.rescue(), 2000);
  }
  private async giveBack() {
    const ws = this.ws;
    const back: string[] = [];
    for (const d of await drafts.list(ws, () => this.ready && void this.rescue())) {
      if (this.ws !== ws) return; // another workspace was opened while they were read
      let status = -1;
      const old = await this.doc(d.path).catch((e) => void (status = e.status ?? -1));
      if (this.ws !== ws) return;
      if (status === 0) this.later(ws);
      if (status === 404) {
        // The file is gone. What was typed in it is not.
        await this.write({ [d.path]: d.text }, { open: false });
        void drafts.drop(ws, d.path, d.key);
        back.push(d.path);
      }
      if (old === undefined) continue;
      const doc = old ?? this.docs.make(d.path, "");
      // What is being typed here comes first. Once it is saved, the other text meets it like any change on disk.
      if (doc.dirty) await this.docs.push(doc).catch(() => {});
      if (this.ws !== ws) return;
      if (doc.dirty) {
        this.later(ws);
        continue;
      }
      const disk = { text: doc.text(), at: doc.at };
      if (disk.text === d.text) {
        void drafts.drop(ws, d.path, d.key);
        if (!this.isOpen(d.path)) this.docs.drop(doc);
        continue;
      }
      doc.base = d.base;
      doc.tried = d.tried ?? [];
      this.docs.turn(doc, d.text);
      doc.saved = -1;
      doc.dirty = true;
      this.docs.meet(doc, disk);
      // From here on it is this window's own text.
      if (doc.dirty) await this.docs.hold(doc);
      void drafts.drop(ws, d.path, d.key);
      back.push(d.path);
      if (doc.clash) await this.open(d.path);
      else await this.docs.push(doc).catch(fail);
    }
    // Brought back where it belongs. If the reader is somewhere else by now, there is nothing here to show them.
    if (back.length && this.ws === ws) {
      await this.refresh();
      if (this.ws !== ws) return;
      toast(
        `Brought back what you typed in ${back.length > 2 ? back.length + " files" : back.join(" and ")} before the connection was lost`,
        { ms: 12_000, action: { label: "Show", run: () => void this.open(back[0]) } },
      );
    }
  }
  files(): Entry[] {
    return this.listed;
  }
  /** Reads a folder below the edge of the tree. */
  async expand(path: string) {
    if (this.deep.has(path)) return;
    this.deep.add(path);
    await this.refresh();
  }
  /** Files with a view of their own that the owner reads as text. */
  private plain = new Set<string>();
  private naming = 0;
  private async name(ws: string) {
    const now = Date.now();
    if (now - this.naming < 5000) return;
    this.naming = now;
    const all = await api.get<string[]>(`/workspaces/${ws}/names`).catch(() => null);
    if (all && this.ws === ws && this.cut)
      this.names = all.map((path) => ({
        name: path.slice(path.lastIndexOf("/") + 1),
        path,
        dir: false,
        size: 0,
        at: 0,
      }));
  }
  private askTree() {
    const open = [...this.deep].slice(-400);
    const url = treeOf(this.ws, open);
    const tree = url.length < 8000 ? api.get<Entry[]>(url) : api.post<Entry[]>(`/workspaces/${this.ws}/tree`, { open });
    return tree.catch(() => null);
  }
  async refresh(asked?: Promise<Entry[] | null>) {
    const ws = this.ws;
    if (!ws) return false;
    const tree = await (asked ?? this.askTree());
    if (!tree || ws !== this.ws) return false;
    const known = new Map<string, Entry>();
    let cut = false;
    const walk = (l: Entry[]) => {
      for (const e of l) {
        known.set(e.path, e);
        cut ||= !!(e.rest || e.more);
        if (e.children) walk(e.children);
      }
    };
    walk(tree);
    this.tree = tree;
    this.known = known;
    this.cut = cut;
    if (cut) void this.name(ws);
    else this.names = null;
    // The tree says when each file last changed: that is how a window that was away finds out what it missed.
    for (const d of this.docs.all.values()) {
      const e = known.get(d.path);
      if (!d.virtual && !d.busy && (e ? e.at !== d.at : d.at && !d.dirty)) void this.docs.look(d.path, e?.at);
    }
    for (const t of this.tabs) if (t.shows) t.at = known.get(t.path)?.at ?? t.at;
    return true;
  }
  /** Remembers the layout with the workspace, once it is there: a page left while it was loading has no tabs yet. */
  keep() {
    if (!this.ready || desk.ws?.id !== this.ws) return;
    const files = (g: Group) => g.tabs.filter((t) => !t.virtual && !t.preview);
    const groups = this.groups.map((g) => {
      this.remember(g);
      return {
        tabs: files(g).map((t) => t.path),
        pinned: files(g)
          .filter((t) => t.pinned)
          .map((t) => t.path),
        active: g.tab?.virtual ? null : g.active,
        text: Object.fromEntries(files(g).flatMap((t) => (t.text === undefined ? [] : [[t.path, t.text]]))),
        places: Object.fromEntries(
          files(g).flatMap((t) => (g.places.has(t.path) ? [[t.path, g.places.get(t.path)!]] : [])),
        ),
      };
    });
    desk.set({
      ide: {
        ...desk.ws.ide,
        tabs: [...new Set(groups.flatMap((g) => g.tabs))],
        active: this.tab?.virtual ? desk.ws.ide.active : this.active,
        panel: this.panel,
        groups,
        at: this.at,
        down: this.down,
        plain: [...this.plain].filter((p) => this.known.has(p)),
      },
    });
  }
  private remember(g: Group) {
    const t = g.tab;
    const e = g.editor;
    if (!t?.doc || !e || e.getModel() !== t.doc.model) return;
    g.views.set(t.path, e.saveViewState());
    const p = e.getPosition();
    if (p) g.places.set(t.path, [p.lineNumber, p.column, e.getVisibleRanges()[0]?.startLineNumber ?? 1]);
  }

  /** The text of a file, loaded once. Null when the file holds no text. */
  /** The language of a file that nobody has chosen another one for. A .h does not say it: beside C++ it is C++, and the language
   *  server takes it so too. */
  langOf(path: string) {
    const lang = langOf(path);
    const header = /^[^/].*\.h$/i.test(path);
    return header && [...this.known.keys()].some((p) => langOf(p) === "cpp") ? "cpp" : lang;
  }
  private doc(path: string, anyway = false): Promise<Doc | null> {
    const old = this.docs.all.get(path);
    if (old) return Promise.resolve(old);
    const known = this.loading.get(path);
    if (known && !anyway) return known;
    const job = (async () => {
      const ws = this.ws;
      const kept = this.others.get(path);
      this.others.delete(path);
      const now = !anyway && kept && kept.at === this.known.get(path)?.at;
      const [f] = await Promise.all([
        now ? kept : api.get(this.docs.url(path) + (anyway ? "?text=1" : "")),
        this.lib(),
      ]);
      if (ws !== this.ws) throw new DOMException("", "AbortError");
      if (typeof f.text !== "string") return null;
      const again = this.docs.all.get(path);
      if (again) return again;
      const d = this.docs.make(path, f.text, {
        lang: desk.ws?.ide.langs?.[path] ?? (f.broken ? "json" : (f.lang ?? this.langOf(path))),
        virtual: !!f.shown || path[0] === "/",
      });
      d.broken = f.broken ?? "";
      d.at = f.at;
      d.encoding = f.encoding ?? "utf-8";
      this.redraw(path);
      return d;
    })().finally(() => {
      if (this.loading.get(path) === job) this.loading.delete(path);
    });
    this.loading.set(path, job);
    return job;
  }
  /** Files in tabs that nobody has looked at yet, as they were on the disk. The tree says whether they still are. So they open at once,
   *  and also when the line is gone. */
  private others = new Map<string, any>();
  private async fetchOthers(ws: string) {
    for (const { path, virtual, doc } of this.tabs.slice(0, 16)) {
      if (virtual || doc || this.others.has(path) || (this.known.get(path)?.size ?? Infinity) > 200_000) continue;
      const f = await api.get(this.docs.url(path)).catch(() => null);
      if (this.ws !== ws) return;
      if (f) this.others.set(path, f);
    }
  }
  /** The file reads as another kind of text now. */
  private anew(d: Doc) {
    for (const g of this.groups) {
      this.remember(g);
      for (const t of g.tabs) if (t.doc === d) t.doc = null;
    }
    this.docs.drop(d);
    for (const g of this.groups) {
      this.put(g, true);
      if (g.tab?.path === d.path) void this.open(d.path, { group: g, focus: false, still: true });
    }
  }
  /** The text of a file as it is now, saved or not. */
  async text(path = this.active || "") {
    const d = this.docs.all.get(path);
    return d ? d.model.getValue() : ((await api.get(this.docs.url(path))).text ?? "");
  }
  model(path = this.active || "") {
    return this.docs.all.get(path)?.model ?? null;
  }

  // Where a file opens: where it is open already, else where the focus is. A group that only shows things made from other files (assembly, a comparison) is left alone.
  private seat(path: string, beside?: boolean) {
    const here = this.group;
    const there = this.groups.find((g) => g !== here);
    if (!beside && here.has(path)) return here;
    if (there?.has(path)) return there;
    if (beside) return here.has(path) && here.tab?.virtual ? here : (there ?? this.grow());
    return there && here.tabs.length && here.tabs.every((t) => t.virtual) ? there : here;
  }
  private grow() {
    this.groups.push(new Group());
    return this.groups[this.groups.length - 1];
  }
  focus(g: Group) {
    const i = this.groups.indexOf(g);
    if (i >= 0 && i !== this.at) {
      this.at = i;
      this.keep();
    }
  }

  async open(
    path: string,
    o: Place & {
      preview?: boolean;
      focus?: boolean;
      /** In the other group. */ beside?: boolean;
      /** As text, even when it has a view of its own or is not really text; or in that view. It stays so for this file. */
      as?: "text" | "view";
      group?: Group;
      still?: boolean;
    } = {},
  ) {
    const g = o.group ?? this.seat(path, o.beside);
    const from = hands();
    const turn = ++this.turns;
    let t = g.tabs.find((x) => x.path === path);
    const was = g.active;
    const fresh = !t;
    if (!t) {
      t = new Tab(path, { preview: !!o.preview });
      const i = g.tabs.findIndex((x) => x.preview);
      if (o.preview && i >= 0) {
        const [gone] = g.tabs.splice(i, 1, t);
        this.release(gone.doc);
      } else {
        const at = g.tabs.findIndex((x) => x.path === g.active);
        g.tabs.splice(at < 0 ? g.tabs.length : Math.max(at + 1, g.tabs.filter((x) => x.pinned).length), 0, t);
      }
    } else if (!o.preview) t.preview = false;
    t = g.tabs.find((x) => x.path === path)!;
    if (o.focus !== false || !o.still) this.focus(g);
    this.front(g, path);
    const shut = desk.ws?.view === "read" && !o.still;
    if (shut) desk.setView("both");
    try {
      const view = viewOf(path);
      if (view && o.as) {
        t.text = o.as === "text";
        // Beside its text it is a second look, and says nothing about the next time.
        if (!o.beside) this.plain[t.text ? "add" : "delete"](path);
      }
      if (o.as === "text" || o.line) t.shows = null;
      else if (o.as) t.shows = view;
      else if (!t.doc) t.shows ??= (t.text ?? this.plain.has(path)) ? null : view;
      if (!t.shows && !t.doc) {
        if (o.focus !== false && !o.still) this.ahead.expect(path, () => g.active === path && this.group === g);
        const d = await this.doc(path, o.as === "text");
        if (!g.tabs.includes(t)) return this.release(d);
        if (d) {
          t.doc = d;
          if (d.virtual) t.virtual = { title: t.title, readonly: true };
        } else {
          t.shows = bytesOf(path);
          this.ahead.end(path);
        }
      }
      if (shut) {
        // An editor that was not to be seen has no height, and would take its first line for its middle.
        await tick();
        g.editor?.layout();
      }
      if (g.active !== path || (turn !== this.turns && !o.still)) {
        if (g.active === path) {
          this.put(g);
          if (g.editor && !t.shows) this.ahead.give(path, g.editor);
        }
        return this.keep();
      }
      const here = !shut && !!t.doc && g.editor?.getModel() === t.doc.model;
      this.put(g, !!o.line);
      if (o.line) this.when(g, () => this.reveal(o.line!, o.column, o.endLine, o.endColumn, g.editor, here));
      if (o.focus !== false) this.enter(g, from, () => g.active === path && this.group === g && !t!.shows);
      this.keep();
    } catch (e) {
      this.ahead.end(path);
      if (fresh) {
        const i = g.tabs.indexOf(t);
        if (i >= 0) g.tabs.splice(i, 1);
        if (g.active === path) {
          g.active = was && g.has(was) ? was : (g.tabs[0]?.path ?? null);
          this.put(g);
        }
        this.fold(g, false);
      }
      fail(e);
    }
  }
  /** A tab that is not a file: `id` names it, and opening it again replaces its text. With `save` it can be edited. */
  async openVirtual(
    id: string,
    o: {
      title: string;
      text: string;
      lang?: string;
      readonly?: boolean;
      line?: number;
      beside?: boolean;
      focus?: boolean;
      save?: (text: string) => Promise<unknown>;
    },
  ) {
    const m = await this.lib();
    let d = this.docs.all.get(id);
    if (d) {
      if (!d.dirty) this.docs.turn(d, o.text);
    } else {
      d = this.docs.make(id, o.text, {
        lang: o.lang || langOf(o.title),
        virtual: true,
        uri: m.Uri.parse("ocsr:/" + encodeURIComponent(id)),
      });
      this.redraw(id);
    }
    d.saved = d.dirty ? d.saved : d.model.getAlternativeVersionId();
    d.write = o.save;
    const g = this.show_(id, { title: o.title, readonly: !o.save && o.readonly !== false }, o);
    g.tabs.find((t) => t.path === id)!.doc = d;
    this.put(g, !!o.line);
    if (o.line) this.when(g, () => this.reveal(o.line!, 1, undefined, undefined, g.editor, false));
    if (o.focus) this.enter(g);
  }
  /** A tab filled by a component of yours. Opening the same `id` again gives it new props. */
  openView(id: string, o: { title: string; beside?: boolean; focus?: boolean } & Shows) {
    const g = this.show_(id, { title: o.title, readonly: true }, o);
    g.tabs.find((t) => t.path === id)!.shows = { load: o.load, props: o.props };
    this.put(g);
  }
  private show_(id: string, virtual: Tab["virtual"], o: { beside?: boolean; focus?: boolean }) {
    const g = this.seat(id, o.beside);
    const t = g.tabs.find((x) => x.path === id);
    if (t) t.virtual = virtual;
    else {
      const at = g.tabs.findIndex((x) => x.path === g.active);
      g.tabs.splice(at < 0 ? g.tabs.length : at + 1, 0, new Tab(id, { virtual }));
    }
    this.turns++;
    this.front(g, id);
    if (o.focus ?? !o.beside) this.focus(g);
    if (desk.ws?.view === "read") desk.setView("both");
    return g;
  }

  private front(g: Group, path: string) {
    const from = g.tab;
    if (from?.path !== path) this.remember(g);
    g.active = path;
    g.recent = [path, ...g.recent.filter((p) => p !== path)].slice(0, 50);
    if (from?.doc && from.path !== path) {
      const d = from.doc;
      queueMicrotask(() => {
        if (d.model.isDisposed()) return;
        if (d.changed) this.docs.tidy(d);
        d.changed = 0;
        void this.docs.push(d).catch(fail);
      });
    }
    // A text that takes a moment leaves the last one standing rather than flashing an empty page.
    if (!g.tab?.doc && !g.tab?.shows)
      setTimeout(() => {
        if (g.active === path && g.tab && !g.tab.doc) g.editor?.setModel(null);
      }, 150);
  }
  /** Puts the active tab's text into the group's editor. `passing`: the cursor is about to go elsewhere in it. */
  private put(g: Group, passing = false) {
    const e = g.editor;
    const t = g.tab;
    if (!e || (t && !t.doc && !t.shows)) return;
    const m = t?.shows ? null : (t?.doc?.model ?? null);
    if (e.getModel() !== m) {
      e.setModel(m);
      if (m) {
        const v = g.views.get(t!.path);
        const at = g.places.get(t!.path);
        if (v) e.restoreViewState(v);
        else if (at && at[0] <= m.getLineCount()) {
          e.setPosition({ lineNumber: at[0], column: at[1] });
          e.setScrollTop(at[2] > 1 ? e.getTopForLineNumber(at[2]) : 0); // over the first line is some air
        }
      }
    }
    e.updateOptions({ readOnly: !!t?.virtual?.readonly });
    const f = g.after;
    g.after = null;
    f?.();
    if (g === this.group && !passing) this.moved(g);
  }
  /** Puts the cursor in a text once it is there, unless a box opened meanwhile: what is typed now belongs to that box. */
  private enter(g: Group, from = hands(), still = () => true) {
    // After the next frame, because a pane that stays alone is drawn anew.
    requestAnimationFrame(() =>
      this.when(g, () => {
        const now = hands();
        const moved = now.at !== from.at || now.given !== from.given;
        // Somebody has begun to write elsewhere meanwhile: in a field, or in the notes.
        const writes = now.at?.matches("input, textarea, [contenteditable]") && !now.at.closest(".monaco-editor");
        if (!still()) return;
        if (!(moved && writes)) g.editor?.focus();
        if (g.editor && g.active) this.ahead.give(g.active, g.editor);
      }),
    );
  }
  // Runs now, or when the group has an editor.
  private when(g: Group, f: () => void) {
    if (g.editor) f();
    else {
      const old = g.after;
      g.after = () => {
        old?.();
        f();
      };
    }
  }
  /** Puts the cursor on a line and brings it into view: gliding there, or at once in a text that has only just come. */
  reveal(line: number, column = 1, endLine?: number, endColumn?: number, e = this.editor, glide = true) {
    if (!e?.getModel()) return;
    e.setSelection(
      endLine
        ? { startLineNumber: line, startColumn: column, endLineNumber: endLine, endColumn: endColumn ?? 1 }
        : { startLineNumber: line, startColumn: column, endLineNumber: line, endColumn: column },
    );
    e.revealLineInCenterIfOutsideViewport(line, glide ? 0 : 1);
    const g = this.groups.find((g) => g.editor === e);
    if (g) this.moved(g);
  }
  /** The editor component of a group calls this when it is ready to show something, and with null when it goes. */
  attach(g: Group, e: Ed | null) {
    if (!e) this.remember(g);
    g.editor = e;
    if (!e) return;
    this.editors.forEach((f) => f(g, e));
    this.put(g);
  }
  private editors = new Set<(g: Group, e: Ed) => unknown>();
  /** Calls back with the editor of each group when it is made, before it shows its first text. */
  onEditor(f: (g: Group, e: Ed) => unknown) {
    this.editors.add(f);
    return () => void this.editors.delete(f);
  }
  /** The cursor moved in a group's editor. */
  moved(g: Group) {
    if (g !== this.group) return;
    const e = g.editor;
    const m = e?.getModel();
    const all = e?.getSelections();
    if (!e || !m || !all?.length) return;
    const s = all[0];
    Object.assign(this.cursor, {
      line: s.positionLineNumber,
      column: s.positionColumn,
      selected: all.reduce((n, x) => n + (x.isEmpty() ? 0 : m.getValueLengthInRange(x)), 0),
      lines: all.reduce((n, x) => n + x.endLineNumber - x.startLineNumber + 1, 0),
      cursors: all.length,
    });
    this.note(g.active!, s.positionLineNumber, s.positionColumn);
  }

  /** Keeps a text loaded without a tab. Call `done` when you no longer need it. */
  async hold(path: string) {
    this.held.set(path, (this.held.get(path) ?? 0) + 1);
    let open = true;
    const done = () => {
      if (!open) return;
      open = false;
      const n = this.held.get(path)! - 1;
      if (n) this.held.set(path, n);
      else this.held.delete(path);
      this.release(this.docs.all.get(path));
    };
    try {
      return { doc: await this.doc(path), done };
    } catch (e) {
      done();
      throw e;
    }
  }
  private release(d?: Doc | null) {
    if (!d || this.docs.shown(d.path) || d.model.isDisposed()) return;
    if (d.changed) this.docs.tidy(d);
    if (d.dirty && (!d.virtual || d.write)) void this.docs.push(d).catch(fail);
    else if (!d.busy) this.docs.drop(d);
  }
  // An empty group closes, unless it is the last one, and the hands go on in the other.
  private fold(g: Group, typing: boolean) {
    if (g.tabs.length || this.groups.length < 2) return;
    const i = this.groups.indexOf(g);
    if (i >= 0) {
      this.groups.splice(i, 1);
      this.at = 0;
      // The pane that stays is drawn anew when it was the second one.
      if (typing) this.enter(this.group);
    }
  }
  /** The hands are in a text or its tabs, not in the files, a panel or a dialog. */
  private typing() {
    const at = document.activeElement;
    return !at || at === document.body || !!at.closest(".ide .pane, .vimline");
  }
  async close(path: string, group?: Group) {
    const g = group ?? (this.group.has(path) ? this.group : this.groups.find((x) => x.has(path)));
    const i = g?.tabs.findIndex((t) => t.path === path) ?? -1;
    if (!g || i < 0) return;
    const t = g.tabs[i];
    const typing = this.typing();
    this.remember(g);
    if (!t.virtual) {
      this.closed.push({ path, index: i, pinned: t.pinned, place: g.places.get(path) });
      if (this.closed.length > 50) this.closed.shift();
    }
    g.recent = g.recent.filter((p) => p !== path);
    const active = g.active === path;
    g.tabs.splice(i, 1);
    if (active) {
      const n = g.recent.find((p) => g.has(p)) ?? g.tabs[Math.min(i, g.tabs.length - 1)]?.path;
      g.active = null;
      if (n) await this.open(n, { group: g, focus: typing, still: true });
      else {
        this.put(g);
        this.fold(g, typing);
      }
    }
    g.views.delete(path);
    this.release(t.doc);
    this.keep();
  }
  /** Closes several at once. Pinned ones stay. */
  closeMany(g: Group, which: (t: Tab, i: number) => boolean) {
    for (const t of g.tabs.filter((t, i) => !t.pinned && which(t, i))) void this.close(t.path, g);
  }
  get canReopen() {
    return this.closed.length > 0;
  }
  async reopen() {
    let c = this.closed.pop();
    while (c && c.path[0] !== "/" && !this.known.has(c.path)) c = this.closed.pop();
    if (!c) return;
    const g = this.group;
    if (c.place) g.places.set(c.path, c.place);
    await this.open(c.path);
    const t = g.tabs.find((x) => x.path === c.path);
    if (!t) return;
    t.pinned = c.pinned;
    this.shift(g, c.path, c.index);
  }
  pin(g: Group, path: string) {
    const t = g.tabs.find((x) => x.path === path);
    if (!t) return;
    t.pinned = !t.pinned;
    t.preview = false;
    this.shift(g, path, g.tabs.filter((x) => x.pinned && x !== t).length);
  }
  /** Moves a tab inside its group. Pinned tabs stay in front. */
  shift(g: Group, path: string, to: number) {
    const i = g.tabs.findIndex((t) => t.path === path);
    if (i < 0) return;
    const [t] = g.tabs.splice(i, 1);
    const pins = g.tabs.filter((x) => x.pinned).length;
    g.tabs.splice(t.pinned ? Math.min(to, pins) : Math.max(to, pins), 0, t);
    this.keep();
  }
  /** Takes a tab to the other group, opening it when there is only one. `copy` leaves it here too. */
  carry(
    from: Group,
    path: string,
    o: { to?: Group; index?: number; copy?: boolean; down?: boolean; first?: boolean } = {},
  ) {
    const t = from.tabs.find((x) => x.path === path);
    if (!t || (!o.to && this.groups.length < 2 && !o.copy && from.tabs.length < 2)) return;
    this.remember(from);
    if (o.down !== undefined && this.groups.length < 2) this.down = o.down;
    let to = o.to ?? this.groups.find((g) => g !== from);
    if (!to) {
      to = new Group();
      if (o.first) {
        this.groups.unshift(to);
        this.at++;
      } else this.groups.push(to);
    }
    if (!to.has(path))
      to.tabs.splice(o.index ?? to.tabs.length, 0, new Tab(path, { doc: t.doc, shows: t.shows, virtual: t.virtual }));
    const place = from.places.get(path);
    const view = from.views.get(path);
    if (place) to.places.set(path, place);
    if (view) to.views.set(path, view);
    if (!o.copy) {
      const i = from.tabs.indexOf(t);
      from.tabs.splice(i, 1);
      from.recent = from.recent.filter((p) => p !== path);
      if (from.active === path) {
        from.active = null;
        const n = from.recent.find((p) => from.has(p)) ?? from.tabs[0]?.path;
        if (n) void this.open(n, { group: from, focus: false, still: true });
      }
      this.fold(from, false);
    }
    this.front(to, path);
    this.put(to);
    this.focus(to);
    const there = to.tabs.find((x) => x.path === path)!;
    // Its text may still be on the way, or was never asked for since the page came up.
    if (!there.doc && !there.shows) void this.open(path, { group: to });
    else this.enter(to);
    this.keep();
  }

  // Back and forward through the places the cursor has been, across files. Steps shorter than ten lines are one place.
  private trail: { path: string; line: number; column: number }[] = [];
  private step = $state(-1);
  private going = false;
  get canBack() {
    return this.step > 0;
  }
  get canForward() {
    return this.step >= 0 && this.step < this.trail.length - 1;
  }
  private note(path: string, line: number, column: number) {
    if (this.going) return;
    const last = this.trail[this.step];
    if (last?.path === path && Math.abs(last.line - line) < 10) {
      last.line = line;
      last.column = column;
      return;
    }
    this.trail = [...this.trail.slice(Math.max(0, this.step - 80), this.step + 1), { path, line, column }];
    this.step = this.trail.length - 1;
  }
  /** Moves the cursor for a look, without making that a place to come back to. */
  glance(f: () => void) {
    this.going = true;
    f();
    this.going = false;
  }
  async travel(by: -1 | 1) {
    let i = this.step + by;
    while (this.trail[i] && !this.isOpen(this.trail[i].path) && !this.known.has(this.trail[i].path)) i += by;
    const p = this.trail[i];
    if (!p) return;
    this.step = i;
    this.going = true;
    try {
      await this.open(p.path, p);
    } finally {
      this.going = false;
    }
  }

  /** Saves a file now, tidied and formatted. (Files save themselves while you type; that only writes what is there.) */
  async save(path = this.active || "", force = false): Promise<void> {
    const d = this.docs.all.get(path);
    if (!d || (d.virtual && !d.write)) return;
    for (const f of this.saving) await Promise.race([f(path), new Promise((r) => setTimeout(r, 1500))]);
    this.docs.tidy(d);
    await this.docs.push(d, force);
  }
  async saveAll() {
    await Promise.all([...this.docs.all.values()].filter((d) => d.dirty).map((d) => this.docs.push(d).catch(fail)));
  }
  private moving = new Set<(from: string, to: string) => unknown>();
  /** Lets a feature act before a file moves: imports follow it. It has two seconds. */
  beforeMove(f: (from: string, to: string) => unknown) {
    this.moving.add(f);
    return () => void this.moving.delete(f);
  }
  /** Runs before a file is saved on purpose: a formatter. */
  beforeSave(f: (path: string) => unknown) {
    this.saving.add(f);
    return () => void this.saving.delete(f);
  }
  /** Creates files (existing ones are left alone unless `over`; what they held stays in the history under `why`), then opens the first. */
  async write(files: Record<string, string>, o: { open?: boolean | string; over?: boolean; why?: string } = {}) {
    if (o.over) await this.saveAll();
    await api.post(`/workspaces/${this.ws}/files`, { do: "write", path: "", files, keep: !o.over, why: o.why });
    await this.refresh();
    if (o.over) await Promise.all(Object.keys(files).map((p) => this.docs.look(p)));
    if (o.open !== false) await this.open(typeof o.open === "string" ? o.open : Object.keys(files)[0]);
  }
  async act(o: { do: "folder" | "move" | "copy" | "delete"; path: string; to?: string; sure?: boolean }) {
    const under = (p: string) => p === o.path || p.startsWith(o.path + "/");
    if (o.do === "move" && o.to)
      for (const f of this.moving)
        await Promise.race([(async () => f(o.path, o.to!))().catch(fail), new Promise((r) => setTimeout(r, 2000))]);
    await this.saveAll();
    const old = o.do === "move" ? [...this.docs.all.values()].filter((d) => !d.virtual && under(d.path)) : [];
    for (const d of old) d.moving = true;
    try {
      await api.post(`/workspaces/${this.ws}/files`, o);
    } catch (e) {
      for (const d of old) {
        d.moving = false;
        if (d.dirty) this.docs.soon(d);
      }
      throw e;
    }
    if (o.do === "delete")
      for (const g of [...this.groups])
        for (const t of g.tabs.filter((t) => !t.virtual && under(t.path))) {
          if (t.doc) {
            t.doc.dirty = false;
            t.doc.changed = 0;
            t.doc.saved = t.doc.model.getAlternativeVersionId();
            clearTimeout(t.doc.timer);
          }
          await this.close(t.path, g);
        }
    if (o.do === "move") {
      const to = (p: string) => o.to + p.slice(o.path.length);
      // A tab of a file that was deleted earlier may still have the new name.
      for (const g of [...this.groups])
        for (const t of g.tabs.filter((t) => under(t.path) && g.has(to(t.path)))) await this.close(to(t.path), g);
      for (const g of this.groups) {
        this.remember(g);
        for (const [p, at] of [...g.places]) if (under(p)) g.places.set(to(p), at);
        for (const [p, v] of [...g.views]) if (under(p)) g.views.set(to(p), v);
        g.recent = g.recent.map((p) => (under(p) ? to(p) : p));
      }
      for (const m of this.marks.values())
        for (const [p, l] of [...m])
          if (under(p)) {
            m.set(to(p), l);
            m.delete(p);
          }
      // One that is another kind of text under its new name is opened anew.
      const kind = (p: string) => langOf(p) === "notebook";
      const next = new Map(
        old
          .filter((d) => kind(d.path) === kind(to(d.path)))
          .map((d) => {
            const lang = desk.ws?.ide.langs?.[d.path] ?? this.langOf(to(d.path));
            return [d.path, this.docs.rename(d, to(d.path), lang)] as const;
          }),
      );
      for (const g of this.groups) {
        for (const t of g.tabs)
          if (!t.virtual && under(t.path)) {
            t.doc &&= next.get(t.path) ?? null;
            if (g.active === t.path) g.active = to(t.path);
            t.path = to(t.path);
          }
        this.put(g, true);
        if (g.tab && !g.tab.doc && !g.tab.shows) void this.open(g.tab.path, { group: g, focus: false, still: true });
      }
      for (const d of old) {
        this.docs.drop(d);
        this.redraw(to(d.path));
      }
      emit("moved", { from: o.path, to: o.to });
    }
    await this.refresh();
    this.keep();
  }

  insert(text: string) {
    const e = this.editor;
    if (!e?.getModel()) return;
    e.executeEdits("ocsr", [{ range: e.getSelection()!, text, forceMoveMarkers: true }]);
    e.focus();
  }
  selection() {
    const e = this.editor;
    const s = e?.getSelection();
    const m = e?.getModel();
    return s && m ? { text: m.getValueInRange(s), startLine: s.startLineNumber, endLine: s.endLineNumber } : null;
  }
  onChange(f: (path: string) => void) {
    return this.docs.onChange(f);
  }
  /** A click in the margin. Return true to say it was yours. */
  onGutter(f: (line: number, path: string) => boolean | void) {
    this.gutter.add(f);
    return () => void this.gutter.delete(f);
  }
  clickedGutter(line: number) {
    if (this.active) for (const f of this.gutter) if (f(line, this.active)) return;
  }
  /** Adds to the menu of a right-click in the text. */
  onMenu(f: (at: { path: string; line: number; column: number }) => Item[]) {
    this.offers.add(f);
    return () => void this.offers.delete(f);
  }
  menuAt(line: number, column: number) {
    return this.active ? [...this.offers].flatMap((f) => f({ path: this.active!, line, column })) : [];
  }
  /** Reads a file as another language from now on. */
  setLang(lang: string) {
    const d = this.tab?.doc;
    if (!d) return;
    void this.docs.color(d, lang);
    if (!d.virtual && desk.ws) {
      const { [d.path]: _, ...rest } = desk.ws.ide.langs || {};
      desk.set({ ide: { ...desk.ws.ide, langs: lang === this.langOf(d.path) ? rest : { ...rest, [d.path]: lang } } });
    }
  }

  /** Problems from one source ("clangd", "gcc", …) replace the ones it gave before. `path` limits that to one file. */
  setProblems(owner: string, list: Problem[], path?: string) {
    const rest = path ? (this.byOwner.get(owner) || []).filter((p) => p.path !== path) : [];
    this.byOwner.set(owner, [...rest, ...list]);
    const rank = { error: 0, warning: 1, info: 2, hint: 3 };
    this.problems = [...this.byOwner.values()]
      .flat()
      .sort((a, b) => rank[a.severity] - rank[b.severity] || a.path.localeCompare(b.path) || a.line - b.line);
  }
  /** Drawings by one feature on one file. An empty list removes them. */
  mark(owner: string, path: string, list: Mark[]) {
    if (!this.marks.has(owner)) this.marks.set(owner, new Map());
    this.marks.get(owner)!.set(path, list);
    this.redraw(path, owner);
  }
  unmark(owner: string) {
    const m = this.marks.get(owner);
    if (!m) return;
    this.marks.delete(owner);
    for (const p of m.keys()) this.redraw(p, owner);
  }
  /** Where the drawings of a feature are by now: they move along while somebody writes. */
  marked(owner: string, path: string) {
    const d = this.docs.all.get(path);
    return (d && this.drawn.get(d)?.get(owner))?.flatMap((id) => d!.model.getDecorationRange(id) ?? []) ?? [];
  }
  /** A text is closed. If it is opened again, the drawings on it are to be where they were last. */
  private settle(d: Doc) {
    for (const [owner, ids] of this.drawn.get(d) ?? []) {
      const list = this.marks.get(owner)?.get(d.path);
      const at = ids.map((id) => d.model.getDecorationRange(id));
      if (list?.length !== ids.length) continue;
      const now = list.map((m, i) => {
        const r = at[i];
        return r ? { ...m, line: r.startLineNumber, ...(m.endLine ? { endLine: r.endLineNumber } : {}) } : m;
      });
      this.marks.get(owner)!.set(d.path, now);
    }
  }
  /** Draws what is there by now from one feature, or from all on a text that has just come. Those of the others stay as they are: they
   *  have moved with the text, and the lines they were given once may be other ones today. */
  private redraw(path: string, only?: string) {
    const d = this.docs.all.get(path);
    if (!d) return;
    if (!this.drawn.has(d)) this.drawn.set(d, new Map());
    for (const owner of only ? [only] : this.marks.keys()) this.paint(d, owner);
  }
  private paint(d: Doc, owner: string) {
    const model = d.model;
    const drawn = this.drawn.get(d)!;
    const all = (this.marks.get(owner)?.get(d.path) ?? []).filter((m) => m.line >= 1 && m.line <= model.getLineCount());
    drawn.set(
      owner,
      model.deltaDecorations(
        drawn.get(owner) ?? [],
        all.map((m) => ({
          range: {
            startLineNumber: m.line,
            startColumn: m.column ?? 1,
            endLineNumber: m.endLine ?? m.line,
            endColumn:
              m.endColumn ??
              (m.after !== undefined || !m.column
                ? model.getLineMaxColumn(Math.min(m.endLine ?? m.line, model.getLineCount()))
                : m.column + 1),
          },
          options: {
            isWholeLine: m.whole ?? (!m.column && m.after === undefined),
            className: m.after === undefined ? m.class : undefined,
            glyphMarginClassName: m.glyph,
            linesDecorationsClassName: m.margin,
            hoverMessage: m.hover ? { value: m.hover } : undefined,
            glyphMarginHoverMessage: m.hover && m.glyph ? { value: m.hover } : undefined,
            // The gap is part of the text: a margin would come again in each piece of a long one, and be underlined with the code.
            after:
              m.after !== undefined
                ? { content: GAP + m.after, inlineClassName: m.afterClass || "after", cursorStops: 3 as any }
                : undefined,
            showIfCollapsed: true,
            stickiness: 1,
            overviewRuler: m.ruler ? { color: m.ruler, position: 4 } : undefined,
          },
        })),
      ),
    );
  }

  show(panel: string) {
    this.panel = panel;
    if (desk.ws?.view === "read") desk.setView("both");
    this.keep();
  }
  hide() {
    this.panel = null;
    this.keep();
  }
  toggle(panel?: string) {
    const p = panel || this.panel || panels.find((x) => x.when?.() ?? true)?.id;
    if (this.panel && (!panel || this.panel === panel)) this.hide();
    else if (p) this.show(p);
  }

  listen() {
    on("files", (e) => {
      if (e.workspace !== this.ws) return;
      if (e.tree) void this.refresh();
      for (const p of e.paths as string[]) {
        void this.docs.look(p, e.at[p]);
        for (const t of this.tabs) if (t.shows && t.path === p && e.at[p]) t.at = e.at[p];
      }
    });
    on("reconnected", async () => {
      if (!this.ready) return void this.load().catch(fail);
      await this.refresh();
      this.docs.again(0);
      await this.rescue();
    });
    on("desk", () => void this.load().then(() => this.resume(), fail));
    on("leaving", () => this.keep());
    drafts.arrive(
      () => this.ws ?? "",
      () => this.ready && void this.rescue(),
    );
    addEventListener("pagehide", () => this.docs.leave());
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) void this.saveAll();
    });
  }
}
export const ide = new Ide();
