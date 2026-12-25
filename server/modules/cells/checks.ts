// Python's language servers and cells. They are given the text with Python wherever there is none, every line as long as
// before, and of what they say only that is passed on which is true in a session.
import { execFile } from "node:child_process";
import {
  cellMagic,
  cut,
  hasCells,
  isNotebook,
  masked,
  ofPython,
  printed,
  sourceOf,
  specials,
} from "../../../shared/cells.ts";

const lines = (text: string) => text.split("\n");
export const seen = (text: string, path: string) =>
  hasCells(path, text) ? masked(lines(text), isNotebook(path)).join("\n") : text;

/** Names a session has without anyone making them. */
const there = /^(display|get_ipython|In|Out|exit|quit|_{1,3}|_i{0,3}|_\d+)$/;
const outside = /^("await" allowed only within async function|Use of "async" not allowed outside of async function)/;
/** Whether a line belongs to a function. */
function within(all: string[], line: number) {
  let depth = /^\s*/.exec(all[line] ?? "")![0].length;
  for (let i = line - 1; i >= 0 && depth; i--) {
    const l = all[i];
    const own = l.length - l.trimStart().length;
    if (!l.trim() || own >= depth) continue;
    if (/^\s*(async\s+)?def\b/.test(l)) return true;
    depth = own;
  }
  return false;
}
export function fitting(list: any[], text: string, path: string) {
  if (!hasCells(path, text)) return list;
  const all = lines(text);
  const given = masked(all, isNotebook(path));
  // `%run`, `%store -r`, `%%capture out`: what a magic makes, or may have made, is not called unknown.
  const made = all.filter((l) => l[0] === "%").join("\n");
  const names = new Set(made.match(/[A-Za-z_]\w*/g));
  // Nor is what a library that is not here would bring.
  const any =
    /^%(run|pylab|store|load|R|rpull)\b/m.test(made) ||
    list.some((d) => d.code === "reportMissingImports" && /\bimport\s*\*/.test(all[d.range.start.line] ?? ""));
  return list.filter((d) => {
    const n = d.range.start.line;
    if (all[n] !== given[n] || (all[n]?.[0] === "%" && d.code !== "reportUndefinedVariable")) return false;
    if (outside.test(d.message) || d.code === "PLE1142" || d.code === "F704") return within(all, n);
    if (d.code === "reportUndefinedVariable") {
      const name = /^"(.+?)"/.exec(d.message)?.[1] ?? "";
      return !(any || there.test(name) || names.has(name));
    }
    // To write a thing once more, better, is what cells are for.
    return d.code !== "reportRedeclaration" && d.code !== "F811";
  });
}

type Edit = { range: { start: Spot; end: Spot }; newText: string };
type Spot = { line: number; character: number };
/** Whether the usual formatting would not do: as one program, `!ls` is a mistake, and cells of a notebook stand for themselves. */
export const apart = (text: string, path: string) => isNotebook(path) || seen(text, path) !== text;
/** Puts the code of every cell in order, each for itself. One that is not finished stays as it is. */
export async function format(
  ruff: string,
  o: { text: string; path: string; dir: string; range?: { start: Spot; end: Spot } },
): Promise<Edit[]> {
  const notebook = isNotebook(o.path);
  const all = lines(o.text.replaceAll("\r", ""));
  let cells = cut(all, notebook)
    .filter((c) => c.kind === "code" && c.from <= c.to)
    .filter((c) => !o.range || (c.from - 1 <= o.range.end.line && c.to - 1 >= o.range.start.line))
    .map((c) => ({ ...c, source: sourceOf(all, c, notebook) }))
    .filter((c) => ofPython.has(cellMagic(c.source)?.name ?? "time"));
  for (let tries = 0; cells.length && tries < 30; tries++) {
    const r = await run(
      ruff,
      o,
      cells.map((c) => c.source),
    );
    if (Array.isArray(r))
      return cells.flatMap((c, i) => {
        const source = r[i].trimEnd().replace(/^(%%.*\n)\n+/, "$1");
        if (source === c.source.trimEnd()) return [];
        return {
          range: {
            start: { line: c.from - 1, character: 0 },
            end: { line: c.to - 1, character: all[c.to - 1].length },
          },
          newText: notebook ? printed({ kind: "code", source }).replace(/^.*\n/, "") : source,
        };
      });
    if (!r) break;
    cells = cells.filter((_, i) => i !== r - 1);
  }
  return [];
}
/** The sources as ruff writes them, or the number of the cell it cannot read. */
function run(ruff: string, o: { path: string; dir: string }, sources: string[]) {
  const file = JSON.stringify({
    cells: sources.map((s) => ({
      cell_type: "code",
      execution_count: null,
      metadata: {},
      outputs: [],
      source: s.match(/.*\n|.+$/g) ?? [],
    })),
    metadata: { language_info: { name: "python" } },
    nbformat: 4,
    nbformat_minor: 4,
  });
  return new Promise<string[] | number>((done, fail) => {
    const name = o.path.replace(/\.py$/i, ".ipynb");
    const p = execFile(
      ruff,
      ["format", "--stdin-filename", name, "-"],
      { cwd: o.dir, timeout: 20_000, maxBuffer: 256 << 20 },
      (e, out, err) => {
        if (!e) return done(JSON.parse(out).cells.map((c: any) => [c.source].flat().join("")));
        // One that ends too soon is noticed where the next begins.
        const at = /ipynb:(\d+):\d+:\d+: (.*)/.exec(err);
        if (!at) return fail(new Error(err.trim() || e.message));
        done(Math.min(sources.length, Number(at[1]) - Number(/unexpected EOF/.test(at[2]))));
      },
    );
    p.stdin!.on("error", () => {});
    p.stdin!.end(file);
  });
}
