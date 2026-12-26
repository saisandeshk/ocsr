// From a state to a drawing: which boxes there are, what stands in them, and what points where. layout.ts decides where
// the boxes go and Picture.svelte draws them. Nothing here knows about the screen.
//
// The shapes are the ones from a blackboard: a list node is two compartments side by side, a tree node hangs its children
// below it, an array is a row of cells with its index variables under them, a hash table is a column with its chains to
// the right, a matrix is a grid, everything else is a small table of its fields.
import type { Obj, State, Timeline, Value } from "../../../../shared/trace/timeline";
import { said } from "./say.ts";

export type Tone = "none" | "bad" | "faint";
export type Cell = {
  key: string;
  text: string;
  x: number;
  y: number;
  w: number;
  h: number;
  /** The value it shows. */
  place?: string;
  name?: string;
  tone?: Tone;
  changed?: boolean;
  /** Above it (an index), or in its corner (the name of a field). */
  label?: string;
  corner?: string;
  /** An arrow starts here. */
  port?: boolean;
  /** How large the number is among its neighbors, 0 to 1: drawn as a level in the cell. */
  level?: number;
  /** A name and not a value, a stretch that is left out, or text that stands without a border. */
  head?: boolean;
  gap?: boolean;
  bare?: boolean;
};
export type Box = {
  id: string;
  kind: "row" | "grid" | "card" | "node" | "tree" | "text";
  w: number;
  h: number;
  cells: Cell[];
  /** The outline, inside the space above for index numbers. */
  frame: { x: number; y: number; w: number; h: number };
  title?: string;
  freed?: boolean;
  changed?: boolean;
  /** What stands to the right of it, row by row; what comes after it in a list; what hangs below it in a tree. */
  right: { cell: string; to: string }[];
  next?: string;
  below: { to: string; side: -1 | 0 | 1 }[];
};
export type Arrow = {
  id: string;
  from: string;
  cell: string;
  to: string;
  place?: string;
  into?: string;
  tone?: "bad" | "changed" | "back";
  kind: "next" | "below" | "right" | "free";
};
export type Tag = {
  id: string;
  name: string;
  box: string;
  cell?: string;
  under?: boolean;
  current: boolean;
  title?: string;
};
export type Loose = { name: string; text: string; tone?: Tone };
export type Scene = {
  boxes: Map<string, Box>;
  arrows: Arrow[];
  tags: Tag[];
  roots: string[];
  loose: Loose[];
  hidden: number;
  /** The boxes are calls, not things in memory. */ calls?: boolean;
};

const CH = 7.25;
const ROW = 28;
const MOST_BOXES = 140;
const MOST_CELLS = 28;
const wide = (s: string) => Math.ceil(s.length * CH);
/** A number in a cell: four digits say enough, the exact value is in the list. */
const number = (v: Value) =>
  v.kind === "number" && v.num !== undefined && v.text.length > 7 && !Number.isInteger(v.num)
    ? String(+v.num.toPrecision(4))
    : null;
const cut = (s: string, n: number) => (s.length > n ? s.slice(0, n - 1) + "…" : s);

/* ── What the program's text says ────────────────────────────────────────── */

/** Array name → the names of variables that index it, first and second place apart: a[i], grid[r][c], h->data[h->size]. */
export type Uses = Map<string, [Set<string>, Set<string>]>;
/** What a piece of code indexes with what. The same name may mean something else in the next function, so each has its own. */
export function uses(t: Timeline): (path: string, line: number) => Uses {
  const blocks = new Map<string, { from: number; uses: Uses }[]>();
  for (const [path, text] of Object.entries(t.sources)) {
    const list: { from: number; uses: Uses }[] = [];
    let line = 1;
    // In C a function ends with a brace at the left edge; in Python the next one begins at it.
    for (const part of text.split(path.endsWith(".py") ? /(?=^(?:@|def |async |class ))/m : /(?<=^\}.*\n)/m)) {
      list.push({ from: line, uses: read(part) });
      line += part.split("\n").length - 1;
    }
    blocks.set(path, list);
  }
  return (path, line) => blocks.get(path)?.findLast((b) => b.from <= line)?.uses ?? new Map();
}
const BOUND = /^(lo|hi|low|high|left|right|start|end|begin|first|last|l|r)$/;
function read(text: string): Uses {
  const out: Uses = new Map();
  for (const m of text.matchAll(/([A-Za-z_]\w*)\s*((?:\[[^[\]\n]{1,40}\]\s*){1,2})/g)) {
    const places = [...m[2].matchAll(/\[([^\]]*)\]/g)].map(
      (x) =>
        /^\s*(?:--|\+\+)?(?:[A-Za-z_]\w*\s*(?:->|\.)\s*)*([A-Za-z_]\w*)\s*(?:\+\+|--|[-+]\s*\w+\s*)?$/.exec(x[1])?.[1],
    );
    if (!out.has(m[1])) out.set(m[1], [new Set(), new Set()]);
    places.forEach((p, i) => p && out.get(m[1])![i]?.add(p));
  }
  // `i = lo` and `j < hi` make lo and hi places in the same array, also when it is never written a[lo].
  for (const places of out.values())
    for (const set of places)
      for (const i of [...set])
        for (const m of text.matchAll(new RegExp(`\\b${i}\\s*(=|<=?|>=?|!=)\\s*([A-Za-z_]\\w*)\\s*[;,)&|]`, "g")))
          if (m[1] === "=" ? !out.has(m[2]) : BOUND.test(m[2])) set.add(m[2]);
  return out;
}

