// The color codes of a terminal as pieces of text with a style. A color named by its number is one of the desk's own;
// any other keeps its hue and is made as light or dark as the page needs it.
export type Piece = { text: string; css?: string; href?: string };

const named = ["--ink-4", "--bad", "--ok", "--warn", "--info", "--s-meta", "--s-type", "--ink"];
const web = /https?:\/\/[^\s"'<>\\^`{|}]*[^\s"'<>\\^`{|}.,:;!?)\]]/g;
const cube = (n: number) => (n ? 55 + n * 40 : 0);
const none = { fg: "", bg: "", bold: false, dim: false, italic: false, under: false, back: false, gone: false };

/** The value of a color code that begins at `i`, and how many numbers it takes. */
function color(p: number[], i: number): [string, number] | null {
  if (p[i + 1] === 2 && p.length > i + 4) return [`rgb(${p[i + 2]} ${p[i + 3]} ${p[i + 4]})`, 4];
  if (p[i + 1] !== 5 || p.length <= i + 2) return null;
  const n = p[i + 2];
  if (n < 16) return [`var(${named[n % 8]})`, 2];
  const grey = 8 + (n - 232) * 10;
  if (n > 231) return [`rgb(${grey} ${grey} ${grey})`, 2];
  const c = n - 16;
  return [`rgb(${cube(Math.floor(c / 36))} ${cube(Math.floor(c / 6) % 6)} ${cube(c % 6)})`, 2];
}
function style(on: typeof none) {
  const [fg, bg] = on.back ? [on.bg || "var(--bg)", on.fg || "var(--ink-2)"] : [on.fg, on.bg];
  const own = fg.startsWith("rgb") && !bg;
  return [
    fg && `color:${own ? `oklch(from ${fg} clamp(var(--cells-lo), l, var(--cells-hi)) c h)` : fg}`,
    bg && `background:${bg}`,
    on.bold && "font-weight:650",
    on.dim && "opacity:.65",
    on.italic && "font-style:italic",
    (on.under || on.gone) && `text-decoration:${on.under ? "underline" : ""} ${on.gone ? "line-through" : ""}`,
  ]
    .filter(Boolean)
    .join(";");
}
function apply(on: typeof none, p: number[]) {
  for (let i = 0; i < p.length; i++) {
    const c = p[i];
    const tens = Math.floor(c / 10);
    if (!c) Object.assign(on, none);
    else if (c === 1) on.bold = true;
    else if (c === 2) on.dim = true;
    else if (c === 3) on.italic = true;
    else if (c === 4) on.under = true;
    else if (c === 7) on.back = true;
    else if (c === 9) on.gone = true;
    else if (c === 22) on.bold = on.dim = false;
    else if (c === 23) on.italic = false;
    else if (c === 24) on.under = false;
    else if (c === 27) on.back = false;
    else if (c === 29) on.gone = false;
    else if (c === 39) on.fg = "";
    else if (c === 49) on.bg = "";
    else if (c === 38 || c === 48) {
      const x = color(p, i);
      if (!x) return;
      on[c === 38 ? "fg" : "bg"] = x[0];
      i += x[1];
    } else if (c % 10 > 7) continue;
    else if (tens === 3 || tens === 9) on.fg = `var(${named[c % 10]})`;
    else if (tens === 4 || tens === 10) on.bg = `color-mix(in srgb, var(${named[c % 10]}) 30%, transparent)`;
  }
}

const seen = new Map<string, Piece[]>();
/** A line begins without color. The same lines come again and again while a cell prints. */
export function pieces(line: string): Piece[] {
  if (!line.includes("\x1b") && !line.includes("://")) return [{ text: line }];
  const old = seen.get(line);
  if (old) return old;
  if (seen.size > 5000) seen.clear();
  const out: Piece[] = [];
  const on = { ...none };
  const add = (text: string) => {
    if (!text) return;
    const css = style(on) || undefined;
    let at = 0;
    for (const m of text.matchAll(web)) {
      if (m.index > at) out.push({ text: text.slice(at, m.index), css });
      out.push({ text: m[0], css, href: m[0] });
      at = m.index + m[0].length;
    }
    if (at < text.length) out.push({ text: text.slice(at), css });
  };
  let at = 0;
  for (const m of line.matchAll(/\x1b\[([\d;:]*)m/g)) {
    add(line.slice(at, m.index));
    at = m.index + m[0].length;
    apply(on, m[1].split(/[;:]/).map(Number));
  }
  add(line.slice(at));
  seen.set(line, out);
  return out;
}
/** The words alone. */
export const plain = (line: string) => line.replace(/\x1b\[[\d;:]*m/g, "");
