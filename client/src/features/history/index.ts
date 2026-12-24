// The past of every file: a timeline to look through and go back along, names for the versions that matter, and deleted files.
import { Bookmark, History, RotateCcw } from "@lucide/svelte";
import { fuzzyPath } from "../../../../shared/fuzzy";
import { langOf, langSign } from "../../../../shared/syntax";
import { api } from "../../core/api";
import { command, run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerLookup } from "../../core/registry";
import { toast } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import { compareHead } from "../../ide/compare";
import { git } from "../../ide/git.svelte";
import { ago } from "../../ui/ago";

export const url = (rest = "") => `/history/${desk.ws!.id}${rest}`;
const real = () => !!ide.active && !ide.tab?.virtual;
const open = (path = ide.active!) =>
  ide.openView("history:" + path, {
    title: `${path.split("/").pop()}: history`,
    load: () => import("./Timeline.svelte"),
    props: { path },
  });
export async function back(id: number) {
  const { path } = await api.post(url("/restore"), { id });
  await ide.refresh();
  await ide.docs.look(path);
  return path as string;
}

registerLookup({
  id: "deleted",
  placeholder: "Find a deleted file",
  none: "No deleted file like that.",
  find: async (q) =>
    (await api.get<{ id: number; path: string; at: number }[]>(url("/deleted")))
      .map((d) => ({ d, f: q ? fuzzyPath(q, d.path) : { score: 0, marks: [] } }))
      .filter((x) => x.f)
      .sort((a, b) => b.f!.score - a.f!.score || b.d.at - a.d.at)
      .slice(0, 100)
      .map(({ d, f }) => ({
        title: d.path,
        note: `Deleted ${ago(d.at)}`,
        marks: f!.marks,
        sign: langSign[langOf(d.path)] || "·",
        run: async () => {
          const path = await back(d.id);
          toast(`Brought back ${path}`);
          await ide.open(path);
        },
      })),
});
registerLookup({
  id: "version",
  placeholder: "Name this version, such as: works, before refactoring",
  none: "Type a name for the file as it is now.",
  find: (q) =>
    q
      ? [
          {
            title: `Keep ${ide.active!.split("/").pop()} as “${q}”`,
            icon: Bookmark,
            run: async () => {
              await ide.docs.push(ide.tab!.doc!);
              await api.post(url(), { path: ide.active, name: q });
              toast(`Kept as “${q}”`, { action: { label: "Show", run: () => run("history.open") } });
            },
          },
        ]
      : [],
});
command(
  {
    id: "history.open",
    title: "History of this file",
    group: "File",
    icon: History,
    keys: "Alt+Shift+H",
    when: () => !!desk.ws,
    run: (path?: unknown) => {
      if (typeof path === "string") return open(path);
      if (real()) open();
    },
  },
  {
    id: "history.name",
    title: "Keep this version under a name",
    group: "File",
    icon: Bookmark,
    when: () => real() && !!ide.tab?.doc,
    run: () => run("palette.open", "", "version"),
  },
  {
    id: "history.deleted",
    title: "Bring back a deleted file",
    group: "File",
    icon: RotateCcw,
    when: () => !!desk.ws,
    run: () => run("palette.open", "", "deleted"),
  },
  {
    id: "git.compare",
    title: "Compare with the last commit",
    group: "File",
    when: () => git.repos.length > 0 && real(),
    run: (path?: unknown, line?: unknown) =>
      compareHead(typeof path === "string" ? path : ide.active!, typeof line === "number" ? line : undefined),
  },
);