/** Fields that lead on to another of the same kind, and those that lead back. */
const ONWARD = /^(next|nxt|link|succ|rest|tail|cdr|flink|forward|sibling)$|next$/i;
const BACK = /^(prev|previous|pred|parent|up|back|blink|owner|p)$|prev$|parent$/i;
const SIDE = /^(left|right|l|r|lo|hi|lchild|rchild|low|high|less|more|lt|gt|yes|no|first|second)$|left$|right$|child$/i;
const RIGHT = /^(right|r|hi|rchild|high|more|gt|yes|second)$|right$/i;
/** "node" of "struct node *", "list.Node" and "a::Node". */
const kindOf = (type: string) =>
  type
    .replace(/\b(struct|class|const|volatile|enum)\b/g, "")
    .replace(/[*&\s]+$/, "")
    .trim()
    .split(/::|\./)
    .pop()!;

type Row = { name: string; v: Value };

class Builder {
  boxes = new Map<string, Box>();
  arrows: Arrow[] = [];
  tags: Tag[] = [];
  roots: string[] = [];
  loose: Loose[] = [];
  hidden = 0;
  private s: State;
  private changed: Set<string>;
  private uses: Uses;
  private refs = new Map<string, number>();
  private objs: Map<string, Obj>;
  /** The names a box goes by: variables and fields that lead to it. */
  private names = new Map<string, Set<string>>();
  private cellAt = new Map<string, { box: string; cell: string }>();
  /** Boxes a variable points at directly are never folded into another one. */
  private tagged = new Set<string>();

  constructor(s: State, changed: Set<string>, about: ReturnType<typeof uses>) {
    this.s = s;
    this.changed = changed;
    this.uses = about(s.path, s.line);
    this.objs = new Map(s.objects.map((o) => [o.id, o]));
    const count = (v: Value) => {
      if (v.to?.id) this.refs.set(v.to.id, (this.refs.get(v.to.id) ?? 0) + 1);
      if (!v.to?.id || v.kind === "pointer") v.items?.forEach(count);
    };
    for (const f of s.frames) f.vars.forEach(count);
    s.globals.forEach(count);
    for (const o of s.objects) o.value.items?.forEach(count);
  }

  build(): Scene {
    const s = this.s;
    const frames = [...s.frames].reverse();
    const own = (i: number) => i === 0 || i >= frames.length - 4;
    for (const f of s.frames) for (const v of f.vars) if (v.to?.id && v.kind !== "text") this.tagged.add(v.to.id);
    s.globals.forEach((v) => this.variable(v, "", false, true));
    frames.forEach((f, i) => f.vars.forEach((v) => this.variable(v, f.name, i === frames.length - 1, own(i))));
    this.point();
    this.carets();
    // The same name in the call that runs and in the one that made it, on the same thing: once is enough.
    this.tags = this.tags.filter(
      (t) =>
        t.current || !this.tags.some((x) => x.current && x.name === t.name && x.box === t.box && x.cell === t.cell),
    );
    return {
      boxes: this.boxes,
      arrows: this.arrows,
      tags: this.tags,
      roots: this.roots,
      loose: this.loose,
      hidden: this.hidden,
    };
  }

  /* ── Variables ─────────────────────────────────────────────────────────── */

  private variable(v: Value, frame: string, current: boolean, own: boolean) {
    const id = v.to?.id;
    const tag = (box: string, place?: string, under = false) => {
      const same = this.tags.find(
        (t) =>
          t.box === box &&
          t.name === v.name &&
          (t as any).place === place &&
          !under &&
          !t.under &&
          !current &&
          !t.current,
      );
      if (same) return;
      this.tags.push({
        id: v.place,
        name: v.name,
        box,
        cell: place,
        under,
        current,
        title: frame ? `${v.name} in ${frame}` : v.name,
      });
    };
    if (v.kind === "pointer" || (id && v.to!.state !== "ok")) {
      if (!v.set) {
        if (current) this.loose.push({ name: v.name, text: said(v, this.s).text, tone: "faint" });
        return;
      }
      if (!v.to || v.to.state === "null") {
        if (current) this.loose.push({ name: v.name, text: "NULL", tone: "none" });
        return;
      }
      if (v.to.state === "gone" || v.to.state === "wild") {
        this.loose.push({
          name: v.name,
          text: v.to.state === "gone" ? "points to a variable that is gone" : "points nowhere sensible",
          tone: "bad",
        });
        return;
      }
      if (!id || !this.box(id, v.name)) return;
      this.root(id);
      const o = this.objs.get(id);
      const whole = v.to.into === o?.value.items?.[0]?.place && this.uses.has(v.name);
      const inside =
        v.to.state === "end" ? "end" : v.to.into && o && v.to.into !== o.value.place && !whole ? v.to.into : undefined;
      const cells = this.boxes.get(id)!.kind === "row" && this.boxes.get(id)!.cells.length > 1;
      return tag(id, cells && !whole ? (inside ?? o?.value.items?.[0]?.place) : inside, cells && !whole);
    }
    if (id) {
      if (v.kind === "text" || !this.box(id, v.name)) return;
      this.root(id);
      return tag(id);
    }
    if (!own || (!["array", "struct", "table"].includes(v.kind) && !(v.kind === "text" && v.items && this.wanted(v))))
      return;
    const at = v.place.split("/")[0];
    if (!this.boxes.has(at) && !this.make(at, v, v.name)) return;
    this.root(at);
    this.name(at, v.name);
    this.tags.push({ id: v.place, name: v.name, box: at, current, title: frame ? `${v.name} in ${frame}` : v.name });
  }
  /** Characters are worth cells of their own only when the program goes through them one by one. */
  private wanted(v: Value) {
    return (
      !!this.uses.get(v.name)?.[0].size ||
      this.s.frames.some((f) =>
        f.vars.some((x) => x.kind === "pointer" && x.to?.into && v.items?.some((i) => i.place === x.to!.into)),
      )
    );
  }
  private root(id: string) {
    if (!this.roots.includes(id)) this.roots.push(id);
  }
  private name(id: string, name: string) {
    if (!name) return;
    if (!this.names.has(id)) this.names.set(id, new Set());
    this.names.get(id)!.add(name);
  }

