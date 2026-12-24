// The notes editor. There is one, and it moves between the drawer and the tab: so it opens at once, keeps its cursor,
// and a capture that arrives while it is hidden lands in the same text.
import {
  autocompletion,
  closeCompletion,
  completionKeymap,
  completionStatus,
  type CompletionContext,
  type CompletionResult,
} from "@codemirror/autocomplete";
import {
  addCursorAbove,
  addCursorBelow,
  defaultKeymap,
  history,
  historyKeymap,
  indentLess,
  indentMore,
  isolateHistory,
} from "@codemirror/commands";
import { indentUnit, syntaxTree } from "@codemirror/language";
import { closeSearchPanel, search, searchKeymap, selectNextOccurrence } from "@codemirror/search";
import { EditorSelection, EditorState, Prec, StateEffect, StateField, Transaction } from "@codemirror/state";
import {
  crosshairCursor,
  Decoration,
  drawSelection,
  dropCursor,
  EditorView,
  keymap,
  placeholder,
  rectangularSelection,
  tooltips,
  type DecorationSet,
} from "@codemirror/view";
import { blockOf, referenceOf, type Capture, type NoteLink } from "../../../../shared/notes";
import { api, enc } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { dismiss, fail, toast } from "../../core/toast.svelte";
import { finder } from "./find";
import { svg } from "./icons";
import { around, backspace, check, enter, forward, handles, link, moveBy, shift, wrap } from "./lists";
import { live, redraw, showFrom } from "./live";
import { language } from "./markdown";
import { notes } from "./notes.svelte";
import { Pad } from "./pad";
import { visit } from "./place";
import { nextCell, tableEnter } from "./tables";

/* ── Things that move with the text ──────────────────────────────────────── */

/** The last capture, so that it can be taken back or added to after more was written; and what lights up for a moment. */
const setLast = StateEffect.define<{ from: number; to: number } | null>();
const setLight = StateEffect.define<{ from: number; to: number } | null>();
const last = StateField.define<{ from: number; to: number } | null>({
  create: () => null,
  update(v, tr) {
    if (v && tr.docChanged) v = { from: tr.changes.mapPos(v.from, 1), to: tr.changes.mapPos(v.to, -1) };
    for (const e of tr.effects) if (e.is(setLast)) v = e.value;
    return v && v.to > v.from ? v : null;
  },
});
const light = StateField.define<DecorationSet>({
  create: () => Decoration.none,
  update(v, tr) {
    v = v.map(tr.changes);
    for (const e of tr.effects)
      if (e.is(setLight)) {
        const out = [];
        if (e.value)
          for (let p = e.value.from; p <= e.value.to;) {
            const l = tr.state.doc.lineAt(p);
            out.push(Decoration.line({ class: "lit" }).range(l.from));
            p = l.to + 1;
          }
        v = Decoration.set(out);
      }
    return v;
  },
  provide: (f) => EditorView.decorations.from(f),
});
function shine(from: number, to: number) {
  view.dispatch({
    effects: [setLight.of({ from, to }), EditorView.scrollIntoView(from, { y: "nearest", yMargin: 40 })],
  });
  setTimeout(() => view.dispatch({ effects: setLight.of(null) }), 1600);
}

/* ── Pasting ─────────────────────────────────────────────────────────────── */

