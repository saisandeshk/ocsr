// Turns what the Python recorder writes (server/modules/trace/record.py) into a timeline.
//
// Every variable and every object has a log of what it has been. The state at a step is what each log said last at that
// moment, so any step can be shown at once, and "who changed this?" is a search in one log.
import { atMost, Timeline, type Frame, type Obj, type State, type Value, type Write } from "./timeline.ts";

type Ref = number | string | [number];
type More = { shape?: number[]; window?: number[]; of?: string; state?: string };
/** What the recorder says about an object: its type, how to read it, what it holds, how many, and more. */
type Thing = [type: string, kind: string, content: any, total: number, more?: More];

class Log<T> {
  steps: number[] = [];
  said: T[] = [];
  add(step: number, v: T) {
    // Two changes at the same step: only the last one could ever be seen.
    if (this.steps.at(-1) === step) this.said[this.said.length - 1] = v;
    else {
      this.steps.push(step);
      this.said.push(v);
    }
  }
  find(n: number) {
    return atMost(this.steps, n);
  }
  at(n: number): T | undefined {
    return this.said[this.find(n)];
  }
}

const DEEP = 60;
const NESTED = 5;

export class ObjectTimeline extends Timeline {
  /** The variables of every call, by name, in the order they came to be. */
  private vars: Map<string, Log<Ref | null>>[] = [];
  private things = new Map<number, Log<Thing>>();
  private results = new Map<number, { text: string; gave: boolean }>();
  private raised = "";

  constructor(sources: Record<string, string>) {
    super();
    this.sources = sources;
  }

  /* ── Reading ───────────────────────────────────────────────────────────── */

  /** Whole lines, each a record. */
  add(text: string) {
    for (const line of text.split("\n")) if (line) this.record(JSON.parse(line));
  }

  private record(r: any[]) {
    const n = this.length;
    switch (r[0]) {
      case "s": {
        for (const call in r[4])
          for (const name in r[4][call]) this.log(this.vars[+call], name).add(n, r[4][call][name]);
        for (const id in r[5]) this.log(this.things, +id).add(n, r[5][id]);
        this.addStep(r[2], r[1], this.top, !!r[3]);
        break;
      }
      case "c":
        this.enter(r[1]);
        this.vars.push(new Map());
        break;
      case "r":
        if (r[2] !== 2) this.results.set(this.top, { text: plain(r[1]), gave: r[2] === 1 });
        this.leave();
        break;
      case "o":
        this.addOutput(r[1] === 2, r[2]);
        break;
      case "f":
        this.files.push(r[1]);
        break;
      case "x":
        this.raised = r[2] ? `${r[1]}: ${r[2]}` : r[1];
        this.event("error", this.raised);
        break;
      case "n":
        this.event(r[1], r[2], n);
        break;
      case "p":
        this.paused = true;
        break;
      case "e":
        this.end(r[1], null, r[2]);
        break;
    }
  }
  private log<K, T>(all: Map<K, Log<T>>, key: K) {
    let l = all.get(key);
    if (!l) all.set(key, (l = new Log<T>()));
    return l;
  }

  /** The program has ended. The server says so itself when the recorder no longer could. */
  end(code: number | null, signal: string | null, why?: string | null) {
    if (this.ending) return;
    this.paused = false;
    if (why) {
      // The exception that nobody caught was marked where it was raised, and that is where the program really stopped.
      const raised = this.events.findLast((e) => e.kind === "error" && e.text === why);
      if (raised) raised.kind = "crash";
      else this.event("crash", why);
      this.stopAlsoAt((raised ?? this.events.at(-1)!).step);
    }
    const text = signal
      ? `Stopped by ${signal}`
      : why
        ? `Stopped by an error: ${why}`
        : code
          ? `Ended with exit code ${code}`
          : "Ended normally";
    this.ending = { ok: !code && !signal, code, signal: signal ?? undefined, text };
    if (!why) this.event("end", text);
  }

  /* ── Values ────────────────────────────────────────────────────────────── */

  private value(name: string, r: Ref, place: string, n: number, above: number[] = []): Value {
    if (Array.isArray(r)) return this.object(name, r[0], place, n, above);
    const v = (kind: Value["kind"], type: string, text: string, num?: number): Value => ({
      name,
      type,
      kind,
      text,
      place,
      set: true,
      num,
    });
    if (typeof r === "number") return v("number", "int", String(r), r);
    const text = r.slice(1);
    switch (r[0]) {
      case "s":
        return v("text", "str", quoted(text));
      case "f":
        return v("number", "float", text, text === "inf" ? Infinity : text === "-inf" ? -Infinity : Number(text));
      case "i":
        return v("number", "int", text, Number.isSafeInteger(Number(text)) ? Number(text) : undefined);
      case "b":
        return v("bool", "bool", text, text === "True" ? 1 : 0);
      case "z":
        return v("none", "NoneType", "None");
      default:
        return v("opaque", "", text);
    }
  }

