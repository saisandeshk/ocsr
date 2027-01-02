// A figure is shown as a picture, and a picture has only the fonts that it carries or that the system has. Its words stand in boxes
// that were measured with one font: with another they are cut off, or run into each other, and "= 182" reads "= 18". So every figure
// carries what it was drawn with, cut down to the signs that it shows (two to four kilobytes), and looks the same on every machine.
import { readFileSync } from "node:fs";
import { brotliCompressSync, constants } from "node:zlib";

type Font = { table: (tag: string) => Buffer; ids: Map<number, number>; glyph: (id: number) => Buffer; pairs: Buffer };
const fonts = new Map<string, Font>();
/** One of the files in fonts/, which make.py has made so that there is little to understand in them. */
function font(name: string): Font {
  const known = fonts.get(name);
  if (known) return known;
  const b = readFileSync(new URL(`./fonts/${name}.ttf`, import.meta.url));
  const at = new Map<string, Buffer>();
  for (let i = 0, p = 12; i < b.readUInt16BE(4); i++, p += 16) {
    const from = b.readUInt32BE(p + 8);
    at.set(b.toString("latin1", p, p + 4), b.subarray(from, from + b.readUInt32BE(p + 12)));
  }
  const table = (tag: string) => at.get(tag) ?? Buffer.alloc(0);
  const ids = new Map<number, number>();
  const cmap = table("cmap");
  const groups = cmap.readUInt32BE(8);
  for (let i = 0, p = groups + 16; i < cmap.readUInt32BE(groups + 12); i++, p += 12)
    for (let c = cmap.readUInt32BE(p), id = cmap.readUInt32BE(p + 8); c <= cmap.readUInt32BE(p + 4); c++)
      ids.set(c, id++);
  const long = table("head").readInt16BE(50);
  const place = (id: number) => (long ? table("loca").readUInt32BE(id * 4) : table("loca").readUInt16BE(id * 2) * 2);
  const glyph = (id: number) => table("glyf").subarray(place(id), place(id + 1));
  const f = { table, ids, glyph, pairs: table("kern").subarray(18) };
  fonts.set(name, f);
  return f;
}

const u16 = (...n: number[]) => {
  const b = Buffer.alloc(n.length * 2);
  n.forEach((x, i) => b.writeUInt16BE(x & 0xffff, i * 2));
  return b;
};
const u32 = (...n: number[]) => {
  const b = Buffer.alloc(n.length * 4);
  n.forEach((x, i) => b.writeUInt32BE(x, i * 4));
  return b;
};
const changed = (b: Buffer, at: number, to: number) => {
  const out = Buffer.from(b);
  out.writeUInt16BE(to, at);
  return out;
};
/** The three numbers with which a table says how it can be searched. */
const search = (n: number, size: number) => {
  const log = Math.floor(Math.log2(n));
  return [size << log, log, size * n - (size << log)];
};

