// Writing: what Enter, Backspace and Tab do in lists and quotes, bold and its kind, and moving items about.
// Every command leaves Markdown that other programs read the same way, with numbered lists numbered.
import { insertNewlineKeepIndent } from "@codemirror/commands";
import { ensureSyntaxTree, syntaxTree } from "@codemirror/language";
import {
  ChangeSet,
  EditorSelection,
  type ChangeSpec,
  type EditorState,
  type Line,
  type SelectionRange,
} from "@codemirror/state";
import { EditorView, ViewPlugin, type Command, type ViewUpdate } from "@codemirror/view";
import type { SyntaxNode } from "@lezer/common";
import { GripVertical } from "@lucide/svelte";
import { draw } from "./icons";
import { leadOf } from "./live";

const up = (n: SyntaxNode | null, name: RegExp) => {
  while (n && !name.test(n.name)) n = n.parent;
  return n;
};
const at = (state: EditorState, pos: number, side: 1 | -1 = -1) => syntaxTree(state).resolveInner(pos, side);
const inCode = (state: EditorState, pos: number) =>
  !!up(at(state, pos), /^(FencedCode|BlockMath)$/) && !!up(at(state, pos, 1), /^(FencedCode|BlockMath)$/);
/** The columns before an item's words: 2 for "- ", 3 for "1. ". */
const width = (state: EditorState, item: SyntaxNode) =>
  /^(?:[-+*]|\d{1,9}[.)])\s?/.exec(state.sliceDoc(item.from, item.from + 12))?.[0].padEnd(2).length ?? 2;
const column = (state: EditorState, item: SyntaxNode) => item.from - state.doc.lineAt(item.from).from;
/** The lines an item covers, with everything inside it. */
const linesOf = (state: EditorState, item: SyntaxNode) => {
  let last = state.doc.lineAt(item.to);
  while (!last.text.trim() && last.number > 1) last = state.doc.line(last.number - 1);
  return { first: state.doc.lineAt(item.from), last };
};

/** Applies a change and numbers the lists around it again, as one step to undo. */
function settle(
  view: EditorView,
  changes: ChangeSpec,
  cursor?: (c: ChangeSet) => EditorSelection | SelectionRange,
  userEvent = "input",
) {
  const { state } = view;
  const first = state.changes(changes);
  const next = state.update({ changes: first }).state;
  const tree = ensureSyntaxTree(next, next.doc.length, 60) || syntaxTree(next);
  const fix: ChangeSpec[] = [];
  first.iterChangedRanges((_, __, from, to) =>
    tree.iterate({
      from: Math.max(0, from - 1),
      to: Math.min(next.doc.length, to + 1),
      enter(n) {
        if (n.name !== "OrderedList") return;
        let want = 0;
        for (const item of n.node.getChildren("ListItem")) {
          const m = /^\d+/.exec(next.sliceDoc(item.from, item.from + 10))![0];
          want = want ? want + 1 : Number(m);
          if (String(want) !== m && !fix.some((f: any) => f.from === item.from))
            fix.push({ from: item.from, to: item.from + m.length, insert: String(want) });
        }
      },
    }),
  );
  const second = ChangeSet.of(fix, next.doc.length);
  const all = first.compose(second);
  const sel = cursor?.(first);
  view.dispatch({
    changes: all,
    selection: sel ? (sel instanceof EditorSelection ? sel : EditorSelection.create([sel])).map(second, 1) : undefined,
    scrollIntoView: true,
    userEvent,
  });
  return true;
}
const blankBefore = (state: EditorState, line: Line) =>
  line.number === 1 || !/[^\s>]/.test(state.doc.line(line.number - 1).text);

