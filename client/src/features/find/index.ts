// Getting anywhere: files by a few letters of their name, symbols, lines, and text in every file.
import { FilePlus, Search, TextSearch } from "@lucide/svelte";
import { fuzzy, fuzzyPath } from "../../../../shared/fuzzy";
import { langOf, langSign } from "../../../../shared/syntax";
import { command, run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerFinder, registerLookup, registerPanel, type Found } from "../../core/registry";
import { fail } from "../../core/toast.svelte";
import { compareWith } from "../../ide/compare";
import { ide } from "../../ide/ide.svelte";
import { create } from "../../ide/new";
import { symbols, type Sym } from "../../ide/symbols";
import { find } from "./find.svelte";

/** Files you were in, latest first: this group, the other one, then what is open. */
const recent = () =>
  [...new Set([...ide.group.recent, ...ide.groups.flatMap((g) => g.recent), ...ide.tabs.map((t) => t.path)])].filter(
    (p) => ide.known.has(p),
  );
const folder = (p: string) => p.split("/").slice(0, -1).join("/");
function file(path: string, marks?: number[], group?: string, place?: { line: number; column?: number }): Found {
  const name = path.split("/").pop()!;
  const cut = path.length - name.length;
  return {
    title: name,
    note: folder(path),
    sign: langSign[langOf(path)] || "·",
    marks: marks?.filter((m) => m >= cut).map((m) => m - cut),
    group,
    run: (beside) => ide.open(path, { ...place, beside }),
  };
}
function files(q: string, max: number, place?: { line: number; column?: number }): Found[] {
  const last = recent();
  const rank = new Map(last.map((p, i) => [p, i]));
  if (!q) {
    const now = ide.active;
    const first = last.filter((p) => p !== now);
    const rest = ide
      .files()
      .filter((f) => !rank.has(f.path))
      .sort((a, b) => Number(a.name[0] === ".") - Number(b.name[0] === ".") || b.at - a.at)
      .slice(0, max);
    return [
      ...first.map((p) => file(p, undefined, "Opened lately", place)),
      ...rest.map((f) => file(f.path, undefined, first.length ? "Everything else" : "Files", place)),
    ].slice(0, max);
  }
  const hits: { p: string; score: number; marks: number[] }[] = [];
  for (const f of ide.files()) {
    const m = fuzzyPath(q, f.path);
    if (m) {
      const r = rank.get(f.path);
      hits.push({ p: f.path, score: m.score + (r === undefined ? 0 : Math.max(1, 6 - r)), marks: m.marks });
    }
  }
  return hits
    .sort((a, b) => b.score - a.score || a.p.length - b.p.length)
    .slice(0, max)
    .map((h) => file(h.p, h.marks, undefined, place));
}

