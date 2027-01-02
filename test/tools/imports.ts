// Whether a list of suggestions in Python brings an import that nobody meant. Programs are typed letter by letter into a real desk, and
// what comes back is put in order by Monaco's own code: what would Tab take after each letter?
//
//   node test/tools/imports.ts FOLDER… [--files 20] [--each 4] [--pythons FOLDER] [--as-monaco] [--out FILE.json]
//
//   new      where a program makes a name: nothing with an import may be taken
//   use      where it uses a name that it has made: that one is meant
//   wanted   where it first uses a name that it imports, without that import: after how many letters would it come by itself?
//
// --files: programs from each folder. --each: places of a kind in each program. --as-monaco: without the desk's own order.
import "../lib/cache.ts";
import { execFileSync } from "node:child_process";
import { existsSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { parseArgs } from "node:util";
import { FuzzyScoreOptions } from "monaco-editor/base/common/filters.js";
import { CompletionModel, LineContext } from "monaco-editor/editor/contrib/suggest/browser/completionModel.js";
import { suggestions } from "../../client/src/features/languages/convert.ts";
import { root, startDesk } from "../lib/desk.ts";
import { speak } from "../lib/server.ts";

type Place = { path: string; kind: "new" | "use" | "wanted"; how: string; name: string; before: string; after: string };
type Step = { typed: string; first: string; brings: string; taken: boolean };
const { values: o, positionals: folders } = parseArgs({
  allowPositionals: true,
  options: {
    files: { type: "string", default: "20" },
    each: { type: "string", default: "4" },
    pythons: { type: "string" },
    "as-monaco": { type: "boolean" },
    out: { type: "string" },
  },
});
const meant = o["as-monaco"] ? undefined : await import("../../client/src/ide/meant.ts");
meant?.order(CompletionModel);

const spread = <T>(all: T[], n: number) => (all.length <= n ? all : Array.from({ length: n }, (_, i) => all[Math.floor((i * all.length) / n)])); // prettier-ignore
const programs = folders.flatMap((f) =>
  spread(
    (readdirSync(f, { recursive: true }) as string[])
      .filter((p) => p.endsWith(".py") && !/(^|\/)(__init__|conftest|setup)\.py$/.test(p))
      .map((p) => join(f, p))
      .filter((p) => statSync(p).size > 400 && statSync(p).size < 12_000)
      .sort(),
    Number(o.files),
  ),
);
const python = o.pythons && (readdirSync(o.pythons) as string[]).map((e) => join(o.pythons!, e, "bin/python")).find((f) => existsSync(f)); // prettier-ignore
const read = execFileSync(python || "python3", ["-I", join(root, "test/tools/written.py"), o.each, ...programs], {
  encoding: "utf8",
  maxBuffer: 1 << 28,
});
const places: Place[] = read
  .split("\n")
  .filter(Boolean)
  .flatMap((l) => {
    const { path, places } = JSON.parse(l);
    return places.map((p: Place) => ({ ...p, path }));
  });

/* ── What Monaco makes of an answer ──────────────────────────────────────── */

const snippets = "main def class dataclass for forr if while with try test cell".split(" ");
/** The words within the innermost brackets go before others. */
function nearby(before: string, after: string) {
  if (!after) return new Set<string>();
  let deep = 0;
  for (let i = before.length - 1; i >= 0; i--) {
    if (")]}".includes(before[i])) deep++;
    else if ("([{".includes(before[i]) && !deep--) return new Set(before.slice(i + 1).match(/\w+/g));
  }
  return new Set<string>();
}
function listed(r: any, { before, after }: Place, typed: string) {
  const line = before.split("\n").length;
  const start = before.length - before.lastIndexOf("\n");
  const position = { lineNumber: line, column: start + typed.length };
  const model: any = {
    getWordUntilPosition: () => ({ word: typed, startColumn: start }),
    getWordAtPosition: () => null,
    getLanguageId: () => "python",
  };
  const theirs = suggestions(r, model, position, () => undefined);
  const word = { startLineNumber: line, startColumn: start, endLineNumber: line, endColumn: position.column };
  const ours = { incomplete: true, suggestions: /[@.\w]$/.test(before) ? [] : snippets.map((label) => ({ label, kind: 28, insertText: label, range: word, sortText: label === typed ? "!" : "~" })) }; // prettier-ignore
  const items = [theirs, ours].flatMap((container) =>
    container.suggestions.map((completion: any) => {
      const textLabel: string = completion.label.label ?? completion.label;
      const from = completion.range.insert ?? completion.range;
      return {
        ...{ completion, container, provider: container, textLabel, position, labelLow: textLabel.toLowerCase() },
        sortTextLow: completion.sortText?.toLowerCase(),
        filterTextLow: completion.filterText?.toLowerCase(),
        editStart: { lineNumber: line, column: from.startColumn },
      };
    }),
  );
  const by = (x: any) => x.sortTextLow ?? "￿";
  const less = (a: string | number, b: string | number) => (a < b ? -1 : a > b ? 1 : 0);
  items.sort((a, b) => less(by(a), by(b)) || less(a.textLabel, b.textLabel) || a.completion.kind - b.completion.kind);
  const near = nearby(before, after);
  const distance = { distance: (_: unknown, c: any) => (near.has(c.label.label ?? c.label) && c.kind !== 17 ? 0 : 2 << 20) }; // prettier-ignore
  const list = new CompletionModel(items, position.column, new LineContext("", 0), distance, { filterGraceful: true }, "inline", { ...FuzzyScoreOptions.default, firstMatchCanBeWeak: false }); // prettier-ignore
  return { list, column: position.column, whole: !theirs.incomplete };
}

/* ── Typing ──────────────────────────────────────────────────────────────── */

/** What a suggestion brings besides its name: a line with an import, or the module in front of it, as in `np.linspace`. */
const more = ({ completion: c, textLabel }: any): string =>
  (c.additionalTextEdits ?? []).map((e: any) => e.text.trim()).join("; ") ||
  (c.insertText.endsWith("." + textLabel) ? c.insertText : "");
const silent: string[] = [];
type Speaker = NonNullable<Awaited<ReturnType<typeof speak>>>;
async function type(s: Speaker, p: Place): Promise<Step[]> {
  const out: Step[] = [];
  const row = p.before.split("\n").length - 1;
  const head = p.before.slice(p.before.lastIndexOf("\n") + 1);
  let now: ReturnType<typeof listed> | undefined;
  for (let n = 1; n <= p.name.length; n++) {
    const typed = p.name.slice(0, n);
    if (!now?.whole) {
      s.change(p.before + typed + p.after + "\n");
      let said: any;
      // While the server is getting ready for what a program imports, nobody answers.
      for (let i = 0; i < 5 && !(said = await s.ask("completion", row, head.length + n)); i++)
        await new Promise((ok) => setTimeout(ok, 100));
      if (!said) silent.push(`${typed} in ${p.path}`);
      now = listed(said, p, typed);
    }
    now.list.lineContext = new LineContext(head + typed, head.length + n + 1 - now.column);
    const [first] = now.list.items;
    if (!first) now = undefined; // the list goes, and the next letter asks for another
    const taken = !!first && (!meant || meant.chosen(first));
    out.push({ typed, first: first?.textLabel ?? "", brings: first ? more(first) : "", taken });
  }
  return out;
}

/** `math.` brings its import with whatever is chosen behind the point. */
async function point(s: Speaker, p: Place): Promise<boolean> {
  s.change(p.before + p.name + "." + p.after + "\n");
  const row = p.before.split("\n").length - 1;
  const r = await s.ask("completion", row, p.before.length - p.before.lastIndexOf("\n") + p.name.length);
  return !!r?.items[0]?.additionalTextEdits?.some((e: any) => e.newText.includes(p.how));
}

const d = await startDesk({ env: o.pythons ? { OCSR_PYTHONS: o.pythons } : {} });
const results: (Place & { steps: Step[]; point: boolean })[] = [];
const began = performance.now();
try {
  const waiting = [...places];
  await Promise.all(
    [1, 2, 3].map(async (n) => {
      const { id } = (await d.api("POST", "/workspaces", { name: "Typing " + n })).data;
      if (python) await d.api("PATCH", "/workspaces/" + id, { python });
      const { dir } = (await d.api("GET", "/workspaces/" + id)).data;
      const s = await speak(d, { id, dir }, "basedpyright", "a.py", "python", "import numpy\n");
      if (!s) throw new Error("basedpyright is not here");
      // Until it knows what there is to import.
      for (let i = 0; i < 200; i++) {
        s.change("import numpy\nDefaultd\n".replace("D", "d"));
        const r = await s.ask("completion", 1, 8);
        if (r?.items.some((x: any) => x.label === "defaultdict")) break;
        await new Promise((ok) => setTimeout(ok, 100));
      }
      for (let p; (p = waiting.shift());)
        results.push({
          ...p,
          steps: await type(s, p),
          point: p.kind === "wanted" && p.how.startsWith("import") && (await point(s, p)),
        });
      s.close();
    }),
  );
} finally {
  await d.stop();
}

/* ── What came of it ─────────────────────────────────────────────────────── */

const strange = (s: Step) => !!s.brings;
console.log(`${programs.length} programs, ${Math.round((performance.now() - began) / 1000)} s\n`);
const table = (title: string, all: typeof results) => {
  const steps = all.flatMap((r) => r.steps);
  const first = steps.filter(strange);
  const taken = first.filter((s) => s.taken);
  const whole = all.filter((r) => strange(r.steps.at(-1)!) && r.steps.at(-1)!.taken);
  const other = all.filter((r) => r.steps.at(-1)!.taken && ![r.name, r.name + "="].includes(r.steps.at(-1)!.first));
  console.log(
    `${title.padEnd(16)} ${String(all.length).padStart(5)} names ${String(steps.length).padStart(6)} letters   an import is first ${String(first.length).padStart(5)}, taken ${String(taken.length).padStart(5)}, of names typed out ${whole.length}; another word is taken for ${other.length}`,
  );
};
for (const kind of ["new", "use"] as const) {
  const all = results.filter((r) => r.kind === kind);
  table(kind, all);
  for (const how of new Set(all.map((r) => r.how))) if (kind === "new") table("  " + how, all.filter((r) => r.how === how)); // prettier-ignore
}
const own = results.filter((r) => r.kind === "use").map((r) => r.steps.findIndex((s) => s.first === r.name) + 1 || r.name.length); // prettier-ignore
const wanted = results.filter((r) => r.kind === "wanted");
/** After how many letters the right one would be taken. With the point, or never: one more than it has. */
const letters = wanted.map((r) => {
  const n = r.steps.findIndex((s) => s.taken && s.brings && s.first === r.name);
  return { r, n: n < 0 ? r.name.length + 1 : n + 1, never: n < 0 && !r.point };
});
const sum = (all: number[]) => all.reduce((a, b) => a + b, 0);
console.log(`                 one's own name is first after ${(sum(own) / own.length).toFixed(2)} letters`);
console.log(
  `wanted           ${String(wanted.length).padStart(5)} names, after ${(sum(letters.map((l) => l.n)) / wanted.length).toFixed(2)} of ${(sum(wanted.map((r) => r.name.length)) / wanted.length).toFixed(2)} letters, never ${letters.filter((l) => l.never).length}`,
);
if (silent.length) console.log(`\nNo answer ${silent.length} times, at ${silent.slice(0, 5).join(", ")}`);
if (o.out) writeFileSync(o.out, JSON.stringify(results));
