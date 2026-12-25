// Puts the imports of a program in order: what is missing comes, what nobody uses goes, and the rest stands as everyone writes it.
import { execFile } from "node:child_process";
import { cut, hasCells, isNotebook } from "../../../../shared/cells.ts";
import { compare } from "../../../../shared/merge.ts";
import { seen } from "../../cells/checks.ts";
import { bound, bring, type Names, type Offer } from "./names.ts";

type Edit = ReturnType<typeof bring>[number];
/** `name`: used at this line, and nobody made it. */
export type Lost = { name: string; line: number };
/** The names that nobody made, of what the server has found. */
export const undefineds = (found: any[]): Lost[] =>
  found.flatMap((d) => {
    const name = d.code === "reportUndefinedVariable" && /^"(\w+)" is not defined/.exec(d.message)?.[1];
    return name ? [{ name, line: d.range.start.line }] : [];
  });
const list = (names: string[]) => new Intl.ListFormat("en-GB").format(names);

function apply(text: string, edits: Edit[]) {
  const all = text.split("\n");
  // From below, so that no edit moves the place of another. Two at one place stand in the order in which they come.
  for (const e of edits.toReversed()) {
    const { line, character } = e.range.start;
    all[line] = all[line].slice(0, character) + e.newText + all[line].slice(character);
  }
  return all.join("\n");
}
/** The cell of a line, where there are cells. */
export function cellAt(path: string, text: string, line: number): [number, number] | undefined {
  if (!hasCells(path, text)) return;
  const c = cut(text.split("\n"), isNotebook(path)).find((c) => c.mark <= line + 1 && line + 1 <= c.end);
  return c && [c.mark, c.end];
}
/** The text with an import for each name, from where it most likely comes. In cells it goes into the first that needs it. */
export function complete(text: string, lost: Lost[], path: string, names: Names, top: string) {
  const first = new Map<string, number>();
  for (const { name, line } of lost) if (!((first.get(name) ?? Infinity) <= line)) first.set(name, line);
  const added: Offer[] = [];
  // From below: what is added there does not move those above.
  for (const [name, line] of [...first].sort((a, b) => b[1] - a[1])) {
    const o = names.of(name, text, path, top)[0];
    if (!o || o.via) continue;
    added.unshift(o);
    text = apply(text, bring(o, text, cellAt(path, text, line)));
  }
  return { text, added };
}

/** Lets ruff take out what is not used, and sort. In cells nothing is sorted: a mark is a comment to it, and would go along with the
 *  import below. There it is given the text as the language servers have it, where `%time f()` is a use of f. */
async function sorted(ruff: string, text: string, path: string, dir: string): Promise<string> {
  const run = (given: string, ...args: string[]) =>
    new Promise<string>((done, fail) => {
      const p = execFile(
        ruff,
        ["check", "--exit-zero", "--no-cache", ...args, "--stdin-filename", path.replace(/\.ipynb$/i, ".py"), "-"],
        { cwd: dir, timeout: 20_000, maxBuffer: 64 << 20 },
        (e, out) => (e ? fail(e) : done(out)),
      );
      p.stdin!.on("error", () => {});
      p.stdin!.end(given);
    });
  if (!hasCells(path, text)) return (await run(text, "--quiet", "--select", "F401,I001", "--fix")) || text;
  type Place = { row: number; column: number };
  type Found = { fix: { edits: { content: string; location: Place; end_location: Place }[] } | null };
  const found: Found[] = JSON.parse(await run(seen(text, path), "--select", "F401", "--output-format", "json"));
  // Of two names that nobody uses in one line, both bring the change for that line.
  const edits = [...new Set(found.flatMap((f) => (f.fix?.edits ?? []).map((e) => JSON.stringify(e))))].map((e) =>
    JSON.parse(e),
  );
  const all = text.split("\n");
  const starts = all.reduce((s, l) => [...s, s.at(-1)! + l.length + 1], [0]);
  const at = (p: Place) => Math.min(text.length, starts[p.row - 1] + p.column - 1);
  for (const e of edits.sort((a, b) => at(b.location) - at(a.location)))
    text = text.slice(0, at(e.location)) + e.content + text.slice(at(e.end_location));
  return text;
}

/** The changes that make one text of the other, line by line. */
export function changes(before: string, after: string): Edit[] {
  const [a, b] = [before.split("\n"), after.split("\n")];
  const end = (line: number) => ({ line, character: a[line].length });
  return compare(a, b).map((h) => {
    const text = b.slice(h.b0, h.b1).join("\n");
    const none = h.b0 === h.b1;
    const start = { line: h.a0, character: 0 };
    if (h.a1 < a.length)
      return { range: { start, end: { line: h.a1, character: 0 } }, newText: none ? "" : text + "\n" };
    // The last line has none below it to begin at: the end of the one before goes along.
    if (h.a0 && (none || h.a0 === a.length))
      return { range: { start: end(h.a0 - 1), end: end(a.length - 1) }, newText: none ? "" : "\n" + text };
    return { range: { start, end: end(a.length - 1) }, newText: text };
  });
}
/** What has to change, and what that is in words. */
export async function ordered(o: {
  text: string;
  lost: Lost[];
  path: string;
  top: string;
  names: Names;
  ruff: string;
}) {
  const with_ = complete(o.text, o.lost, o.path, o.names, o.top);
  // A program that cannot be read, because a bracket is open somewhere, is only given what it lacks.
  const now = await sorted(o.ruff, with_.text, o.path, o.top).catch(() => with_.text);
  const before = bound(o.text);
  const after = bound(now);
  const gone = [...before.keys()].filter((n) => !after.has(n));
  const said = [
    with_.added.length ? `Added ${list(with_.added.map((a) => a.name))}` : "",
    gone.length ? `${with_.added.length ? "removed" : "Removed"} ${list(gone)}` : "",
  ].filter(Boolean);
  const edits = changes(o.text, now);
  return { edits, said: said.join(", ") || (edits.length ? "The imports are in order" : "The imports were in order") };
}
