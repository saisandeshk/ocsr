// Which file of the workspace a printed path means.
import type { Entry } from "../../../../shared/types";
import { ide } from "../../ide/ide.svelte";
let tree: Entry[] | null = null;
let files = new Set<string>();
const all = () => {
  if (tree !== ide.tree) {
    tree = ide.tree;
    files = new Set(ide.files().map((f) => f.path));
  }
  return files;
};
const tidy = (p: string) => {
  const out: string[] = [];
  for (const s of p.split("/"))
    if (s === "..") out.pop();
    else if (s && s !== ".") out.push(s);
  return out.join("/");
};
/** `cwd` is the folder it was printed in, inside the workspace. */
export function fileAt(path: string, cwd = ""): string | null {
  const known = all();
  if (path[0] === "/") {
    const p = ide.pathOf(path);
    return p && known.has(p) ? p : null;
  }
  for (const p of [tidy(`${cwd}/${path}`), tidy(path)]) if (known.has(p)) return p;
  const ends = path.includes("/") ? [...known].filter((f) => f.endsWith("/" + tidy(path))) : [];
  return ends.length === 1 ? ends[0] : null;
}
export const folder = (path: string) => path.split("/").slice(0, -1).join("/");