  private object(name: string, id: number, place: string, n: number, above: number[]): Value {
    const t = this.things.get(id)?.at(n);
    const to = { state: "ok" as const, id: "o" + id };
    if (!t) return { name, type: "", kind: "opaque", text: "…", place, set: true };
    const [type, kind, content, total, more] = t;
    const inside = above.includes(id) || above.length >= NESTED;
    const path = [...above, id];
    const v = (k: Value["kind"], text: string, extra: Partial<Value> = {}): Value => ({
      name,
      type,
      kind: k,
      text,
      place,
      set: true,
      to,
      total,
      ...extra,
    });
    const item = (key: string, r: Ref, label = key) => this.value(label, r, `o${id}/${key}`, n, path);
    switch (kind) {
      case "l":
      case "u": {
        const [open, close] = type === "tuple" ? "()" : kind === "u" ? "{}" : "[]";
        if (inside) return v("array", `${open}…${close}`);
        const items = (content as Ref[]).map((r, i) => item(String(i), r, kind === "u" ? "" : String(i)));
        return v(
          "array",
          open +
            some(
              items.map((x) => x.text),
              total,
            ) +
            (type === "tuple" && total === 1 ? "," : "") +
            close,
          { items },
        );
      }
      case "d": {
        if (inside) return v("table", "{…}");
        const items = (content as [Ref, Ref][]).map(([k, r], i): Value => {
          const label = plain(k);
          const key = this.value("key", k, `o${id}/#${i}`, n, path);
          const value = item("=" + label, r, label);
          return {
            name: label,
            type: "",
            kind: "table",
            text: `${key.text}: ${short(value.text)}`,
            place: value.place,
            set: true,
            items: [key, value],
          };
        });
        return v(
          "table",
          `{${some(
            items.map((x) => x.text),
            total,
            6,
          )}}`,
          { items },
        );
      }
      case "s":
      case "c":
      case "g": {
        if (inside) return v("struct", kind === "s" ? `${type}(…)` : type);
        const items = (content as [string, Ref][]).map(([k, r]) => item(k, r));
        return v(
          "struct",
          kind === "g"
            ? `${type}, ${more?.state}`
            : kind === "c"
              ? type
              : `${type}(${some(
                  items.map((x) => `${x.name}=${short(x.text)}`),
                  total,
                  6,
                )})`,
          { items, ...(kind === "s" ? {} : { type: kind === "g" ? "generator" : "function" }) },
        );
      }
      case "a":
        return v("array", `${type} ${more!.shape!.join("×") || "scalar"}`, {
          type: `${type} ${more!.of}`,
          items: this.cells(id, content, more!.window!, more!.shape!),
          shape: more!.shape,
        });
      case "t":
        return v("table", `${type} ${more!.shape!.join("×")}`, {
          grid: { columns: content[0], index: content[1], rows: content[2] },
          shape: more!.shape,
        });
      default:
        return v("opaque", type);
    }
  }
  /** The recorded corner of an array, row by row. */
  private cells(id: number, flat: Ref[], window: number[], shape: number[], from = 0): Value[] {
    const [count, ...inner] = window;
    const each = inner.reduce((a, b) => a * b, 1);
    if (!window.length) return flat.map((r) => this.value("", r, `o${id}/0`, 0));
    return Array.from({ length: count }, (_, i): Value => {
      const at = from + i * each;
      if (!inner.length) return this.value(String(i), flat[at], `o${id}/${at}`, 0);
      const items = this.cells(id, flat, inner, shape.slice(1), at);
      return {
        name: String(i),
        type: "",
        kind: "array",
        text: `[${some(
          items.map((x) => x.text),
          shape[1],
        )}]`,
        place: `o${id}/${at}:${each}`,
        set: true,
        items,
        total: shape[1],
      };
    });
  }

  /* ── The whole state ───────────────────────────────────────────────────── */

  state(n: number): State {
    n = Math.max(0, Math.min(n, this.length - 1));
    const all = this.stack(n);
    const deep = all.length > DEEP + 40;
    const objects = new Map<number, Obj>();
    const queue: number[] = [];
    const follow = (r: Ref | null | undefined) => {
      if (Array.isArray(r)) queue.push(r[0]);
    };
    const frames = (deep ? [...all.slice(0, DEEP), ...all.slice(-8)] : all).map(({ call, at }): Frame => {
      const vars: Value[] = [];
      for (const [name, log] of this.vars[call.id]) {
        const r = log.at(n);
        if (r === undefined || r === null) continue;
        follow(r);
        vars.push(this.value(name, r, `v${call.id}/${name}`, n));
      }
      const result = call.end === n && !call.open ? this.results.get(call.id) : undefined;
      return {
        call: call.id,
        name: call.name,
        path: this.path(at),
        line: this.line(at),
        vars,
        ...(result ? { result: result.text } : {}),
      };
    });
    for (let q = 0; q < queue.length && objects.size < 500; q++) {
      const id = queue[q];
      const known = objects.get(id);
      const t = this.things.get(id)?.at(n);
      if (known) {
        known.shared = true;
        continue;
      }
      if (!t) continue;
      const value = this.object("", id, `o${id}`, n, []);
      objects.set(id, { id: "o" + id, where: "object", type: value.type, value });
      if ("lu".includes(t[1])) t[2].forEach(follow);
      else if ("dscg".includes(t[1])) for (const pair of t[2]) pair.forEach(follow);
    }
    const before =
      n > 0 && this.callOf.data[n - 1] !== this.callOf.data[n] ? this.calls[this.callOf.data[n - 1]] : undefined;
    const back =
      before && !before.open && before.end === n - 1 && before.parent === this.callOf.data[n]
        ? this.results.get(before.id)
        : undefined;
    return {
      step: n,
      path: this.path(n),
      line: this.line(n),
      frames,
      globals: [],
      objects: [...objects.values()],
      ...(deep ? { gap: { after: DEEP, count: all.length - DEEP - 8 } } : {}),
      ...(back ? { returned: { name: before!.name, text: back.text, gave: back.gave || undefined } } : {}),
    };
  }

