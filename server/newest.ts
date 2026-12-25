import { readdirSync, rmSync, statSync } from "node:fs";
import { join } from "node:path";
/** Keeps the newest entries of a folder that holds only what can be made again, and drops the others. Another window or another
    desk may be doing the same at this moment, so an entry that is gone already is nothing to stumble over. */
export function keepNewest(dir: string, keep: number, olderThan = 0) {
  readdirSync(dir)
    .map((name) => ({ name, at: statSync(join(dir, name), { throwIfNoEntry: false })?.mtimeMs ?? 0 }))
    .sort((a, b) => b.at - a.at)
    .slice(keep)
    .filter((e) => Date.now() - e.at > olderThan)
    .forEach((e) => rmSync(join(dir, e.name), { recursive: true, force: true }));
}
