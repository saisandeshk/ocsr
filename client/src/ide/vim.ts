// Vim, for those whose hands know it. monaco-vim does the modes and motions; this adds what a Vim user expects around
// them: files and windows by command, code navigation, comments, folds, the system clipboard and a leader key (Space).
import type * as M from "monaco-editor/editor/editor.api.js";
import { initVimMode, StatusBar, VimMode } from "monaco-vim";
import { claims, run } from "../core/commands.svelte";
import { prefs, setPref } from "../core/prefs.svelte";
import { fail, toast } from "../core/toast.svelte";
import { ide, type Group } from "./ide.svelte";

const Vim = (VimMode as any).Vim;
const act =
  (id: string, ...args: unknown[]) =>
  () =>
    void run(id, ...args);
const editor = (id: string) => () => void ide.editor?.getAction(id)?.run();
const ex = (name: string, short: string, f: (arg: string, p: any) => unknown) =>
  Vim.defineEx(name, short, (_: any, p: any) => void Promise.resolve(f((p.argString || "").trim(), p)).catch(fail));
const map = (keys: string, name: string, f: () => void, contexts = ["normal"]) => {
  Vim.defineAction(name, f);
  for (const context of contexts) Vim.mapCommand(keys, "action", name, {}, { context });
};

ex("write", "w", () => ide.save());
ex("quit", "q", (_, p) => close(p));
ex("wq", "wq", async (_, p) => {
  await ide.save();
  await close(p);
});
ex("xit", "x", async (_, p) => {
  await ide.save();
  await close(p);
});
ex("wall", "wa", () => ide.saveAll());
ex("qall", "qa", () => ide.groups.forEach((g) => ide.closeMany(g, () => true)));
ex("wqall", "wqa", async () => {
  await ide.saveAll();
  ide.groups.forEach((g) => ide.closeMany(g, () => true));
});
ex("edit", "e", (path) => (!path ? run("go.file") : ide.known.has(path) ? ide.open(path) : ide.write({ [path]: "" })));
ex("split", "sp", (path) => side(path, true));
ex("vsplit", "vs", (path) => side(path, false));
ex("only", "on", () => {
  for (const g of ide.groups) if (g !== ide.group) ide.closeMany(g, () => true);
});
ex("bnext", "bn", act("ide.next"));
ex("bprevious", "bp", act("ide.prev"));
ex("bdelete", "bd", (_, p) => close(p));
ex("ls", "ls", act("go.file"));
ex("make", "mak", act("run.start"));
ex("history", "his", act("history.open"));
const close = (_?: unknown) => (ide.active ? ide.close(ide.active, ide.group) : undefined);
async function side(path: string, down: boolean) {
  if (ide.active) ide.carry(ide.group, ide.active, { copy: true, down });
  if (path) await ide.open(path, { group: ide.group });
}
const other = () => {
  const g = ide.groups.find((x) => x !== ide.group);
  if (g) {
    ide.focus(g);
    g.editor?.focus();
  }
};
Vim.defineOption("relativenumber", false, "boolean", ["rnu"], (v?: boolean) => {
  if (v !== undefined) setPref("relative", v);
  return prefs.relative;
});
Vim.defineOption("wrap", false, "boolean", [], (v?: boolean) => {
  if (v !== undefined) setPref("wrap", v);
  return prefs.wrap;
});

map("gd", "ocsr:definition", editor("editor.action.revealDefinition"));
map("gD", "ocsr:declaration", editor("editor.action.revealDeclaration"));
map("gy", "ocsr:type", editor("editor.action.goToTypeDefinition"));
map("gr", "ocsr:uses", editor("editor.action.goToReferences"));
// A moment later: the editor takes a hover away on any key, this one included.
map("K", "ocsr:hover", () => void setTimeout(editor("editor.action.showHover")));
map("gt", "ocsr:next", act("ide.next"));
map("gT", "ocsr:prev", act("ide.prev"));
map("]d", "ocsr:problem", editor("editor.action.marker.next"));
map("[d", "ocsr:problem-back", editor("editor.action.marker.prev"));
map("<C-o>", "ocsr:back", () => void ide.travel(-1));
map("<C-i>", "ocsr:forward", () => void ide.travel(1));
map("za", "ocsr:fold", editor("editor.toggleFold"));
map("zc", "ocsr:shut", editor("editor.fold"));
map("zo", "ocsr:unfold", editor("editor.unfold"));
map("zM", "ocsr:shut-all", editor("editor.foldAll"));
map("zR", "ocsr:unfold-all", editor("editor.unfoldAll"));
Vim.unmap("<C-w>", "normal");
for (const [k, f] of [
  ["w", other],
  ["h", other],
  ["l", other],
  ["j", other],
  ["k", other],
  ["v", () => void side("", false)],
  ["s", () => void side("", true)],
  ["q", () => void close()],
  ["c", () => void close()],
] as const) {
  map(`<C-w>${k}`, "ocsr:window-" + k, f);
  map(`<C-w><C-${k}>`, "ocsr:window-ctrl-" + k, f);
}
// gc is an operator, so gcc, gcap and gc on a selection all follow from it.
Vim.defineOperator("ocsr:comment", (cm: any, _args: any, ranges: any[]) => {
  const e: M.editor.ICodeEditor = cm.editor;
  const from = Math.min(...ranges.flatMap((r) => [r.anchor.line, r.head.line])) + 1;
  const last = Math.max(...ranges.flatMap((r) => [r.anchor.line, r.head.line])) + 1;
  const tail = ranges.find((r) => Math.max(r.anchor.line, r.head.line) + 1 === last);
  const end =
    last > from && tail && (tail.anchor.line > tail.head.line ? tail.anchor.ch : tail.head.ch) === 0 ? last - 1 : last;
  const at = e.getPosition()!;
  e.setSelection({
    startLineNumber: from,
    startColumn: 1,
    endLineNumber: end,
    endColumn: e.getModel()!.getLineMaxColumn(end),
  });
  void e
    .getAction("editor.action.commentLine")
    ?.run()
    .then(() => e.setPosition({ lineNumber: from, column: Math.min(at.column, e.getModel()!.getLineMaxColumn(from)) }));
});
Vim.mapCommand("gc", "operator", "ocsr:comment", {}, {});
Vim.unmap("<Space>");
const leader: [string, string, () => void][] = [
  ["f", "files", act("go.file")],
  ["s", "symbols", act("go.symbol")],
  ["/", "search", act("find.open")],
  ["e", "tree", act("ide.files")],
  ["w", "write", () => void ide.save()],
  ["q", "quit", () => void close()],
  ["r", "rename", editor("editor.action.rename")],
  ["a", "action", editor("editor.action.quickFix")],
  ["=", "format", editor("editor.action.formatDocument")],
  ["h", "history", act("history.open")],
  ["<Space>", "palette", act("palette.open")],
];
for (const [k, name, f] of leader) map("<Space>" + k, "ocsr:leader-" + name, f, ["normal", "visual"]);

