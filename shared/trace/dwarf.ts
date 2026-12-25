// Reads the debug information of a Linux program (ELF with DWARF 2 to 5, as gcc, clang, rustc and zig write it):
// which addresses belong to which lines, where every variable lives, and what every type looks like.
import type { Fn, Loc, Member, Program, Type, Var, View, Whole } from "./program.ts";

const text = new TextDecoder();
class Reader {
  d: Uint8Array;
  v: DataView;
  i: number;
  constructor(d: Uint8Array, i = 0) {
    this.d = d;
    this.v = new DataView(d.buffer, d.byteOffset, d.byteLength);
    this.i = i;
  }
  get end() {
    return this.i >= this.d.length;
  }
  u8() {
    return this.d[this.i++];
  }
  s8() {
    return this.v.getInt8(this.i++);
  }
  u16() {
    this.i += 2;
    return this.v.getUint16(this.i - 2, true);
  }
  s16() {
    this.i += 2;
    return this.v.getInt16(this.i - 2, true);
  }
  u32() {
    this.i += 4;
    return this.v.getUint32(this.i - 4, true);
  }
  s32() {
    this.i += 4;
    return this.v.getInt32(this.i - 4, true);
  }
  u64() {
    const lo = this.u32();
    return lo + this.u32() * 2 ** 32;
  }
  s64() {
    const lo = this.u32();
    return lo + this.s32() * 2 ** 32;
  }
  leb() {
    let r = 0;
    let m = 1;
    let b;
    do {
      b = this.d[this.i++];
      r += (b & 127) * m;
      m *= 128;
    } while (b & 128);
    return r;
  }
  sleb() {
    let r = 0;
    let m = 1;
    let b;
    do {
      b = this.d[this.i++];
      r += (b & 127) * m;
      m *= 128;
    } while (b & 128);
    return b & 64 ? r - m : r;
  }
  /** A coded number, exact also when a double cannot hold it. */
  whole(signed: boolean): number | bigint {
    const from = this.i;
    const near = signed ? this.sleb() : this.leb();
    if (Number.isSafeInteger(near)) return near;
    let v = 0n;
    for (let k = from; k < this.i; k++) v |= BigInt(this.d[k] & 127) << BigInt(7 * (k - from));
    return signed ? BigInt.asIntN(7 * (this.i - from), v) : v;
  }
  str() {
    const a = this.i;
    const e = this.d.indexOf(0, a);
    this.i = e + 1;
    return text.decode(this.d.subarray(a, e));
  }
  take(n: number) {
    this.i += n;
    return this.d.subarray(this.i - n, this.i);
  }
}

const whole = (v: number | bigint): Whole => (typeof v === "bigint" ? String(v) : Number(v));

/* ── The file ────────────────────────────────────────────────────────────── */

export type Section = {
  name: string;
  at: number;
  size: number;
  writable: boolean;
  loaded: boolean;
  code: boolean;
  empty: boolean;
  body: Uint8Array;
};
export type Elf = {
  machine: number;
  first: number;
  sections: Map<string, Section>;
  tls?: { size: number; align: number };
};
export function readElf(file: Uint8Array): Elf {
  const r = new Reader(file);
  if (r.u32() !== 0x464c457f || file[4] !== 2) throw new Error("This is not a 64-bit Linux program.");
  r.i = 18;
  const machine = r.u16();
  r.i = 32;
  const segments = r.u64();
  const table = r.u64();
  r.i = 54;
  const each = r.u16();
  const count = r.u16();
  const entry = r.u16();
  const n = r.u16();
  const names = r.u16();
  let first = Infinity;
  let tls: Elf["tls"];
  for (let i = 0; i < count; i++) {
    r.i = segments + i * each;
    const kind = r.u32();
    r.i += 12;
    const at = r.u64();
    r.i += 16;
    const size = r.u64();
    const align = r.u64();
    if (kind === 1) first = Math.min(first, at);
    if (kind === 7) tls = { size, align };
  }
  const raw = Array.from({ length: n }, (_, i) => {
    r.i = table + i * entry;
    const name = r.u32();
    const type = r.u32();
    const flags = r.u64();
    const at = r.u64();
    const from = r.u64();
    const size = r.u64();
    return { name, type, flags, at, from, size };
  });
  const strings = new Reader(file);
  const sections = new Map<string, Section>();
  for (const s of raw) {
    strings.i = raw[names].from + s.name;
    const name = strings.str();
    const empty = s.type === 8;
    if (s.flags & 0x800) throw new Error("The debug information is compressed. Build with -gz=none.");
    sections.set(name, {
      name,
      at: s.at,
      size: s.size,
      writable: !!(s.flags & 1),
      loaded: !!(s.flags & 2),
      code: !!(s.flags & 4),
      empty,
      body: empty ? new Uint8Array() : file.subarray(s.from, s.from + s.size),
    });
  }
  return { machine, first, sections, tls };
}

/* ── Debug entries ───────────────────────────────────────────────────────── */

const AT: Record<number, string> = {
  0x02: "location",
  0x03: "name",
  0x0b: "size",
  0x0c: "bitOffset",
  0x0d: "bitSize",
  0x10: "lines",
  0x11: "low",
  0x12: "high",
  0x13: "language",
  0x15: "discr",
  0x16: "discrValue",
  0x1b: "dir",
  0x1d: "container",
  0x1c: "value",
  0x22: "inline",
  0x25: "producer",
  0x2f: "upper",
  0x31: "origin",
  0x34: "artificial",
  0x36: "convention",
  0x37: "count",
  0x38: "offset",
  0x3a: "file",
  0x3b: "line",
  0x3c: "declaration",
  0x3e: "encoding",
  0x3f: "external",
  0x40: "frame",
  0x47: "specification",
  0x49: "type",
  0x55: "ranges",
  0x6b: "dataBit",
  0x6e: "linkage",
  0x72: "strBase",
  0x73: "addrBase",
  0x74: "rangeBase",
  0x8b: "defaulted",
  0x8c: "placeBase",
};
const T = {
  array: 1,
  class: 2,
  enum: 4,
  param: 5,
  block: 0x0b,
  member: 0x0d,
  pointer: 0x0f,
  reference: 0x10,
  unit: 0x11,
  struct: 0x13,
  subroutine: 0x15,
  typedef: 0x16,
  union: 0x17,
  variant: 0x19,
  inheritance: 0x1c,
  memberPointer: 0x1f,
  range: 0x21,
  base: 0x24,
  const: 0x26,
  enumerator: 0x28,
  function: 0x2e,
  inlined: 0x1d,
  templateType: 0x2f,
  variable: 0x34,
  volatile: 0x35,
  restrict: 0x37,
  variantPart: 0x33,
  namespace: 0x39,
  unspecified: 0x3b,
  rvalue: 0x42,
  atomic: 0x47,
};
type Unit = {
  at: number;
  next: number;
  version: number;
  abbrevs: number;
  body: number;
  root?: Die;
  strBase: number;
  addrBase: number;
  rangeBase: number;
  placeBase: number;
};
type Die = { tag: number; at: number; kids: Die[]; parent: Die | null; unit: Unit; [attribute: string]: any };
type Abbrev = { tag: number; kids: boolean; attrs: [string | undefined, number, number][] };

