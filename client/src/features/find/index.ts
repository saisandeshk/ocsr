// Getting anywhere: files by a few letters of their name, symbols, lines, and text in every file.
import { FilePlus, Search, TextSearch } from "@lucide/svelte";
import { fuzzy, fuzzyPath } from "../../../../shared/fuzzy";
import { langOf, langSign } from "../../../../shared/syntax";
import { command, run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerFinder, registerLookup, registerPanel, type Found } from "../../core/registry";
import { ide } from "../../ide/ide.svelte";
import { create } from "../../ide/new";
import { symbols, type Sym } from "../../ide/symbols";
import { ago } from "../../ui/ago";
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
      .sort((a, b) => b.at - a.at)
      .slice(0, max);
    return [
      ...first.map((p) => file(p, undefined, "Opened lately", place)),
      ...rest.map((f) => ({
        ...file(f.path, undefined, first.length ? "Everything else" : "Files", place),
        ...(folder(f.path) ? {} : { note: ago(f.at) }),
      })),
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
const jump = (line: number, column = 1, focus = false) => {
  ide.reveal(line, column);
  if (focus) {
    view = null;
    ide.editor?.focus();
  }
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
    sign:
      (
        {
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
        } as Record<string, string>
      )[s.kind] ?? "·",
    peek: here
      ? () => {
          keep();
          jump(s.line, s.column);
        }
      : undefined,
    run: () => (here ? jump(s.line, s.column, true) : ide.open(path, { line: s.line, column: s.column })),
  });
  if (!q) return list.map((s) => row(s));
  return list
    .map((s) => ({ s, f: fuzzy(q, s.name) }))
    .filter((x) => x.f)
    .sort((a, b) => b.f!.score - a.f!.score || a.s.line - b.s.line)
    .slice(0, 80)
    .map((x) => row(x.s, x.f!.marks));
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
      peek: () => {
        keep();
        jump(line, column);
      },
      run: () => jump(line, column, true),
    },
  ];
}

registerLookup({
  id: "files",
  placeholder: "Find a file. Add :12 for a line, @ for what is in it",
  none: "No file has a name like that.",
  leave,
  find: (q) => {
    if (q.startsWith(":")) return lines(q);
    if (q.startsWith("@")) return names(q.slice(1).trim());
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
  id: "symbols",
  placeholder: "Find a function, a type or a heading",
  none: "Nothing here has a name like that.",
  leave,
  find: (q) => names(q),
});
registerLookup({ id: "line", placeholder: "Line, or line:column", none: "Type a line number.", leave, find: lines });

registerFinder({ id: "files", heading: "Files", order: 10, find: (q) => (desk.ws ? files(q, 5) : []) });
registerFinder({
  id: "find",
  heading: "Text",
  order: 90,
  find: (q) =>
    desk.ws && ide.known.size && !/^https?:/.test(q)
      ? [{ title: `Find “${q}” in all files`, icon: TextSearch, run: () => void run("find.open", q) }]
      : [],
});
// Fetched ahead: whoever presses the keys goes on typing at once.
const load = () => import("./Find.svelte");
setTimeout(() => void load().catch(() => {}), 1500);
registerPanel({ id: "find", title: "Search", icon: Search, order: 40, load, badge: () => find.out?.count || null });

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
    id: "go.symbol",
    title: "Go to a function or a type",
    also: "symbol",
    group: "Go",
    keys: "Mod+Shift+O",
    when: text,
    run: open("symbols"),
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
