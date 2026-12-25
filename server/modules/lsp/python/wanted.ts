// What the programs of a workspace want from their Python: every module that they import and that is not made in the workspace.
import { readFileSync, statSync } from "node:fs";
import { relative } from "node:path";
import { isNotebook } from "../../../../shared/cells.ts";
import { imports } from "../../../../shared/python.ts";
import type { Place } from "../servers.ts";

export type Wanted = {
  /** Of the file that was opened or written in last. */ front: string[];
  /** Of the files that are open. */ open: string[];
  /** Of all files. */ all: string[];
  /** Folders without an __init__.py. Python takes one of these for a module only if nothing else has that name. */ folders: Set<string>;
};
const code = (path: string) => {
  const text = readFileSync(path, "utf8");
  if (!isNotebook(path)) return text;
  const { cells } = JSON.parse(text) as { cells?: { cell_type: string; source: string | string[] }[] };
  return (cells ?? []).flatMap((c) => (c.cell_type === "code" ? [[c.source].flat().join("")] : [])).join("\n");
};
export function wanted(p: Place): Wanted {
  const files = p.files().filter((f) => /\.(pyi?|ipynb)$/i.test(f));
  const made = new Set<string>();
  const folders = new Set<string>();
  for (const f of files) {
    const above = relative(p.dir, f)
      .replace(/\.\w+$/, "")
      .split("/");
    const name = above.pop()!;
    made.add(name === "__init__" ? (above.at(-1) ?? name) : name);
    for (const d of above) folders.add(d);
  }
  const of = (text: string) => imports(text).filter((m) => !made.has(m));
  const open = new Set(p.texts().flatMap(of));
  const all = new Set(open);
  let room = 6 << 20;
  for (const f of files.slice(0, 400))
    try {
      const { size } = statSync(f);
      if (size < 2 << 20 && (room -= size) > 0) for (const m of of(code(f))) all.add(m);
    } catch {} // it is gone, or no notebook yet
  return { front: of(p.front()), open: [...open], all: [...all], folders };
}