  /* ── Boxes ─────────────────────────────────────────────────────────────── */

  /** The box of an object, made the first time it is asked for. */
  private box(id: string, name = ""): Box | undefined {
    this.name(id, name);
    const known = this.boxes.get(id);
    if (known) return known;
    const o = this.objs.get(id);
    if (!o) return;
    const b = this.make(
      id,
      o.freed && o.value.kind !== "struct"
        ? { ...o.value, kind: "opaque", items: undefined, text: "freed memory" }
        : o.value,
      name || o.name || "",
    );
    if (b) {
      b.freed = o.freed;
      b.changed = this.changed.has(id);
    }
    return b;
  }
  private make(id: string, v: Value, name: string): Box | undefined {
    if (this.boxes.size >= MOST_BOXES) {
      this.hidden++;
      return;
    }
    const b: Box = { id, kind: "text", w: 0, h: 0, cells: [], frame: { x: 0, y: 0, w: 0, h: 0 }, right: [], below: [] };
    this.boxes.set(id, b);
    this.name(id, name);
    if (v.kind === "struct" && v.items?.length) this.struct(b, v);
    else if (v.grid) this.frame_(b, v);
    else if (v.kind === "table") this.table(b, v);
    else if (v.kind === "array" && v.items) this.array(b, v);
    else if (v.kind === "text" && v.items && this.wanted({ ...v, name }))
      this.row(b, v.items, v.total ?? v.items.length, false);
    else {
      const t = said(v, this.s, 40);
      this.add(b, {
        key: "it",
        text: t.text,
        x: 0,
        y: 0,
        w: Math.max(34, wide(t.text) + 18),
        h: ROW,
        tone: t.tone as Tone,
        place: v.place,
        name,
      });
    }
    this.fit(b);
    return b;
  }
  private add(b: Box, c: Cell) {
    c.changed = !!c.place && this.changed.has(c.place) && !c.head;
    b.cells.push(c);
    if (c.place && !this.cellAt.has(c.place)) this.cellAt.set(c.place, { box: b.id, cell: c.key });
    return c;
  }
  private fit(b: Box) {
    const x = Math.max(0, ...b.cells.map((c) => c.x + c.w));
    const y = Math.max(0, ...b.cells.map((c) => c.y + c.h));
    const top = b.cells.some((c) => c.label !== undefined) ? 14 : 0;
    for (const c of b.cells) c.y += top;
    b.w = x;
    b.h = y + top;
    b.frame = { x: 0, y: top, w: x, h: y };
  }

  /** Whether a value can stand inside another box as text: small, simple, and nobody else's. */
  private folds(v: Value) {
    const id = v.to?.id;
    if (!id || v.to!.state !== "ok") return true;
    if (v.kind === "pointer" || (v.kind === "text" && !v.items)) return v.kind === "text";
    return (
      !this.tagged.has(id) &&
      (this.refs.get(id) ?? 0) < 2 &&
      !this.boxes.has(id) &&
      !(v.items ?? []).some((x) => x.to?.id || x.items?.some((y) => y.to?.id || y.items?.length)) &&
      v.text.length <= 26 &&
      v.kind !== "struct"
    );
  }
  /** What stands in a cell for a value: a dot with an arrow, or a few words. */
  private put(b: Box, v: Value, c: Omit<Cell, "text">, arrow: Arrow["kind"] = "right"): Cell {
    const to = this.leads(v) ? this.box(v.to!.id!, v.name) : undefined;
    if (to) {
      const cell = this.add(b, { ...c, text: "", port: true, place: v.place });
      this.arrows.push({
        id: v.place,
        from: b.id,
        cell: c.key,
        to: v.to!.id!,
        place: v.to!.state === "end" ? "end" : v.to!.into,
        tone: v.to!.state === "freed" ? "bad" : this.changed.has(v.place) ? "changed" : undefined,
        kind: arrow,
      });
      if (arrow === "right") b.right.push({ cell: c.key, to: v.to!.id! });
      return cell;
    }
    const empty = this.hollow(v);
    const t = empty ? { text: empty, tone: c.w < 40 ? "none" : undefined } : said(v, this.s, 26);
    const none = t.tone === "none";
    return this.add(b, {
      ...c,
      text: none && c.w < 40 ? "" : !v.set && !v.items ? "?" : cut(t.text, 26),
      tone: t.tone === "to" ? undefined : (t.tone as Tone),
      place: v.place,
    });
  }

  /* ── Structs and instances ─────────────────────────────────────────────── */

