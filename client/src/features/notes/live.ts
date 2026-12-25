// Live rendering. The text stays plain Markdown; this decides what is drawn in its place.
//
// What gives a line its shape (the bullet, the bar of a quote) is always drawn, and the cursor steps over it.
// What decorates words (stars, brackets, an address) shows only while the cursor touches that element.
// Tables and formulas open as a whole when the cursor enters them.
import { syntaxTree } from "@codemirror/language";
import { EditorSelection, EditorState, Prec, StateEffect, StateField, type Line, type Range } from "@codemirror/state";
import { Decoration, EditorView, ViewPlugin, WidgetType, type DecorationSet, type ViewUpdate } from "@codemirror/view";
import type { SyntaxNode } from "@lezer/common";
import { Check, Copy } from "@lucide/svelte";
import { langName, langOf } from "../../../../shared/syntax";
import { placeOf, referenceOf } from "../../../../shared/notes";
import { colors, langNamed, onColor } from "./color";
import { draw, svg } from "./icons";
import { chip, html, imageAt } from "./markdown";
import { onMath, tex } from "./math";
import { cellsOf } from "./tables";

/** Room one level of list or quote takes, in pixels. */
const ITEM = 24;
const QUOTE = 18;
export type Live = { workspace: () => string; visit: (href: string, quote?: string) => void };

/* ── Where the cursor is ─────────────────────────────────────────────────── */

const setFocus = StateEffect.define<boolean>();
/** Something outside the text changed what it looks like: a font of formulas arrived, a picture was saved. */
export const redraw = StateEffect.define<null>();
const focus = StateField.define<boolean>({
  create: () => false,
  update: (v, tr) => tr.effects.reduce((x, e) => (e.is(setFocus) ? e.value : x), v),
});
const touched = (s: EditorState, from: number, to: number) =>
  s.field(focus) && s.selection.ranges.some((r) => r.from <= to && r.to >= from);

/* ── The start of a line ─────────────────────────────────────────────────── */

type Sign = { kind: "dot" | "number" | "task"; text: string; on?: boolean };
/** The signs a line starts with. `end` is where its words start, `x` how far in they are, `item` the list item that starts here. */
export type Lead = {
  end: number;
  x: number;
  bars: number[];
  signs: Sign[];
  item: SyntaxNode | null;
  inside: SyntaxNode | null;
};
const marker = /^(\s*)([-+*]|\d{1,9}[.)])(?:[ \t]+|$)(\[[ xX]\](?:[ \t]|$))?/;
export function leadOf(state: EditorState, line: Line): Lead | null {
  const boxes: SyntaxNode[] = [];
  syntaxTree(state).iterate({
    from: line.from,
    to: line.to,
    enter: (n) => {
      if (n.from > line.to || (n.to <= line.from && n.from !== line.from)) return false;
      if (n.name === "Blockquote" || n.name === "ListItem") boxes.push(n.node);
      return /^(Document|Blockquote|BulletList|OrderedList|ListItem)$/.test(n.name);
    },
  });
  if (!boxes.length) return null;
  let at = 0;
  const l: Lead = { end: 0, x: 0, bars: [], signs: [], item: null, inside: null };
  for (const b of boxes) {
    const rest = line.text.slice(at);
    if (b.name === "Blockquote") {
      l.bars.push(l.x);
      l.x += QUOTE;
      at += /^\s{0,3}> ?/.exec(rest)?.[0].length ?? 0;
      continue;
    }
    l.x += ITEM;
    l.inside = b;
    if (b.from >= line.from) {
      const m = marker.exec(rest);
      if (!m) break;
      at += m[0].length;
      l.item = b;
      l.signs.push(
        m[3]
          ? { kind: "task", text: "", on: m[3][1] !== " " }
          : /\d/.test(m[2])
            ? { kind: "number", text: m[2] }
            : { kind: "dot", text: "" },
      );
    } else
      at += Math.min(
        /^\s*/.exec(rest)![0].length,
        marker.exec(state.doc.sliceString(b.from, b.from + 40))?.[0].replace(/\[.\].?$/, "").length ?? 2,
      );
  }
  l.end = line.from + at;
  return l;
}