  /* ── Who changed it ────────────────────────────────────────────────────── */

  /** The log a place belongs to, and what to look at in it. */
  private trail(place: string): { log: Log<any>; pick: (said: any) => Ref | null | undefined } | null {
    const cut = place.indexOf("/");
    const id = +place.slice(1, cut < 0 ? undefined : cut);
    const key = cut < 0 ? "" : place.slice(cut + 1);
    if (place[0] === "v") {
      const log = this.vars[id]?.get(key);
      return log ? { log, pick: (r) => r } : null;
    }
    const log = this.things.get(id);
    if (!log) return null;
    if (!key) return { log, pick: (t: Thing) => JSON.stringify(t) };
    if (key.includes(":")) {
      const [at, count] = key.split(":").map(Number);
      return { log, pick: (t: Thing) => JSON.stringify(t[2].slice(at, at + count)) };
    }
    return {
      log,
      pick: (t: Thing) =>
        t[1] === "d"
          ? t[2].find((p: Ref[]) => "=" + plain(p[0]) === key)?.[1]
          : Array.isArray(t[2]) && "scg".includes(t[1])
            ? t[2].find((p: [string, Ref]) => p[0] === key)?.[1]
            : t[2][+key],
    };
  }
  lastWrite(place: string, n: number): number | null {
    const t = this.trail(place);
    if (!t) return null;
    let i = t.log.find(n);
    if (i < 0) return null;
    const now = JSON.stringify(t.pick(t.log.said[i]));
    while (i > 0 && JSON.stringify(t.pick(t.log.said[i - 1])) === now) i--;
    return t.log.steps[i] > 0 ? t.log.steps[i] - 1 : null;
  }
  writes(place: string): Write[] {
    const t = this.trail(place);
    const out: Write[] = [];
    let before: string | undefined;
    t?.log.said.forEach((said, i) => {
      const r = t.pick(said);
      const now = JSON.stringify(r);
      if (now === before) return;
      before = now;
      const step = Math.max(0, t.log.steps[i] - 1);
      if (r === undefined || r === null) out.push({ step, text: "gone" });
      else {
        const v = place.includes("/")
          ? this.value("", r, place, t.log.steps[i])
          : this.object("", +place.slice(1), place, t.log.steps[i], []);
        out.push({ step, text: short(v.text, 48), num: v.num });
      }
    });
    return out;
  }
  part(): Value[] {
    return [];
  }
}

/* ── Writing values down ─────────────────────────────────────────────────── */

const short = (s: string, n = 40) => (s.length > n ? s.slice(0, n - 1) + "…" : s);
const some = (parts: string[], total: number, most = 12) =>
  parts
    .slice(0, most)
    .map((p) => short(p))
    .join(", ") + (total > most ? ", …" : "");
/** The way Python writes a string: what cannot be seen is written as its number. */
const quoted = (s: string) => {
  const q = s.includes("'") && !s.includes('"') ? '"' : "'";
  const number = (c: string) => {
    const n = c.codePointAt(0)!;
    const [mark, digits] = n < 0x100 ? ["\\x", 2] : n < 0x10000 ? ["\\u", 4] : ["\\U", 8];
    return mark + n.toString(16).padStart(digits as number, "0");
  };
  return (
    q +
    s
      .replace(
        /[\\\p{C}\p{Zl}\p{Zp}]|(?! )\p{Zs}/gu,
        (c) => ({ "\\": "\\\\", "\n": "\\n", "\r": "\\r", "\t": "\\t" })[c] ?? number(c),
      )
      .replaceAll(q, "\\" + q) +
    q
  );
};
/** A simple value in words. */
const plain = (r: Ref): string =>
  typeof r === "number"
    ? String(r)
    : Array.isArray(r)
      ? "…"
      : r === "z"
        ? "None"
        : r[0] === "s"
          ? quoted(r.slice(1))
          : r.slice(1);