export const enter: Command = (view) => {
  const { state } = view;
  const r = state.selection.main;
  if (state.selection.ranges.length > 1 || !r.empty) return false;
  const line = state.doc.lineAt(r.head);
  const code = up(at(state, r.head), /^(FencedCode|BlockMath)$/);
  // Enter after an opening fence or $$ makes the closing one.
  const open = /^((?:\s*>\s?)*\s*)(`{3,}|~{3,}|\$\$)([^`$]*)$/.exec(line.text);
  if (open && r.head === line.to) {
    const node = up(at(state, line.to), /^FencedCode$/);
    const lone =
      open[2] === "$$"
        ? !state
            .sliceDoc(line.to, line.to + 4000)
            .split(/\n\s*\n/)[0]
            .includes("$$") && !up(at(state, line.from, 1), /^BlockMath$/)
        : node && node.from >= line.from && node.getChildren("CodeMark").length < 2;
    if (lone && (open[2] !== "$$" || !open[3].trim()))
      return settle(view, { from: r.head, insert: `\n${open[1]}\n${open[1]}${open[2]}` }, () =>
        EditorSelection.cursor(r.head + 1 + open[1].length),
      );
  }
  if (code) return insertNewlineKeepIndent(view);
  const l = leadOf(state, line);
  if (!l || r.head < l.end) return false;
  const words = state.sliceDoc(l.end, line.to).trim();
  const before = line.text.slice(0, l.end - line.from);
  if (l.item) {
    const parent = up(l.item.parent!.parent, /^ListItem$/);
    if (!words && parent) return shift(view, -1);
    if (!words) {
      const quote = /^(?:\s*>\s?)*/.exec(before)![0];
      const gap = blankBefore(state, line) ? "" : quote.trimEnd() + "\n";
      return settle(view, { from: line.from, to: line.to, insert: gap + quote }, () =>
        EditorSelection.cursor(line.from + gap.length + quote.length),
      );
    }
    const sign = before.replace(/\[[xX]\]/, "[ ]").replace(/(\d+)(?=[.)])/, (n) => String(+n + 1));
    const pad = /\s*$/.exec(state.sliceDoc(l.end, r.head))![0].length;
    const after = /^\s*/.exec(state.sliceDoc(r.head, line.to))![0].length;
    return settle(view, { from: r.head - pad, to: r.head + after, insert: "\n" + sign }, () =>
      EditorSelection.cursor(r.head - pad + 1 + sign.length),
    );
  }
  if (!words && l.bars.length && !l.inside) {
    const prev = line.number > 1 ? state.doc.line(line.number - 1) : null;
    const from = prev && /^\s*>\s*$/.test(prev.text) ? prev.from : line.from;
    const gap = from > 0 ? "\n" : "";
    return settle(view, { from, to: line.to, insert: gap }, () => EditorSelection.cursor(from + gap.length));
  }
  return settle(view, { from: r.head, insert: "\n" + before }, () =>
    EditorSelection.cursor(r.head + 1 + before.length),
  );
};

export const backspace: Command = (view) => {
  const { state } = view;
  const r = state.selection.main;
  if (state.selection.ranges.length > 1 || !r.empty || inCode(state, r.head)) return false;
  const line = state.doc.lineAt(r.head);
  const l = leadOf(state, line);
  if (!l || r.head !== l.end || l.end === line.from) return false;
  const text = line.text.slice(0, l.end - line.from);
  const task = /\[[ xX]\]\s?$/.exec(text);
  if (task) return settle(view, { from: l.end - task[0].length, to: l.end }, undefined, "delete");
  if (l.item && up(l.item.parent!.parent, /^ListItem$/)) return shift(view, -1);
  // The sign goes, the words stay, apart from what is above them.
  const sign = l.item ? /(?:[-+*]|\d{1,9}[.)])\s*$/.exec(text) : /(?:>\s?|\s+)$/.exec(text);
  if (!sign) return false;
  const from = l.end - sign[0].length;
  const gap = blankBefore(state, line) ? "" : (l.item ? text.slice(0, -sign[0].length).trimEnd() : "") + "\n";
  return settle(
    view,
    [
      { from: line.from, insert: gap },
      { from, to: l.end },
    ],
    () => EditorSelection.cursor(from + gap.length),
    "delete",
  );
};
/** Delete at the end of a line takes the signs of the next line along. */
export const forward: Command = (view) => {
  const { state } = view;
  const r = state.selection.main;
  const line = state.doc.lineAt(r.head);
  if (!r.empty || r.head !== line.to || line.number === state.doc.lines || inCode(state, r.head)) return false;
  const l = leadOf(state, state.doc.line(line.number + 1));
  return (
    !!l &&
    l.end > line.to + 1 &&
    !!line.text.trim() &&
    settle(view, { from: line.to, to: l.end }, () => EditorSelection.cursor(line.to), "delete")
  );
};