/* ── What is drawn ───────────────────────────────────────────────────────── */

/** `key` says what it shows: the same key keeps what is on the screen. Positions are asked for when something happens. */
class Drawn extends WidgetType {
  private key: string;
  private make: (view: EditorView) => HTMLElement;
  private height: number;
  constructor(key: string, make: (view: EditorView) => HTMLElement, height = -1) {
    super();
    this.key = key;
    this.make = make;
    this.height = height;
  }
  eq(o: Drawn) {
    return o.key === this.key;
  }
  toDOM(view: EditorView) {
    return this.make(view);
  }
  get estimatedHeight() {
    return this.height;
  }
  ignoreEvent() {
    return true;
  }
}
const el = (tag: string, cls: string, inner = "") => {
  const e = document.createElement(tag);
  e.className = cls;
  e.innerHTML = inner;
  return e;
};
const hide = Decoration.replace({});
const cls = (name: string) => Decoration.mark({ class: name });
const sign = cls("sign-md");
const tied = cls("tied");
const press = (e: HTMLElement, f: () => void) => {
  e.addEventListener("mousedown", (m) => {
    m.preventDefault();
    m.stopPropagation();
  });
  e.addEventListener("click", (m) => {
    m.preventDefault();
    if (!m.button) f();
  });
};

export function toggleTask(view: EditorView, line: Line) {
  const m = /\[([ xX])\]/.exec(line.text);
  const at = m && line.from + m.index + 1;
  if (at)
    view.dispatch({ changes: { from: at, to: at + 1, insert: m[1] === " " ? "x" : " " }, userEvent: "input.task" });
}
const lead = (l: Lead) =>
  new Drawn("lead" + JSON.stringify(l.signs), (view) => {
    const e = el("span", "lead");
    e.style.width = l.signs.length * ITEM + "px";
    e.style.marginLeft = -l.signs.length * ITEM + "px";
    for (const s of l.signs) {
      const i = e.appendChild(el(s.kind === "task" ? "i" : "span", s.kind === "task" ? "note-check" : s.kind));
      if (s.kind === "number") i.textContent = s.text;
      if (s.kind === "task") {
        i.setAttribute("role", "checkbox");
        i.setAttribute("aria-checked", String(!!s.on));
        if (s.on) i.dataset.on = "";
        press(i, () => toggleTask(view, view.state.doc.lineAt(view.posAtDOM(e))));
      }
    }
    return e;
  });
