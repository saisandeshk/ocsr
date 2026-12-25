// What a line has just worked with, written at its end. The debugger and the time machine both do this.
import type * as M from "monaco-editor/editor/editor.api.js";
import type { Mark } from "./ide.svelte";

/** The beginning of a long value, cut where a part of it ends. */
export const brief = (s: string, n = 64) => (s.length <= n ? s : s.slice(0, n).replace(/[\s,]+[^\s,]*$/, "") + ", …");
/** What a name in Python stands for all along: `np = <module 'numpy' from …>` says nothing about the line. */
const steady = /^<(module|function|class|built-in|bound method)\b/;
const QUIET = /"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|\/\/.*$|#(?!include).*$/g;

/** Values for the lines from `from` to `line`: only names that stand on a line, and each name once, on the nearest line. A value
    that begins with an arrow is where a pointer leads; any other is what a variable equals. */
export function atEnds(
  m: M.editor.ITextModel,
  from: number,
  line: number,
  values: Map<string, string>,
  className: (name: string) => string = () => "debug-value",
): Mark[] {
  const out: Mark[] = [];
  const told = new Set<string>();
  for (let l = Math.min(line, m.getLineCount()); l >= Math.max(1, from) && out.length < 40; l--) {
    const names = [
      ...new Set(
        m
          .getLineContent(l)
          .replace(QUIET, "")
          .match(/[A-Za-z_]\w*/g) ?? [],
      ),
    ].filter((w) => values.has(w) && !steady.test(values.get(w)!) && !told.has(w));
    if (!names.length) continue;
    names.forEach((w) => told.add(w));
    out.push({
      line: l,
      after: names
        .map((w) => {
          const v = brief(values.get(w)!.replace(/\s*\n\s*/g, " ")); // the rows of a tensor
          return v.startsWith("→") ? `${w} ${v}` : `${w} = ${v}`;
        })
        .join("   "),
      afterClass: names.map(className).find((c) => c !== "debug-value") ?? "debug-value",
    });
  }
  return out;
}