  /** The parts of a struct, with the parts of structs inside it as "outer.inner". */
  private rows(v: Value, before = "", depth = 0): Row[] {
    return (v.items ?? []).flatMap((x) =>
      x.kind === "struct" && !x.to && x.items?.length && depth < 2 && x.items.length < 6
        ? this.rows(x, before + x.name + ".", depth + 1)
        : [{ name: before + x.name, v: x }],
    );
  }
  /** Whether a field leads to another of its own kind. */
  private links(own: string, x: Value) {
    if (x.kind === "pointer" || x.to) {
      const o = x.to?.id && this.objs.get(x.to.id);
      if (o && x.to!.state !== "null")
        return (o.value.kind === "struct" || o.value.kind === "enum") && kindOf(o.value.type) === own;
    }
    if (x.kind === "pointer") return x.type.split(/\W+/).includes(own) && !/\*\s*\*/.test(x.type);
    return x.kind === "none" && (ONWARD.test(x.name) || BACK.test(x.name) || SIDE.test(x.name));
  }
  /** A case with nothing in it, as the leaves of a tree in Rust are. It reads like NULL, unless a variable is looking at it. */
  private hollow(x: Value) {
    const o = x.to?.id && !this.tagged.has(x.to.id) ? this.objs.get(x.to.id) : undefined;
    return o?.value.kind === "enum" && o.value.num === undefined ? o.value.text : undefined;
  }
  private struct(b: Box, v: Value) {
    const rows = this.rows(v);
    const own = kindOf(v.type);
    const links = rows.filter((r) => this.links(own, r.v));
    const many = rows.find((r) => r.v.kind === "array" && !r.v.to && r.v.items?.some((x) => this.links(own, x)));
    const body = rows.filter((r) => !links.includes(r) && r !== many);
    const onward = links.filter((r) => !BACK.test(r.name) || links.length === 1);
    const back = links.filter((r) => !onward.includes(r));
    const simple =
      body.length <= 3 &&
      body.every(
        (r) => (r.v.kind !== "array" && r.v.kind !== "table" && r.v.kind !== "struct") || r.v.text.length < 14,
      );
    if ((links.length || many) && simple) {
      const tree = !!many || onward.length > 1 || (onward.length === 1 && SIDE.test(onward[0].name));
      const named = body.length > 1;
      b.kind = tree ? "tree" : "node";
      const h = named ? 36 : 32;
      let x = 0;
      for (const r of body) {
        const t = said(r.v, this.s, 16);
        const w = Math.max(
          tree ? 36 : 34,
          wide(this.leads(r.v) ? "" : t.text) + 16,
          named ? r.name.length * 5.6 + 12 : 0,
        );
        this.put(
          b,
          { ...r.v, name: r.name },
          { key: r.name, x, y: 0, w, h, name: r.name, corner: named ? r.name : undefined },
          "free",
        );
        x += w;
      }
      if (!tree)
        for (const r of onward) {
          this.put(b, r.v, { key: r.name, x, y: 0, w: 24, h, name: r.name }, "next");
          x += 24;
          if (r.v.to?.id && r.v.to.state === "ok" && !this.hollow(r.v)) b.next ??= r.v.to.id;
        }
      else {
        const kids = many ? many.v.items!.filter((c) => c.to?.id && c.to.state === "ok") : onward.map((r) => r.v);
        kids.forEach((c, i) => {
          if (!c.to?.id || c.to.state === "null" || this.hollow(c)) return;
          const to = this.box(c.to.id, c.name);
          if (!to) return;
          const side =
            many || onward.length !== 2 ? 0 : RIGHT.test(c.name) || (i === 1 && !RIGHT.test(kids[0].name)) ? 1 : -1;
          b.below.push({ to: c.to.id, side });
          this.arrows.push({
            id: c.place,
            from: b.id,
            cell: "",
            to: c.to.id,
            tone: c.to.state === "freed" ? "bad" : this.changed.has(c.place) ? "changed" : undefined,
            kind: "below",
          });
        });
      }
      for (const r of back)
        if (r.v.to?.id && r.v.to.state !== "null" && this.box(r.v.to.id, r.name))
          this.arrows.push({ id: r.v.place, from: b.id, cell: "", to: r.v.to.id, tone: "back", kind: "free" });
      return;
    }
    // Anything else: a small table of its fields. An array of pointers in it gets a row for each.
    b.kind = "card";
    const show: (Row & { h: number; left?: number })[] = [];
    let hidden = 0;
    for (const r of rows) {
      const list = r.v.kind === "array" && !r.v.to ? (r.v.items ?? []) : [];
      const leads = list.filter((x) => this.leads(x));
      const node = leads.some((x) => this.isNode(x.to!.id!));
      if (list.length && (leads.length || list.every((x) => x.kind === "pointer" && !x.text.startsWith('"'))))
        for (const i of this.shown(
          list,
          r.v.total ?? list.length,
          24,
          list.flatMap((x, k) => (leads.includes(x) ? [k] : [])).slice(0, 22),
        ))
          show.push(
            typeof i === "number"
              ? {
                  name: show.at(-1)?.name.startsWith(r.name + "[") ? `[${i}]` : `${r.name}[${i}]`,
                  v: list[i],
                  h: node ? 42 : 24,
                }
              : { name: `+${i.left}`, v: list[0], h: 18, left: i.left },
          );
      else if (show.length < 14) show.push({ ...r, h: 24 });
      else hidden++;
      if (list.length && show.length)
        for (const x of show)
          if (x.name.startsWith(r.name + "[") && x !== show.find((y) => y.name.startsWith(r.name + "[")))
            x.name = x.name.slice(r.name.length);
    }
    const left = Math.max(...show.map((r) => wide(r.name))) + 16;
    const strips = show.map((r) => (r.left ? undefined : this.strip(r.v)));
    const right = Math.max(
      34,
      ...show.map((r, i) =>
        strips[i]
          ? strips[i]!.reduce((n, c) => n + this.cellWidth(c.text), 0) + 8
          : this.leads(r.v)
            ? 30
            : r.left
              ? 0
              : wide(cut(said(r.v, this.s, 26).text, 26)) + 16,
      ),
    );
    let y = 0;
    show.forEach((r, i) => {
      const strip = strips[i];
      const h = strip ? 38 : r.h;
      const key = r.name + i;
      if (r.left) {
        this.add(b, { key, text: r.name, x: 0, y, w: left + right, h, gap: true, bare: true });
        y += h;
        return;
      }
      this.add(b, { key: "~" + key, text: r.name, x: 0, y, w: left, h, head: true, bare: true });
      if (strip) {
        let x = left + 4;
        strip.forEach((c, k) => {
          const w = this.cellWidth(c.text);
          this.add(b, {
            key: `${r.name}[${k}]`,
            text: c.text,
            x,
            y: y + 13,
            w,
            h: 21,
            place: c.place,
            name: `${r.name}[${k}]`,
            tone: c.tone,
          });
          x += w;
        });
        this.strips.push({ box: b.id, name: r.name.split(".").pop()!, field: r.name, count: strip.length, body: v });
      } else this.put(b, { ...r.v, name: r.name }, { key, x: left, y, w: right, h, name: r.name, bare: true });
      y += h;
    });
    if (hidden)
      this.add(b, { key: "more", text: `${hidden} more`, x: 0, y, w: left + right, h: 20, gap: true, bare: true });
  }
  /** Whether a value ends in an arrow to a box of its own. */
  private leads(x: Value) {
    return (
      !!x.to?.id &&
      x.to.state !== "null" &&
      !this.hollow(x) &&
      !x.text.startsWith('"') &&
      (x.kind === "pointer" ? x.to.state !== "gone" && x.to.state !== "wild" : !this.folds(x))
    );
  }
  /** Whether an object is a node of a list or a tree. */
  private isNode(id: string) {
    const o = this.objs.get(id);
    return o?.value.kind === "struct" && this.rows(o.value).some((r) => this.links(kindOf(o.value.type), r.v));
  }
  private strips: { box: string; name: string; field: string; count: number; body: Value }[] = [];
  private cellWidth(s: string) {
    return Math.max(22, wide(s) + 10);
  }
  /** A short array of simple values that belongs to a struct is drawn inside it. */
  private strip(v: Value) {
    if (
      v.kind !== "array" ||
      v.shape ||
      !v.items?.length ||
      v.items.length > 16 ||
      (v.total ?? 0) > 16 ||
      (v.to?.id && ((this.refs.get(v.to.id) ?? 0) > 1 || this.tagged.has(v.to.id)))
    )
      return;
    if (v.items.some((x) => x.items || x.to?.id)) return;
    const cells = v.items.map((x) => {
      const t = said(x, this.s, 12);
      return { text: !x.set ? "?" : t.text, tone: (!x.set ? "faint" : t.tone) as Tone | undefined, place: x.place };
    });
    return cells.reduce((n, c) => n + c.text.length, 0) < 60 ? cells : undefined;
  }