/** The items the selection is on, without those inside another one that is selected too. */
function picked(state: EditorState) {
  const out: SyntaxNode[] = [];
  for (const r of state.selection.ranges)
    for (let n = state.doc.lineAt(r.from).number; n <= state.doc.lineAt(r.to).number; n++) {
      const i = leadOf(state, state.doc.line(n))?.inside;
      if (i && !out.some((o) => o.from <= i.from && o.to >= i.to)) out.push(i);
    }
  return out;
}
/** One level in or out, with everything the item holds. */
export function shift(view: EditorView, d: 1 | -1) {
  const { state } = view;
  const items = picked(state);
  const changes: ChangeSpec[] = [];
  if (!items.length) return false;
  const first = items[0];
  const before = first.prevSibling?.name === "ListItem" ? first.prevSibling : null;
  const parent = up(first.parent!.parent, /^ListItem$/);
  const by =
    d > 0
      ? before
        ? column(state, before) + width(state, before) - column(state, first)
        : 0
      : parent
        ? column(state, parent) - column(state, first)
        : 0;
  if (!by) return true;
  // The first of a new numbered list is 1.
  const digits =
    by > 0 && first.parent!.name === "OrderedList" && !/List$/.test(before!.lastChild?.name || "")
      ? /^\d+/.exec(state.sliceDoc(first.from, first.from + 10))
      : null;
  if (digits) changes.push({ from: first.from, to: first.from + digits[0].length, insert: "1" });
  for (const item of items) {
    const { first: a, last } = linesOf(state, item);
    const quote = /^(?:\s*>\s?)*/.exec(a.text)![0].length;
    for (let n = a.number; n <= last.number; n++) {
      const l = state.doc.line(n);
      if (!l.text.trim()) continue;
      const from = l.from + Math.min(quote, l.length);
      if (by > 0) changes.push({ from, insert: " ".repeat(by) });
      else changes.push({ from, to: from + Math.min(-by, /^\s*/.exec(state.sliceDoc(from, l.to))![0].length) });
    }
  }
  return settle(view, changes, (c) => state.selection.map(c, 1), "input.indent");
}

/** Puts an item before or after another one, at its level, with everything it holds. */
export function moveItem(view: EditorView, item: SyntaxNode, to: SyntaxNode, side: "before" | "after") {
  const { state } = view;
  const a = linesOf(state, item);
  const b = linesOf(state, to);
  if (to.from >= item.from && to.to <= item.to) return false;
  const by = column(state, to) - column(state, item);
  const text = state
    .sliceDoc(a.first.from, a.last.to)
    .split("\n")
    .map((l) => (by > 0 ? " ".repeat(by) + l : l.slice(Math.min(-by, /^\s*/.exec(l)![0].length))))
    .join("\n");
  const from = a.first.from > 0 && a.last.number === state.doc.lines ? a.first.from - 1 : a.first.from;
  const gone = { from, to: from === a.first.from ? Math.min(state.doc.length, a.last.to + 1) : a.last.to };
  const into =
    side === "before" ? { from: b.first.from, insert: text + "\n" } : { from: b.last.to, insert: "\n" + text };
  const head = state.selection.main.head;
  const held = head >= a.first.from && head <= a.last.to ? head - a.first.from : 0;
  return settle(
    view,
    [gone, into],
    (c) =>
      EditorSelection.cursor(
        Math.min(
          c.newLength,
          c.mapPos(into.from, -1) + (side === "after" ? 1 : 0) + Math.max(0, held + (held ? by : 0)),
        ),
      ),
    "move.item",
  );
}
export const moveBy =
  (d: 1 | -1): Command =>
  (view) => {
    const item = leadOf(view.state, view.state.doc.lineAt(view.state.selection.main.head))?.inside;
    if (!item) return false;
    const next = d > 0 ? item.nextSibling : item.prevSibling;
    if (next?.name === "ListItem") moveItem(view, item, next, d > 0 ? "after" : "before");
    return true;
  };