// Where the cursor and the page were before looking around, to go back there when nothing is chosen.
let view: any = null;
const keep = () => {
  view ??= ide.editor?.getModel()
    ? { editor: ide.editor, model: ide.editor.getModel(), state: ide.editor.saveViewState() }
    : null;
};
const leave = () => {
  if (view && view.editor.getModel() === view.model) view.editor.restoreViewState(view.state);
  view = null;
  ide.editor?.focus();
};
const look = (line: number, column = 1) => {
  keep();
  ide.glance(() => ide.reveal(line, column));
};
const jump = (line: number, column = 1) => {
  ide.reveal(line, column);
  view = null;
  ide.editor?.focus();
};
const signs: Record<string, string> = {
  function: "ƒ",
  method: "ƒ",
  constructor: "ƒ",
  class: "C",
  struct: "S",
  type: "T",
  enum: "E",
  interface: "I",
  constant: "K",
  variable: "x",
  field: "x",
  property: "x",
  namespace: "N",
  module: "N",
  string: "#",
  key: "k",
};
async function names(q: string, path = ide.active ?? ""): Promise<Found[]> {
  let list: Sym[] = [];
  const here = path === ide.active;
  if (here) {
    const d = ide.tab?.doc;
    if (d) list = await symbols(d);
  } else {
    const h = await ide.hold(path).catch(() => null);
    if (h?.doc) list = await symbols(h.doc);
    h?.done();
  }
  const row = (s: Sym, marks?: number[]): Found => ({
    title: s.name,
    note: `${s.kind ? s.kind + " · " : ""}${s.line}`,
    marks,
    depth: q ? 0 : s.depth,
    icon: undefined,
    sign: signs[s.kind] ?? "·",
    peek: here ? () => look(s.line, s.column) : undefined,
    run: () => (here ? jump(s.line, s.column) : ide.open(path, { line: s.line, column: s.column })),
  });
  if (!q) return list.map((s) => row(s));
  return list
    .map((s) => ({ s, f: fuzzy(q, s.name) }))
    .filter((x) => x.f)
    .sort((a, b) => b.f!.score - a.f!.score || a.s.line - b.s.line)
    .slice(0, 80)
    .map((x) => row(x.s, x.f!.marks));
}
/** Names in every file, those of the workspace first. `max` of them; libraries only when `far`. */
async function everywhere(q: string, max: number, far: boolean): Promise<Found[]> {
  if (!ide.monaco || q.length < 2) return [];
  const { languages } = await import("../languages/languages.svelte");
  return (await languages.names(q))
    .filter((s) => s.own || far)
    .map((s) => ({ s, f: fuzzy(q, s.name) }))
    .filter((x) => x.f)
    .sort((a, b) => Number(b.s.own) - Number(a.s.own) || b.f!.score - a.f!.score || a.s.name.length - b.s.name.length)
    .slice(0, max)
    .map(({ s, f }) => ({
      title: s.name,
      note: `${s.of ? s.of + " · " : ""}${s.own ? s.path : s.path.split("/").pop()}:${s.line}`,
      sign: signs[s.kind] ?? "·",
      marks: f!.marks,
      group: far ? (s.own ? "In this workspace" : "In libraries") : undefined,
      run: (beside) => ide.open(s.path, { line: s.line, column: s.column, beside }),
    }));
}
function lines(q: string): Found[] {
  const m = ide.editor?.getModel();
  if (!m) return [];
  const g = /^:?\s*(-?\d+)?(?:[:, ]+(\d+))?/.exec(q)!;
  const last = m.getLineCount();
  if (!g[1]) return [];
  const n = Number(g[1]);
  const line = Math.max(1, Math.min(last, n < 0 ? last + 1 + n : n));
  const column = Number(g[2] || 1);
  return [
    {
      title: `Line ${line}${g[2] ? `, column ${column}` : ""}`,
      note: m.getLineContent(line).trim().slice(0, 60),
      sign: ":",
      peek: () => look(line, column),
      run: () => jump(line, column),
    },
  ];
}

const near = (p: string) => {
  const here = ide.active ?? "";
  return p.split("/").pop() === here.split("/").pop() ? 0 : folder(p) === folder(here) ? 1 : 2;
};
/** Another file on the left, and the one in front on the right, where it can be changed. */
async function against(path: string) {
  const here = ide.active!;
  const [name, other] = [here, path].map((p) => p.split("/").pop()!);
  const text = await ide.text(path);
  compareWith(`with:${path}:${here}`, `${other} and ${name}`, { path: here, name: here, left: { label: path, text } });
}