  /* ── Arrays ────────────────────────────────────────────────────────────── */

  private array(b: Box, v: Value) {
    const items = v.items!;
    const total = v.total ?? items.length;
    const rowish = (x: Value) => x.kind === "array" && !!x.items && x.items.every((y) => !y.items && !y.to?.id);
    if (!items.length)
      return void this.add(b, {
        key: "it",
        text: total ? `${total} elements` : v.text.length < 24 ? v.text || "empty" : "empty",
        x: 0,
        y: 0,
        w: Math.max(30, wide(total ? `${total} elements` : v.text) + 16),
        h: ROW,
        tone: "faint",
        place: v.place,
      });
    // Rows that belong to nobody else make a grid. A row that several places share is drawn once, with arrows to it.
    if (
      items.every(rowish) &&
      items.some((x) => x.items!.length > 1) &&
      items.every((x) => !x.to?.id || (!this.tagged.has(x.to.id) && (this.refs.get(x.to.id) ?? 0) < 2))
    )
      return this.grid(
        b,
        items.map((x) => x.items!),
        v.shape?.[0] ?? total,
        Math.max(...items.map((x) => x.total ?? x.items!.length)),
      );
    if (
      items.every(
        (x) =>
          x.kind === "struct" &&
          !x.to &&
          x.items?.length &&
          x.items.length < 8 &&
          x.items.every((y) => !y.items || y.kind === "text"),
      )
    )
      return this.records(b, items, total);
    const leads = items.filter((x) => this.leads(x));
    const nulls = items.some((x) => x.kind === "pointer" && !x.text.startsWith('"'));
    if (leads.length || (nulls && items.every((x) => x.kind === "pointer"))) return this.column(b, items, total, leads);
    this.row(b, items, total, true);
  }
  /** Which of n things to show when there is no room for all: the ends, and where something is going on. */
  private shown(items: Value[], total: number, most: number, always: number[] = []): (number | { left: number })[] {
    const n = items.length;
    if (n <= most && total <= most) return items.map((_, i) => i);
    const keep = new Set<number>();
    for (let i = 0; i < Math.min(8, n); i++) keep.add(i);
    if (n === total) for (let i = n - 2; i < n; i++) keep.add(i);
    for (const i of always) for (let k = i - 1; k <= i + 1; k++) if (k >= 0 && k < n) keep.add(k);
    items.forEach((x, i) => {
      if (keep.size < most && this.changed.has(x.place)) keep.add(i);
    });
    for (let i = 0; i < n && keep.size < most; i++) keep.add(i);
    const out: (number | { left: number })[] = [];
    let last = -1;
    for (const i of [...keep].sort((a, b) => a - b)) {
      if (i > last + 2) out.push({ left: i - last - 1 });
      else if (i === last + 2) out.push(i - 1);
      out.push(i);
      last = i;
    }
    if (last < total - 1) out.push({ left: total - 1 - last });
    return out;
  }
  /** Where the index variables of an array stand now. */
  private indexes(id: string, place = 0) {
    const top = this.s.frames[0]?.vars ?? [];
    const out: { name: string; at: number; v: Value }[] = [];
    for (const n of this.names.get(id) ?? [])
      for (const i of this.uses.get(n)?.[place] ?? []) {
        const v = top.find((x) => x.name === i) ?? this.s.globals.find((x) => x.name === i);
        if (v?.set && v.num !== undefined && Number.isInteger(v.num) && !out.some((o) => o.name === i))
          out.push({ name: i, at: v.num, v });
      }
    return out;
  }
  private pointed(items: Value[]) {
    const at = new Map(items.map((x, i) => [x.place, i]));
    const out: number[] = [];
    for (const f of this.s.frames)
      for (const v of f.vars) {
        const i = v.to?.into !== undefined ? at.get(v.to.into) : undefined;
        if (i !== undefined) out.push(i);
      }
    return out;
  }

