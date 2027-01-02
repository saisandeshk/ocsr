// Which files of a lab stand open when somebody comes to it: what they write, the file to begin with in front, or the one that they
// have written in last. Never one that says of itself that it is given.
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { basename, dirname, join } from "node:path";
import type { LabAt } from "../content/labs.ts";

/** What a lab has besides what is written for it. */
const ASIDE = /^(visible|visible_tests|solution|given|before|data|fixtures|artifacts?|__pycache__|\..*)$/;
/** Tests are somebody's own where the lab asks for some, and nobody begins with them unless it says so. */
const TESTS = /^(tests|regression_tests|review_tests)$/;
const CODE = /\.(py|c|cu|h|s|S|sh|sql)$/;
const WORDS = /\.(toml|md)$/;
/** How the courses say in the head of a file that it is not the reader's. */
const GIVEN =
  /you do not (need to change|edit) this file|do not (edit|change) (it|this file)|this file is given|all of this is given|nothing to change here/i;
const GAP = /raise NotImplementedError|^\s*\.\.\.\s*$|TODO/m;

const read = (f: string) => readFileSync(f, "utf8");
export const given = (f: string) =>
  GIVEN.test(
    read(f)
      .slice(0, 1500)
      .split("\n", 16)
      .join(" ")
      .replace(/[\s*#-]+/g, " "),
  );
function walk(here: string, dir = "", deep = 3): string[] {
  const at = join(here, dir);
  return (existsSync(at) ? readdirSync(at, { withFileTypes: true }) : []).flatMap((e) =>
    e.isDirectory()
      ? deep && !ASIDE.test(e.name)
        ? walk(here, join(dir, e.name), deep - 1)
        : []
      : [join(dir, e.name)],
  );
}
/** Files that the lab names itself, by their place in the workspace. Those of the library that grows lie beside all labs. */
export const named = (x: LabAt) => x.write.map((f) => (f.startsWith("src/forge/") ? f : `labs/${x.id}/${f}`));

/** `dir` is the workspace, `from` the lab in the material. No more than three, by their place in the workspace. */
export function begins(dir: string, x: LabAt, from: string): string[] {
  const here = join(dir, "labs", x.id);
  const placed = (f: string) => `labs/${x.id}/${f}`;
  const all = walk(here).filter((f) => !/^(README|conftest|__init__)/.test(basename(f)));
  const page = read(join(from, "README.md"));
  const task = page.slice(Math.max(0, page.search(/^## What you (write|fix|do)\b/m)));
  // The lab may say where to begin. Otherwise it is where something is missing, in the order in which its page speaks of it.
  const SILENT = 1e7;
  const spoken = (f: string) => {
    const [i, k] = [task, page].map((t) => t.search(new RegExp(`(?<![\\w/])(labs/${x.id}/)?${literal(f)}(?!\\w)`)));
    return i >= 0 ? i : k >= 0 ? 1e6 + k : SILENT;
  };
  const rank = (f: string) => {
    const at = spoken(f);
    if (/\.h$/.test(f) || WORDS.test(f)) return 1e8 + at;
    const yours =
      f === x.main ||
      new RegExp(`\`${literal(f)}\` *\\| *your file`, "i").test(page) ||
      (at < SILENT && GAP.test(read(join(here, f))));
    return (yours ? 0 : 2e7) + at;
  };
  const own = (list: string[]) =>
    list.filter((f) => !TESTS.test(f.split("/")[0]) && !given(join(here, f))).map((f) => ({ f, at: rank(f) }));
  const code = own(all.filter((f) => CODE.test(f)));
  const order = (code.length ? code : own(all.filter((f) => WORDS.test(f)))).sort(
    (a, b) => a.at - b.at || (a.f < b.f ? -1 : 1),
  );
  const first = named(x).filter((f) => existsSync(join(dir, f)));
  // What its page does not speak of is there to be found, and not in the way.
  const open = first.length ? first : order.filter((o, i) => !i || spoken(o.f) < SILENT).map((o) => placed(o.f));
  const last = lately(dir, x, [...all.filter((f) => CODE.test(f) || WORDS.test(f)).map(placed), ...first]);
  return [...new Set([...(last ? [last] : []), ...open])].slice(0, 3);
}
const literal = (f: string) => f.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** The file that was written in last since the lab was begun. Its page is copied with its files, which are as old as the course. */
function lately(dir: string, x: LabAt, files: string[]) {
  const page = statSync(join(dir, "labs", x.id, "README.md"), { throwIfNoEntry: false });
  if (!page) return;
  // A whole package is to be written where its first file is.
  const more = files
    .filter((f) => f.startsWith("src/") && basename(f) === "__init__.py")
    .flatMap((f) => walk(join(dir, dirname(f))).map((g) => join(dirname(f), g)))
    .filter((f) => CODE.test(f));
  let found: { f: string; at: number } | undefined;
  for (const f of new Set([...files, ...more])) {
    const at = statSync(join(dir, f)).mtimeMs;
    if (at > page.ctimeMs && at > (found?.at ?? 0) && !given(join(dir, f))) found = { f, at };
  }
  return found?.f;
}