/** A font with these signs alone, as WOFF2. */
function cut(f: Font, codes: number[]): Buffer {
  codes.sort((a, b) => a - b);
  const old = [0, ...new Set(codes.map((c) => f.ids.get(c)!))];
  const now = new Map(old.map((id, i) => [id, i]));
  const to = (c: number) => now.get(f.ids.get(c)!)!;

  const glyphs = old.map((id) => f.glyph(id));
  const loca = [0];
  for (const g of glyphs) loca.push(loca.at(-1)! + g.length);
  const wide = f.table("hhea").readUInt16BE(34);
  const hmtx = old.map((id) => {
    const width = Math.min(id, wide - 1) * 4;
    const left = id < wide ? width + 2 : wide * 4 + (id - wide) * 2;
    return Buffer.concat([f.table("hmtx").subarray(width, width + 2), f.table("hmtx").subarray(left, left + 2)]);
  });

  const low = [...codes.filter((c) => c < 0xffff), 0xffff];
  const segments = u16(
    ...[4, 16 + low.length * 8, 0, low.length * 2, ...search(low.length, 2)],
    ...[...low, 0, ...low],
    ...[...low.map((c) => (c < 0xffff ? to(c) - c : 1)), ...low.map(() => 0)],
  );
  const groups = [u16(12, 0), u32(16 + codes.length * 12, 0, codes.length, ...codes.flatMap((c) => [c, c, to(c)]))];
  const cmap = [u16(0, 2, 3, 1), u32(20), u16(3, 10), u32(20 + segments.length), segments, ...groups];

  const pairs: [number, Buffer][] = [];
  for (let p = 0; p + 6 <= f.pairs.length; p += 6) {
    const a = now.get(f.pairs.readUInt16BE(p));
    const b = now.get(f.pairs.readUInt16BE(p + 2));
    if (a && b) pairs.push([a * 65536 + b, Buffer.concat([u16(a, b), f.pairs.subarray(p + 4, p + 6)])]);
  }
  pairs.sort((a, b) => a[0] - b[0]);
  const kern = [u16(0, 1, 0, 14 + pairs.length * 6, 1, pairs.length, ...search(pairs.length, 6))];

  // Each table with the number that WOFF2 has for its name.
  const tables: [number, Buffer][] = [
    [0, Buffer.concat(cmap)],
    [1, changed(f.table("head"), 50, 1)],
    [2, changed(f.table("hhea"), 34, old.length)],
    [3, Buffer.concat(hmtx)],
    [4, changed(f.table("maxp"), 4, old.length)],
    [5, u16(0, 0, 6)],
    [6, f.table("OS/2")],
    [7, f.table("post")],
    [10, Buffer.concat(glyphs)],
    [11, u32(...loca)],
  ];
  if (pairs.length) tables.push([19, Buffer.concat([...kern, ...pairs.map(([, b]) => b)])]);
  const list = tables.flatMap(([tag, b]) => {
    const size = [b.length & 127];
    for (let n = b.length >> 7; n; n >>= 7) size.unshift((n & 127) | 128);
    // The outlines are as they were. There is a closer way to write them, and it is not worth its rules.
    return [tag === 10 || tag === 11 ? tag | 0xc0 : tag, ...size];
  });
  // The closest that brotli knows takes ten times as long, for three bytes in a hundred.
  const params = { [constants.BROTLI_PARAM_MODE]: constants.BROTLI_MODE_FONT, [constants.BROTLI_PARAM_QUALITY]: 6 };
  const packed = brotliCompressSync(Buffer.concat(tables.map(([, b]) => b)), { params });
  const size = (48 + list.length + packed.length + 3) & ~3;
  const whole = tables.reduce((n, [, b]) => n + 16 + ((b.length + 3) & ~3), 12);
  const head = [u32(0x774f4632, 0x00010000, size), u16(tables.length, 0), u32(whole, packed.length, 1, 0, 0, 0, 0, 0)];
  const out = Buffer.alloc(size);
  Buffer.concat([...head, Buffer.from(list), packed]).copy(out);
  return out;
}

type Look = { kind: string; bold: boolean; italic: boolean };
// What the figures were drawn with: Instrument Sans, one as wide as Helvetica and Arial, and one as wide as Menlo. What a font does
// not have itself comes from the other two: letters of other alphabets, then signs.
function kindOf(list: string) {
  return /instrument/i.test(list) ? "instrument" : /mono|menlo|consolas|courier/i.test(list) ? "mono" : "sans";
}
const after = (kind: string) => [...new Set([kind, "sans", "signs"])];
const listOf = (kind: string) => [...after(kind).map((k) => "fig-" + k), "sans-serif"].join();
/** The file for it. Where there is none that is slanted, the browser slants the upright one. */
const fileOf = (kind: string, { bold, italic }: Look) =>
  kind + (bold && kind !== "signs" ? "-bold" : "") + (italic && kind === "sans" ? "-italic" : "");

