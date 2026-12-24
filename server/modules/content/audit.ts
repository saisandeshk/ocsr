// Renders every document there is and reports what is wrong with any of them. node server/modules/content/audit.ts [--fast]
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { cache } from "../../config.ts";
import { Library } from "./library.ts";
const t0 = performance.now();
const lib = new Library(process.argv.includes("--cold") ? mkdtempSync(join(tmpdir(), "audit-")) : cache);
const known = lib.known();
const fast = process.argv.includes("--fast");
const list = fast ? known.filter((_, i) => i % 23 === 0) : known;
console.log(
  `Index in ${(performance.now() - t0).toFixed(0)} ms: ${known.length} documents, ${lib.atlas.paths.length} paths, ${Object.keys(lib.atlas.topics).length} topics`,
);
if (lib.index.missing.length) console.log("Links to things that do not exist:", lib.index.missing);
const bad: string[] = [];
const dead = new Map<string, number>();
const leftovers: string[] = [];
const times: number[] = [];
const kinds: Record<string, number> = {};
let questions = 0;
let runnable = 0;
let cells = 0;
let bytes = 0;
for (const k of list)
  try {
    const t = performance.now();
    const d = await lib.doc(k.ref);
    times.push(performance.now() - t);
    kinds[d.kind] = (kinds[d.kind] || 0) + 1;
    questions += d.questions.length;
    cells += d.cells.length;
    runnable += d.cells.filter((c) => c.mode === "run" || c.mode === "part").length;
    bytes += d.html.length;
    for (const x of d.faults?.dead ?? []) dead.set(x, (dead.get(x) || 0) + 1);
    for (const x of d.faults?.broken ?? []) bad.push(`${k.ref}: formula ${x}`);
    const text = d.html.replace(/<(pre|code|annotation)\b[^>]*>[\s\S]*?<\/\1>/g, "").replace(/<[^>]+>/g, " ");
    if (/\*\*\S|\]\(#|^#{2,6} |\$\$|\\begin\{/m.test(text))
      leftovers.push(`${k.ref}: ${/.{0,30}(\*\*\S|\]\(#|\$\$|\\begin\{).{0,30}/.exec(text)?.[0].replace(/\s+/g, " ")}`);
    if (d.kind === "problem" && !(await lib.solution(k.ref)).files.length) bad.push(`${k.ref}: no solution`);
  } catch (e: any) {
    bad.push(`${k.ref}: ${e.message}`);
  }
times.sort((a, b) => a - b);
const cover = (f: (t: any) => boolean) => Object.values(lib.atlas.topics).filter(f).length;
console.log(
  `Rendered ${JSON.stringify(kinds)} in ${((performance.now() - t0) / 1000).toFixed(1)} s, ${(bytes / 1e6).toFixed(0)} MB; median ${times[times.length >> 1].toFixed(1)} ms, slowest ${times.at(-1)!.toFixed(0)} ms`,
);
console.log(`${questions} questions, ${cells} code blocks, ${runnable} runnable`);
console.log(
  `Topics with lessons ${cover((t) => t.parts.length)}, building ${cover((t) => t.projects.length)}, problems ${cover((t) => t.practice.length)}, self-tests ${cover((t) => t.questions)}, nothing but resources ${cover((t) => !t.parts.length && !t.projects.length && !t.practice.length)}`,
);
const placed = new Set(Object.keys(lib.index.topicsOf));
console.log(
  `On the map: ${["lesson", "exercise", "problem"].map((k) => `${known.filter((x) => x.kind === k && placed.has(x.ref)).length} of ${known.filter((x) => x.kind === k).length} ${k}s`).join(", ")}`,
);
console.log(`Failures ${bad.length}`, bad.slice(0, 20));
console.log(`Dead links ${dead.size}`, [...dead].slice(0, 20));
console.log(`Leftover Markdown ${leftovers.length}`, leftovers.slice(0, 20));
process.exit(bad.length || lib.index.missing.length ? 1 : 0);
