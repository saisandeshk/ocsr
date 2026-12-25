// Numbers as d3-format writes them, which is what `readout_format` means: ".2f", "d", ".3g", ",", ".0%", ".2e", ".3s", "+d", "x".
const HOW = /^([+ ]?)(\$?)0?(\d*)(,?)(?:\.(\d+))?(~?)([a-zA-Z%]?)$/;
const SI = ["y", "z", "a", "f", "p", "n", "µ", "m", "", "k", "M", "G", "T", "P", "E", "Z", "Y"];

export function format(v: number, how = ""): string {
  if (!Number.isFinite(v)) return Number.isNaN(v) ? "NaN" : v < 0 ? "−∞" : "∞";
  const m = HOW.exec(how.trim());
  if (!m) return String(v);
  const [, sign, money, , comma, digits, trim, kind] = m;
  const size = Math.abs(v);
  const n = digits === undefined ? undefined : Math.min(20, +digits);
  let out: string;
  let more = "";
  if (kind === "d") out = whole(size);
  else if (kind === "f" || kind === "F") out = size.toFixed(n ?? 6);
  else if (kind === "e") out = size.toExponential(n ?? 6);
  else if (kind === "%") [out, more] = [(size * 100).toFixed(n ?? 6), "%"];
  else if (kind === "p") [out, more] = [plain(+(size * 100).toPrecision(n || 6)), "%"];
  else if (kind === "r") out = plain(+size.toPrecision(n || 6));
  else if (kind === "s") {
    const three = size ? Math.max(-8, Math.min(8, Math.floor(Math.log10(+size.toPrecision(n || 6)) / 3))) : 0;
    const part = size / 10 ** (3 * three);
    out = part.toFixed(Math.max(0, (n || 6) - 1 - Math.floor(Math.log10(part || 1))));
    more = SI[three + 8];
  } else if (/^[xXob]$/.test(kind)) {
    out = Math.round(size).toString({ x: 16, X: 16, o: 8, b: 2 }[kind]);
    if (kind === "X") out = out.toUpperCase();
  } else if (kind === "g" || kind === "n") out = size.toPrecision(n || 6);
  else out = trimmed(size.toPrecision(n || 12));
  if (trim) out = trimmed(out);
  if (comma || kind === "n") out = out.replace(/^\d+/, (d) => d.replace(/\B(?=(\d{3})+$)/g, ","));
  // What is rounded to nothing has no sign.
  const minus = v < 0 && /[1-9a-f]/i.test(out.replace(/e.*$/, ""));
  return (minus ? "−" : sign) + money + out + more;
}
const whole = (v: number) => plain(Math.round(v));
/** All digits, where JavaScript would say 1e+21. */
const plain = (v: number) => (v >= 1e21 ? BigInt(v).toString() : v && v < 1e-6 ? trimmed(v.toFixed(20)) : String(v));
const trimmed = (s: string) => s.replace(/(\.\d*?)0+(?=e|$)/, "$1").replace(/\.(?=e|$)/, "");

/** What somebody typed: "0.5", "1e-3", "1,000", "−2", "50%" where percents are shown. */
export function parsed(text: string, how = ""): number | undefined {
  const t = text
    .trim()
    .replace(/[−–]/g, "-")
    .replace(/[\s_$]/g, "");
  if (!t) return undefined;
  // One comma and no point: many write 0,5.
  const n = Number((/^[^.,]*,\d{1,2}$/.test(t) ? t.replace(",", ".") : t.replace(/,/g, "")).replace(/%$/, ""));
  if (!Number.isFinite(n)) return undefined;
  return /[%p]$/.test(how) || t.endsWith("%") ? n / 100 : n;
}
/** Without the dust of adding tenths: 0.30000000000000004 is 0.3. */
export const clean = (v: number) => +v.toPrecision(12);