class Entries {
  units: Unit[] = [];
  at = new Map<number, Die>();
  elf: Elf;
  private info: Reader;
  private strings = new Map<number, string>();
  private tables = new Map<number, Map<number, Abbrev>>();
  constructor(elf: Elf) {
    this.elf = elf;
    const s = elf.sections.get(".debug_info");
    if (!s) throw new Error("This program has no debug information.");
    const r = (this.info = new Reader(s.body));
    while (!r.end) {
      const at = r.i;
      const length = r.u32();
      const end = r.i + length;
      const version = r.u16();
      let abbrevs;
      if (version >= 5) {
        r.u8();
        r.u8();
        abbrevs = r.u32();
      } else {
        abbrevs = r.u32();
        r.u8();
      }
      this.units.push({
        at,
        next: end,
        version,
        abbrevs,
        body: r.i,
        strBase: 8,
        addrBase: 8,
        rangeBase: 12,
        placeBase: 12,
      });
      r.i = end;
    }
  }
  private section(name: string) {
    return new Reader(this.elf.sections.get(name)?.body ?? new Uint8Array());
  }
  private string(section: string, at: number) {
    const key = at * 2 + (section === ".debug_str" ? 0 : 1);
    let s = this.strings.get(key);
    if (s === undefined) {
      const r = this.section(section);
      r.i = at;
      this.strings.set(key, (s = r.str()));
    }
    return s;
  }
  private table(at: number) {
    let t = this.tables.get(at);
    if (t) return t;
    t = new Map();
    const a = this.section(".debug_abbrev");
    a.i = at;
    for (let code; (code = a.leb());) {
      const tag = a.leb();
      const kids = !!a.u8();
      const attrs: Abbrev["attrs"] = [];
      for (;;) {
        const n = a.leb();
        const f = a.leb();
        const v = f === 0x21 ? a.sleb() : 0;
        if (!n && !f) break;
        attrs.push([AT[n], f, v]);
      }
      t.set(code, { tag, kids, attrs });
    }
    this.tables.set(at, t);
    return t;
  }
  private value(u: Unit, form: number, implicit: number, wanted: boolean): any {
    const r = this.info;
    const indexed = (i: number) => () => {
      const o = this.section(".debug_str_offsets");
      o.i = u.strBase + i * 4;
      return this.string(".debug_str", o.u32());
    };
    const address = (i: number) => {
      const o = this.section(".debug_addr");
      o.i = u.addrBase + i * 8;
      return o.u64();
    };
    switch (form) {
      case 0x01:
      case 0x20:
        return r.u64();
      case 0x07: {
        const v = r.v.getBigInt64((r.i += 8) - 8, true);
        return Number.isSafeInteger(Number(v)) ? Number(v) : v;
      }
      case 0x05:
        return r.u16();
      case 0x06:
      case 0x17:
        return r.u32();
      case 0x0b:
      case 0x0c:
        return r.u8();
      case 0x0d:
        return r.whole(true);
      case 0x0f:
        return r.whole(false);
      case 0x1e:
        return r.take(16);
      case 0x08:
        return r.str();
      case 0x0e: {
        const at = r.u32();
        return wanted ? () => this.string(".debug_str", at) : 0;
      }
      case 0x1f: {
        const at = r.u32();
        return wanted ? () => this.string(".debug_line_str", at) : 0;
      }
      case 0x0a:
        return r.take(r.u8());
      case 0x03:
        return r.take(r.u16());
      case 0x04:
        return r.take(r.u32());
      case 0x09:
      case 0x18:
        return r.take(r.leb());
      case 0x11:
        return u.at + r.u8();
      case 0x12:
        return u.at + r.u16();
      case 0x13:
        return u.at + r.u32();
      case 0x14:
        return u.at + r.u64();
      case 0x15:
        return u.at + r.leb();
      case 0x10:
        return r.u32();
      case 0x19:
        return true;
      case 0x21:
        return implicit;
      case 0x1a:
        return indexed(r.leb());
      case 0x25:
        return indexed(r.u8());
      case 0x26:
        return indexed(r.u16());
      case 0x27:
        return indexed(r.u8() + r.u16() * 256);
      case 0x28:
        return indexed(r.u32());
      case 0x1b:
        return address(r.leb());
      case 0x29:
        return address(r.u8());
      case 0x2a:
        return address(r.u16());
      case 0x2b:
        return address(r.u8() + r.u16() * 256);
      case 0x2c:
        return address(r.u32());
      case 0x22:
      case 0x23: {
        const i = r.leb();
        return { index: i };
      }
      case 0x16:
        return this.value(u, r.leb(), implicit, wanted);
      default:
        throw new Error(`The debug information uses a form this reader does not know (0x${form.toString(16)}).`);
    }
  }
  /** Reads one unit, or only its first entry. */
  read(u: Unit, onlyRoot = false) {
    if (u.root && !(onlyRoot === false && u.root.partial)) return u.root;
    const r = this.info;
    const table = this.table(u.abbrevs);
    const top: Die = { tag: 0, at: 0, kids: [], parent: null, unit: u };
    let into: Die = top;
    r.i = u.body;
    while (r.i < u.next) {
      const at = r.i;
      const code = r.leb();
      if (!code) {
        into = into.parent!;
        if (!into || into === top) break;
        continue;
      }
      const a = table.get(code)!;
      const die: Die = { tag: a.tag, at, kids: [], parent: into, unit: u };
      for (const [name, form, implicit] of a.attrs) {
        const v = this.value(u, form, implicit, name !== undefined);
        if (name === undefined) continue;
        if (name === "high" && form !== 0x01 && form !== 0x1b && !(form >= 0x29 && form <= 0x2c)) die.highIsSize = true;
        die[name] = v;
      }
      if (into === top) {
        if (die.strBase) u.strBase = die.strBase;
        if (die.addrBase) u.addrBase = die.addrBase;
        if (die.rangeBase) u.rangeBase = die.rangeBase;
        if (die.placeBase) u.placeBase = die.placeBase;
        if (onlyRoot) {
          die.partial = true;
          return (u.root = die);
        }
      }
      if (die.highIsSize) die.high += die.low;
      into.kids.push(die);
      this.at.set(at, die);
      if (a.kids) into = die;
    }
    return (u.root = top.kids[0]);
  }
  find(at: number): Die | undefined {
    const d = this.at.get(at);
    if (d) return d;
    const u = this.units.find((x) => at >= x.at && at < x.next);
    if (u && (!u.root || u.root.partial)) {
      this.read(u);
      return this.at.get(at);
    }
  }
  ranges(d: Die): [number, number][] {
    if (d.low !== undefined && d.high !== undefined) return [[d.low, d.high]];
    if (d.ranges === undefined) return [];
    const u = d.unit;
    const list: [number, number][] = [];
    let base = u.root?.low || 0;
    if (u.version < 5) {
      const r = this.section(".debug_ranges");
      r.i = d.ranges;
      for (;;) {
        const a = r.u64();
        const b = r.u64();
        if (!a && !b) return list;
        if (a > 2 ** 63) base = b;
        else list.push([base + a, base + b]);
      }
    }
    const r = this.section(".debug_rnglists");
    const index = (i: number) => {
      const o = this.section(".debug_addr");
      o.i = u.addrBase + i * 8;
      return o.u64();
    };
    if (typeof d.ranges === "object") {
      r.i = u.rangeBase + d.ranges.index * 4;
      r.i = u.rangeBase + r.u32();
    } else r.i = d.ranges;
    for (;;) {
      const k = r.u8();
      if (k === 0) return list;
      if (k === 1) base = index(r.leb());
      else if (k === 2) list.push([index(r.leb()), index(r.leb())]);
      else if (k === 3) {
        const a = index(r.leb());
        list.push([a, a + r.leb()]);
      } else if (k === 4) {
        const a = r.leb();
        list.push([base + a, base + r.leb()]);
      } else if (k === 5) base = r.u64();
      else if (k === 6) list.push([r.u64(), r.u64()]);
      else if (k === 7) {
        const a = r.u64();
        list.push([a, a + r.leb()]);
      } else return list;
    }
  }
  /** What a variable's list of places says: from which address to which, and how to find it then. */
  places(d: Die): [number, number, Uint8Array][] {
    const u = d.unit;
    const list: [number, number, Uint8Array][] = [];
    let base = u.root?.low || 0;
    if (u.version < 5) {
      const r = this.section(".debug_loc");
      r.i = d.location;
      for (;;) {
        const a = r.u64();
        const b = r.u64();
        if (!a && !b) return list;
        if (a > 2 ** 63) base = b;
        else list.push([base + a, base + b, r.take(r.u16())]);
      }
    }
    const r = this.section(".debug_loclists");
    const index = (i: number) => {
      const o = this.section(".debug_addr");
      o.i = u.addrBase + i * 8;
      return o.u64();
    };
    if (typeof d.location === "object") {
      r.i = u.placeBase + d.location.index * 4;
      r.i = u.placeBase + r.u32();
    } else r.i = d.location;
    for (;;) {
      const k = r.u8();
      let a = 0;
      let b = 0;
      if (k === 0) return list;
      if (k === 1) base = index(r.leb());
      else if (k === 6) base = r.u64();
      else if (k === 9) (r.leb(), r.leb());
      else {
        if (k === 2) [a, b] = [index(r.leb()), index(r.leb())];
        else if (k === 3) b = (a = index(r.leb())) + r.leb();
        else if (k === 4) [a, b] = [base + r.leb(), base + r.leb()];
        else if (k === 5) b = Infinity;
        else if (k === 7) [a, b] = [r.u64(), r.u64()];
        else if (k === 8) b = (a = r.u64()) + r.leb();
        else return list;
        list.push([a, b, r.take(r.leb())]);
      }
    }
  }
  /** An attribute of the entry, or of the declaration it completes. */
  get(d: Die | undefined, name: string): any {
    for (let n = 0; d && n < 5; n++) {
      if (d[name] !== undefined) {
        const v = d[name];
        return typeof v === "function" ? (d[name] = v()) : v;
      }
      d = d.specification ? this.find(d.specification) : d.origin ? this.find(d.origin) : undefined;
    }
  }
}

/* ── Lines ───────────────────────────────────────────────────────────────── */

/** `starts`: a statement begins here. Between those the compiler goes back and forth. */
type Row = { at: number; file: string; line: number; end: boolean; starts: boolean };
const joined = (dir: string, name: string) => {
  const parts: string[] = [];
  for (const p of (name.startsWith("/") ? name : dir + "/" + name).split("/"))
    if (p === "..") parts.pop();
    else if (p && p !== ".") parts.push(p);
  return "/" + parts.join("/");
};
/** `files`: the numbers other parts of the debug information call them by. */
function readLines(elf: Elf, offset: number, home: string): { rows: Row[]; files: string[] } {
  const r = new Reader(elf.sections.get(".debug_line")!.body, offset);
  const string = (section: string, at: number) => new Reader(elf.sections.get(section)!.body, at).str();
  const rows: Row[] = [];
  const end = r.u32() + r.i;
  const version = r.u16();
  if (version >= 5) r.i += 2;
  const program = r.u32() + r.i;
  const step = r.u8();
  if (version >= 4) r.u8();
  const usual = !!r.u8();
  const base = r.s8();
  const range = r.u8();
  const first = r.u8();
  const lengths = r.take(first - 1);
  const files: string[] = [];
  if (version >= 5) {
    const entries = () => {
      const forms: [number, number][] = [];
      for (let n = r.u8(); n--;) forms.push([r.leb(), r.leb()]);
      return Array.from({ length: r.leb() }, () => {
        let name = "";
        let dir = 0;
        for (const [what, form] of forms) {
          let v: any;
          switch (form) {
            case 0x08:
              v = r.str();
              break;
            case 0x0e:
              v = string(".debug_str", r.u32());
              break;
            case 0x1f:
              v = string(".debug_line_str", r.u32());
              break;
            case 0x0b:
              v = r.u8();
              break;
            case 0x05:
              v = r.u16();
              break;
            case 0x06:
              v = r.u32();
              break;
            case 0x0f:
              v = r.leb();
              break;
            case 0x1e:
              v = r.take(16);
              break;
            default:
              v = r.take(r.leb());
          }
          if (what === 1) name = v;
          else if (what === 2) dir = v;
        }
        return { name, dir };
      });
    };
    const dirs = entries().map((d) => joined(home, d.name));
    for (const f of entries()) files.push(joined(dirs[f.dir] ?? home, f.name));
  } else {
    const dirs = [home];
    for (let s; (s = r.str());) dirs.push(joined(home, s));
    files.push("");
    for (let s; (s = r.str());) {
      const d = r.leb();
      r.leb();
      r.leb();
      files.push(joined(dirs[d] ?? home, s));
    }
  }
  r.i = program;
  let at = 0;
  let file = 1;
  let line = 1;
  let starts = usual;
  const row = (last = false) => rows.push({ at, file: files[file] ?? "", line, end: last, starts });
  while (r.i < end) {
    const op = r.u8();
    if (op >= first) {
      const n = op - first;
      at += Math.floor(n / range) * step;
      line += base + (n % range);
      row();
    } else if (op === 0) {
      const n = r.leb();
      const next = r.i + n;
      const sub = r.u8();
      if (sub === 1) {
        row(true);
        at = 0;
        file = 1;
        line = 1;
        starts = usual;
      } else if (sub === 2) at = r.u64();
      r.i = next;
    } else if (op === 1) row();
    else if (op === 2) at += r.leb() * step;
    else if (op === 3) line += r.sleb();
    else if (op === 4) file = r.leb();
    else if (op === 6) starts = !starts;
    else if (op === 8) at += Math.floor((255 - first) / range) * step;
    else if (op === 9) at += r.u16();
    else for (let n = lengths[op - 1]; n > 0; n--) r.leb();
  }
  return { rows, files };
}

