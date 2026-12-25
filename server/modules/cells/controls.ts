// The controls of one file (ipywidgets): what is known of each, which were moved, and whose turn it is. Python does what
// hangs on them (native/cells/ocsr_cells/widgets.py), the windows draw them, and between the two the newest value waits here:
// however fast a slider goes, Python works on one value at a time, and next on the last there is.
import { DEAD, partOf, partsOf, tied, type Control, type Output, type Ref } from "../../../shared/cells.ts";
import { Cell } from "./book.ts";
import { STATES, type Saved, type State } from "./notebook.ts";
import type { Paper } from "./paper.ts";
import { opened } from "./saved.ts";
import type { Store } from "./store.ts";

/** Values it has now, or what was done with it: a press. */
export type Move = { id: string; state?: Control; content?: object };
/** What the cells of the file offer. */
export type Host = {
  store: Store;
  /** The windows are told in a moment. */ stir(): void;
  /** Python has nothing else to do. */ free(): boolean;
  /** Somebody looks. */ watched(): boolean;
  turn(m: Move): void;
  place(c: Cell, o: Output): void;
  print(c: Cell, err: boolean, text: string): void;
  empty(c: Cell): void;
  /** It was closed. */ close(id: string): void;
};

const KEPT = 100; // Outputs that nothing shows, in case they are shown again
const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);
/** The controls among results. */
export const controlsIn = (all: Iterable<Output | Paper>) =>
  [...all].flatMap((o) => ("control" in o && o.control ? [o.control] : []));

export class Controls {
  all = new Map<string, Control>();
  /** What each Output holds, as if it were a cell. */ sheets = new Map<string, Cell>();
  /** Not yet told to the windows. */ news: Record<string, Control | null> = {};
  /** The Output that takes what is printed and shown now. */ into: Cell | null = null;
  /** Whether the page was dark when somebody last moved something. */ night = false;
  private host: Host;
  private moves: Move[] = [];
  /** Players that go, and those whose next step waits for Python. */
  private beats = new Map<string, NodeJS.Timeout>();
  private late = new Set<string>();
  /** What each Output was told to show, beside what it took in. */ private told = new Map<string, Saved[]>();
  constructor(host: Host) {
    this.host = host;
  }
  /** Those that were moved and have not had their turn. */
  get waiting() {
    return [...new Set(this.moves.map((m) => m.id))];
  }
  sheet(name: string): Cell {
    let c = this.sheets.get(name);
    if (!c) this.sheets.set(name, (c = new Cell(name, "")));
    return c;
  }

  /* ── What is new ─────────────────────────────────────────────────────── */

  /** Python says so. */
  hear(news: Record<string, Control>, gone: string[]) {
    for (const [id, state] of Object.entries(news)) {
      // Somebody moved it on meanwhile: Python hears of that next, and has the last word then.
      const newer = this.moves.filter((m) => m.id === id && m.state);
      const its = Object.fromEntries(Object.entries(state).filter(([k]) => !newer.some((m) => k in m.state!)));
      this.put(id, its);
      this.follow(id, its);
    }
    for (const id of gone) {
      this.all.delete(id);
      this.sheets.delete(id);
      this.told.delete(id);
      this.rest(id);
      this.news[id] = null;
      this.host.close(id);
      this.host.stir();
    }
  }
  /** A window says so, or a control it is tied to. */
  move(m: Move) {
    const c = this.all.get(m.id);
    if (!c || c[DEAD]) return;
    if (m.state) {
      this.put(m.id, m.state);
      // Only the newest value waits, unless something was pressed in between: that has to find the values of its time.
      const old = this.moves.slice(this.moves.findLastIndex((x) => x.content) + 1).find((x) => x.id === m.id);
      if (old) old.state = { ...old.state, ...m.state };
      else this.moves.push(m);
      this.follow(m.id, m.state);
    } else this.moves.push(m);
    this.next();
  }
  /** The next one that waits gets its turn, when Python is free. */
  next() {
    if (!this.host.free()) return;
    const m = this.moves.shift();
    if (m) return this.host.turn(m);
    for (const id of [...this.late]) {
      this.late.delete(id);
      this.step(id);
    }
  }
  private put(id: string, news: Control) {
    const { outputs, ...state } = news;
    const c = this.all.get(id) ?? {};
    this.all.set(id, Object.assign(c, state));
    for (const [k, v] of Object.entries(state)) {
      const raw = (v as { base64?: string } | null)?.base64;
      if (typeof raw === "string") c[k] = state[k] = this.host.store.put(typeOf(c), Buffer.from(raw, "base64"));
    }
    if (Array.isArray(outputs)) this.show(id, outputs);
    this.news[id] = { ...this.news[id], ...state };
    if (c._model_name === "PlayModel") this.beat(id);
    this.host.stir();
  }
  /** What is tied to it goes along. */
  private follow(id: string, state: Control) {
    const c = this.all.get(id)!;
    if (/LinkModel$/.test(String(c._model_name))) {
      const [from, key] = c.source as [string, string];
      const its = this.all.get(partOf(from)!);
      if (its && key in its) this.follow(partOf(from)!, { [key]: its[key] });
      return;
    }
    for (const [other, its] of tied(this.all.values(), id, state)) {
      const now = this.all.get(other);
      if (now && Object.entries(its).some(([k, v]) => !same(now[k], v))) this.move({ id: other, state: its });
    }
  }
  /** What an Output is told to show. What it took in stays where it is, as long as the list says so ("kept"). */
  private show(id: string, list: Saved[]) {
    const own = (l: Saved[]) => l.filter((o) => o.output_type !== "kept");
    const had = this.told.get(id) ?? [];
    this.told.set(id, list);
    const [a, b] = [own(had), own(list)];
    const keeps = a.length === had.length || b.length < list.length;
    const more = keeps && same(b.slice(0, a.length), a);
    const sheet = this.sheet(id);
    if (!more) this.host.empty(sheet);
    for (const o of more ? b.slice(a.length) : b)
      if (o.output_type === "stream") this.host.print(sheet, o.name === "stderr", [o.text].flat().join(""));
      else for (const x of opened([o], this.host.store, () => undefined)) this.host.place(sheet, x);
  }

