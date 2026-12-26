// A recorded run, as the interface sees it, whatever the language.
//
// A run is a list of steps. Step n is the moment when a piece of a line is about to run; what that piece does is
// visible from step n + 1. `stops` are the steps where a reader wants to stand: a new line, another call, another
// trip round a loop. Everything is decoded here, in the browser, so moving through time never waits for the network.

/** Where a pointer leads. `into` is the place inside the object, when it points at a part of it. */
export type Target = {
  state: "ok" | "end" | "null" | "freed" | "gone" | "wild" | "function";
  id?: string;
  into?: string;
};
export type Kind =
  "number" | "char" | "bool" | "enum" | "text" | "pointer" | "struct" | "array" | "table" | "none" | "opaque";
export type Value = {
  name: string;
  type: string;
  kind: Kind;
  /** On one line, the way the programmer would write it. */
  text: string;
  /** Names this piece of storage for lastWrite and writes, and stays the same from step to step. */
  place: string;
  /** False while nothing has been stored here: whatever is shown is left over from earlier use. */
  set: boolean;
  num?: number;
  /** What the program takes the number for: 'd', or EOF. */ means?: string;
  to?: Target;
  /** Parts: fields, elements, or for a table pairs of key and value. `total` counts those not listed too. */
  items?: Value[];
  total?: number;
  shape?: number[];
  /** A data frame: the corner of it that was recorded. */
  grid?: { columns: string[]; index: string[]; rows: string[][] };
};
export type Obj = {
  id: string;
  where: "heap" | "stack" | "global" | "object";
  type: string;
  name?: string;
  value: Value;
  size?: number;
  address?: string;
  freed?: boolean;
  /** A Python object several names may share. */ shared?: boolean;
};
export type Frame = { call: number; name: string; path: string; line: number; vars: Value[]; result?: string };
export type State = {
  step: number;
  path: string;
  line: number;
  /** Innermost first. */ frames: Frame[];
  /** In a deep recursion the middle of the stack is left out: how many frames, and after which. */ gap?: {
    after: number;
    count: number;
  };
  globals: Value[];
  objects: Obj[];
  /** What the call that just ended gave back. */ returned?: {
    name: string;
    text: string;
    /** A generator gave it and waits. */ gave?: boolean;
  };
};
export type Call = {
  id: number;
  name: string;
  parent: number;
  depth: number;
  start: number;
  end: number;
  /** The caller's own step that made this call, not one of an earlier call it made on the same line. */
  from: number;
  /** Its own last step so far. */ now: number;
  open: boolean;
};
export type Event = {
  step: number;
  kind: "signal" | "crash" | "error" | "thread" | "fork" | "exec" | "cut" | "end";
  text: string;
};
/** Memory that was never freed: the line that asked for it, when it first did, how often, and how much is left. */
export type Leak = { step: number; path: string; line: number; name: string; count: number; bytes: number };
export type Write = { step: number; text: string; num?: number };
export type Ending = { ok: boolean; code: number | null; signal?: string; text: string };

/** Numbers that grow without being copied one by one. */
export class Column<A extends Int32Array | Float64Array | Uint8Array> {
  data: A;
  n = 0;
  private make: new (n: number) => A;
  constructor(make: new (n: number) => A, room = 1024) {
    this.make = make;
    this.data = new make(room);
  }
  room(n: number) {
    if (this.n + n <= this.data.length) return;
    const d = new this.make(Math.max(this.data.length * 2, this.n + n));
    d.set(this.data as any);
    this.data = d;
  }
  push(v: number) {
    if (this.n === this.data.length) this.room(1);
    this.data[this.n++] = v;
  }
}
/** The last position in a sorted list whose value is at most `v`, or -1. */
export function atMost(list: ArrayLike<number>, v: number, n = list.length) {
  let lo = -1;
  let hi = n - 1;
  while (lo < hi) {
    const m = (lo + hi + 1) >> 1;
    if (list[m] <= v) lo = m;
    else hi = m - 1;
  }
  return lo;
}

export abstract class Timeline {
  /** Files of the workspace, and their text as it was recorded. */
  files: string[] = [];
  sources: Record<string, string> = {};
  protected lines = new Column(Int32Array);
  protected fileOf = new Column(Int32Array);
  protected callOf = new Column(Int32Array);
  private stopList = new Column(Int32Array);
  calls: Call[] = [];
  events: Event[] = [];
  ending: Ending | null = null;
  /** More could be recorded: the program is waiting where the recording stopped. */
  paused = false;
  protected output = ["", ""];
  /** `step`: when it reached the screen. `by`: when it was printed, which is earlier for what had to wait in a buffer. */
  protected outputs: { step: number; by: number; error: boolean; from: number; to: number }[] = [];
  /** What waits in the program's buffer. An entry without `more` begins it anew. */
  private waiting: { step: number; text: string; more: boolean }[] = [];
  protected top = -1;