  private row(b: Box, items: Value[], total: number, numbers: boolean) {
    b.kind = "row";
    const list = this.shown(items, total, MOST_CELLS, [...this.indexes(b.id).map((i) => i.at), ...this.pointed(items)]);
    const nums = items.map((x) => x.num);
    const level =
      numbers &&
      items.length > 3 &&
      items.every((x) => x.kind === "number") &&
      nums.every((n) => n !== undefined && n >= 0 && Number.isFinite(n))
        ? Math.max(...(nums as number[]))
        : 0;
    const texts = list.map((i) =>
      typeof i === "number"
        ? items[i].set
          ? (number(items[i]) ?? said(items[i], this.s, 18).text)
          : "?"
        : `${i.left}`,
    );
    const w = Math.max(
      numbers ? 30 : 20,
      ...texts.filter((_, k) => typeof list[k] === "number").map((t) => Math.min(wide(t) + 12, 150)),
    );
    let x = 0;
    list.forEach((i, k) => {
      if (typeof i !== "number") {
        const g = wide(`+${i.left}`) + 14;
        this.add(b, { key: `gap${k}`, text: `+${i.left}`, x, y: 0, w: g, h: ROW, gap: true });
        x += g;
        return;
      }
      const v = items[i];
      const t = said(v, this.s, 18);
      this.add(b, {
        key: String(i),
        text: v.set ? (number(v) ?? t.text) : "?",
        x,
        y: 0,
        w,
        h: ROW,
        place: v.place,
        name: String(i),
        label: numbers && v.name === "" ? undefined : String(i),
        tone: v.set ? (t.tone === "to" ? undefined : (t.tone as Tone)) : "faint",
        level: level ? (v.num ?? 0) / level : undefined,
      });
      x += w;
    });
  }
  private column(b: Box, items: Value[], total: number, leads: Value[]) {
    b.kind = "card";
    const node = leads.some((x) => this.isNode(x.to!.id!));
    const h = node ? 42 : 27;
    const list = this.shown(items, total, 24, items.flatMap((x, i) => (leads.includes(x) ? [i] : [])).slice(0, 22));
    const left = wide(String(items.length)) + 14;
    let y = 0;
    list.forEach((i, k) => {
      if (typeof i !== "number") {
        this.add(b, { key: `gap${k}`, text: `+${i.left}`, x: 0, y, w: left + 34, h: 18, gap: true, bare: true });
        y += 18;
        return;
      }
      this.add(b, { key: "~" + i, text: String(i), x: 0, y, w: left, h, head: true, bare: true });
      this.put(
        b,
        { ...items[i], name: String(i) },
        {
          key: String(i),
          x: left,
          y,
          w: Math.max(34, ...items.map((x) => (this.leads(x) ? 0 : wide(cut(said(x, this.s, 26).text, 26)) + 14))),
          h,
          name: String(i),
          bare: true,
        },
      );
      y += h;
    });
  }
  private grid(b: Box, rows: Value[][], total: number, columns: number) {
    b.kind = "grid";
    const text = (v: Value) => (v.set ? (number(v) ?? said(v, this.s, 10).text) : "?");
    const w = Math.max(
      24,
      ...rows
        .flat()
        .slice(0, 600)
        .map((v) => Math.min(wide(text(v)) + 10, 84)),
    );
    const across = Math.max(6, Math.min(24, Math.floor(620 / w)));
    const r = this.shown(
      rows.map((x) => x[0] ?? ({ place: "" } as Value)),
      total,
      18,
      this.indexes(b.id).map((i) => i.at),
    );
    const first = rows[0] ?? [];
    const c = this.shown(
      first.length ? rows.reduce((a, x) => (x.length > a.length ? x : a), first) : first,
      columns,
      across,
      this.indexes(b.id, 1).map((i) => i.at),
    );
    const side = wide(String(rows.length)) + 12;
    let y = 0;
    r.forEach((i, k) => {
      if (typeof i !== "number") {
        this.add(b, {
          key: `gap${k}`,
          text: `+${i.left} rows`,
          x: side,
          y,
          w: Math.max(w, 60),
          h: 18,
          gap: true,
          bare: true,
        });
        y += 18;
        return;
      }
      this.add(b, { key: "~" + i, text: String(i), x: 0, y, w: side, h: 25, head: true, bare: true });
      let x = side;
      c.forEach((j, m) => {
        if (typeof j !== "number") {
          if (!k)
            this.add(b, {
              key: `right${m}`,
              text: `+${j.left}`,
              x,
              y,
              w: wide(`+${j.left}`) + 12,
              h: 25,
              gap: true,
              bare: true,
            });
          x += wide(`+${j.left}`) + 12;
          return;
        }
        const v = rows[i][j];
        if (v)
          this.add(b, {
            key: `${i},${j}`,
            text: text(v),
            x,
            y,
            w,
            h: 25,
            place: v.place,
            name: `${i}][${j}`,
            label: k ? undefined : String(j),
            tone: v.set ? undefined : "faint",
          });
        x += w;
      });
      y += 25;
    });
  }
  /** Structs of the same kind under one another, with their fields as columns. */
  private records(b: Box, items: Value[], total: number) {
    b.kind = "grid";
    const list = this.shown(items, total, 16, [...this.indexes(b.id).map((i) => i.at), ...this.pointed(items)]);
    const fields = items[0].items!;
    const side = wide(String(items.length)) + 12;
    const w = fields.map((f, k) =>
      Math.max(
        wide(f.name) + 12,
        ...items.slice(0, 60).map((x) => Math.min(wide(said(x.items![k] ?? f, this.s, 18).text) + 12, 150)),
      ),
    );
    let y = 0;
    list.forEach((i, k) => {
      if (typeof i !== "number") {
        this.add(b, { key: `gap${k}`, text: `+${i.left}`, x: side, y, w: 60, h: 18, gap: true, bare: true });
        y += 18;
        return;
      }
      this.add(b, {
        key: "~" + i,
        text: String(i),
        x: 0,
        y,
        w: side,
        h: 25,
        head: true,
        bare: true,
        place: items[i].place,
      });
      let x = side;
      items[i].items!.forEach((v, m) => {
        this.put(
          b,
          { ...v, name: `${i}].${v.name}` },
          { key: `${i}.${v.name}`, x, y, w: w[m], h: 25, name: `${i}].${v.name}`, label: k ? undefined : v.name },
        );
        x += w[m];
      });
      y += 25;
    });
  }