  /* ── Players ─────────────────────────────────────────────────────────── */

  // They go here and not in a window: there may be two, or none.
  private beat(id: string) {
    const c = this.all.get(id)!;
    if (!c.playing || c[DEAD]) return this.rest(id);
    if (this.beats.has(id) || this.late.has(id)) return;
    const wait = Math.max(20, Number(c.interval ?? 100) || 0);
    this.beats.set(
      id,
      setTimeout(() => {
        this.beats.delete(id);
        this.step(id);
      }, wait),
    );
  }
  private rest(id: string) {
    clearTimeout(this.beats.get(id));
    this.beats.delete(id);
    this.late.delete(id);
  }
  /** One further, when what hangs on the last step is done. */
  private step(id: string) {
    if (this.moves.length || !this.host.free() || !this.host.watched()) return void this.late.add(id);
    const c = this.all.get(id)!;
    const [value, min, max] = [Number(c.value ?? 0), Number(c.min ?? 0), Number(c.max ?? 100)];
    const to = value + Number(c.step ?? 1);
    const state = to <= max ? { value: to } : c.repeat ? { value: min } : { playing: false };
    this.move({ id, state });
  }

  /* ── What is there ───────────────────────────────────────────────────── */

  /** These, and all they are made of, with what is shown inside them. */
  within(names: Iterable<string>): Set<string> {
    const out = new Set<string>();
    const todo = [...names];
    for (let id = todo.pop(); id; id = todo.pop()) {
      if (out.has(id)) continue;
      out.add(id);
      todo.push(...partsOf(this.all.get(id)), ...controlsIn(this.sheets.get(id)?.outputs ?? []));
    }
    return out;
  }
  *refs(): Iterable<string> {
    for (const c of this.all.values()) yield* refsIn(c);
  }
  /** These, and all they are made of, for a notebook to keep. `outputs`: what an Output holds, as the file has it. */
  saved(names: Iterable<string>, outputs: (c: Cell) => Saved[]): Record<string, State> {
    const out: Record<string, State> = {};
    for (const id of this.within(names)) {
      const c = this.all.get(id);
      if (!c) continue;
      const { _model_module, _model_module_version, _model_name, [DEAD]: _, ...all } = c;
      const s: State = {
        model_module: String(_model_module),
        model_module_version: String(_model_module_version),
        model_name: String(_model_name),
        state: {},
      };
      for (const [k, v] of Object.entries(all)) {
        const bytes = typeof (v as Ref | null)?.ref === "string" && this.host.store.get((v as Ref).ref)?.body;
        if (bytes) (s.buffers ??= []).push({ data: bytes.toString("base64"), encoding: "base64", path: [k] });
        // A layout names all that could be said about it, and says next to nothing.
        else if (v !== null || _model_name !== "LayoutModel") s.state[k] = v;
      }
      const sheet = this.sheets.get(id);
      if (sheet) s.state.outputs = outputs(sheet);
      out[id] = s;
    }
    return out;
  }
  /** Those that a notebook keeps, for what its results show. One that lives is not replaced by what the file says of it. */
  restore(kept: Kept) {
    for (const [id, c] of Object.entries(kept.all)) {
      const now = this.all.get(id);
      if (now && !now[DEAD]) continue;
      this.all.set(id, c);
      this.news[id] = c;
      if (!kept.sheets[id]) continue;
      const sheet = this.sheet(id);
      this.host.empty(sheet);
      for (const o of kept.sheets[id]) this.host.place(sheet, o);
    }
    this.host.stir();
  }
  /** What was pressed is called off, and nothing goes on by itself. But where a slider stands, there it stands: that value
   * still has its turn, or Python would have another one than the page shows. */
  stop() {
    const left = new Map<string, Control>();
    for (const m of this.moves) if (m.state) left.set(m.id, { ...left.get(m.id), ...m.state });
    this.moves = [...left].map(([id, state]) => ({ id, state }));
    for (const id of [...this.beats.keys(), ...this.late]) this.move({ id, state: { playing: false } });
  }
  /** The session is over: they stay as they are. */
  end() {
    this.moves = [];
    for (const id of [...this.beats.keys(), ...this.late]) this.put(id, { playing: false });
    this.into = null;
    for (const [id, c] of this.all) if (!c[DEAD]) this.put(id, { [DEAD]: true });
  }
  /** `shown`: the controls that results show. */
  tidy(shown: Iterable<string>) {
    const used = this.within(shown);
    for (const [id, c] of this.all) if (c[DEAD] && !used.has(id)) (this.all.delete(id), this.sheets.delete(id));
    for (const id of [...this.sheets.keys()].filter((id) => !used.has(id)).slice(0, -KEPT)) this.sheets.delete(id);
    for (const id of this.told.keys()) if (!this.sheets.has(id)) this.told.delete(id);
  }
}

