// Watches a folder and everything below it, with one watch for each folder.
//
// Node can watch recursively by itself, but on Linux it then follows every single file, and loses a file that is replaced
// instead of written into. Git, most editors and this server save that way. A folder's watch sees whatever happens in it.
import { readdirSync, statSync, watch, type FSWatcher } from "node:fs";
import { join } from "node:path";

const MOST = 5000;
type Options = {
  /** A path that is not worth hearing about, nor what is below it. */
  skip: (path: string) => boolean;
  /** The folder itself is gone, or cannot be watched any more. */
  gone?: () => void;
};

/** Calls `heard` with the path, from the root, of everything that appears, changes or goes. */
export function watchTree(root: string, heard: (path: string) => void, o: Options) {
  const folders = new Map<string, FSWatcher>();
  let closed = false;

  const leave = (folder: string) => {
    for (const [f, w] of folders)
      if (f === folder || f.startsWith(folder + "/")) {
        w.close();
        folders.delete(f);
      }
  };
  /** Watches a folder and those in it. `news`: it has just appeared, so what is in it may have come before the watch did. */
  const enter = (folder: string, news: boolean) => {
    if (closed || folders.has(folder) || folders.size >= MOST) return;
    const at = folder ? join(root, folder) : root;
    let w: FSWatcher;
    try {
      w = watch(at, (event, name) => {
        if (name) changed(folder ? `${folder}/${name}` : String(name), event === "rename");
      });
    } catch (e) {
      if (!folder) throw e;
      return;
    }
    w.on("error", () => {
      leave(folder);
      if (!folder) o.gone?.();
    });
    folders.set(folder, w);
    let inside;
    try {
      inside = readdirSync(at, { withFileTypes: true });
    } catch {
      return;
    }
    for (const e of inside) {
      const path = folder ? `${folder}/${e.name}` : e.name;
      if (o.skip(path)) continue;
      if (news) heard(path);
      if (e.isDirectory()) enter(path, news);
    }
  };
  const changed = (path: string, moved: boolean) => {
    if (closed || o.skip(path)) return;
    heard(path);
    if (!moved) return;
    // A name came or went. A folder that came is watched from now on; one that went, or was exchanged for another, is not.
    leave(path);
    if (statSync(join(root, path), { throwIfNoEntry: false })?.isDirectory()) enter(path, true);
  };

  enter("", false);
  return {
    close() {
      closed = true;
      for (const w of folders.values()) w.close();
      folders.clear();
    },
    get size() {
      return folders.size;
    },
  };
}