  /* ── Tables ────────────────────────────────────────────────────────────── */

  private table(b: Box, v: Value) {
    b.kind = "card";
    const items = v.items ?? [];
    const total = v.total ?? items.length;
    if (!items.length)
      return void this.add(b, {
        key: "it",
        text: total ? `${total} entries` : v.text || "{}",
        x: 0,
        y: 0,
        w: 40 + (total ? wide(`${total} entries`) : 0),
        h: ROW,
        tone: "faint",
        place: v.place,
      });
    const pairs = items.every((x) => x.items?.length === 2 && x.kind === "table");
    if (!pairs) return this.row(b, items, total, false);
    const list = this.shown(
      items.map((x) => x.items![1]),
      total,
      20,
    );
    const text = (x: Value) => cut(said(x, this.s, 26).text, 26);
    const left = Math.max(...items.map((x) => wide(cut(x.items![0].text, 20)))) + 16;
    const right = Math.max(34, ...items.map((x) => (this.leads(x.items![1]) ? 0 : wide(text(x.items![1])) + 16)));
    let y = 0;
    list.forEach((i, k) => {
      if (typeof i !== "number") {
        this.add(b, { key: `gap${k}`, text: `+${i.left}`, x: 0, y, w: left + right, h: 18, gap: true, bare: true });
        y += 18;
        return;
      }
      const [key, value] = items[i].items!;
      this.add(b, {
        key: "~" + items[i].name + i,
        text: cut(key.text, 20),
        x: 0,
        y,
        w: left,
        h: 25,
        head: true,
        bare: true,
      });
      this.put(
        b,
        { ...value, name: items[i].name },
        { key: items[i].name + i, x: left, y, w: right, h: 25, name: items[i].name, bare: true },
      );
      y += 25;
    });
  }
  private frame_(b: Box, v: Value) {
    b.kind = "grid";
    const { columns, index, rows } = v.grid!;
    const side = Math.max(...index.map(wide), 14) + 12;
    const w = columns.map((c, k) => Math.max(wide(c) + 12, ...rows.map((r) => Math.min(wide(r[k] ?? "") + 12, 130))));
    let y = 0;
    rows.forEach((r, i) => {
      this.add(b, { key: "~" + i, text: index[i], x: 0, y, w: side, h: 24, head: true, bare: true });
      let x = side;
      r.forEach((t, k) => {
        this.add(b, { key: `${i},${k}`, text: cut(t, 18), x, y, w: w[k], h: 24, label: i ? undefined : columns[k] });
        x += w[k];
      });
      y += 24;
    });
    const [h = rows.length, c = columns.length] = v.shape ?? [];
    if (h > rows.length || c > columns.length)
      this.add(b, {
        key: "more",
        text: `${h} rows, ${c} columns in all`,
        x: side,
        y,
        w: Math.max(wide(`${h} rows, ${c} columns in all`) + 8, 40),
        h: 18,
        gap: true,
        bare: true,
      });
  }