const address = /^(https?:\/\/|www\.)[^\s<>]+$/i;
async function keepPicture(ws: string, f: Blob, name: string) {
  const r = await fetch(`/api/workspaces/${ws}/upload/${enc(name)}`, { method: "POST", body: f }).catch(() => null);
  if (!r?.ok)
    throw new Error(
      "The picture could not be saved. It is still in the clipboard: paste it again when your machine answers.",
    );
}
const nameFor = (f: Blob, n = 0) => {
  const d = new Date();
  const two = (x: number) => String(x).padStart(2, "0");
  const kind = f.type.split("/")[1]?.replace("jpeg", "jpg").replace(/\+.*/, "") || "png";
  return `notes/${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}-${two(d.getHours())}${two(d.getMinutes())}${two(d.getSeconds())}${n ? "-" + n : ""}.${kind}`;
};
/** Pictures show at once and are sent behind them. One that cannot be sent is taken out again. */
function addPictures(files: File[], pos: number) {
  const pad = current!;
  const ws = pad.ws;
  let at = pos;
  files.forEach((f, i) => {
    const name = nameFor(f, i);
    const text = `![](${name})`;
    const line = view.state.doc.lineAt(at);
    const pre = line.text.slice(0, at - line.from).trim() ? "\n\n" : "";
    showFrom(name, f);
    view.dispatch({
      changes: { from: at, insert: pre + text + "\n" },
      selection: { anchor: at + pre.length + text.length + 1 },
      scrollIntoView: true,
      userEvent: "input.paste",
    });
    at += pre.length + text.length + 1;
    keepPicture(ws, f, name).then(
      () => {
        const img = new Image();
        img.onload = img.onerror = () => {
          showFrom(name);
          if (current === pad) view.dispatch({ effects: redraw.of(null) });
        };
        img.src = `/api/workspaces/${ws}/file/${name}?raw=1`;
      },
      (e) => {
        const k = pad.text.indexOf(text);
        showFrom(name);
        if (k >= 0) pad.apply({ changes: { from: k, to: k + text.length } });
        fail(e);
      },
    );
  });
}
const pasting = EditorView.domEventHandlers({
  paste(e, v) {
    const files = [...(e.clipboardData?.files || [])].filter((f) => f.type.startsWith("image/"));
    const text = e.clipboardData?.getData("text/plain").trim() || "";
    if (files.length && !text) {
      e.preventDefault();
      addPictures(files, v.state.selection.main.to);
      return true;
    }
    if (
      address.test(text) &&
      v.state.selection.ranges.every((r) => !r.empty && !address.test(v.state.sliceDoc(r.from, r.to)))
    ) {
      e.preventDefault();
      return link(
        v,
        (text.startsWith("www.") ? "https://" + text : text).replace(/[()]/g, (c) => (c === "(" ? "%28" : "%29")),
      );
    }
    return false;
  },
  drop(e, v) {
    const files = [...(e.dataTransfer?.files || [])].filter((f) => f.type.startsWith("image/"));
    if (!files.length) return false;
    e.preventDefault();
    const pos = v.posAtCoords({ x: e.clientX, y: e.clientY }) ?? v.state.doc.length;
    addPictures(files, v.state.doc.lineAt(pos).to);
    return true;
  },
});

/* ── [[ links ────────────────────────────────────────────────────────────── */

