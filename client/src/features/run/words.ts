// Small ways of saying things.
/** "0.5 ms", "45 ms", "3.2 s", "2 min 5 s". A running clock moves in tenths. */
export const took = (ms: number, clock = false) =>
  ms >= 60_000
    ? `${Math.floor(ms / 60_000)} min ${Math.floor((ms % 60_000) / 1000)} s`
    : ms >= 1000 || clock
      ? `${(ms / 1000).toFixed(ms >= 10_000 && !clock ? 0 : 1)} s`
      : ms >= 10
        ? `${Math.round(ms)} ms`
        : `${ms.toFixed(1)} ms`;
export const amount = (b: number) =>
  b < 1000
    ? `${b} bytes`
    : b < 1e6
      ? `${Math.round(b / 1024)} KB`
      : b < 1e9
        ? `${(b / (1 << 20)).toFixed(b < 1e7 ? 1 : 0)} MB`
        : `${(b / (1 << 30)).toFixed(1)} GB`;
/** Splits "`n` is null" into words and code: [text, is it code]. */
export const code = (text: string): [string, boolean][] =>
  text
    .split("`")
    .map((t, i) => [t, i % 2 === 1] as [string, boolean])
    .filter(([t]) => t);
/** The same for a compiler's message, which has quotes around code: ‘;’ from gcc, ';' from clang. */
export const said = (message: string) => code(message.replace(/[‘’]/g, "`").replace(/(^|[\s(])'([^']+)'/g, "$1`$2`"));