registerLookup({
  id: "files",
  placeholder: "Find a file. Add :12 for a line, @ for what is in it, or # and a name",
  none: "No file has a name like that.",
  leave,
  find: (q) => {
    if (q.startsWith(":")) return lines(q);
    if (q.startsWith("@")) return names(q.slice(1).trim());
    if (q.startsWith("#")) return everywhere(q.slice(1).trim(), 80, true);
    const at = /^(.+?)@(.*)$/.exec(q);
    if (at) {
      const f = files(at[1].trim(), 1)[0];
      const p = f && [f.note, f.title].filter(Boolean).join("/");
      return p ? names(at[2].trim(), p) : [];
    }
    const g = /^(.+?)(?::(\d+)(?::(\d+))?)?:?$/.exec(q);
    const name = (g?.[1] ?? "").trim();
    const list = files(name, 60, g?.[2] ? { line: Number(g[2]), column: Number(g[3] || 1) } : undefined);
    if (/^[\w./ -]*\w\.\w+$/.test(name) && !ide.known.has(name) && !name.includes(".."))
      list.push({ title: `Create ${name}`, icon: FilePlus, group: "New", run: () => create({ name, text: "" }) });
    return list;
  },
});
registerLookup({
  id: "compare",
  placeholder: "Find the file to compare it with",
  none: "No file has a name like that.",
  find: (q) =>
    files(q, 60)
      .map((f) => ({ ...f, path: [f.note, f.title].filter(Boolean).join("/") }))
      .filter((f) => f.path !== ide.active)
      // One of the same name in another folder is meant most often, then one beside it.
      .sort((a, b) => (q ? 0 : near(a.path) - near(b.path)))
      .map(({ path, ...f }) => ({ ...f, run: () => against(path).catch(fail) })),
});
registerLookup({
  id: "symbols",
  placeholder: "Find a function, a type or a heading",
  none: "Nothing here has a name like that.",
  leave,
  find: (q) => names(q),
});
registerLookup({
  id: "names",
  placeholder: "Find a function or a type in any file",
  none: "No name like that in the languages that are open here.",
  find: (q) => everywhere(q, 80, true),
});
registerLookup({ id: "line", placeholder: "Line, or line:column", none: "Type a line number.", leave, find: lines });

registerFinder({ id: "files", heading: "Files", order: 10, find: (q) => (desk.ws ? files(q, 5) : []) });
registerFinder({
  id: "names",
  heading: "In the code",
  order: 12,
  find: (q) => (desk.ws ? everywhere(q, 5, false) : []),
});
registerFinder({
  id: "find",
  heading: "Text",
  order: 90,
  find: (q) =>
    desk.ws && ide.known.size && !/^https?:/.test(q)
      ? [{ title: `Find “${q}” in all files`, icon: TextSearch, run: () => void run("find.open", q) }]
      : [],
});
registerPanel({
  id: "find",
  title: "Search",
  icon: Search,
  order: 40,
  load: () => import("./Find.svelte"),
  badge: () => find.out?.count || null,
});

const open = (id: string) => () => run("palette.open", "", id);
const text = () => !!ide.editor?.getModel() && !ide.tab?.shows;
command(
  {
    id: "go.file",
    title: "Go to a file",
    also: "quick open",
    group: "Go",
    keys: "Mod+P",
    when: () => !!desk.ws,
    run: open("files"),
  },
  {
    id: "file.compare",
    title: "Compare with another file",
    also: "diff two files",
    group: "File",
    when: () => !!ide.tab?.doc && !ide.tab.virtual,
    run: open("compare"),
  },
  {
    id: "go.symbol",
    title: "Go to a function or a type",
    also: "symbol",
    group: "Go",
    keys: "Mod+Shift+O",
    when: text,
    run: open("symbols"),
  },
  {
    id: "go.name",
    title: "Go to a name in any file",
    also: "workspace symbol class everywhere",
    group: "Go",
    keys: "Mod+T",
    when: () => !!desk.ws && !!ide.monaco,
    run: open("names"),
  },
  { id: "go.line", title: "Go to a line", group: "Go", keys: "Mod+G", when: text, run: open("line") },
  {
    id: "find.open",
    title: "Find in all files",
    group: "Find",
    keys: "Mod+Shift+F",
    when: () => !!desk.ws,
    run: (q?: unknown) => find.open(typeof q === "string" ? q : undefined),
  },
  {
    id: "find.replace",
    title: "Replace in all files",
    group: "Find",
    keys: "Mod+Shift+H",
    when: () => !!desk.ws,
    run: () => find.open(undefined, true),
  },
  {
    id: "find.next",
    title: "Next result",
    group: "Find",
    keys: "F4",
    when: () => !!find.out?.count,
    run: () => find.step(1),
  },
  {
    id: "find.prev",
    title: "Previous result",
    group: "Find",
    keys: "Shift+F4",
    when: () => !!find.out?.count,
    run: () => find.step(-1),
  },
);