/** For whoever has only addresses: the line behind one, and the name that begins there. */
export function places(file: Uint8Array) {
  const elf = readElf(file);
  const rows: Row[] = [];
  const lines = elf.sections.get(".debug_line")?.body;
  // Before the fifth version, a file is named from the folder that its unit was compiled in.
  const homes = new Map<number, string>();
  if (elf.sections.has(".debug_info")) {
    const e = new Entries(elf);
    for (const u of e.units) {
      const root = e.read(u, true);
      if (root?.lines !== undefined) homes.set(root.lines, String(e.get(root, "dir") ?? "/"));
    }
  }
  for (let at = 0; lines && at + 4 < lines.length;) {
    for (const r of readLines(elf, at, homes.get(at) ?? "/").rows) rows.push(r);
    at += new Reader(lines, at).u32() + 4;
  }
  // Where one stretch of code ends, another one may begin.
  rows.sort((a, b) => a.at - b.at || Number(b.end) - Number(a.end));
  const names = new Map<number, string>();
  const spans: { name: string; at: number; size: number }[] = [];
  for (const s of symbols(elf)) {
    if (s.name && !names.has(s.at)) names.set(s.at, s.name);
    if (s.name && s.size) spans.push(s);
  }
  spans.sort((a, b) => a.at - b.at);
  return {
    name: (at: number) => names.get(at) ?? "",
    /** The function that an address lies in. */
    within(at: number) {
      const s = before(spans, at);
      return s && at < s.at + s.size ? s.name : "";
    },
    line(at: number) {
      const r = before(rows, at);
      return r && !r.end && r.line ? { file: r.file, line: r.line } : undefined;
    },
  };
}
/** The last one that begins at an address or in front of it. */
function before<T extends { at: number }>(list: T[], at: number): T | undefined {
  let [low, high] = [0, list.length];
  while (low < high) {
    const mid = (low + high) >> 1;
    if (list[mid].at <= at) low = mid + 1;
    else high = mid;
  }
  return list[low - 1];
}

/* ── Where frames begin ──────────────────────────────────────────────────── */

type Rule = { at: number; reg: number; off: number; saved: [number, number][] };
function readFrames(elf: Elf, wanted: (low: number) => boolean) {
  const s = elf.sections.get(".eh_frame");
  const rules = new Map<number, Rule[]>();
  if (!s) return rules;
  const r = new Reader(s.body);
  const pointer = (enc: number) => {
    const at = s.at + r.i;
    const f = enc & 15;
    const v =
      f === 0x0b
        ? r.s32()
        : f === 0x03
          ? r.u32()
          : f === 0x0c || f === 0x04 || f === 0
            ? r.s64()
            : f === 0x0a
              ? r.s16()
              : f === 0x02
                ? r.u16()
                : f === 1
                  ? r.leb()
                  : r.sleb();
    return enc & 0x10 ? v + at : v;
  };
  const commons = new Map<number, { code: number; data: number; enc: number; start: [number, number] }>();
  while (!r.end) {
    const start = r.i;
    const length = r.u32();
    if (!length) break;
    const end = r.i + length;
    const idAt = r.i;
    const id = r.u32();
    if (id === 0) {
      r.u8();
      const aug = r.str();
      const code = r.leb();
      const data = r.sleb();
      r.leb();
      let enc = 0;
      if (aug[0] === "z") {
        r.leb();
        for (const c of aug.slice(1))
          if (c === "R") enc = r.u8();
          else if (c === "P") pointer(r.u8() & ~0x80);
          else if (c === "L") r.u8();
      }
      commons.set(start, { code, data, enc, start: [r.i, end] });
    } else {
      const c = commons.get(idAt - id)!;
      const low = pointer(c.enc);
      pointer(c.enc & 15);
      const extra = r.leb();
      r.i += extra;
      if (wanted(low)) {
        const rows: Rule[] = [];
        const from = r.i;
        let now: Rule = { at: low, reg: 7, off: 8, saved: [] };
        let first = now;
        const kept: Rule[] = [];
        const move = (at: number) => {
          rows.push(now);
          now = { ...now, saved: [...now.saved], at };
        };
        const save = (reg: number, off: number) => {
          now.saved = [...now.saved.filter((x) => x[0] !== reg), [reg, off]];
        };
        const run = (a: number, b: number) => {
          for (r.i = a; r.i < b;) {
            const op = r.u8();
            const low6 = op & 63;
            if (op >> 6 === 1) move(now.at + low6 * c.code);
            else if (op >> 6 === 2) save(low6, r.leb() * c.data);
            else if (op >> 6 === 3) now.saved = now.saved.filter((x) => x[0] !== low6);
            else if (op === 0x01) move(pointer(c.enc));
            else if (op === 0x02) move(now.at + r.u8() * c.code);
            else if (op === 0x03) move(now.at + r.u16() * c.code);
            else if (op === 0x04) move(now.at + r.u32() * c.code);
            else if (op === 0x05) save(r.leb(), r.leb() * c.data);
            else if (op === 0x06 || op === 0x07 || op === 0x08) r.leb();
            else if (op === 0x09) {
              r.leb();
              r.leb();
            } else if (op === 0x0a) kept.push({ ...now });
            else if (op === 0x0b) {
              const k = kept.pop() ?? first;
              now = { ...k, at: now.at };
            } else if (op === 0x0c) {
              now.reg = r.leb();
              now.off = r.leb();
            } else if (op === 0x0d) now.reg = r.leb();
            else if (op === 0x0e) now.off = r.leb();
            else if (op === 0x0f) {
              r.take(r.leb());
              now.reg = -1;
            } else if (op === 0x10 || op === 0x16) {
              r.leb();
              r.take(r.leb());
            } else if (op === 0x11) save(r.leb(), r.sleb() * c.data);
            else if (op === 0x12) {
              now.reg = r.leb();
              now.off = r.sleb() * c.data;
            } else if (op === 0x13) now.off = r.sleb() * c.data;
            else if (op === 0x2e) r.leb();
          }
        };
        run(...c.start);
        first = { ...now };
        run(from, end);
        rows.push(now);
        rules.set(
          low,
          rows.filter((x, i) => rows[i + 1]?.at !== x.at),
        );
      }
    }
    r.i = end;
  }
  return rules;
}

/** Whether a function has a variable whose place changes. */
const listed = (d: Die, params: boolean): boolean =>
  d.kids.some(
    (k) =>
      (((params && k.tag === T.param) || k.tag === T.variable) &&
        k.location !== undefined &&
        !(k.location instanceof Uint8Array)) ||
      ((k.tag === T.block || k.tag === T.inlined) && listed(k, params)),
  );

/** What the first instructions of a function say about its frame.
 *  A function with wide values (AVX) moves its frame down to a round address. How far that is from the frame's usual top
 *  differs from call to call, so its places are counted from the round address instead. Every stop can work that out
 *  from a register, as (register + offset) & mask. */
type Opening = {
  /** 0 when nothing is rounded: the places are counted from the usual top. */
  mask: number;
  /** The offset from the stack pointer where the function is entered, and from rbp in its body. */
  entry: number;
  body: number;
  /** What a place relative to rbp, to the stack pointer or to the usual top is, relative to the round address. */
  fp?: number;
  sp?: number;
  top?: number;
};
function openingOf(code: Uint8Array): Opening | undefined {
  let i = 0;
  const is = (...b: number[]) => b.every((x, k) => code[i + k] === x) && (i += b.length) > 0;
  const s8 = () => (code[i++] << 24) >> 24;
  const s32 = () => code[i++] | (code[i++] << 8) | (code[i++] << 16) | (code[i++] << 24);
  const push = () =>
    (code[i] & 0xf8) === 0x50 ? (i += 1) > 0 : code[i] === 0x41 && (code[i + 1] & 0xf8) === 0x50 ? (i += 2) > 0 : false;
  const and = () => (is(0x48, 0x83, 0xe4) ? s8() : is(0x48, 0x81, 0xe4) ? s32() : 0); // and $mask, %rsp
  is(0xf3, 0x0f, 0x1e, 0xfa); // endbr64
  if (is(0x4c, 0x8d, 0x54, 0x24, 0x08)) {
    // lea 8(%rsp), %r10: parts of the frame have a size that only the program knows. Then rbp lies at a fixed distance, and the usual top is kept in the frame.
    const mask = and();
    if (!mask || !is(0x41, 0xff, 0x72, 0xf8) || !is(0x55) || !is(0x48, 0x89, 0xe5)) return;
    for (let kept = -24; ; kept -= 8)
      if (is(0x41, 0x52)) return { mask, entry: 0, body: 16, fp: -16, top: kept };
      else if (!push()) return;
  }
  if (!is(0x55) || !is(0x48, 0x89, 0xe5)) return;
  let before = 0;
  while (push()) before += 8;
  const mask = and();
  let room = 0;
  for (;;)
    if (push()) room += 8;
    else if (is(0x48, 0x83, 0xec)) room += s8();
    else if (is(0x48, 0x81, 0xec)) room += s32();
    else if (is(0x48, 0x83, 0xc4)) room -= s8();
    else if (is(0x4c, 0x8d, 0x9c, 0x24)) {
      room -= s32(); // a large frame is taken page by page, in a loop
      if (!is(0x48, 0x81, 0xec, 0, 16, 0, 0, 0x48, 0x83, 0x0c, 0x24, 0, 0x4c, 0x39, 0xdc, 0x75, 0xef)) return;
    } else if (!is(0x48, 0x83, 0x0c, 0x24, 0)) break;
  // gcc sometimes prepares for rounding, finds that it is not needed, and still counts from the stack pointer.
  return mask
    ? { mask, entry: -8 - before, body: -before, sp: -room }
    : { mask, entry: 8, body: 16, sp: -16 - before - room };
}

/* ── Names, as the programmer wrote them ─────────────────────────────────── */

const defaults =
  /^(std::)?(__cxx11::)?(allocator|less|hash|equal_to|char_traits|default_delete|deque|vector)<|^(alloc::alloc::)?Global$/;
