// Files and whole folders dragged in from the laptop.
import { api, enc } from "../core/api";
import { desk } from "../core/desk.svelte";
import { fail, toast } from "../core/toast.svelte";
import { ide } from "./ide.svelte";
const junk = new Set(["node_modules", "__pycache__", ".DS_Store", "Thumbs.db", "desktop.ini"]);

async function walk(e: FileSystemEntry, at: string, out: { path: string; file: File }[]) {
  if (junk.has(e.name)) return;
  const path = at + e.name;
  if (e.isFile) out.push({ path, file: await new Promise((done, no) => (e as FileSystemFileEntry).file(done, no)) });
  else {
    const r = (e as FileSystemDirectoryEntry).createReader();
    for (;;) {
      const some = await new Promise<FileSystemEntry[]>((done, no) => r.readEntries(done, no));
      if (!some.length) break;
      for (const x of some) await walk(x, path + "/", out);
    }
  }
}
/** Copies what was dropped into a folder of the workspace. Returns the paths that were made. */
export async function bring(d: DataTransfer, to: string): Promise<string[]> {
  // The list is only there while the event is being handled. What was pasted has no entry, only the file itself.
  const items = [...d.items]
    .filter((i) => i.kind === "file")
    .map((i) => ({ entry: i.webkitGetAsEntry(), file: i.getAsFile() }));
  const found: { path: string; file: File }[] = [];
  const id = desk.ws!.id;
  const at = to ? to + "/" : "";
  for (const { entry, file } of items)
    if (entry) await walk(entry, at, found);
    else if (file) found.push({ path: at + file.name, file });
  if (!found.length) return [];
  const over = found.filter((f) => ide.known.has(f.path)).map((f) => f.path);
  const slow = setTimeout(() => toast(`Copying ${found.length === 1 ? found[0].path : found.length + " files"}`), 500);
  const left = [...found];
  let failed: any;
  await ide.saveAll();
  await Promise.all(
    [1, 2, 3, 4].map(async () => {
      for (let f; !failed && (f = left.shift());)
        try {
          await api.post(`/workspaces/${id}/upload/${enc(f.path)}`, f.file);
        } catch (e) {
          failed = e;
        }
    }),
  );
  clearTimeout(slow);
  await ide.refresh();
  if (failed) throw failed;
  if (over.length)
    toast(`Replaced ${over.length === 1 ? over[0] : over.length + " files"}`, {
      action: {
        label: "Undo",
        run: () =>
          void Promise.all(
            over.map(async (p) => {
              const { versions } = await api.get(`/history/${id}?path=${encodeURIComponent(p)}`);
              if (versions[1]) await api.post(`/history/${id}/restore`, { id: versions[1].id });
            }),
          ).catch(fail),
      },
    });
  else if (found.length > 1) toast(`Copied ${found.length} files`);
  return found.map((f) => f.path);
}