// "+ and "* are the clipboard of the laptop. Vim asks for a register at once, the browser answers later: so it is read
// ahead, when " is typed and when the window comes back.
let board = "";
const read = () =>
  void navigator.clipboard?.readText().then(
    (t) => (board = t),
    () => {},
  );
class Clipboard {
  linewise = false;
  blockwise = false;
  insertModeChanges = [];
  searchQueries = [];
  get keyBuffer() {
    return [board];
  }
  setText(t: string, line?: boolean, block?: boolean) {
    board = t || "";
    this.linewise = !!line;
    this.blockwise = !!block;
    void navigator.clipboard
      ?.writeText(board)
      .catch(() => toast("The browser did not allow copying.", { kind: "bad" }));
  }
  pushText(t: string, line?: boolean) {
    this.setText(board + t, line);
  }
  pushInsertModeChanges() {}
  pushSearchQuery() {}
  clear() {
    board = "";
  }
  toString() {
    this.linewise = board.endsWith("\n");
    return board;
  }
}
for (const r of ["+", "*"]) Vim.defineRegister(r, new Clipboard());

// Ctrl keys that belong to Vim while its editor has the focus. Everything else stays with the app.
const normal = new Set("ABCDEFIORUVWXY[".split("").map((k) => "Mod+" + k));
const insert = new Set(["Mod+W", "Mod+U", "Mod+R", "Mod+[", "Mod+O", "Mod+H"]);
const modes = new WeakMap<Element, any>();
claims.add((c, e) => {
  const root = (e.target as HTMLElement).closest?.(".monaco-editor")?.parentElement;
  const cm = root && modes.get(root);
  if (!cm || !prefs.vim || !(e.target as HTMLElement).matches(".inputarea, .native-edit-context") || e.metaKey)
    return false;
  return (cm.state.vim?.insertMode ? insert : normal).has(c);
});

class Line extends (StatusBar as any) {
  setMode(m: { mode: string; subMode?: string }) {
    (this as any).modeInfoNode.className = "mode";
    (this as any).setText(
      m.mode === "visual"
        ? m.subMode === "linewise"
          ? "VISUAL LINE"
          : m.subMode === "blockwise"
            ? "VISUAL BLOCK"
            : "VISUAL"
        : m.mode.toUpperCase(),
    );
  }
  // Without the note behind the search prompt about which regular expressions it takes.
  setSec(what: unknown, ...rest: unknown[]) {
    if (what instanceof DocumentFragment) while (what.childNodes.length > 1) what.lastChild!.remove();
    return super.setSec(what, ...rest);
  }
  // What was begun and waits for more. Escape ends it, and would stand there until the next command.
  setKeyBuffer(keys: string) {
    super.setKeyBuffer(keys.replaceAll("<Esc>", ""));
  }
}
/** Turns Vim on in an editor. Returns how to turn it off. */
export function attach(ed: M.editor.IStandaloneCodeEditor, group: Group) {
  const node = document.createElement("span");
  node.className = "vimline";
  const cm = (initVimMode as any)(ed, node, Line);
  node.querySelector("span")!.className = "mode";
  node.querySelector("span")!.textContent = "NORMAL";
  group.vim = node;
  const root = ed.getContainerDomNode();
  modes.set(root, cm);
  read();
  const quote = ed.onKeyDown((e) => {
    if (e.browserEvent.key === '"') read();
  });
  addEventListener("focus", read);
  return () => {
    quote.dispose();
    removeEventListener("focus", read);
    modes.delete(root);
    cm.dispose();
    if (group.vim === node) group.vim = null;
    ed.updateOptions({ cursorStyle: "line", cursorBlinking: "smooth" });
  };
}
