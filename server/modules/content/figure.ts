// Figures are drawn on white. For the dark theme they are redrawn, not inverted: lightness is mirrored in OKLCH, where
// equal steps look equal, so every color keeps its hue and the strongest line stays the strongest.
export type Figure = { width: number; height: number; themes: boolean };

const attr = (tag: string, name: string) => new RegExp(`\\s${name}\\s*=\\s*"([^"]*)"`).exec(tag)?.[1];
export function measure(svg: string): Figure {
  const tag = /<svg\b[^>]*>/.exec(svg)?.[0] ?? "";
  const box = attr(tag, "viewBox")
    ?.trim()
    .split(/[\s,]+/)
    .map(Number);
  const size = (n: string, i: number) => {
    const v = attr(tag, n);
    return v && /^[\d.]+(px)?$/.test(v) ? parseFloat(v) : box?.[i] || 0;
  };
  // A photograph inside a drawing cannot be recolored.
  return { width: Math.round(size("width", 2)), height: Math.round(size("height", 3)), themes: !/<image\b/.test(svg) };
}

const NAMED: Record<string, string> = {
  white: "ffffff",
  black: "000000",
  gray: "808080",
  grey: "808080",
  silver: "c0c0c0",
  lightgray: "d3d3d3",
  lightgrey: "d3d3d3",
  darkgray: "a9a9a9",
  darkgrey: "a9a9a9",
  dimgray: "696969",
  dimgrey: "696969",
  whitesmoke: "f5f5f5",
  gainsboro: "dcdcdc",
  red: "ff0000",
  darkred: "8b0000",
  crimson: "dc143c",
  firebrick: "b22222",
  tomato: "ff6347",
  orange: "ffa500",
  darkorange: "ff8c00",
  gold: "ffd700",
  yellow: "ffff00",
  green: "008000",
  darkgreen: "006400",
  seagreen: "2e8b57",
  lightgreen: "90ee90",
  teal: "008080",
  cyan: "00ffff",
  blue: "0000ff",
  navy: "000080",
  darkblue: "00008b",
  steelblue: "4682b4",
  royalblue: "4169e1",
  dodgerblue: "1e90ff",
  lightblue: "add8e6",
  purple: "800080",
  indigo: "4b0082",
  violet: "ee82ee",
  magenta: "ff00ff",
  pink: "ffc0cb",
  brown: "a52a2a",
  maroon: "800000",
  olive: "808000",
};
const linear = (c: number) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const gamma = (c: number) => (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055);
function flip(r: number, g: number, b: number): [number, number, number] {
  [r, g, b] = [r, g, b].map((c) => linear(c / 255));
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  const L = 0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s;
  let A = 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s;
  let B = 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s;
  // White becomes the shade of a panel, black nearly white. The bend keeps mid-tones, which carry the meaning, bright enough.
  const to = 0.21 + 0.75 * Math.max(0, 1 - L) ** 0.72;
  for (let k = L > 0.9 ? 1.5 : 1; ; k *= 0.92) {
    // pale tints need more color to be told apart in the dark; then stay within sRGB
    const x = (to + 0.3963377774 * A * k + 0.2158037573 * B * k) ** 3;
    const y = (to - 0.1055613458 * A * k - 0.0638541728 * B * k) ** 3;
    const z = (to - 0.0894841775 * A * k - 1.291485548 * B * k) ** 3;
    const out = [
      4.0767416621 * x - 3.3077115913 * y + 0.2309699292 * z,
      -1.2684380046 * x + 2.6097574011 * y - 0.3413193965 * z,
      -0.0041960863 * x - 0.7034186147 * y + 1.707614701 * z,
    ];
    if (k < 0.05 || out.every((c) => c > -0.002 && c < 1.002))
      return out.map((c) => Math.round(Math.min(1, Math.max(0, gamma(Math.max(0, c)))) * 255)) as [
        number,
        number,
        number,
      ];
  }
}
const cache = new Map<string, string>();
function dark(color: string): string {
  let out = cache.get(color);
  if (out) return out;
  const c = color.toLowerCase();
  const hex = c[0] === "#" ? (c.length < 6 ? [...c.slice(1)].map((x) => x + x).join("") : c.slice(1)) : NAMED[c];
  if (hex)
    out =
      "#" +
      flip(parseInt(hex.slice(0, 2), 16), parseInt(hex.slice(2, 4), 16), parseInt(hex.slice(4, 6), 16))
        .map((x) => x.toString(16).padStart(2, "0"))
        .join("") +
      hex.slice(6);
  else {
    const n = c.match(/[\d.]+%?/g)?.map((x) => (x.endsWith("%") ? parseFloat(x) * 2.55 : parseFloat(x)));
    out =
      c.startsWith("rgb") && n && n.length >= 3
        ? `rgba(${flip(n[0], n[1], n[2]).join(",")},${n[3] === undefined ? 1 : n[3]})`
        : color;
  }
  cache.set(color, out);
  return out;
}