/** "std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> >" becomes "string". */
export function tidy(name: string): string {
  const open = name.indexOf("<");
  if (open < 0 || name.startsWith("operator")) return name.replace(/^(std|alloc|core|hashbrown)::(\w+::)*/, "");
  const args: string[] = [];
  let depth = 0;
  let from = open + 1;
  let end = name.length;
  for (let i = open; i < name.length; i++) {
    const c = name[i];
    if (c === "<" || c === "(") depth++;
    else if (c === ">" || c === ")") {
      if (name[i - 1] === "-") continue;
      if (--depth === 0) {
        args.push(name.slice(from, i));
        end = i;
        break;
      }
    } else if (c === "," && depth === 1) {
      args.push(name.slice(from, i));
      from = i + 1;
    }
  }
  const head = name.slice(0, open).replace(/^(std|alloc|core|hashbrown)::(\w+::)*/, "");
  const rest = name.slice(end + 1);
  const parts = args.map((a) => a.trim());
  if (head === "basic_string" || head === "basic_string_view")
    return (parts[0] === "char" ? "" : tidy(parts[0]) + " ") + head.slice(6) + rest;
  const kept = parts.filter((a, i) => i === 0 || !defaults.test(a));
  return `${head}<${kept.map(tidy).join(", ")}>${rest ? tidy(rest) : ""}`;
}

/* ── Types ───────────────────────────────────────────────────────────────── */