async function complete(c: CompletionContext): Promise<CompletionResult | null> {
  const m = c.matchBefore(/\[\[[^\]\n[]*$/);
  if (!m) return null;
  const q = m.text.slice(2);
  const wait = new AbortController();
  c.addEventListener("abort", () => wait.abort());
  if (q) await new Promise((r) => setTimeout(r, 60));
  if (c.aborted) return null;
  const list = await api
    .get<NoteLink[]>(`/notes/links?workspace=${desk.ws?.id || ""}&q=${encodeURIComponent(q)}`, { signal: wait.signal })
    .catch(() => [] as NoteLink[]);
  return {
    from: m.from,
    filter: false,
    options: list.map((l) => ({
      label: l.title,
      detail: l.note,
      type: l.kind,
      link: l,
      apply: (v: EditorView, _: unknown, from: number, to: number) => {
        const end = v.state.sliceDoc(to, to + 2) === "]]" ? to + 2 : to;
        const insert = `[${l.title.replace(/[\\[\]]/g, "\\$&")}](${l.href})`;
        v.dispatch({
          changes: { from, to: end, insert },
          selection: { anchor: from + insert.length },
          userEvent: "input.complete",
        });
      },
    })),
  };
}

/* ── The editor ──────────────────────────────────────────────────────────── */

/** One thing at a time: the list of links, the find panel, the selection, then the notes. */
const escape = (v: EditorView) => {
  if (completionStatus(v.state) === "active") return closeCompletion(v);
  if (closeSearchPanel(v)) return true;
  if (v.state.selection.ranges.length > 1 || !v.state.selection.main.empty) {
    v.dispatch({ selection: { anchor: v.state.selection.main.head } });
    return true;
  }
  notes.leave();
  return true;
};
/** Up and down go into a table or a formula instead of over it. */
const step = (d: 1 | -1) => (v: EditorView) => {
  const r = v.state.selection.main;
  if (!r.empty) return false;
  const from = v.state.doc.lineAt(r.head).number;
  const to = v.state.doc.lineAt(v.moveVertically(r, d > 0).head).number;
  if ((to - from) * d < 1) return false;
  for (let n = syntaxTree(v.state).topNode.firstChild; n; n = n.nextSibling)
    if (n.name === "Table" || n.name === "BlockMath") {
      const a = v.state.doc.lineAt(n.from);
      const b = v.state.doc.lineAt(n.to);
      if (d > 0 ? a.number > from && a.number <= to : b.number < from && b.number >= to) {
        v.dispatch({
          selection: { anchor: d > 0 ? a.from + (n.name === "Table" ? 2 : 0) : b.from + (n.name === "Table" ? 2 : 0) },
          scrollIntoView: true,
        });
        return true;
      }
    }
  return false;
};
const inCode = (s: EditorState) => {
  for (let n = syntaxTree(s).resolveInner(s.selection.main.head, -1), k = 0; n && k < 8; n = n.parent!, k++)
    if (n.name === "FencedCode" || n.name === "BlockMath") return true;
  return false;
};
const tab = (d: 1 | -1) => (v: EditorView) =>
  nextCell(d)(v) || (inCode(v.state) ? (d > 0 ? indentMore : indentLess)(v) : shift(v, d)) || true;

const extensions = [
  language,
  live({
    workspace: () => current?.ws || "",
    visit: (href, quote) => void visit(href, { quote, title: titleOf(href) }),
  }),
  last,
  light,
  handles,
  around,
  pasting,
  history(),
  drawSelection(),
  dropCursor(),
  rectangularSelection(),
  crosshairCursor({ key: "Alt" }),
  EditorState.allowMultipleSelections.of(true),
  EditorView.clickAddsSelectionRange.of((e) => e.altKey),
  EditorView.lineWrapping,
  EditorView.scrollMargins.of(() => ({ top: 20, bottom: 28 })),
  EditorState.tabSize.of(4),
  indentUnit.of("  "),
  EditorView.editorAttributes.of({ class: "notes-editor" }),
  EditorView.contentAttributes.of({ "aria-label": "Notes", spellcheck: "true", autocapitalize: "sentences" }),
  placeholder("Write, or select something you are reading and add it here."),
  search({ top: true, createPanel: finder }),
  tooltips({ position: "fixed", parent: document.body }),
  autocompletion({
    override: [complete],
    defaultKeymap: false,
    icons: false,
    tooltipClass: () => "note-links",
    addToOptions: [
      {
        position: 10,
        render: (c: any) => {
          const e = document.createElement("i");
          e.innerHTML = svg(c.type);
          if (c.link?.path) e.dataset.path = c.link.path;
          return e;
        },
      },
    ],
  }),
  EditorView.updateListener.of((u) => {
    if (!current?.screen) return;
    current.state = u.state;
    if (u.docChanged) current.changed();
  }),
  Prec.high(
    keymap.of([
      { key: "Escape", run: escape },
      ...completionKeymap.filter((k) => k.key !== "Escape"),
      { key: "Enter", run: (v) => tableEnter(v) || enter(v) },
      { key: "Backspace", run: backspace },
      { key: "Delete", run: forward },
      { key: "Tab", run: tab(1), shift: tab(-1) },
      { key: "Alt-ArrowUp", run: moveBy(-1) },
      { key: "Alt-ArrowDown", run: moveBy(1) },
      { key: "ArrowDown", run: step(1) },
      { key: "ArrowUp", run: step(-1) },
      { key: "Mod-Alt-ArrowUp", run: addCursorAbove },
      { key: "Mod-Alt-ArrowDown", run: addCursorBelow },
      { key: "Mod-d", run: selectNextOccurrence, preventDefault: true },
    ]),
  ),
  keymap.of([...searchKeymap, ...historyKeymap, ...defaultKeymap]),
];
const blank = EditorState.create({ extensions });
export const view = new EditorView({ state: blank });

// Where the editor is: a place in the page that asked for it. It keeps its scroll when it moves.
const waiting: (() => void)[] = [];
export function seat(host: HTMLElement) {
  if (view.dom.parentElement !== host) {
    const place = view.scrollSnapshot();
    host.append(view.dom);
    view.dispatch({ effects: place });
  }
  view.requestMeasure();
  waiting.splice(0).forEach((f) => f());
}
/** Resolves when the editor can be seen, so that it can take the cursor. */
export const visible = () =>
  view.dom.checkVisibility() ? Promise.resolve() : new Promise<void>((done) => waiting.push(done));

/* ── Workspaces ──────────────────────────────────────────────────────────── */

const pads = new Map<string, Pad>();
let current: Pad | null = null;
/** Puts a workspace's notes on the screen. What the last one still has to save, it saves behind this. */
export async function open(ws: string) {
  if (current?.ws === ws) return;
  if (current) {
    const old = current;
    old.state = view.state;
    old.screen = null;
    void old.save().then(() => {
      if (!old.dirty && current !== old) pads.delete(old.ws);
    });
  }
  let pad = pads.get(ws);
  if (!pad) {
    pad = new Pad(ws, blank, (t) => {
      if (current === pad) notes.trouble = t;
    });
    pads.set(ws, pad);
  }
  current = pad;
  notes.trouble = "";
  pad.screen = (t) => view.dispatch({ ...t, annotations: Transaction.addToHistory.of(false) });
  view.setState(pad.state);
  await pad.sync();
  if (current === pad && !view.hasFocus && pad.state.selection.main.head === 0)
    view.dispatch({
      selection: { anchor: view.state.doc.length },
      effects: EditorView.scrollIntoView(view.state.doc.length, { y: "end", yMargin: 24 }),
    });
}
export const sync = (ws?: string) => {
  for (const p of pads.values()) if (!ws || p.ws === ws) void p.sync();
};
export const save = () => Promise.all([...pads.values()].map((p) => p.save()));
export const keep = () => pads.forEach((p) => p.keep(true));
export const text = () => current?.text ?? "";

/** Shows a line of the notes and puts the cursor there. */
export async function openAt(line: number) {
  await current?.sync();
  const l = view.state.doc.line(Math.max(1, Math.min(line, view.state.doc.lines)));
  view.dispatch({
    selection: { anchor: l.to },
    effects: EditorView.scrollIntoView(l.from, { y: "start", yMargin: 24 }),
  });
  shine(l.from, l.to);
  view.focus();
}

/* ── Commands ────────────────────────────────────────────────────────────── */

export const act = {
  bold: () => wrap(view, "**"),
  italic: () => wrap(view, "*"),
  code: () => wrap(view, "`"),
  strike: () => wrap(view, "~~"),
  link: () => link(view),
  check: () => check(view),
};
function linkAt(pos: number) {
  for (let n = syntaxTree(view.state).resolveInner(pos, -1), k = 0; n && k < 6; n = n.parent!, k++) {
    const url = n.name === "Link" ? n.getChild("URL") : n.name === "URL" ? n : null;
    if (url) return view.state.sliceDoc(url.from, url.to);
  }
  return referenceOf(view.state.doc.lineAt(pos).text)?.href;
}
export const follow = () => {
  const pos = view.state.selection.main.head;
  const href = linkAt(pos) || linkAt(Math.min(view.state.doc.length, pos + 1));
  if (href) void visit(href, { title: titleOf(href) });
};
/** What a link is called in the notes: a good name for the tab it opens. */
function titleOf(href: string) {
  const at = text().indexOf(`](${href})`);
  const line = at < 0 ? "" : view.state.doc.lineAt(at).text;
  const m = /\[((?:\\.|[^\]\\])+)\]$/.exec(line.slice(0, line.indexOf(`](${href})`) + 1));
  return m?.[1].replace(/\\([\\[\]])/g, "$1").replace(/^(?:▸ )?(?:(?:\d+:)?\d?\d:\d\d|p\. \S+) · /, "");
}

/* ── Captures ────────────────────────────────────────────────────────────── */

let shown = 0;
let lately = { text: "", at: 0 };
export async function capture(c: Capture) {
  if (!desk.ws) {
    toast("Notes belong to a workspace. Open one first.", { kind: "bad" });
    return;
  }
  await open(desk.ws.id);
  const pad = current!;
  if (c.image?.startsWith("data:") || c.image?.startsWith("blob:")) {
    const b = await (await fetch(c.image)).blob();
    const name = nameFor(b);
    await keepPicture(pad.ws, b, name);
    c = { ...c, image: name };
  }
  const block = blockOf(c);
  if (lately.text === block && Date.now() - lately.at < 1500) return;
  lately = { text: block, at: Date.now() };
  // At the end; or, when the notes are open, after what the cursor is in.
  const s = view.state;
  const doc = s.doc;
  const here = notes.showing;
  let line = doc.lineAt(here ? s.selection.main.head : doc.length);
  if (here && line.text.trim()) {
    let n = syntaxTree(s).resolve(line.from + /^\s*/.exec(line.text)![0].length, 1);
    while (n.parent?.parent) n = n.parent;
    if (n.parent) line = doc.lineAt(Math.max(line.to, n.to));
    while (line.number < doc.lines && line.text.trim() && doc.line(line.number + 1).text.trim())
      line = doc.line(line.number + 1);
  }
  const before = doc.sliceString(0, line.to);
  const from = line.text.trim() ? line.to : line.from;
  const gap = !before.trim()
    ? ""
    : line.text.trim()
      ? "\n\n"
      : line.number > 1 && doc.line(line.number - 1).text.trim()
        ? "\n"
        : "";
  const rest = doc.sliceString(line.to);
  const tail = rest.trim() ? (/^\n\s*\n/.test(rest) ? "\n" : /^\n/.test(rest) ? "\n" : "\n\n") : "\n\n";
  const start = from + gap.length;
  const end = start + block.length;
  view.dispatch({
    changes: { from, to: line.to, insert: gap + block + tail },
    selection: EditorSelection.cursor(end + (rest.trim() ? 1 : 2)),
    effects: setLast.of({ from: start, to: end }),
    annotations: isolateHistory.of("full"),
    userEvent: "input.capture",
  });
  void pad.save();
  if (here) shine(start, end);
  dismiss(shown);
  shown = toast("Added to notes", {
    ms: 10_000,
    action: {
      label: "Undo",
      run: () => {
        const v = view.state.field(last);
        if (current === pad && v) {
          const to = /^\n{0,2}/.exec(view.state.sliceDoc(v.to, v.to + 2))![0].length;
          view.dispatch({ changes: { from: v.from, to: v.to + to }, effects: setLast.of(null), userEvent: "delete" });
          void pad.save();
        }
      },
    },
    field: view.hasFocus
      ? undefined
      : {
          placeholder: "Add a thought…",
          keys: "Alt+Enter",
          save: (t) => {
            const v = current === pad ? view.state.field(last) : null;
            if (v) {
              view.dispatch({
                changes: { from: v.to, insert: "\n\n" + t },
                effects: setLast.of({ from: v.from, to: v.to + 2 + t.length }),
                userEvent: "input",
              });
              void pad.save();
              if (notes.showing) shine(v.to, v.to + 2 + t.length);
            }
          },
        },
  });
}