/** Bold, italic, code: on the selection or the word at the cursor, and off again. */
export function wrap(view: EditorView, sign: "**" | "*" | "`" | "~~") {
  const { state } = view;
  const name = { "**": "StrongEmphasis", "*": "Emphasis", "`": "InlineCode", "~~": "Strikethrough" }[sign];
  const n = sign.length;
  view.dispatch(
    state.changeByRange((r) => {
      const inside = up(at(state, r.from, 1), new RegExp(`^${name}$`)) || up(at(state, r.to), new RegExp(`^${name}$`));
      if (inside && inside.from <= r.from && inside.to >= r.to) {
        const c = state.changes([
          { from: inside.from, to: inside.from + n },
          { from: inside.to - n, to: inside.to },
        ]);
        return { changes: c, range: r.map(c) };
      }
      const word = r.empty ? state.wordAt(r.head) : null;
      const text = state.sliceDoc(r.from, r.to);
      const a = word?.from ?? r.from + /^\s*/.exec(text)![0].length;
      const b = word?.to ?? Math.max(a, r.to - /\s*$/.exec(text)![0].length);
      return {
        changes: [
          { from: a, insert: sign },
          { from: b, insert: sign },
        ],
        range: r.empty ? EditorSelection.cursor(r.head + n) : EditorSelection.range(a + n, b + n),
      };
    }),
    { userEvent: "input", scrollIntoView: true },
  );
  return true;
}
/** The selection becomes a link and the cursor waits where the address goes. */
export function link(view: EditorView, href = "") {
  const { state } = view;
  view.dispatch(
    state.changeByRange((r) => {
      const text = state.sliceDoc(r.from, r.to);
      const out = `[${text}](${href})`;
      return {
        changes: { from: r.from, to: r.to, insert: out },
        range: EditorSelection.cursor(r.from + out.length - (href ? 0 : 1)),
      };
    }),
    { userEvent: "input", scrollIntoView: true },
  );
  return true;
}
/** Checks an item, or makes the line one that can be checked. */
export function check(view: EditorView) {
  const { state } = view;
  const line = state.doc.lineAt(state.selection.main.head);
  const l = leadOf(state, line);
  const box = /\[([ xX])\]\s?$/.exec(state.sliceDoc(line.from, l?.end ?? line.from));
  if (box) {
    const from = l!.end - box[0].length + 1;
    return settle(view, { from, to: from + 1, insert: box[1] === " " ? "x" : " " });
  }
  return settle(view, { from: l?.end ?? line.from, insert: l?.item ? "[ ] " : "- [ ] " }, (c) =>
    state.selection.map(c, 1),
  );
}
/** A sign typed over selected words goes around them. */
export const around = EditorView.inputHandler.of((view, _, __, text) => {
  const close = { "*": "*", _: "_", "`": "`", "[": "]", "(": ")", '"': '"', "~": "~", $: "$" }[text];
  const { state } = view;
  if (!close || state.selection.ranges.some((r) => r.empty)) return false;
  view.dispatch(
    state.changeByRange((r) => ({
      changes: [
        { from: r.from, insert: text },
        { from: r.to, insert: close },
      ],
      range: EditorSelection.range(r.anchor + 1, r.head + 1),
    })),
    { userEvent: "input.type" },
  );
  return true;
});

/* ── Dragging an item by its handle ──────────────────────────────────────── */

