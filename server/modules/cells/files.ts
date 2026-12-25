// The names of files, for one who writes a path between quotes. The session says where it stands; the desk looks, so Python
// never waits for a disk.
import { readdir, stat } from "node:fs/promises";
import { homedir } from "node:os";
import { join, resolve } from "node:path";
import type { Row } from "../../../shared/know.ts";
import { size } from "../run/tty.ts";

const MANY = 1000;
const SIZED = 200; // so many are looked at one by one
const collator = new Intl.Collator("en", { numeric: true });

/** What the folder holds that the path so far leads to, folders with a stroke at the end. */
export async function files(from: string, typed: string): Promise<Row[]> {
  if (/^\w+:\/\//.test(typed)) return [];
  const cut = typed.lastIndexOf("/") + 1;
  const name = typed.slice(cut);
  const dir = resolve(from, typed.slice(0, cut).replace(/^~(?=\/)/, homedir()) || ".");
  const all = (await readdir(dir, { withFileTypes: true }).catch(() => []))
    .filter((e) => e.name.startsWith(".") === name.startsWith(".") && e.name !== "__pycache__")
    .sort((a, b) => collator.compare(a.name, b.name))
    .slice(0, MANY);
  return Promise.all(
    all.map(async (e, i): Promise<Row> => {
      const s = i < SIZED || e.isSymbolicLink() ? await stat(join(dir, e.name)).catch(() => null) : null;
      if (e.isDirectory() || s?.isDirectory()) return [`${e.name}/`, "folder", "folder", 0];
      return [e.name, "file", s ? size(s.size) : "", 0];
    }),
  );
}