  /* ── Afterwards, when every box is known ───────────────────────────────── */

  /** Arrows and tags that lead to a part of a box find its cell. */
  private point() {
    const cell = (box: string, place?: string) => {
      if (!place) return undefined;
      const b = this.boxes.get(box);
      if (place === "end") {
        const last = b?.cells.filter((c) => /^\d+$/.test(c.key)).at(-1);
        return last ? "end" : undefined;
      }
      const at = this.cellAt.get(place);
      return at?.box === box ? at.cell : undefined;
    };
    for (const a of this.arrows) {
      a.into = cell(a.to, a.place);
      if (a.into && this.boxes.get(a.to)?.cells.length === 1) a.into = undefined;
    }
    for (const t of this.tags) {
      t.cell = cell(t.box, t.cell);
      if (!t.cell) t.under = false;
    }
  }
  /** Index variables stand under the cell they mean. */
  private carets() {
    for (const [id, b] of this.boxes) {
      if (b.kind !== "row" && b.kind !== "grid") continue;
      const cells = new Set(b.cells.map((c) => c.key));
      for (const i of this.indexes(id)) {
        const last = Math.max(
          -1,
          ...b.cells.map((c) => (/^\d+$/.test(c.key) ? +c.key : /^\d+,0$/.test(c.key) ? parseInt(c.key) : -1)),
        );
        const key = b.kind === "row" ? String(i.at) : "~" + i.at;
        if (cells.has(key)) this.caret(id, i, key, b.kind === "row");
        else if (b.kind === "row" && i.at === last + 1) this.caret(id, i, "end", true);
      }
      if (b.kind === "grid")
        for (const i of this.indexes(id, 1)) if (cells.has(`0,${i.at}`)) this.caret(id, i, `^${i.at}`, false);
    }
    for (const { box, name, field, count, body } of this.strips)
      for (const i of this.uses.get(name)?.[0] ?? []) {
        const v = body.items?.find((x) => x.name === i) ?? this.s.frames[0]?.vars.find((x) => x.name === i);
        if (v?.set && v.num !== undefined && v.num >= 0 && v.num < count)
          this.tags.push({
            id: `${box}^${field}^${i}`,
            name: i,
            box,
            cell: `${field}[${v.num}]`,
            under: true,
            current: true,
          });
      }
  }
  private caret(box: string, i: { name: string; at: number; v: Value }, cell: string, under: boolean) {
    this.tags.push({
      id: `${box}^${i.v.place}`,
      name: i.name,
      box,
      cell,
      under,
      current: true,
      title: `${i.name} is ${i.at}`,
    });
  }
}

export function scene(s: State, changed: Set<string>, u: ReturnType<typeof uses>): Scene {
  const all = new Builder(s, changed, u).build();
  return all.boxes.size ? all : calls(s, changed);
}

/** When there is nothing with a shape, the calls are the picture: each with its variables, from the first to the one that runs. */
function calls(s: State, changed: Set<string>): Scene {
  const boxes = new Map<string, Box>();
  const arrows: Arrow[] = [];
  const tags: Tag[] = [];
  const roots: string[] = [];
  const shown = s.frames.slice(0, 7).reverse();
  shown.forEach((f, i) => {
    // One that is not set yet is there all the same, and says so. Where there is no room for all, those with a value come first.
    const vars = (f.vars.length > 10 ? f.vars.filter((v) => v.set || v.items) : f.vars).slice(0, 10);
    const id = "f" + f.call;
    const texts = vars.map((v) => cut(said(v, s, 26).text, 26));
    const left = Math.max(20, ...vars.map((v) => wide(v.name))) + 16;
    const right = Math.max(34, ...texts.map((t) => wide(t) + 16));
    const cells: Cell[] = [];
    vars.forEach((v, k) => {
      cells.push(
        { key: "~" + v.name, text: v.name, x: 0, y: k * 24, w: left, h: 24, head: true, bare: true },
        {
          key: v.name,
          text: texts[k],
          x: left,
          y: k * 24,
          w: right,
          h: 24,
          bare: true,
          place: v.place,
          name: v.name,
          changed: changed.has(v.place),
          tone: said(v, s).tone as Tone,
        },
      );
    });
    if (!vars.length)
      cells.push({
        key: "it",
        text: "nothing yet",
        x: 0,
        y: 0,
        w: wide("nothing yet") + 16,
        h: 24,
        tone: "faint",
        bare: true,
      });
    const w = Math.max(...cells.map((c) => c.x + c.w));
    const h = Math.max(1, vars.length) * 24;
    const next = shown[i + 1];
    boxes.set(id, {
      id,
      kind: "card",
      w,
      h,
      cells,
      frame: { x: 0, y: 0, w, h },
      right: next ? [{ cell: cells.at(-1)!.key, to: "f" + next.call }] : [],
      below: [],
    });
    if (next) arrows.push({ id: "calls" + f.call, from: id, cell: "", to: "f" + next.call, kind: "right" });
    tags.push({ id: "name" + f.call, name: f.name, box: id, current: i === shown.length - 1 });
    roots.push(id);
  });
  return {
    boxes,
    arrows,
    tags,
    roots,
    loose: [],
    hidden: Math.max(0, s.frames.length - shown.length) + (s.gap?.count ?? 0),
    calls: true,
  };
}