const COLOR = new RegExp(
  `(?<!url\\(["']?|href=["'])#(?:[0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{3,4})(?![\\w-])|rgba?\\([^)]*\\)|(?<=(?:fill|stroke|color|background|border(?:-\\w+)?)\\s*[:=]\\s*["']?(?:[\\w.]+ [\\w.]+ )?)(?:${Object.keys(NAMED).join("|")})(?![\\w-])`,
  "gi",
);
export function darken(svg: string): string {
  const { width, height } = measure(svg);
  const [x0, y0, w = width, h = height] = attr(/<svg\b[^>]*>/.exec(svg)?.[0] ?? "", "viewBox")
    ?.trim()
    .split(/[\s,]+/)
    .map(Number) ?? [0, 0];
  let canvas = true;
  let mask = 0;
  let defs = 0;
  return svg.replace(/<style\b[^>]*>[\s\S]*?<\/style>|<!--[\s\S]*?-->|<[^>]+>/g, (tag) => {
    // In a mask, white and black mean "show" and "hide".
    if (/^<\/?mask\b/.test(tag)) {
      mask += tag[1] === "/" ? -1 : tag.endsWith("/>") ? 0 : 1;
      return tag;
    }
    if (mask || tag.startsWith("<!--")) return tag;
    if (/^<\/?defs\b/.test(tag) && !tag.endsWith("/>")) defs += tag[1] === "/" ? -1 : 1;
    const num = (n: string, d: number, whole: number) => {
      const v = attr(tag, n);
      return v === undefined ? d : v.endsWith("%") ? (parseFloat(v) / 100) * whole : parseFloat(v);
    };
    // Whatever covers the whole drawing before anything else is drawn is paper, and there may be more than one sheet of it.
    if (
      canvas &&
      /^<rect\b/.test(tag) &&
      /fill\s*[:=]\s*["']?\s*(?:#f[a-f0-9]f[a-f0-9]f[a-f0-9]|#fff|white)\b/i.test(tag) &&
      num("width", 0, w) >= w * 0.97 &&
      num("height", 0, h) >= h * 0.97 &&
      num("x", 0, w) <= x0 + 1 &&
      num("y", 0, h) <= y0 + 1
    )
      return tag.replace(/(fill\s*[:=]\s*["']?\s*)(?:#[0-9a-f]{3,6}|white)\b/i, "$1none");
    if (
      !defs &&
      /^<(?:path|polygon|polyline|line|circle|ellipse|text|use|rect)\b/.test(tag) &&
      !/^<rect\b[^>]*fill\s*[:=]\s*["']?\s*none/.test(tag)
    )
      canvas = false;
    if (/^<svg\b/.test(tag)) tag = tag.replace(/background(?:-color)?\s*:\s*[^;"']+;?/gi, "");
    const out = tag.replace(COLOR, dark);
    // What names no color is black by default.
    return /^<svg\b/.test(tag)
      ? out.replace(/^<svg\b/, `<svg color="#f0f0f0"${attr(tag, "fill") === undefined ? ' fill="#f0f0f0"' : ""}`)
      : out;
  });
}
