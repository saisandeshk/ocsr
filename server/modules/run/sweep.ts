// What can be built again is not kept for ever. A project in Rust leaves half a gigabyte behind, and whoever solves an exercise a day
// would have a full disk within the year. The builds of a workspace go when it is gone, and when nobody has used them for a month.
import { readdirSync, statSync } from "node:fs";
import { rm } from "node:fs/promises";
import { join } from "node:path";

const DAY = 86_400_000;
const MONTH = 30 * DAY;
/** When something in a folder was last built or used. Every program that runs again is given a new date. */
function used(dir: string) {
  const at = (p: string) => statSync(p, { throwIfNoEntry: false })?.mtimeMs ?? 0;
  return Math.max(at(dir), ...readdirSync(dir).map((f) => at(join(dir, f))));
}
/** `folders`: each has one folder for every workspace, by its id, and maybe some that belong to all. */
export async function sweep(folders: string[], there: (workspace: string) => boolean, now = Date.now()) {
  const gone: string[] = [];
  for (const folder of folders) {
    let all: string[];
    try {
      all = readdirSync(folder, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? [e.name] : []));
    } catch {
      continue; // nothing has been built yet
    }
    for (const id of all) {
      const dir = join(folder, id);
      try {
        // Another desk on this machine may keep its own here, so one that is unknown gets a few days.
        if (now - used(dir) < (there(id) ? MONTH : 3 * DAY)) continue;
        await rm(dir, { recursive: true, force: true });
        gone.push(dir);
      } catch {
        // somebody is just building there
      }
    }
  }
  return gone;
}