export const handles = ViewPlugin.fromClass(
  class {
    private view: EditorView;
    private grip = document.createElement("div");
    private mark = document.createElement("div");
    private item: SyntaxNode | null = null;
    private drop: { to: SyntaxNode; side: "before" | "after" } | null = null;
    private dragging = false;
    private y = 0;
    private timer = 0;
    private over = (e: MouseEvent) => {
      if (!this.dragging && !e.buttons) this.show(e.clientY);
    };
    private leave = () => {
      if (!this.dragging) this.grip.hidden = true;
    };
    constructor(view: EditorView) {
      this.view = view;
      this.grip.className = "grip";
      this.grip.hidden = true;
      this.grip.innerHTML = draw(GripVertical, 13);
      this.mark.className = "drop";
      this.mark.hidden = true;
      view.scrollDOM.append(this.grip, this.mark);
      view.scrollDOM.addEventListener("mousemove", this.over);
      view.scrollDOM.addEventListener("mouseleave", this.leave);
      this.grip.addEventListener("pointerdown", (e) => {
        if (e.button || !this.item) return;
        e.preventDefault();
        e.stopPropagation();
        this.dragging = true;
        this.y = e.clientY;
        this.timer = window.setInterval(() => this.edge(), 16);
        this.grip.setPointerCapture(e.pointerId);
        view.dom.classList.add("dragging");
      });
      this.grip.addEventListener("pointermove", (e) => {
        if (this.dragging) this.aim((this.y = e.clientY));
      });
      this.grip.addEventListener("lostpointercapture", () => {
        const { item, drop } = this;
        this.end();
        if (item && drop) moveItem(view, item, drop.to, drop.side);
      });
      addEventListener("keydown", this.stop, true);
    }
    private end() {
      clearInterval(this.timer);
      this.dragging = false;
      this.item = this.drop = null;
      this.mark.hidden = this.grip.hidden = true;
      this.view.dom.classList.remove("dragging");
    }
    private stop = (e: KeyboardEvent) => {
      if (this.dragging && e.key === "Escape") {
        e.preventDefault();
        e.stopPropagation();
        this.end();
      }
    };
    /** Near the top or the bottom the notes scroll on while something is held there. */
    private edge() {
      const s = this.view.scrollDOM;
      const b = s.getBoundingClientRect();
      const by = this.y < b.top + 26 ? -7 : this.y > b.bottom - 26 ? 7 : 0;
      if (by) {
        s.scrollTop += by;
        this.aim(this.y);
      }
    }
    // What is held is a place in the text: when the text changes, it is let go.
    update(u: ViewUpdate) {
      if (u.docChanged && this.item) this.end();
    }
    private itemAt(y: number) {
      const v = this.view;
      const box = v.contentDOM.getBoundingClientRect();
      const pos = v.posAtCoords({ x: box.left + 80, y: Math.max(box.top + 1, Math.min(box.bottom - 1, y)) }, false);
      return { line: v.state.doc.lineAt(pos), lead: leadOf(v.state, v.state.doc.lineAt(pos)) };
    }
    /** Where a line is, inside the part that scrolls. */
    private rect(pos: number) {
      const s = this.view.scrollDOM;
      const r = s.getBoundingClientRect();
      const c = this.view.coordsAtPos(pos, 1);
      const pad = parseFloat(getComputedStyle(this.view.contentDOM).getPropertyValue("--pad")) || 0;
      return (
        c && {
          top: c.top - r.top + s.scrollTop,
          bottom: c.bottom - r.top + s.scrollTop,
          left: this.view.contentDOM.getBoundingClientRect().left - r.left + pad,
        }
      );
    }
    private show(y: number) {
      const { line, lead } = this.itemAt(y);
      if (!lead?.item || lead.bars.length) {
        this.grip.hidden = true;
        return;
      }
      const r = this.rect(line.from + lead.end - line.from);
      if (!r) return;
      this.item = lead.item;
      this.grip.hidden = false;
      this.grip.style.translate = `${r.left + lead.x - 24 * lead.signs.length - 19}px ${(r.top + r.bottom) / 2 - 10}px`;
    }
    private aim(y: number) {
      const { line, lead } = this.itemAt(y);
      const to = lead?.inside;
      const s = this.view.state;
      if (!to || !this.item || (to.from >= this.item.from && to.to <= this.item.to)) {
        this.drop = null;
        this.mark.hidden = true;
        return;
      }
      const { first, last } = linesOf(s, to);
      const a = this.rect(first.to);
      const b = this.rect(last.to);
      const top = this.view.scrollDOM.getBoundingClientRect().top - this.view.scrollDOM.scrollTop;
      if (!a || !b) return;
      const before = y - top < (a.top + a.bottom) / 2 && line.number === first.number;
      const x = leadOf(s, first)?.x ?? 24;
      this.drop = { to, side: before ? "before" : "after" };
      this.mark.hidden = false;
      this.mark.style.translate = `${a.left + x - 24}px ${(before ? a.top : b.bottom) - 1}px`;
      this.mark.style.width = `calc(100% - ${a.left + x + 24}px)`;
    }
    destroy() {
      clearInterval(this.timer);
      this.grip.remove();
      this.mark.remove();
      this.view.scrollDOM.removeEventListener("mousemove", this.over);
      this.view.scrollDOM.removeEventListener("mouseleave", this.leave);
      removeEventListener("keydown", this.stop, true);
    }
  },
);