  get length() {
    return this.lines.n;
  }
  get stops(): Int32Array {
    return this.stopList.data.subarray(0, this.stopList.n);
  }
  /** The position among the stops of the last one at or before a step. */
  stopAt(step: number) {
    return Math.max(0, atMost(this.stopList.data, step, this.stopList.n));
  }
  line(n: number) {
    return this.lines.data[n];
  }
  path(n: number) {
    return this.files[this.fileOf.data[n]] ?? "";
  }
  call(n: number) {
    return this.calls[this.callOf.data[n]];
  }
  /** Steps with output, in order, for the marks on the track. */
  get printed() {
    return this.outputs;
  }
  /** What had been printed when step n was about to run, as pieces in the order they came. */
  printedBefore(n: number) {
    return this.outputs
      .filter((o) => o.step <= n)
      .map((o) => ({ error: o.error, text: this.output[+o.error].slice(o.from, o.to), step: o.step, by: o.by }));
  }
  /** What had been printed by then, but not reached the screen: at a terminal text waits for the end of its line. */
  held(n: number) {
    const pieces: { text: string; by: number }[] = [];
    for (let k = this.waiting.findLastIndex((w) => w.step <= n); k >= 0; k--) {
      const { step, text, more } = this.waiting[k];
      if (text) pieces.push({ text, by: step });
      if (!more) break;
    }
    return pieces.reverse();
  }

  protected addStep(line: number, file: number, call: number, stop: boolean) {
    const n = this.length;
    this.lines.push(line);
    this.fileOf.push(file);
    this.callOf.push(call);
    if (this.calls[call]) this.calls[call].now = n;
    for (let c = this.calls[call]; c; c = this.calls[c.parent]) {
      if (c.end === n) break;
      c.end = n;
    }
    if (stop) this.stopList.push(n);
    return n;
  }
  /** Makes a step worth a stop, whatever its line is. */
  protected stopAlsoAt(step: number) {
    const list = this.stopList;
    const i = atMost(list.data, step, list.n);
    if (step < 0 || step >= this.length || list.data[i] === step) return;
    list.push(step);
    list.data.copyWithin(i + 2, i + 1, list.n - 1);
    list.data[i + 1] = step;
  }
  /** It ended without a word from its recorder. */
  broke(why: string) {
    if (this.ending) return;
    this.paused = false;
    this.ending = { ok: false, code: null, text: why };
    this.event("crash", why);
  }
  protected addOutput(error: boolean, text: string) {
    const held = error ? [] : this.held(Infinity);
    if (held.length && text.startsWith(held.map((p) => p.text).join(""))) {
      for (const p of held) this.addPiece(false, p.text, p.by);
      text = text.slice(held.reduce((n, p) => n + p.text.length, 0));
      this.addHeld("", false);
    }
    if (text) this.addPiece(error, text, this.length);
  }
  private addPiece(error: boolean, text: string, by: number) {
    const e = +error;
    const step = this.length;
    const last = this.outputs.at(-1);
    const from = this.output[e].length;
    this.output[e] += text;
    if (last && last.step === step && last.by === by && last.error === error) last.to = this.output[e].length;
    else this.outputs.push({ step, by, error, from, to: this.output[e].length });
  }
  protected addHeld(text: string, more: boolean) {
    this.waiting.push({ step: this.length, text, more });
  }
  protected enter(name: string) {
    const parent = this.top;
    const id = this.calls.length;
    const from = parent < 0 ? this.length - 1 : this.calls[parent].now;
    this.calls.push({
      id,
      name,
      parent,
      depth: parent < 0 ? 0 : this.calls[parent].depth + 1,
      start: this.length,
      end: this.length,
      from,
      now: this.length,
      open: true,
    });
    return (this.top = id);
  }
  protected leave() {
    const c = this.calls[this.top];
    c.open = false;
    this.top = c.parent;
  }
  protected event(kind: Event["kind"], text: string, step = Math.max(0, this.length - 1)) {
    this.events.push({ step, kind, text });
  }

  /** Every time a line was about to run, as positions among the stops. */
  visits(path: string, line: number) {
    const file = this.files.indexOf(path);
    const out: number[] = [];
    for (let i = 0; i < this.stopList.n; i++) {
      const n = this.stopList.data[i];
      if (this.lines.data[n] === line && this.fileOf.data[n] === file) out.push(i);
    }
    return out;
  }
  /** The active calls at a step, innermost first, each with the step where it now stands. */
  protected stack(n: number) {
    const out: { call: Call; at: number }[] = [];
    let at = n;
    for (let c = this.call(n); c; c = this.calls[c.parent]) {
      out.push({ call: c, at });
      at = c.from;
    }
    return out;
  }

  /** What nobody freed. Python's memory frees itself. */
  leaks(): Leak[] {
    return [];
  }
  abstract state(n: number): State;
  /** The step whose piece of line last stored something here, or null when nothing has yet. */
  abstract lastWrite(place: string, n: number): number | null;
  /** Every step that changed the value, oldest first, with what it became. */
  abstract writes(place: string): Write[];
  /** More elements of an array than a state lists. */
  abstract part(place: string, from: number, count: number): Value[];
}
