// KaTeX, loaded with the first formula. Until then a formula shows as it was written.
import { esc } from "./icons";
let katex: typeof import("katex").default | undefined;
let coming: Promise<unknown> | undefined;
const made = new Map<string, string>();
const waiting = new Set<() => void>();
/** Calls back when formulas that were shown as text can be drawn. */
export const onMath = (f: () => void) => {
  waiting.add(f);
  return () => void waiting.delete(f);
};
export function tex(source: string, wide: boolean) {
  const key = (wide ? "w" : "i") + source;
  let out = made.get(key);
  if (out) return out;
  if (!katex) {
    coming ??= Promise.all([import("katex"), import("katex/dist/katex.min.css")]).then(
      ([m]) => {
        katex = m.default;
        waiting.forEach((f) => f());
      },
      () => (coming = undefined),
    );
    return `<code class="tex">${esc(source.trim())}</code>`;
  }
  out = katex.renderToString(source.trim(), {
    displayMode: wide,
    throwOnError: false,
    errorColor: "var(--bad)",
    strict: false,
  });
  if (made.size > 800) made.clear();
  made.set(key, out);
  return out;
}
/** For printing, which cannot wait for a second drawing. */
export const mathReady = async () => {
  await coming;
};
