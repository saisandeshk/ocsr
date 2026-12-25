// Which notebooks of a workspace were taken from the web, and from where: <workspace>/.ocsr/taken.json. The files themselves
// stay as their authors wrote them.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";

const at = (dir: string) => join(dir, ".ocsr", "taken.json");
export function taken(dir: string): Record<string, string> {
  try {
    const all = JSON.parse(readFileSync(at(dir), "utf8"));
    return all && typeof all === "object" ? all : {};
  } catch {
    return {};
  }
}
function keep(dir: string, all: Record<string, string>) {
  mkdirSync(dirname(at(dir)), { recursive: true });
  writeFileSync(at(dir), JSON.stringify(all, null, 1) + "\n");
}
/** The reader's copy of a notebook, if there is one. */
export const copyOf = (dir: string, ref: string) =>
  Object.entries(taken(dir)).find(([path, r]) => r === ref && existsSync(join(dir, path)))?.[0] ?? null;
export function note(dir: string, path: string, ref: string) {
  const all = Object.entries(taken(dir)).filter(([p]) => p !== path && existsSync(join(dir, p)));
  keep(dir, { ...Object.fromEntries(all), [path]: ref });
}
/** A file or a folder has another name. */
export function renamed(dir: string, from: string, to: string) {
  const all = Object.entries(taken(dir));
  const now = all.map(([p, r]) => [p === from || p.startsWith(from + "/") ? to + p.slice(from.length) : p, r]);
  if (now.some(([p], i) => p !== all[i][0])) keep(dir, Object.fromEntries(now));
}
/** A place that is free there: "notebooks/demo.ipynb", then "notebooks/demo-2.ipynb". They have a folder of their own, as exercises
 *  do: many books keep their data in "../data", and that should not be outside of the workspace. */
export function free(dir: string, name: string) {
  // eslint-disable-next-line no-control-regex
  const safe = name.replace(/[/\\\x00-\x1f]+/g, "-").replace(/^\.+/, "") || "notebook.ipynb";
  const base = "notebooks/" + (/\.ipynb$/i.test(safe) ? safe : safe + ".ipynb");
  let now = base;
  for (let n = 2; existsSync(join(dir, now)); n++) now = base.replace(/(\.\w+)$/, `-${n}$1`);
  return now;
}