class Types {
  list: Type[] = [];
  private e: Entries;
  private known = new Map<number, number>();
  private locate: (e: Uint8Array | undefined) => Loc | undefined;
  constructor(e: Entries, locate: Types["locate"]) {
    this.e = e;
    this.locate = locate;
  }
  private qualified(d: Die) {
    let s = String(this.e.get(d, "name") ?? "");
    for (let p = d.parent; p; p = p.parent)
      if (p.tag === T.namespace || p.tag === T.struct || p.tag === T.class) {
        const n = this.e.get(p, "name");
        if (n) s = n + "::" + s;
      }
    return s;
  }
  private put(t: Type) {
    this.list.push(t);
    return this.list.length - 1;
  }
  size(i: number): number {
    const t = this.list[i];
    return !t
      ? 0
      : t.k === "alias"
        ? this.size(t.to)
        : t.k === "array"
          ? t.counts.reduce<number>((n, c) => n * (typeof c === "number" ? Math.max(c, 0) : 0), this.size(t.of))
          : t.size;
  }
  strip(i: number): Type | undefined {
    let t = this.list[i];
    while (t?.k === "alias") t = this.list[t.to];
    return t;
  }
  private align(i: number): number {
    const t = this.strip(i);
    if (!t) return 1;
    if (t.k === "array") return this.align(t.of);
    if (t.k === "struct") return Math.max(1, ...t.members.map((m) => this.align(m.type)));
    return Math.min(16, Math.max(1, t.size));
  }
  /** The index of a type. Nothing at all is "void", index -1. */
  of(at: number | undefined): number {
    if (at === undefined) return -1;
    const old = this.known.get(at);
    if (old !== undefined) return old;
    const d = this.e.find(at);
    if (!d) return -1;
    const i = this.put({ k: "opaque", name: this.early(d), size: 0 });
    this.known.set(at, i);
    this.list[i] = this.make(d);
    return i;
  }
  /** What a type will be called, for pointers to it that are read before it is complete. */
  private early(d: Die) {
    const raw = String(this.e.get(d, "name") ?? "");
    return d.tag === T.typedef || d.tag === T.enum || d.tag === T.base
      ? tidy(raw)
      : d.tag === T.struct || d.tag === T.class || d.tag === T.union
        ? /^\w+$/.test(raw) && this.inC(d)
          ? `${d.tag === T.union ? "union" : "struct"} ${raw}`
          : tidy(raw) || (d.tag === T.union ? "union" : "struct")
        : "?";
  }
  private name(i: number) {
    return i < 0 ? "void" : this.list[i].name;
  }
  private make(d: Die): Type {
    const e = this.e;
    const name = String(e.get(d, "name") ?? "");
    const size = Number(d.size ?? 0);
    switch (d.tag) {
      case T.base: {
        const enc = d.encoding;
        const bits = { name, size, ...(d.bitSize && d.bitSize < size * 8 ? { width: Number(d.bitSize) } : {}) };
        if (enc === 2) return { k: "bool", ...bits };
        const quad = /128$/.test(name) ? ({ format: "quad" } as const) : {};
        if (enc === 3) return { k: "complex", name, size, ...quad };
        if (enc === 0x80 && /^complex /.test(name))
          return { k: "complex", name, size, signed: !/unsigned/.test(name), format: "int" };
        if (enc === 4)
          return { k: "float", name, size, ...(size === 2 && /bf/i.test(name) ? { format: "brain" } : quad) };
        if (enc === 0x0f) return { k: "float", name, size, format: "decimal" };
        if (enc === 0x10 || ((enc === 6 || enc === 8) && /^(char|char8_t)$/.test(name)))
          return { k: "char", signed: enc === 6, ...bits };
        return { k: "int", signed: enc === 5 || enc === 6, ...bits };
      }
      case T.typedef: {
        const to = this.of(d.type);
        const inner =
          d.parent &&
          (d.parent.tag === T.struct || d.parent.tag === T.class) &&
          /^(std|__gnu_cxx)::/.test(this.qualified(d));
        return { k: "alias", name: inner ? this.name(to) : tidy(name), size: 0, to };
      } // element_type, value_type and the like mean nothing to a reader
      case T.const:
      case T.volatile:
      case T.restrict:
      case T.atomic: {
        const to = this.of(d.type);
        const word =
          d.tag === T.const ? "const " : d.tag === T.volatile ? "volatile " : d.tag === T.atomic ? "_Atomic " : "";
        const n = this.name(to);
        const pointer = this.list[to]?.k === "pointer";
        return {
          k: "alias",
          name: pointer && word ? n + (n.endsWith("*") ? "" : " ") + word.trim() : word + n,
          size: 0,
          to,
        };
      }
      case T.pointer:
      case T.reference:
      case T.rvalue: {
        const target = d.type === undefined ? undefined : e.find(d.type);
        const sign = d.tag === T.pointer ? "*" : d.tag === T.reference ? "&" : "&&";
        if (name && name !== "") return { k: "pointer", name: tidy(name), size: 8, to: this.of(d.type) };
        if (target?.tag === T.subroutine)
          return { k: "pointer", name: this.signature(target, `(${sign})`), size: 8, to: this.of(d.type) };
        const to = this.of(d.type);
        const n = this.name(to);
        const array = /^(.*?)(\[.*)$/.exec(n);
        return {
          k: "pointer",
          name:
            array && this.list[to]?.k === "array"
              ? `${array[1]}(${sign})${array[2]}`
              : n + (/[*&]$/.test(n) ? "" : " ") + sign,
          size: Number(d.size ?? 8),
          to,
          reference: d.tag !== T.pointer || undefined,
        };
      }
      case T.memberPointer:
        return this.toMember(d);
      case T.subroutine:
        return { k: "function", name: this.signature(d, ""), size: 1 };
      case T.unspecified:
        return { k: "opaque", name: name.replace("decltype(nullptr)", "nullptr_t"), size: 0 };
      case T.enum: {
        const under = this.strip(this.of(d.type));
        const names = d.kids
          .filter((k) => k.tag === T.enumerator)
          .map((k): [string, Whole] => [String(e.get(k, "name")), whole(k.value)]);
        return {
          k: "enum",
          name: tidy(name) || "enum",
          size,
          signed: under?.k === "int" ? !!under.signed : names.some((n) => Number(n[1]) < 0),
          names,
        };
      }
      case T.array: {
        const of = this.of(d.type);
        const counts = d.kids
          .filter((k) => k.tag === T.range)
          .map((k): number | Loc => {
            const n = k.count ?? k.upper;
            const more = k.count === undefined ? 1 : 0;
            if (n === undefined) return -1;
            if (n instanceof Uint8Array) {
              const l = this.locate(n);
              return l ? { ...l, then: [...(l.then || []), more] } : -1;
            }
            if (typeof n === "object") return -1;
            if (n > 2 ** 62) return 0;
            const v = e.at.get(n);
            return v && k.upper !== undefined && v.location ? -1 : Number(n) + more;
          });
        const n = this.name(of);
        const inner = /^(.*?)(\[.*)$/.exec(n);
        const dims = counts.map((c) => `[${typeof c === "number" && c >= 0 ? c : ""}]`).join("");
        const language = this.language(d);
        return {
          k: "array",
          name:
            language === "Zig"
              ? dims + n
              : language === "Rust"
                ? counts.reduceRight<string>((s, c) => `[${s}; ${typeof c === "number" && c >= 0 ? c : "?"}]`, n)
                : inner
                  ? inner[1] + dims + inner[2]
                  : n + dims,
          size: 0,
          of,
          counts: counts.length ? counts : [-1],
        };
      }
      case T.struct:
      case T.class:
      case T.union:
        return this.struct(d, name, size);
      default:
        return { k: "opaque", name: tidy(name) || "?", size };
    }
  }
  private toMember(d: Die): Type {
    const of = this.of(d.container);
    const what = d.type === undefined ? undefined : this.e.find(d.type);
    const star = `${this.name(of)}::*`;
    return what?.tag === T.subroutine
      ? { k: "member", name: this.signature(what, `(${star})`), size: 16, of, function: true }
      : { k: "member", name: `${this.name(this.of(d.type))} ${star}`, size: 8, of, function: false };
  }
  private signature(d: Die, middle: string) {
    const args = d.kids.filter((k) => k.tag === T.param && !k.artificial).map((k) => this.name(this.of(k.type)));
    return `${this.name(this.of(d.type))} ${middle}(${args.join(", ") || "void"})`;
  }
  private struct(d: Die, raw: string, size: number): Type {
    if (d.declaration) {
      const full = this.complete(d);
      if (full) {
        const i = this.of(full.at);
        return { k: "alias", name: this.list[i].name, size: 0, to: i };
      }
      return { k: "opaque", name: tidy(raw) || "?", size: 0 };
    }
    const e = this.e;
    const c = this.inC(d);
    const name = raw ? tidy(raw) : d.tag === T.union ? "union" : "struct";
    const t: Type & { k: "struct" } = {
      k: "struct",
      name:
        c && /^\w+$/.test(raw)
          ? `${d.tag === T.union ? "union" : "struct"} ${raw}`
          : name.startsWith("{")
            ? "tuple"
            : name,
      size,
      members: [],
      union: d.tag === T.union || undefined,
      byReference: d.convention === 4 || undefined,
    };
    for (const k of d.kids) {
      if (
        k.tag === T.member &&
        !k.external &&
        !(k.declaration && k.offset === undefined && k.dataBit === undefined && d.tag !== T.union)
      ) {
        const type = this.of(k.type);
        const bits = k.bitSize !== undefined ? Number(k.bitSize) : 0;
        const offset = typeof k.offset === "number" ? k.offset : 0;
        // Older debug information counts a bitfield from the other end of its unit.
        const bit =
          k.dataBit !== undefined
            ? Number(k.dataBit)
            : k.bitOffset !== undefined
              ? (offset + Number(k.size ?? this.size(type))) * 8 - Number(k.bitOffset) - bits
              : offset * 8;
        const from = bits ? Math.floor(bit / 8) : offset;
        t.members.push({
          name: String(e.get(k, "name") ?? ""),
          type,
          at: from,
          ...(bits ? { bits: [bit - from * 8, bits] as [number, number] } : {}),
        });
      } else if (k.tag === T.inheritance) {
        const type = this.of(k.type);
        const base = { name: this.name(type), type, at: 0, base: true };
        if (this.size(type) > 0 && typeof k.offset === "number") t.members.push({ ...base, at: k.offset });
        else if (k.offset instanceof Uint8Array) {
          // "the number that lies n bytes in front of where the object's table begins"
          const [, , op, n] = k.offset;
          const back =
            op >= 0x30 && op < 0x50 ? op - 0x30 : op === 0x08 ? n : op === 0x10 ? new Reader(k.offset, 3).leb() : 0;
          if (back) t.members.push({ ...base, virtual: back });
        }
      } else if (k.tag === T.variantPart) {
        const which = e.at.get(k.discr);
        const of = k.kids
          .filter((v) => v.tag === T.variant)
          .map((v) => {
            const m = v.kids.find((x) => x.tag === T.member);
            return (
              m && {
                is: v.discrValue === undefined ? null : whole(v.discrValue),
                member: { name: String(e.get(m, "name") ?? ""), type: this.of(m.type), at: Number(m.offset ?? 0) },
              }
            );
          })
          .filter((x) => !!x);
        t.cases = { at: Number(which?.offset ?? 0), size: which ? this.size(this.of(which.type)) : 0, of };
      }
    }
    // rustc numbers the fields of a tuple __0, __1.
    if (t.members.length && t.members.every((m) => /^__\d+$/.test(m.name)))
      t.members.forEach((m) => (m.name = m.name.slice(2)));
    const std = this.qualified(d);
    if (
      /^(std|__gnu_cxx|alloc|core)::/.test(std) ||
      (t.members.length === 2 && t.members.some((m) => m.name === "payload") && this.language(d) === "Zig") ||
      name === "&str" ||
      name.startsWith("&[") ||
      name.startsWith("&mut [") ||
      name.startsWith("[]") ||
      name.startsWith("[:")
    )
      this.waiting.push({ d, t, full: std });
    return t;
  }
  private waiting: { d: Die; t: Type & { k: "struct" }; full: string }[] = [];
  /** How to read the library's types can only be said once everything they are made of is known: they go round in circles. */
  finish() {
    for (let x; (x = this.waiting.pop());) x.t.view = this.view(x.d, x.t, x.full);
    return this.list;
  }
  /** In C a structure's name comes with its keyword. */
  /** Zig calls itself C there, and only says who wrote it. */
  private language(d: Die): "Zig" | "Rust" | "C" {
    const root = d.unit.root;
    return Number(root?.language) === 0x1c
      ? "Rust"
      : String(this.e.get(root, "producer") ?? "").startsWith("zig")
        ? "Zig"
        : "C";
  }
  private inC(d: Die) {
    return [1, 2, 0x0c, 0x1d, 0x2c, 0x3e].includes(Number(d.unit.root?.language));
  }
  private complete(d: Die) {
    const name = this.e.get(d, "name");
    if (!name) return;
    const siblings = d.parent?.kids ?? [];
    return (
      siblings.find((k) => k.tag === d.tag && !k.declaration && this.e.get(k, "name") === name) ??
      [...this.e.units]
        .flatMap((u) => (u.root && !u.root.partial ? u.root.kids : []))
        .find((k) => k.tag === d.tag && !k.declaration && this.e.get(k, "name") === name)
    );
  }

  /** Follows member names down through a type and says where that leads. Inherited parts and nameless ones are looked through. */
  private path(t: Type | undefined, ...names: string[]): { at: number; type: number } | undefined {
    let at = 0;
    let type = -1;
    for (const n of names) {
      const seek = (s: Type | undefined, depth = 0): { at: number; type: number } | undefined => {
        if (s?.k !== "struct" || depth > 8) return;
        const own = s.members.find((m) => m.name === n && !m.base);
        if (own) return { at: own.at, type: own.type };
        for (const m of s.members)
          if (m.base || !m.name) {
            const r = seek(this.strip(m.type), depth + 1);
            if (r) return { at: m.at + r.at, type: r.type };
          }
      };
      const r = seek(t);
      if (!r) return;
      at += r.at;
      type = r.type;
      t = this.strip(type);
    }
    return { at, type };
  }
  /** The first pointer inside a type, however deeply it is wrapped. */
  private firstPointer(i: number, depth = 0): { at: number; type: number } | undefined {
    const t = this.strip(i);
    if (t?.k === "pointer") return { at: 0, type: i };
    if (t?.k === "struct" && depth < 9)
      for (const m of t.members) {
        const r = this.firstPointer(m.type, depth + 1);
        if (r) return { at: m.at + r.at, type: r.type };
      }
  }
  private pointee(i: number) {
    const t = this.strip(i);
    return t?.k === "pointer" ? t.to : -1;
  }
  private view(d: Die, t: Type & { k: "struct" }, full: string): View | undefined {
    const args = d.kids.filter((k) => k.tag === T.templateType).map((k) => k.type as number | undefined);
    const arg = (n: number) => this.of(args[n]);
    const p = (...names: string[]) => this.path(t, ...names);
    const head = full.replace(/<.*$/s, "").replace(/^(std|__gnu_cxx|alloc|core)::(\w+::)*/, "");
    const after = (header: number, type: number) => {
      const a = this.align(type);
      return Math.ceil(header / a) * a;
    };
    const payload = t.members.find((m) => m.name === "payload");
    if (payload && t.members.length === 2 && this.language(d) === "Zig") {
      const mark = t.members.find((m) => m !== payload)!;
      const kinds = this.strip(mark.type);
      const held = this.strip(payload.type);
      if (mark.name === "some") return { as: "optional", of: payload.type, has: mark.at, at: payload.at, none: "null" };
      if (mark.name === "error")
        return { as: "result", of: payload.type, at: payload.at, error: mark.at, errors: mark.type };
      if (mark.name === "tag" && kinds?.k === "enum" && held?.k === "struct")
        t.cases = {
          at: mark.at,
          size: kinds.size,
          of: kinds.names.map(([name, is]) => {
            const m = held.members.find((x) => x.name === name);
            return { is, member: { name, type: m?.type ?? -1, at: payload.at + (m?.at ?? 0) } };
          }),
        };
      return;
    }
    const text = (s: { at: number; type: number }, n: { at: number }): View => {
      const each = this.size(this.pointee(s.type));
      return { as: "string", data: s.at, length: n.at, ...(each > 1 ? { each } : {}) };
    };
    switch (head) {
      case "basic_string": {
        const s = p("_M_dataplus", "_M_p");
        const n = p("_M_string_length");
        return s && n && text(s, n);
      }
      case "basic_string_view": {
        const s = p("_M_str");
        const n = p("_M_len");
        return s && n && text(s, n);
      }
      case "vector": {
        const a = p("_M_impl", "_M_start");
        const b = p("_M_impl", "_M_finish");
        const c = p("_M_impl", "_M_end_of_storage");
        if (a && b && c && this.strip(a.type)?.k === "pointer")
          return { as: "sequence", of: this.pointee(a.type), from: a.at, to: b.at, room: c.at };
        // vector<bool> has eight of them in a byte
        const from = p("_M_impl", "_M_start", "_M_p");
        const to = p("_M_impl", "_M_finish", "_M_p");
        const rest = p("_M_impl", "_M_finish", "_M_offset");
        return from && to && rest && { as: "bits", of: this.flag(), at: from.at, to: to.at, rest: rest.at };
      }
      case "bitset": {
        const w = p("_M_w");
        const count = Number(/^bitset<(\d+)/.exec(t.name)?.[1] ?? 0);
        return w && count ? { as: "bits", of: this.flag(), at: w.at, count } : undefined;
      }
      case "initializer_list": {
        const a = p("_M_array");
        const n = p("_M_len");
        return a && n && { as: "sequence", of: this.pointee(a.type), from: a.at, count: n.at };
      }
      case "span": {
        const a = p("_M_ptr");
        const n = p("_M_extent", "_M_extent_value");
        return a && n && { as: "sequence", of: this.pointee(a.type), from: a.at, count: n.at };
      }
      case "array": {
        const a = p("_M_elems");
        return a && { as: "same", of: a.type, at: a.at };
      }
      case "map":
      case "multimap":
      case "set":
      case "multiset": {
        const h = p("_M_t", "_M_impl", "_M_header");
        const n = p("_M_t", "_M_impl", "_M_node_count");
        const tree = p("_M_t");
        const map = head.endsWith("map");
        if (!h || !n || !tree) return;
        const of = this.templateArg(tree.type, 1);
        return of < 0 ? undefined : { as: "tree", of, head: h.at, count: n.at, at: after(32, of), map };
      }
      case "unordered_map":
      case "unordered_multimap":
      case "unordered_set":
      case "unordered_multiset": {
        const h = p("_M_h");
        const first = p("_M_h", "_M_before_begin", "_M_nxt");
        const n = p("_M_h", "_M_element_count");
        if (!h || !first || !n) return;
        const of = this.templateArg(h.type, 1);
        return of < 0
          ? undefined
          : { as: "chain", of, first: first.at, count: n.at, at: after(8, of), map: head.endsWith("map"), ring: false };
      }
      case "list": {
        const first = p("_M_impl", "_M_node", "_M_next");
        const n = p("_M_impl", "_M_node", "_M_size");
        return (
          first && {
            as: "chain",
            of: arg(0),
            first: first.at,
            count: n?.at,
            at: after(16, arg(0)),
            map: false,
            ring: true,
          }
        );
      }
      case "forward_list": {
        const first = p("_M_impl", "_M_head", "_M_next");
        return first && { as: "chain", of: arg(0), first: first.at, at: after(8, arg(0)), map: false, ring: false };
      }
      case "deque": {
        const a = p("_M_impl", "_M_start");
        const b = p("_M_impl", "_M_finish");
        return a && b && { as: "deque", of: arg(0), start: a.at, finish: b.at };
      }
      case "stack":
      case "queue":
      case "priority_queue": {
        const c = p("c");
        return c && { as: "same", of: c.type, at: c.at };
      }
      case "atomic": {
        const c = p("_M_i") ?? p("_M_base", "_M_i") ?? p("_M_fp") ?? p("_M_b", "_M_p");
        return c && { as: "same", of: c.type, at: c.at };
      }
      case "reference_wrapper": {
        const c = p("_M_data");
        return c && { as: "pointer", to: this.pointee(c.type), at: c.at };
      }
      case "optional": {
        const v = p("_M_payload", "_M_payload", "_M_value") ?? p("_M_payload", "_M_value");
        const has = p("_M_payload", "_M_engaged");
        return v && has && { as: "optional", of: v.type, has: has.at, at: v.at };
      }
      case "unique_ptr": {
        const m = t.members.find((x) => x.name === "_M_t");
        const c = m && this.firstPointer(m.type);
        return m && c && { as: "pointer", to: this.pointee(c.type), at: m.at + c.at };
      }
      case "shared_ptr":
      case "weak_ptr": {
        const c = p("_M_ptr");
        const n = p("_M_refcount", "_M_pi");
        return c && n && { as: "pointer", to: this.pointee(c.type), at: c.at, count: n.at };
      }
      case "tuple": {
        const parts: Member[] = [];
        const walk = (s: Type | undefined, at: number) => {
          if (s?.k !== "struct") return;
          const own = s.members.find((m) => m.name === "_M_head_impl" && !m.base);
          if (own) parts.push({ name: "", type: own.type, at: at + own.at });
          for (const m of s.members) if (m.base) walk(this.strip(m.type), at + m.at);
        };
        walk(t, 0);
        parts.sort((a, b) => b.at - a.at);
        parts.forEach((m, i) => (m.name = String(i)));
        return { as: "parts", parts };
      }
      case "variant": {
        const w = p("_M_index");
        const v = p("_M_u");
        if (!w || !v) return;
        const n = this.size(w.type);
        const pack = d.kids.find((k) => k.tag === 0x4107);
        const kinds = pack
          ? pack.kids.filter((k) => k.tag === T.templateType).map((k) => this.of(k.type))
          : args.map((_, i) => arg(i));
        return { as: "variant", which: w.at, size: n, options: kinds };
      }
      case "String": {
        const at = this.firstPointer(this.member(t, "vec"));
        const n = p("vec", "len");
        return at && n && { as: "string", data: at.at + (p("vec")?.at ?? 0), length: n.at };
      }
      case "Rc":
      case "Arc": {
        const c = this.firstPointer(this.member(t, "ptr"));
        const at = p("ptr");
        return c && at && { as: "pointer", to: this.pointee(c.type), at: at.at + c.at };
      }
      case "RcInner":
      case "ArcInner":
      case "RcBox":
      case "RefCell":
      case "Cell":
      case "UnsafeCell":
      case "ManuallyDrop":
      case "MaybeUninit": {
        const v = p("value");
        return v && { as: "same", of: v.type, at: v.at };
      }
      case "Mutex":
      case "RwLock": {
        const v = p("data");
        return v && { as: "same", of: v.type, at: v.at };
      }
      case "VecDeque": {
        const b = p("buf");
        const data = b && this.firstPointer(b.type);
        const first = p("head");
        const n = p("len");
        const room = p("buf", "inner", "cap");
        return (
          b &&
          data &&
          first &&
          n &&
          room && { as: "ring", of: arg(0), data: b.at + data.at, head: first.at, count: n.at, room: room.at }
        );
      }
      case "HashMap":
      case "HashSet": {
        const map = head === "HashMap";
        const way = map ? ["base", "table"] : ["base", "map", "table"];
        const raw = p(...way) ?? p(...way.slice(1));
        const inner = raw && this.path(this.strip(raw.type), "table");
        const c = inner && this.path(this.strip(inner.type), "ctrl");
        const at = c && this.firstPointer(c.type);
        const m = inner && this.path(this.strip(inner.type), "bucket_mask");
        const n = inner && this.path(this.strip(inner.type), "items");
        if (!raw || !inner || !c || !at || !m || !n) return;
        const from = raw.at + inner.at;
        return {
          as: "swiss",
          of: this.templateArg(raw.type, 0),
          control: from + c.at + at.at,
          mask: from + m.at,
          count: from + n.at,
          map,
        };
      }
      case "BTreeMap":
      case "BTreeSet": {
        const root = head === "BTreeMap" ? p("root") : p("map", "root");
        const n = head === "BTreeMap" ? p("length") : p("map", "length");
        const opt = root && this.strip(root.type);
        const some = opt?.k === "struct" ? opt.cases?.of.find((x) => x.member.name === "Some")?.member : undefined;
        const held = some && this.strip(some.type);
        const node = held?.k === "struct" ? held.members[0] : undefined;
        if (!root || !n || !some || !node) return;
        const of = this.strip(node.type);
        const at = this.path(of, "node", "pointer");
        const high = this.path(of, "height");
        const leaf = at && this.pointee(at.type);
        if (!at || !high || leaf === undefined) return;
        const l = this.strip(leaf);
        const length = this.path(l, "len");
        const keys = this.path(l, "keys");
        const values = this.path(l, "vals");
        const k = keys && this.strip(keys.type);
        const v = values && this.strip(values.type);
        if (!length || !keys || !values || k?.k !== "array" || v?.k !== "array") return;
        const from = root.at + some.at + node.at;
        return {
          as: "btree",
          key: k.of,
          value: v.of,
          root: from + at.at,
          height: from + high.at,
          count: n.at,
          length: length.at,
          keys: keys.at,
          values: values.at,
          edges: Math.ceil(this.size(leaf) / 8) * 8,
          map: head === "BTreeMap",
        };
      }
      case "Vec": {
        const b = p("buf");
        const at = b && this.firstPointer(b.type);
        const n = p("len");
        return at && n && { as: "sequence", of: arg(0), from: b.at + at.at, count: n.at };
      }
    }
    if (/^\[(\]|:)/.test(t.name)) {
      const a = p("ptr");
      const n = p("len");
      const of = a && this.pointee(a.type);
      const one = of !== undefined ? this.strip(of) : undefined;
      if (!a || !n || of === undefined) return;
      return /\bu8$/.test(t.name) || one?.k === "char"
        ? { as: "string", data: a.at, length: n.at }
        : { as: "sequence", of, from: a.at, count: n.at };
    } // a slice in Zig
    if (t.name === "&str") {
      const a = p("data_ptr");
      const n = p("length");
      return a && n && { as: "string", data: a.at, length: n.at };
    }
    if (t.name.startsWith("&")) {
      const a = p("data_ptr");
      const n = p("length");
      return a && n && { as: "sequence", of: this.pointee(a.type), from: a.at, count: n.at };
    }
  }
  private member(t: Type, name: string) {
    return t.k === "struct" ? (t.members.find((m) => m.name === name)?.type ?? -1) : -1;
  }
  private dies = new Map<number, number>();
  /** The nth type argument of a type we have already read. */
  /** The type of a single bit in a library's row of them. */
  private flag() {
    const i = this.list.findIndex((t) => t?.k === "bool");
    return i < 0 ? this.list.push({ k: "bool", name: "bool", size: 1 }) - 1 : i;
  }
  private templateArg(i: number, n: number) {
    if (!this.dies.size || !this.dies.has(i)) for (const [at, x] of this.known) this.dies.set(x, at);
    let d = this.e.find(this.dies.get(i) ?? -1);
    while (d && (d.tag === T.typedef || d.tag === T.const)) d = d.type === undefined ? undefined : this.e.find(d.type);
    const a = d?.kids.filter((k) => k.tag === T.templateType)[n];
    return a ? this.of(a.type) : -1;
  }
}

/* ── The whole program ───────────────────────────────────────────────────── */

const flat = (types: Types, i: number, at = 0, out: { at: number; float: boolean; wide: boolean }[] = []) => {
  const t = types.strip(i);
  if (!t) return out;
  if (t.k === "struct") t.members.forEach((m) => flat(types, m.type, at + m.at, out));
  else if (t.k === "array") {
    const n = types.size(i) / (types.size(t.of) || 1);
    for (let k = 0; k < Math.min(n, 4); k++) flat(types, t.of, at + k * types.size(t.of), out);
  } else
    out.push({ at, float: t.k === "float" || t.k === "complex", wide: t.k === "float" && t.size === 16 && !t.format });
  return out;
};

/** `own` turns the full path of a source file into a path inside the workspace, or null for files of somebody else. */
export function describe(
  file: Uint8Array,
  own: (path: string) => string | null,
  limit = 50000,
): { program: Program; plan: string } {
  const elf = readElf(file);
  const e = new Entries(elf);
  const files: string[] = [];
  const paths = new Map<string, number>();
  const fileOf = (p: string) => {
    let n = paths.get(p);
    if (n === undefined) {
      const o = own(p);
      n = o === null ? -1 : files.push(o) - 1;
      paths.set(p, n);
    }
    return n;
  };
  if (elf.machine !== 62) throw new Error("The time machine records programs for x86-64 only.");
  const tls = elf.tls;
  /** A place so far from another. What a register or a word in memory holds has to be read before anything is added. */
  const under = (l: Loc, n: number): Loc =>
    l.then || l.in === "register" ? { ...l, then: [...(l.then ?? ["*"]), n] } : { ...l, at: l.at + n };
  /** `base`: what the registers rbp and rsp, and the frame's base, are in this function. */
  const locate = (
    x: Uint8Array | undefined,
    frameBase?: Loc,
    base?: (reg: number) => Loc | undefined,
  ): Loc | undefined => {
    if (!(x instanceof Uint8Array) || !x.length) return;
    const r = new Reader(x);
    const op = r.u8();
    let l: Loc;
    if (op === 0x91) {
      l = under(frameBase ?? { in: "frame", at: 0 }, r.sleb());
    } else if (op === 0x03) l = { in: "fixed", at: r.u64() };
    else if (
      (op >= 0x30 && op <= 0x4f) ||
      (op >= 0x08 && op <= 0x11 && op !== 0x0e && op !== 0x0c && op !== 0x10) ||
      op === 0x9e
    ) {
      if (op === 0x9e) {
        const bytes = [...r.take(r.leb())];
        return r.end ? { in: "constant", at: 0, bytes } : undefined; // only a piece of it
      }
      const n =
        op >= 0x30
          ? op - 0x30
          : [r.u8, r.s8, r.u16, r.s16, r.u32, r.s32, r.u64, r.s64, r.leb, r.sleb][op - 0x08].call(r);
      return r.u8() === 0x9f && r.end ? constant(n) : undefined;
    } else if (op >= 0x50 && op <= 0x6f) l = { in: "register", at: op - 0x50 };
    else if (op === 0x90) l = { in: "register", at: r.leb() };
    else if (op === 0x0e || op === 0x0c || op === 0x10) {
      const n = op === 0x0e ? r.u64() : op === 0x0c ? r.u32() : r.leb();
      const next = r.u8();
      if (next === 0x9f && r.end) return constant(n);
      if (next !== 0xe0 && next !== 0x9b) return;
      l = { in: "thread", at: n };
    } else if (op >= 0x70 && op <= 0x8f) {
      const from = base?.(op - 0x70);
      if (!from) return;
      l = under(from, r.sleb());
    } else return;
    const then: (number | "*")[] = [];
    while (!r.end) {
      const o = r.u8();
      if (o === 0x06) then.push("*");
      else if (o === 0x23 && then.length) then.push(r.leb());
      else if (o === 0x23) l = under(l, r.leb());
      else if (o === 0x9f && r.end) l.value = true;
      else return;
    }
    if (then.length) l.then = [...(l.then || []), ...then];
    return l;
  };
  const constant = (n: number | bigint): Loc => {
    const b = new DataView(new ArrayBuffer(8));
    b.setBigInt64(0, BigInt(n), true);
    return { in: "constant", at: 0, bytes: [...new Uint8Array(b.buffer)] };
  };
  let registers = 0;
  const uses = (l: Loc) => {
    if (l.in === "register") registers += (registers / 2 ** l.at) & 1 ? 0 : 2 ** l.at;
    return l;
  };
  /** What rbp, the stack pointer and the frame's base are in the function that is being read. */
  let current: { base?: Loc; held?: (reg: number) => Loc | undefined } = {};
  // An array whose length only the program knows has a type of its own, and the length is found like a variable.
  const types = new Types(e, (x) => {
    const l = locate(x, current.base, current.held);
    return l && uses(l);
  });
  const functions: Fn[] = [];
  const globals: Var[] = [];
  const rows: Row[] = [];
  const bases: { fn: Fn; base: Uint8Array | undefined; die: Die }[] = [];
  const seen = new Set<string>();
  /** Those of the tests of an exercise, which call the reader's and hand them variables of their own. */
  const callers = new Set<Fn>();
  // Only the units with lines of the user's are read in full: a program in Rust carries megabytes about its library.
  for (const u of e.units) {
    const root = e.read(u, true);
    if (root.tag !== T.unit || root.lines === undefined) continue;
    const home = String(e.get(root, "dir") ?? "/");
    const { rows: all, files: table } = readLines(elf, root.lines, home);
    if (!all.some((x) => !x.end && fileOf(x.file) >= 0) && /rustc|^zig/.test(String(e.get(root, "producer")))) continue;
    rows.push(...all);
    const full = e.read(u);
    const scopeName = (d: Die) => {
      let s = String(e.get(d, "name") ?? "?");
      const o = d.specification ? e.find(d.specification) : d.origin ? e.find(d.origin) : d;
      for (let p = (o?.specification ? e.find(o.specification) : o)?.parent; p; p = p.parent)
        if ((p.tag === T.namespace || p.tag === T.struct || p.tag === T.class) && e.get(p, "name"))
          s = tidy(String(e.get(p, "name"))) + "::" + s;
      return tidy(s);
    };
    const fixed = (d: Die, name = String(e.get(d, "name") ?? "")): Var | undefined => {
      const loc = locate(d.location);
      if (!name || !loc || (loc.in !== "fixed" && loc.in !== "thread") || /^(__ioinit|_ZG|__)/.test(name)) return;
      if (loc.in === "thread" && !tls) return;
      return { name, type: types.of(e.get(d, "type")), loc, line: Number(e.get(d, "line") ?? 0), fixed: true };
    };
    const visit = (d: Die) => {
      for (const k of d.kids) {
        if (k.tag === T.function && k.low !== undefined && k.high > k.low) {
          const line = Number(e.get(k, "line") ?? 0);
          const fn: Fn = {
            name: scopeName(k).replace(/^your_main$/, "main"), // what the tests of an exercise call it, which have one too
            file: -1,
            line,
            low: k.low,
            high: k.high,
            vars: [],
            returns: types.of(e.get(k, "type")),
            saved: [],
            back: -8,
          };
          bases.push({ fn, base: k.frame, die: k });
          if (table[Number(e.get(k, "file"))] === table[u.version >= 5 ? 0 : 1]) callers.add(fn);
          functions.push(fn);
          if (k.kids.some((x) => x.tag === T.function || x.tag === T.struct || x.tag === T.class)) visit(k);
        } else if (k.tag === T.variable) {
          const v = fixed(k);
          const from = table[Number((k.file ?? k.specification) ? (k.file ?? e.get(k, "file")) : NaN)];
          if (from !== undefined && fileOf(from) < 0) continue;
          if (v && !seen.has(v.loc.in + v.loc.at)) {
            seen.add(v.loc.in + v.loc.at);
            if (k.file === undefined && !k.specification) continue;
            globals.push(v);
          }
        } else if (
          k.tag === T.namespace ||
          ((k.tag === T.struct || k.tag === T.class || k.tag === T.block) &&
            k.kids.some((x) => x.tag === T.function || x.tag === T.variable || x.tag === T.struct || x.tag === T.class))
        )
          visit(k);
      }
    };
    visit(full);
  }
  // Lines first: a function counts as the user's when its code comes from the user's files.
  const own_: Row[] = rows
    .filter((x) => !x.end && x.starts && x.line > 0 && fileOf(x.file) >= 0)
    .sort((a, b) => a.at - b.at);
  const byAt = new Map<number, Row>();
  for (const x of own_) byAt.set(x.at, x);
  const lines = [...byAt.values()].sort((a, b) => a.at - b.at);
  const sorted = functions.sort((a, b) => a.low - b.low);
  const mine: Fn[] = [];
  /** The library's, compiled into the program: templates, generics and inline functions. */
  const others: Fn[] = [];
  const points: Program["points"] = { at: [], line: [], file: [], fn: [], quiet: [] };
  let next = 0;
  for (const f of sorted) {
    if (mine.at(-1)?.low === f.low) continue;
    while (next < lines.length && lines[next].at < f.low) next++;
    const from = next;
    while (next < lines.length && lines[next].at < f.high) next++;
    if (next === from || lines[from].at !== f.low) {
      others.push(f);
      continue;
    }
    const fn = mine.push(f) - 1;
    f.file = fileOf(lines[from].file);
    const opening = lines[from].line;
    let quiet = true;
    const body = lines.slice(from, next);
    f.line ||= opening;
    if (body.every((x) => x.line === opening)) quiet = false;
    body.forEach((x, i) => {
      if (x.line !== opening) quiet = false;
      points.at.push(x.at);
      points.line.push(x.line);
      points.file.push(fileOf(x.file));
      points.fn.push(fn);
      points.quiet.push(quiet || i === 0 ? 1 : 0);
    });
  }
  if (!mine.length) throw new Error("None of this program's code comes from your files.");
  const lows = new Set(mine.map((f) => f.low));
  const rules = readFrames(elf, (low) => lows.has(low));
  const ruleAt = (f: Fn, at: number) => {
    const list = rules.get(f.low);
    return list?.findLast((x) => x.at <= at) ?? { at, reg: 7, off: 8, saved: [] };
  };
  const codeAt = (at: number) => {
    const s = [...elf.sections.values()].find((s) => s.code && at >= s.at && at < s.at + s.size);
    return s ? s.body.subarray(at - s.at) : new Uint8Array();
  };
  /** How many bytes a constructor makes an object of. What lay there before means nothing any more, unless the compiler has
   *  written the constructor: then it may have been cleared first. */
  const makes = (d: Die) => {
    const own = d.specification ?? e.find(d.origin)?.specification ?? d.origin;
    const o = own === undefined ? d : e.find(own);
    const of = o?.parent;
    if (!of || (of.tag !== T.struct && of.tag !== T.class) || o.artificial || o.defaulted === 1) return 0;
    if (String(e.get(o, "name")) !== String(e.get(of, "name")).replace(/<.*/, "")) return 0;
    // Bases that several share are made first, and where they are is not for one of the others to say.
    const plain = (i: number): boolean => {
      const t = types.list[i];
      return t?.k !== "struct" || t.members.every((m) => m.virtual === undefined && (!m.base || plain(m.type)));
    };
    const i = types.of(of.at);
    const t = types.list[i];
    return t?.k === "struct" && t.members.length && plain(i) ? t.size : 0;
  };
  const rounds = new Map<Fn, Opening>();
  const plan: string[] = [];
  const numbers = new Map(mine.map((f, i) => [f, i]));
  for (const { fn: f, base, die } of bases) {
    if (!numbers.has(f)) continue;
    const firstLine = points.at.findIndex((x, i) => x > f.low && points.fn[i] === numbers.get(f));
    const inside = ruleAt(f, firstLine >= 0 ? points.at[firstLine] : f.high - 1);
    const list = rules.get(f.low) ?? [inside];
    const settled =
      list.find((x) => x.reg === 6) ?? list.findLast((x) => x.off === Math.max(...list.map((y) => y.off))) ?? inside;
    const rust = die.unit.root?.language === 0x1c;
    const producer = String(e.get(die.unit.root, "producer") ?? "");
    const zig = producer.startsWith("zig");
    /** Optimised code: it moves its stack pointer as it goes, and keeps a variable here now and there then. A pragma can ask
     *  for it too, and then only such variables tell. Zig always says this way where a large parameter is. */
    const moving = / -O[1-3sgz]| -Ofast/.test(producer) || (!rust && listed(die, !zig));
    const opening = moving && !list.some((x) => x.reg < 0) ? undefined : openingOf(codeAt(f.low));
    const round = opening?.mask ? opening : undefined;
    if (round) rounds.set(f, round);
    f.saved = round
      ? [[f.low + 1, [[6, round.fp ?? null]]]]
      : list.filter((x) => x.at > f.low).map((x) => [x.at, x.saved.filter((y) => y[0] !== 16)]);
    if (round) f.back = round.fp === undefined ? null : round.fp + 8;
    // Once the function has begun, rbp or the stack pointer is the frame's top less a constant.
    const heldBy =
      (rule: Rule) =>
      (reg: number): Loc | undefined => {
        const fixed = round
          ? { 6: round.fp, 7: round.sp }[reg]
          : reg === rule.reg
            ? -rule.off
            : reg === 7 && rule.reg === 6
              ? opening?.sp
              : undefined;
        if (fixed !== undefined) return { in: "frame", at: fixed };
        return reg === 7 && !moving ? undefined : { in: "register", at: reg };
      };
    const held = heldBy(settled);
    const op = base?.[0];
    const frameBase: Loc | undefined =
      op === 0x9c
        ? !round
          ? { in: "frame", at: 0 }
          : round.top !== undefined
            ? { in: "frame", at: round.top, then: ["*"] }
            : { in: "register", at: 6, then: ["*", 16] }
        : op !== undefined && op >= 0x50 && op <= 0x6f
          ? held(op - 0x50)
          : undefined;
    let closure: Loc | undefined;
    // gcc turns a coroutine into a function that gets a pointer to all that outlives a pause, and adds names of its own.
    const paused = die.kids.some((k) => k.tag === T.param && e.get(k, "name") === "frame_ptr");
    const fixedValue = (d: Die): Loc | undefined => {
      const v = e.get(d, "value");
      return v instanceof Uint8Array
        ? { in: "constant", at: 0, bytes: [...v] }
        : v === undefined || typeof v === "string"
          ? undefined
          : constant(v);
    };
    const placesOf = (d: Die) =>
      e.places(d).flatMap(([a, b, x]) => {
        // The stack pointer may move while a place is counted from it.
        const cuts = [a, ...(round ? [] : list.filter((y) => y.at > a && y.at < b).map((y) => y.at)), b];
        const out: [number, number, Loc][] = [];
        for (let i = 0; i + 1 < cuts.length; i++) {
          const l = locate(x, frameBase, heldBy(ruleAt(f, cuts[i])));
          const last = out.at(-1);
          if (last && l && last[1] === cuts[i] && JSON.stringify(l) === JSON.stringify(last[2])) last[1] = cuts[i + 1];
          else if (l && cuts[i + 1] > cuts[i]) out.push([cuts[i], cuts[i + 1], uses(l)]);
        }
        return out;
      });
    const walk = (d: Die, scope?: [number, number][]) => {
      for (const k of d.kids) {
        if (k.tag === T.param || k.tag === T.variable) {
          const name = String(e.get(k, "name") ?? "");
          if (!name || k.declaration || e.get(k, "external")) continue;
          if (/^_Coro_/.test(name) || (paused && /^(frame_ptr|Is|Fs|Aw\d+|Yd\d+|T\d{3})$/.test(name))) continue;
          if (
            /^__(func__|PRETTY_FUNCTION__|FUNCTION__|for_range|for_begin|for_end|in_chrg|vtt_parm)|^_task_context$/.test(
              name,
            )
          )
            continue;
          const listed = k.location !== undefined && !(k.location instanceof Uint8Array);
          const known =
            locate(k.location instanceof Uint8Array ? k.location : undefined, frameBase, held) ?? fixedValue(k);
          const l = known && uses(known);
          if (name === "__closure") {
            closure = l;
            continue;
          }
          // What a lambda or a closure has captured was there before it was called.
          const captured =
            l?.then?.[0] === "*" &&
            (rust ||
              (paused && !Number(e.get(k, "line") ?? 0)) ||
              (closure && l.in === "frame" && l.at === closure.at));
          f.vars.push({
            name,
            type: types.of(e.get(k, "type")),
            loc: l ?? { in: "constant", at: 0 },
            line: Number(e.get(k, "line") ?? 0),
            ...(k.tag === T.param || captured ? { param: true } : {}),
            ...(l?.in === "fixed" || l?.in === "thread" ? { fixed: true } : {}),
            ...(l ? {} : { where: listed ? placesOf(k) : [] }),
            ...(scope ? { scope } : {}),
            ...(rust || zig ? { late: true } : {}),
            ...(paused && l?.then ? { lasting: true } : {}),
          });
        } else if (k.tag === T.block || k.tag === T.inlined) {
          const r = e.ranges(k);
          // What a library's function has, copied into one of yours, is nothing you wrote.
          if (k.tag === T.inlined && !lines.some((x) => r.some(([a, b]) => x.at >= a && x.at < b))) continue;
          walk(k, r.length ? r : scope);
        }
      }
    };
    current = { base: frameBase, held };
    walk(die);
    current = {};
    // Rust's lists are the only sign there: it does not say how it was built.
    if (moving) f.optimised = true;
    const back =
      f.returns < 0
        ? 0
        : 1 |
          (flat(types, f.returns).some((x) => x.float) ? 2 : 0) |
          (flat(types, f.returns).some((x) => x.wide) ? 4 : 0);
    const fp = round ? (round.fp === undefined ? 0 : -round.fp) : (list.find((x) => x.reg === 6)?.off ?? 0);
    const sp = round ? -(round.sp ?? 0) : -(opening?.sp ?? 0);
    plan.push(
      `fn ${f.low.toString(16)} ${f.high.toString(16)} ${fp} ${sp} ${back} ${round?.mask ?? -1} ${round?.body ?? 0} ${makes(die)}`,
    );
  }
  for (const f of others) plan.push(`library ${f.low.toString(16)} ${f.high.toString(16)} ${+callers.has(f)}`);
  if (!elf.sections.has(".interp")) plan.push("alone");
  // Zig brings its own memcpy, which nothing but a stop in it would tell of.
  for (const s of symbols(elf))
    if (/^mem(cpy|move|set)$/.test(s.name) && s.size && !functions.some((f) => f.low === s.at))
      plan.push(`fills ${s.at.toString(16)} ${(s.at + s.size).toString(16)}`);
  for (const f of mine)
    if (!rounds.has(f))
      for (const x of rules.get(f.low) ?? [ruleAt(f, f.low)]) plan.push(`row ${x.at.toString(16)} ${x.reg} ${x.off}`);
  types.finish();
  // Statics inside functions belong to them, not to the globals.
  const inner = new Set(mine.flatMap((f) => f.vars.filter((v) => v.fixed).map((v) => v.loc.in + v.loc.at)));
  points.at.forEach((at, i) => {
    const f = mine[points.fn[i]];
    const round = rounds.get(f);
    const rule = !round ? ruleAt(f, at) : at === f.low ? { reg: 7, off: round.entry } : { reg: 6, off: round.body };
    plan.push(`at ${at.toString(16)} ${rule.reg} ${rule.off} ${round?.mask ?? -1}`);
  });
  for (const s of elf.sections.values())
    if (
      s.loaded &&
      !s.code &&
      s.size &&
      !/^\.(eh_frame|gcc_except|gnu|dyn|rela|note|interp|init_array|fini_array|got|dynamic|tdata|tbss|relro_padding)/.test(
        s.name,
      )
    )
      plan.push(
        `${s.writable && !s.name.startsWith(".data.rel.ro") ? "data" : "const"} ${s.at.toString(16)} ${(s.at + s.size).toString(16)}`,
      );
  if (tls && globals.some((g) => g.loc.in === "thread")) plan.push(`tls ${tls.size} ${tls.align}`);
  // Where the stack ends tells a temporary that is in use from what a call has left.
  uses({ in: "register", at: 7 });
  plan.push(`registers ${registers.toString(16)}`);
  plan.push(`base ${elf.first.toString(16)}`, `limit ${limit}`);
  // In Rust everything of one's own begins with the name of the crate. Nobody writes it, so nobody needs to read it.
  const crates = new Set(
    e.units
      .filter((u) => Number(u.root?.language) === 0x1c && u.root && !u.root.partial)
      .flatMap((u) =>
        u
          .root!.kids.filter(
            (k) =>
              k.tag === T.namespace &&
              k.kids.some((x) => x.tag === T.function || x.tag === T.struct || x.tag === T.enum),
          )
          .map((k) => String(e.get(k, "name"))),
      )
      .filter((n) => !/^(std|core|alloc|hashbrown|\{)/.test(n)),
  );
  if (crates.size) {
    const own = new RegExp(`\\b(?:${[...crates].join("|")})::`, "g");
    for (const f of mine) f.name = f.name.replace(own, "");
    for (const t of types.list) t.name = t.name.replace(own, "");
  }
  // Zig puts the name of the file in front.
  const modules = files.filter((f) => f.endsWith(".zig")).map((f) => f.split("/").pop()!.slice(0, -4));
  if (modules.length) {
    const own = new RegExp(`\\b(?:${modules.join("|")})\\.`, "g");
    for (const f of mine) f.name = f.name.replace(own, "");
    for (const t of types.list) t.name = t.name.replace(own, "");
  }
  return {
    program: {
      files,
      points,
      functions: mine,
      others: others.map((f) => [f.name, f.low, f.high]),
      globals: globals.filter((g) => !inner.has(g.loc.in + g.loc.at)),
      types: types.list,
      classes: virtuals(elf, types.list),
    },
    plan: plan.join("\n") + "\n",
  };
}

/** The functions and objects the file has names for. */
function* symbols(elf: Elf) {
  const table = elf.sections.get(".symtab");
  const names = elf.sections.get(".strtab");
  if (!table || !names) return;
  const r = new Reader(table.body);
  const s = new Reader(names.body);
  while (!r.end) {
    s.i = r.u32();
    r.i += 4;
    const at = r.u64();
    const size = r.u64();
    if (at) yield { name: s.str(), at, size };
  }
}

// "vtable for Dog" is the symbol _ZTV3Dog. Objects point 16 bytes into it.
function virtuals(elf: Elf, types: Type[]): [number, number][] {
  const out: [number, number][] = [];
  if (!types.some((t) => t.k === "struct" && t.members.some((m) => m.name.startsWith("_vptr")))) return out;
  const byName = new Map(types.flatMap((t, i): [string, number][] => (t.k === "struct" ? [[t.name, i]] : [])));
  for (const { name: n, at } of symbols(elf)) {
    if (!n.startsWith("_ZTV")) continue;
    const parts: string[] = [];
    let rest = n.slice(4).replace(/^N(.*)E$/, "$1");
    for (let m; (m = /^(\d+)/.exec(rest));) {
      const len = Number(m[1]);
      parts.push(rest.slice(m[1].length, m[1].length + len));
      rest = rest.slice(m[1].length + len);
    }
    const type = rest ? undefined : byName.get(parts.at(-1) ?? "");
    if (type !== undefined) out.push([at + 16, type]);
  }
  return out;
}