const NAME = `(?:(?:&quot;|["'])[\\w -]+(?:&quot;|["'])|[\\w-]+(?: [\\w-]+)*)`;
const FAMILY = new RegExp(
  `(font-family\\s*)(?::\\s*(${NAME}(?:\\s*,\\s*${NAME})*)|=\\s*"([^"]*)"|=\\s*'([^']*)')`,
  "g",
);
const TAG = `(?:"[^"]*"|'[^']*'|[^>"'])*>`;
const PIECES = new RegExp(
  `<(style|title|desc|metadata)\\b[^>]*>[\\s\\S]*?</\\1>|<!--[\\s\\S]*?-->|<(?=[\\w/!?])${TAG}|[^<]+`,
  "g",
);
const NAMED: Record<string, string> = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: "\u00a0" };
const plain = (s: string) =>
  s.replace(/&(?:#x([\da-f]+)|#(\d+)|(\w+));/gi, (all, hex, dec, name) => {
    const c = parseInt(hex ?? dec, hex ? 16 : 10);
    return c <= 0x10ffff ? String.fromCodePoint(c) : (NAMED[name] ?? all);
  });

/** The figure with the font of its words in it. */
export function lettered(svg: string): string {
  const sheets = (svg.match(/<style\b[\s\S]*?<\/style>/g) ?? []).join();
  // A style sheet may make some of the words bold. Which ones is not worth finding out: they get both.
  const both = /font-weight\s*:\s*(?:bold|[6-9]00)/.test(sheets);
  const first = { kind: kindOf(/font-family\s*:([^;}]*)/.exec(sheets)?.[1] ?? ""), bold: false, italic: false };
  const shown = new Map<string, Set<number>>();
  const show = (text: string, look: Look) => {
    for (const s of " " + plain(text)) {
      const c = /[\t\n\r]/.test(s) ? 32 : s.codePointAt(0)!;
      const from = after(look.kind)
        .map((kind) => fileOf(kind, look))
        .find((file) => font(file).ids.has(c));
      if (from) shown.set(from, (shown.get(from) ?? new Set<number>()).add(c));
    }
  };
  const open: Look[] = [first];
  for (const [piece] of svg.matchAll(PIECES)) {
    const look = open.at(-1)!;
    if (piece[0] !== "<") {
      if (!piece.trim()) continue;
      show(piece, look);
      if (both) show(piece, { ...look, bold: true });
    } else if (piece[1] === "/") {
      if (open.length > 1) open.pop();
    } else if (!/^<(?:[!?]|(?:style|title|desc|metadata)\b)|\/>$/.test(piece)) {
      const says = (what: string) =>
        new RegExp(`[\\s;"']${what}\\s*[:=]\\s*["']*((?:&quot;|[^;"'])+)`).exec(piece)?.[1];
      const [family, weight, style] = ["font-family", "font-weight", "font-style"].map(says);
      open.push({
        kind: family ? kindOf(family) : look.kind,
        bold: weight ? /bold|[6-9]00/.test(weight) : look.bold || /^<(?:b|strong|th)\b/.test(piece),
        italic: style ? /italic|oblique/.test(style) : look.italic || /^<(?:i|em)\b/.test(piece),
      });
    }
  }
  if (!shown.size) return svg;
  const faces = [...shown].map(([file, codes]) => {
    const [kind, ...how] = file.split("-");
    const look = `font-weight:${how.includes("bold") ? 700 : 400};font-style:${how.includes("italic") ? "italic" : "normal"}`;
    const data = cut(font(file), [...codes]).toString("base64");
    return `@font-face{font-family:fig-${kind};${look};src:url(data:font/woff2;base64,${data})}`;
  });
  const named = svg.replace(FAMILY, (_, name, css, one, two) =>
    css ? `${name}:${listOf(kindOf(css))}` : `${name}="${listOf(kindOf(one ?? two))}"`,
  );
  return named.replace(new RegExp(`<svg\\b${TAG}`), (tag) => {
    const family = named === svg ? ` font-family="${listOf("sans")}"` : "";
    // Should a label be wider than its box all the same, it is better whole.
    return `${tag.slice(0, -1)}${family}><style>foreignObject{overflow:visible}${faces.join("")}</style>`;
  });
}