/** What was captured with a reference: the passage or the code above it. */
function above(state: EditorState, line: Line) {
  const node = syntaxTree(state).resolveInner(line.from, 1);
  for (let n: SyntaxNode | null = node; n; n = n.parent)
    if (n.name === "Blockquote") {
      const out = state
        .sliceDoc(n.from, line.from)
        .split("\n")
        .map((l) => l.replace(/^\s*(> ?)+/, ""));
      return out
        .join("\n")
        .replace(/\\([!-/:-@[-`{-~])/g, "$1")
        .trim();
    }
  const m = /(?:^|\n)(`{3,})[^\n]*\n([^]*?)\n\1$/.exec(
    state.sliceDoc(Math.max(0, line.from - 20_000), Math.max(0, line.from - 1)),
  );
  return m?.[2];
}
const reference = (o: Live, label: string, href: string, kind: string) =>
  new Drawn("ref" + kind + label + href, (view) => {
    const e = el("span", "ref", chip(label, href, kind));
    const a = e.firstElementChild as HTMLElement;
    press(a, () => o.visit(href, above(view.state, view.state.doc.lineAt(view.posAtDOM(e)))));
    return e;
  });
const icon = (kind: string) => new Drawn("icon" + kind, () => el("span", "icon", svg(kind)));
const dots = new Drawn("dots", () => el("span", "dots", "…"));
const rule = new Drawn("rule", () => el("span", "rule"));

const sizes = new Map<string, number>();
const local = new Map<string, string>();
/** A picture that is still on its way to the server shows from memory. */
export const showFrom = (href: string, blob?: Blob) => {
  const old = local.get(href);
  if (blob) local.set(href, URL.createObjectURL(blob));
  else if (old) {
    local.delete(href);
    URL.revokeObjectURL(old);
  }
};
const picture = (o: Live, href: string, alt: string) => {
  const src = local.get(href) || imageAt(o.workspace(), href);
  return new Drawn("img" + href + alt + local.has(href), (view) => {
    const e = el("span", "picture");
    const img = e.appendChild(document.createElement("img"));
    img.alt = alt;
    if (sizes.has(src)) img.style.minHeight = sizes.get(src) + "px";
    img.onload = () => {
      img.style.minHeight = "";
      sizes.set(src, img.offsetHeight);
      view.requestMeasure();
    };
    img.onerror = () => {
      e.replaceChildren(el("span", "missing"));
      e.firstElementChild!.textContent = `${alt || href} is not there`;
      view.requestMeasure();
    };
    img.src = src;
    e.addEventListener("mousedown", (m) => {
      m.preventDefault();
      view.dispatch({ selection: { anchor: view.posAtDOM(e) } });
      view.focus();
    });
    return e;
  });
};
const formula = (source: string, wide: boolean) => {
  const drawn = tex(source, wide);
  return new Drawn(
    "tex" + drawn,
    (view) => {
      const e = el(wide ? "div" : "span", wide ? "math" : "tex-in", drawn);
      e.addEventListener("mousedown", (m) => {
        m.preventDefault();
        view.dispatch({ selection: { anchor: view.posAtDOM(e) + (wide ? 2 : 1) } });
        view.focus();
      });
      return e;
    },
    wide ? 60 : -1,
  );
};
const tables = new Map<string, string>();
onMath(() => tables.clear());
const tableHtml = (source: string, workspace: string) => {
  const key = workspace + source;
  let out = tables.get(key);
  if (!out) {
    if (tables.size > 60) tables.clear();
    tables.set(key, (out = html(source, workspace)));
  }
  return out;
};
const table = (source: string, workspace: string) =>
  new Drawn(
    "table" + tableHtml(source, workspace),
    (view) => {
      const e = el("div", "note-table prose", tableHtml(source, workspace));
      e.addEventListener("mousedown", (m) => {
        const a = (m.target as HTMLElement).closest("a");
        m.preventDefault();
        if (a || m.button) return;
        const cell = (m.target as HTMLElement).closest("td, th") as HTMLTableCellElement | null;
        const row = cell?.closest("tr");
        const n = row ? [...e.querySelectorAll("tr")].indexOf(row) : 0;
        const first = view.state.doc.lineAt(view.posAtDOM(e));
        const line = view.state.doc.line(Math.min(view.state.doc.lines, first.number + (n > 0 ? n + 1 : 0)));
        const c = cellsOf(line.text)[cell?.cellIndex ?? 0];
        view.dispatch({ selection: { anchor: line.from + (c?.to ?? 0) } });
        view.focus();
      });
      return e;
    },
    (source.split("\n").length - 1) * 35 + 16,
  );
const fence = (label: string) =>
  new Drawn("fence" + label, (view) => {
    const e = el(
      "span",
      "fence",
      `<span></span><button type="button" aria-label="Copy the code" tabindex="-1">${draw(Copy, 13)}</button>`,
    );
    const b = e.lastElementChild as HTMLElement;
    e.firstElementChild!.textContent = label;
    press(b, () => {
      const at = view.posAtDOM(e);
      let n: SyntaxNode | null = syntaxTree(view.state).resolveInner(at, 1);
      while (n && n.name !== "FencedCode") n = n.parent;
      if (n)
        void navigator.clipboard.writeText(codeOf(view.state, n).code).then(() => {
          b.innerHTML = draw(Check, 13);
          setTimeout(() => (b.innerHTML = draw(Copy, 13)), 1200);
        });
    });
    return e;
  });

/** The text of a code block without what the lines around it start with, and where each of its lines is. */
function codeOf(state: EditorState, n: SyntaxNode) {
  const first = state.doc.lineAt(n.from).number;
  const last = state.doc.lineAt(n.to).number;
  const open = n.getChildren("CodeMark").length < 2;
  const lines: { from: number; at: number; text: string }[] = [];
  let at = 0;
  for (let i = first + 1; i <= last - (open ? 0 : 1); i++) {
    const line = state.doc.line(i);
    const from = leadOf(state, line)?.end ?? line.from;
    const text = state.sliceDoc(from, line.to);
    lines.push({ from, at, text });
    at += text.length + 1;
  }
  return { code: lines.map((l) => l.text).join("\n"), lines };
}

/* ── Inside lines ────────────────────────────────────────────────────────── */

function build(view: EditorView, o: Live) {
  const { state } = view;
  const { doc } = state;
  const out: Range<Decoration>[] = [];
  const leads: Range<Decoration>[] = [];
  const ties = new Map<string, Range<Decoration>>();
  const tree = syntaxTree(state);
  const seen = new Set<number>();
  const add = (d: Decoration, from: number, to = from) => {
    if (to > from || d.spec.class || d.spec.attributes || d.spec.widget) out.push(d.range(from, to));
  };
  const marks = (n: SyntaxNode, shown: boolean) => {
    for (let c = n.firstChild; c; c = c.nextSibling)
      if (/^(Emphasis|Strikethrough|Code|Link)Mark$/.test(c.name)) add(shown ? sign : hide, c.from, c.to);
  };
  // A line may break beside anything hidden or drawn, which leaves a full stop alone on the next one: what has no space between it is tied.
  const tie = (from: number, to: number) => {
    if (to > from) ties.set(from + ":" + to, tied.range(from, to));
  };
  const bind = (from: number, to: number, a = from, b = to, icon = false) => {
    const line = doc.lineAt(from);
    const left = /\S*$/.exec(line.text.slice(0, from - line.from))![0].length;
    const right = /^\S*/.exec(line.text.slice(to - line.from))![0].length;
    const words = state.sliceDoc(a, b);
    if (left > 24 || right > 24 || (!left && !right && !icon)) return;
    if (!/\s/.test(words)) {
      if (b - a < 40) tie(from - left, to + right);
      return;
    }
    if (left || icon) tie(from - left, a + /^\S*/.exec(words)![0].length);
    if (right) tie(b - /\S*$/.exec(words)![0].length, to + right);
  };
  for (const { from, to } of view.visibleRanges) {
    const code = new Map<number, boolean>();
    tree.iterate({
      from,
      to,
      enter(ref) {
        const { name } = ref;
        const n = ref.node;
        if (/^ATXHeading/.test(name)) {
          const line = doc.lineAt(n.from);
          const on = touched(state, line.from, line.to);
          const [open, close] = n.getChildren("HeaderMark");
          add(Decoration.line({ class: "h h" + name.slice(-1) }), line.from);
          if (open) {
            const end = open.to + /^\s*/.exec(state.sliceDoc(open.to, line.to))![0].length;
            add(
              on ? Decoration.mark({ class: "hash", attributes: { style: `--n:${end - open.from}` } }) : hide,
              open.from,
              end,
            );
          }
          if (close && !on) add(hide, close.from - (/\s$/.test(state.sliceDoc(n.from, close.from)) ? 1 : 0), close.to);
          return;
        }
        if (name === "FencedCode") {
          const first = doc.lineAt(n.from);
          const last = doc.lineAt(n.to);
          const closed = n.getChildren("CodeMark").length > 1;
          const info = n.getChild("CodeInfo");
          const lang = info ? langNamed(state.sliceDoc(info.from, info.to)) : "";
          const on = touched(state, first.from, first.to);
          for (
            let i = Math.max(first.number, doc.lineAt(Math.max(from, n.from)).number);
            i <= last.number && doc.line(i).from <= to;
            i++
          ) {
            const edge = i === first.number ? " open" : closed && i === last.number ? " shut" : "";
            code.set(i, !edge);
            add(
              Decoration.line({ class: "code" + edge + (i === last.number && !closed ? " end" : "") }),
              doc.line(i).from,
            );
          }
          if (on) add(sign, n.from, first.to);
          else
            add(
              Decoration.replace({
                widget: fence(
                  info
                    ? langName[lang] ||
                        langName[langOf("x." + state.sliceDoc(info.from, info.to))] ||
                        state.sliceDoc(info.from, info.to)
                    : "",
                ),
              }),
              n.from,
              first.to,
            );
          if (closed) {
            const c = n.getChildren("CodeMark").at(-1)!;
            add(touched(state, last.from, last.to) ? sign : hide, c.from, c.to);
          }
          if (lang) {
            const { code: text, lines } = codeOf(state, n);
            let k = 0;
            for (const s of colors(text, lang)) {
              while (k < lines.length - 1 && lines[k + 1].at <= s.from) k++;
              const l = lines[k];
              const a = l.from + s.from - l.at;
              const b = Math.min(l.from + l.text.length, l.from + s.to - l.at);
              if (b > from && a < to && b > a)
                add(Decoration.mark({ attributes: { style: "color:" + s.color } }), a, b);
            }
          }
          return false;
        }
        if (name === "Table" || name === "BlockMath") {
          for (
            let i = doc.lineAt(Math.max(from, n.from)).number;
            i <= doc.lineAt(n.to).number && doc.line(i).from <= to;
            i++
          ) {
            code.set(i, false);
            add(Decoration.line({ class: "raw" }), doc.line(i).from);
          }
          return false;
        }
        if (name === "HorizontalRule") {
          if (!touched(state, n.from, n.to)) add(Decoration.replace({ widget: rule }), n.from, n.to);
          return false;
        }
        if (name === "Emphasis" || name === "StrongEmphasis" || name === "Strikethrough" || name === "InlineCode") {
          const on = touched(state, n.from, n.to);
          add(
            cls({ Emphasis: "em", StrongEmphasis: "strong", Strikethrough: "del", InlineCode: "code-in" }[name]!),
            n.from,
            n.to,
          );
          marks(n, on);
          if (name !== "InlineCode") bind(n.from, n.to);
          else if (n.to - n.from < 28)
            tie(
              n.from - /\S*$/.exec(state.sliceDoc(doc.lineAt(n.from).from, n.from))![0].length,
              n.to + /^\S*/.exec(state.sliceDoc(n.to, doc.lineAt(n.to).to))![0].length,
            );
          return;
        }
        if (name === "InlineMath") {
          if (n.to - n.from < 40) bind(n.from, n.to, n.from, n.from);
          if (touched(state, n.from, n.to)) add(cls("tex"), n.from, n.to);
          else {
            const t = state.sliceDoc(n.from, n.to);
            const wide = t.startsWith("$$");
            add(Decoration.replace({ widget: formula(t.slice(wide ? 2 : 1, wide ? -2 : -1), false) }), n.from, n.to);
          }
          return false;
        }
        if (name === "Image") {
          const url = n.getChild("URL");
          const alt = /^!\[((?:\\.|[^\]\\])*)\]/.exec(state.sliceDoc(n.from, n.to))?.[1] || "";
          const on = touched(state, n.from, n.to);
          if (!url) return false;
          const widget = picture(o, state.sliceDoc(url.from, url.to), alt);
          if (on) {
            add(sign, n.from, n.to);
            add(Decoration.widget({ widget, side: 1 }), n.to);
          } else add(Decoration.replace({ widget }), n.from, n.to);
          return false;
        }
        if (name === "Link") {
          const url = n.getChild("URL");
          const line = doc.lineAt(n.from);
          if (!url) return;
          const href = state.sliceDoc(url.from, url.to);
          const on = touched(state, n.from, n.to);
          const whole = referenceOf(line.text);
          const place = placeOf(href);
          if (whole && !on) {
            add(Decoration.replace({ widget: reference(o, whole.label, href, whole.place.kind) }), n.from, n.to);
            return false;
          }
          const [, shut] = n.getChildren("LinkMark");
          if (shut) bind(n.from, n.to, n.from + 1, shut.from, !!place && place.kind !== "site");
          add(Decoration.mark({ class: "a", attributes: on ? {} : { "data-href": href } }), n.from, n.to);
          if (!on) {
            if (place && place.kind !== "site") add(Decoration.widget({ widget: icon(place.kind), side: 1 }), n.from);
            add(hide, n.from, n.from + 1);
            if (shut) add(hide, shut.from, n.to);
          } else {
            add(sign, n.from, n.from + 1);
            if (shut) add(sign, shut.from, n.to);
            if (href.length > 24 && !touched(state, url.from + 1, url.to))
              add(Decoration.replace({ widget: dots }), url.from, url.to);
          }
          return;
        }
        if (name === "Autolink") {
          marks(n, touched(state, n.from, n.to));
          return;
        }
        if (name === "URL") {
          if (n.parent?.name === "Link") return;
          const href = state.sliceDoc(n.from, n.to);
          add(
            Decoration.mark({
              class: "a",
              attributes: touched(state, n.from, n.to)
                ? {}
                : { "data-href": /^https?:/i.test(href) ? href : "https://" + href },
            }),
            n.from,
            n.to,
          );
          return;
        }
        if (name === "Escape") {
          if (!touched(state, n.from, n.to)) add(hide, n.from, n.from + 1);
          return;
        }
        if (/^(HTML|Comment|ProcessingInstruction)/.test(name)) {
          add(sign, n.from, n.to);
          return false;
        }
      },
    });
    for (let p = from; p <= to;) {
      const line = doc.lineAt(p);
      p = line.to + 1;
      if (seen.has(line.number)) continue;
      seen.add(line.number);
      const l = leadOf(state, line);
      if (l?.x) {
        const bars = l.bars
          .map((x) => `linear-gradient(var(--line-3), var(--line-3)) calc(var(--pad) + ${x}px) 0 / 2px 100% no-repeat`)
          .join(", ");
        const done = l.signs.at(-1)?.on;
        add(
          Decoration.line({
            class: `in${l.bars.length ? " quote" : ""}${l.item ? " item" : ""}${done ? " done" : ""}`,
            attributes: { style: `--in:${l.x}px${bars ? `;--bars:${bars}` : ""}` },
          }),
          line.from,
        );
      }
      if (l && l.end > line.from) {
        const d = (l.signs.length ? Decoration.replace({ widget: lead(l) }) : hide).range(line.from, l.end);
        out.push(d);
        leads.push(d);
      }
      // A line of code that does not fit goes on under itself, one tab further in.
      if (code.get(line.number)) {
        let n = 0;
        for (const c of /^[ \t]*/.exec(line.text.slice((l?.end ?? line.from) - line.from))![0])
          n += c === "\t" ? 4 - (n % 4) : 1;
        add(Decoration.line({ attributes: { style: `--hang:${(Math.floor(n / 4) + 1) * 4}ch` } }), line.from);
        for (const m of line.text.matchAll(/->/g)) tie(line.from + m.index, line.from + m.index + 2);
      }
      if (
        line.number > 1 &&
        !code.has(line.number) &&
        referenceOf(line.text) &&
        /^\s*(`{3,}|~{3,})\s*$/.test(doc.line(line.number - 1).text)
      )
        add(Decoration.line({ class: "under" }), line.from);
      if (!code.has(line.number) && !/[^\s>]/.test(line.text) && !l?.signs.length)
        add(Decoration.line({ class: "blank" }), line.from);
    }
  }
  return {
    deco: Decoration.set(out, true),
    leads: Decoration.set(leads, true),
    ties: Decoration.set([...ties.values()], true),
  };
}

/* ── Whole blocks ────────────────────────────────────────────────────────── */

function whole(state: EditorState, o: Live) {
  const out: Range<Decoration>[] = [];
  for (let n = syntaxTree(state).topNode.firstChild; n; n = n.nextSibling) {
    if (n.name !== "Table" && n.name !== "BlockMath") continue;
    const from = state.doc.lineAt(n.from).from;
    const to = state.doc.lineAt(n.to).to;
    const on = touched(state, from, to);
    const source = state.sliceDoc(from, to);
    const widget = n.name === "Table" ? table(source, o.workspace()) : formula(source.trim().slice(2, -2), true);
    if (!on) out.push(Decoration.replace({ widget, block: true }).range(from, to));
    else if (n.name === "BlockMath") out.push(Decoration.widget({ widget, block: true, side: 1 }).range(to));
  }
  return Decoration.set(out);
}
const parsed = (tr: { startState: EditorState; state: EditorState }) =>
  syntaxTree(tr.startState) !== syntaxTree(tr.state);
const stirred = (e: StateEffect<any>) => e.is(setFocus) || e.is(redraw);

/** A cursor never rests among the signs at the start of a line, where typing would break them. It passes the # of a heading, which can be changed: Home stops at the title first, and goes there when pressed again. */
const keepOut = EditorState.transactionFilter.of((tr) => {
  if (!tr.selection && !tr.docChanged) return tr;
  let moved = false;
  const ranges = tr.newSelection.ranges.map((r, i) => {
    if (!r.empty) return r;
    const line = tr.newDoc.lineAt(r.head);
    const was = tr.startState.selection.ranges[i];
    const hash = /^#{1,6}\s+(?=\S)/.exec(line.text)?.[0].length;
    if (
      hash &&
      !tr.docChanged &&
      r.head < line.from + hash &&
      !(was && was.head >= line.from && was.head <= line.from + hash)
    ) {
      moved = true;
      return EditorSelection.cursor(line.from + hash);
    }
    const signs = /^\s*(?:> ?|[-+*](?:\s|$)|\d{1,9}[.)](?:\s|$)|\s+(?=\S))+/.exec(line.text);
    if (!signs || r.head >= line.from + line.text.length || r.head - line.from >= signs[0].length + 4) return r;
    const l = leadOf(tr.docChanged ? tr.state : tr.startState, line);
    if (!l || r.head >= l.end) return r;
    moved = true;
    const back = !tr.docChanged && was?.head === l.end && line.number > 1;
    return EditorSelection.cursor(back ? line.from - 1 : l.end);
  });
  return moved ? [tr, { selection: EditorSelection.create(ranges, tr.newSelection.mainIndex), sequential: true }] : tr;
});

export function live(o: Live) {
  const blocks = StateField.define<DecorationSet>({
    create: (s) => whole(s, o),
    update: (v, tr) =>
      tr.docChanged || tr.selection || parsed(tr) || tr.effects.some(stirred) ? whole(tr.state, o) : v,
    provide: (f) => EditorView.decorations.from(f),
  });
  const lines = ViewPlugin.fromClass(
    class {
      deco: DecorationSet;
      leads: DecorationSet;
      ties: DecorationSet;
      private held = false;
      private off: (() => void)[];
      constructor(view: EditorView) {
        ({ deco: this.deco, leads: this.leads, ties: this.ties } = build(view, o));
        const again = () => view.dispatch({ effects: redraw.of(null) });
        this.off = [onColor(again), onMath(again)];
        // While the mouse is down the text must not move under it: what the click opens, opens when it is let go.
        const up = () => {
          if (this.held) {
            this.held = false;
            again();
          }
        };
        addEventListener("mouseup", up);
        addEventListener("dragend", up);
        this.off.push(() => {
          removeEventListener("mouseup", up);
          removeEventListener("dragend", up);
        });
      }
      hold() {
        this.held = true;
      }
      update(u: ViewUpdate) {
        if (this.held && !u.docChanged) {
          if (!u.viewportChanged) return;
        }
        if (
          u.docChanged ||
          u.selectionSet ||
          u.viewportChanged ||
          parsed(u) ||
          u.transactions.some((t) => t.effects.some(stirred))
        )
          ({ deco: this.deco, leads: this.leads, ties: this.ties } = build(u.view, o));
      }
      destroy() {
        this.off.forEach((f) => f());
      }
    },
    {
      decorations: (v) => v.deco,
      provide: (p) => [
        EditorView.atomicRanges.of((view) => view.plugin(p)?.leads || Decoration.none),
        EditorView.decorations.of((view) => view.plugin(p)?.ties || Decoration.none),
      ],
      eventHandlers: {
        mousedown(e) {
          const a = (e.target as HTMLElement).closest<HTMLElement>("[data-href]");
          if (!a || e.button || e.altKey || e.shiftKey) {
            this.hold();
            return;
          }
          e.preventDefault();
          const href = a.dataset.href!;
          addEventListener(
            "mouseup",
            (u) => {
              if (a.contains(u.target as Node)) o.visit(href);
            },
            { once: true },
          );
          return true;
        },
      },
    },
  );
  // Lowest: what is found or selected in a word is drawn inside its box and does not cut it in two.
  return [focus, EditorView.focusChangeEffect.of((_, on) => setFocus.of(on)), blocks, Prec.lowest(lines), keepOut];
}
