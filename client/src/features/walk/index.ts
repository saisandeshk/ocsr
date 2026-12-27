// "Show me around": a way through code that somebody else has written, from place to place, or through one file, or to one thing in it.
import { FileCode, Folder, Footprints } from "@lucide/svelte";
import { fuzzy } from "../../../../shared/fuzzy";
import { repoAt } from "../../../../shared/take";
import { lastName, titleOf } from "../../../../shared/walk";
import { command, run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerFinder, registerLookup, registerSlot, registerSource, type Found } from "../../core/registry";
import { fail } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import { around, files, walks } from "./walk.svelte";

registerSource({ kind: "walk", label: "A walk", icon: Footprints, load: () => import("./Walk.svelte") });

registerSlot({
  place: "empty",
  id: "walk",
  order: 10,
  load: () => import("./Offer.svelte"),
  when: () => walks.programs.length > 0,
});

// The address of a repository: its code comes, and one is shown around in it.
registerFinder({
  id: "walk",
  heading: "Show me around",
  order: 51,
  find: () => [],
  link: (url) => {
    const r = repoAt(url);
    return r?.kind === "repo"
      ? {
          title: `Show me around ${r.name}`,
          note: "Gets the code, and walks through it",
          icon: Footprints,
          run: () => around(url),
        }
      : undefined;
  },
});

const begin = (root: string, wish = "") => void walks.start(root, wish).catch(fail);
/** The file in front, when it is long enough to be worth it. */
const file = () => {
  const path = ide.active;
  const lines = path && path[0] !== "/" && ide.known.has(path) ? ide.docs.all.get(path)?.model.getLineCount() : 0;
  return path && lines && lines > 40 ? { path, lines } : null;
};
/** The repository whose page is in front, or the page of a file in it, as long as its code is not here. */
const ahead = () => {
  const page = desk.sources.find((s) => s.id === desk.ws?.active)?.url;
  const r = page ? repoAt(page) : undefined;
  const whole = r?.kind === "repo" || r?.kind === "part" ? repoAt(r.url) : undefined;
  return whole && !walks.roots.some((at) => lastName(at) === whole.name) ? whole : undefined;
};
const NONE = "There is no code in this workspace yet. Paste the address of a repository to get some.";
registerLookup({
  id: "walk",
  placeholder: "What do you want to understand? Or choose what to see",
  none: NONE,
  empty: NONE,
  find(q) {
    const far = ahead();
    if (!ide.known.size && !far) return [];
    const roots = ide.known.size ? walks.roots : [];
    const one = file();
    const fetch = (wish = "") => void around(far!.url, wish).catch(fail);
    const said: Found[] =
      q.length > 2
        ? [
            ...(far
              ? [
                  {
                    title: `Show me: ${q}`,
                    note: `gets ${far.name} first`, // short: beside it stands a whole question
                    icon: Footprints,
                    run: () => fetch(q),
                  },
                ]
              : []),
            ...roots.slice(0, 3).map((r) => ({
              title: `Show me: ${q}`,
              note: `in ${walks.name(r)}`,
              icon: Footprints,
              run: () => begin(r, q),
            })),
          ]
        : [];
    const had = walks.lines
      .filter((l) => l.total || l.making)
      .map((l): Found => ({
        title: titleOf(l, desk.ws!.name),
        note: l.making ? "being written" : l.seen < l.total ? `${l.seen} of ${l.total} seen` : "seen",
        icon: Footprints,
        group: "Before",
        run: () => walks.open(l),
      }));
    const known = new Set(walks.lines.filter((l) => !l.wish && (l.total || l.making)).map((l) => l.root));
    const all: Found[] = [
      ...(far
        ? [{ title: `Around ${far.name}`, note: "gets its code first", icon: Footprints, run: () => fetch() }]
        : []),
      ...roots
        .filter((r) => !known.has(r))
        .slice(0, 6)
        .map((r) => ({
          title: `Around ${walks.name(r)}`,
          note: r ? "from where it starts to what comes out" : "all the code in this workspace",
          icon: Folder,
          run: () => begin(r),
        })),
      ...(one && !known.has(one.path)
        ? [
            {
              title: `Through ${one.path.split("/").at(-1)}`,
              note: `${one.lines} lines`,
              icon: FileCode,
              run: () => begin(one.path),
            },
          ]
        : []),
      ...had,
    ];
    if (!q) return all;
    const near = all.flatMap((f) => {
      const m = fuzzy(q, f.title);
      return m ? [{ f: { ...f, marks: m.marks, group: undefined }, score: m.score }] : [];
    });
    return [...near.sort((a, b) => b.score - a.score).map((x) => x.f), ...said];
  },
});
command({
  id: "walk.open",
  title: "Show me around this code",
  also: "walk tour guide explain repository codebase understand how it works",
  group: "Learn",
  keys: "Alt+Shift+G",
  icon: Footprints,
  when: () => !!desk.ws,
  off: () => "Open a workspace with code in it first, or paste the address of a repository.",
  /** `root`: somebody has pointed at something, such as a folder, or a repository that has just come. */
  run: async (root?: string) => {
    if (typeof root === "string") return begin(root);
    await Promise.all([walks.load(), files()]);
    return run("palette.open", "", "walk");
  },
});
walks.listen();