function* refsIn(c: Control): Iterable<string> {
  for (const v of Object.values(c)) if (typeof (v as Ref | null)?.ref === "string") yield (v as Ref).ref;
}
/** What the bytes of a control are. */
function typeOf(c: Control) {
  const kind = /^(Image|Audio|Video)Model$/.exec(String(c._model_name))?.[1].toLowerCase();
  const format = String(c.format ?? "png").toLowerCase();
  if (!kind || format === "url") return "application/octet-stream";
  return `${kind}/${{ svg: "svg+xml", jpg: "jpeg", mp3: "mpeg" }[format] ?? format.replace(/[^\w.+-]/g, "")}`;
}

/* ── As a notebook keeps them ────────────────────────────────────────────── */

export type Kept = { all: Record<string, Control>; sheets: Record<string, Output[]> };
/** What the file knows of the controls that its results show. `cell`: which one a saved traceback means by its number. */
export function kept(
  metadata: any,
  shown: Iterable<string>,
  store: Store,
  cell: (n: number) => string | undefined,
): Kept {
  const states = metadata?.widgets?.[STATES]?.state ?? {};
  const out: Kept = { all: {}, sheets: {} };
  const todo = [...shown];
  for (let id = todo.pop(); id; id = todo.pop()) {
    const s = Object.hasOwn(states, id) ? states[id] : null;
    if (out.all[id] || typeof s?.state !== "object" || !s.state) continue;
    const { outputs, ...state }: Control = s.state;
    const c: Control = {
      _model_name: s.model_name,
      _model_module: s.model_module,
      _model_module_version: s.model_module_version,
      ...state,
      [DEAD]: true,
    };
    for (const b of Array.isArray(s.buffers) ? s.buffers : [])
      if (b?.path?.length === 1 && typeof b.data === "string")
        c[b.path[0]] = store.put(typeOf(c), Buffer.from(b.data, b.encoding === "hex" ? "hex" : "base64"));
    out.all[id] = c;
    todo.push(...partsOf(c));
    if (!Array.isArray(outputs)) continue;
    out.sheets[id] = opened(outputs, store, cell);
    todo.push(...controlsIn(out.sheets[id]));
  }
  return out;
}
/** Everything of theirs that is in the store, but for what their Outputs show. */
export function* refsOf(k: Kept): Iterable<string> {
  for (const c of Object.values(k.all)) yield* refsIn(c);
}
