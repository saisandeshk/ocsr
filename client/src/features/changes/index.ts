// Git, as far as one needs it every day: see what changed, commit it, send it on. The rest is a command in the terminal.
import { ArrowDown, ArrowUp, GitBranch, GitCommitHorizontal, Plus } from "@lucide/svelte";
import { fuzzy } from "../../../../shared/fuzzy";
import { age, api } from "../../core/api";
import { command, run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerLookup, registerPanel, type Found } from "../../core/registry";
import { toast } from "../../core/toast.svelte";
import { git } from "../../ide/git.svelte";
import { ide } from "../../ide/ide.svelte";
import { ago } from "../../ui/ago";
import { changes } from "./changes.svelte";

changes.listen();
const some = () => !!desk.ws && git.repos.length > 0;
registerPanel({
  id: "changes",
  title: "Changes",
  icon: GitCommitHorizontal,
  order: 45,
  load: () => import("./Changes.svelte"),
  when: some,
  badge: () => Object.keys(git.changes).length || null,
});

type Branch = { name: string; at: number; on: boolean; away?: string };
let known: Promise<Branch[]> | null = null;
registerLookup({
  id: "branch",
  placeholder: "Find a branch, or name a new one",
  none: "No branch yet. Type a name for one.",
  leave: () => void (known = null),
  find: async (q) => {
    const root = changes.root;
    known ??= api.get(`/workspaces/${desk.ws!.id}/git/branches?root=${encodeURIComponent(root)}`);
    const all = await known;
    const list: Found[] = all
      .map((b) => ({ b, f: q ? fuzzy(q, b.name) : { score: 0, marks: [] as number[] } }))
      .filter((x) => x.f)
      .sort((a, b) => b.f!.score - a.f!.score || Number(b.b.on) - Number(a.b.on))
      .slice(0, 60)
      .map(({ b, f }) => ({
        title: b.name,
        note: b.on ? "You are on it" : b.away ? `On ${b.away}, ${ago(b.at)}` : ago(b.at),
        icon: GitBranch,
        marks: f!.marks,
        run: () => {
          known = null;
          if (!b.on) void changes.switch(b.name);
        },
      }));
    const name = q.trim().replace(/\s+/g, "-");
    if (name && !all.some((b) => b.name === name))
      list.push({
        title: `Make the branch ${name}`,
        note: "from where you are",
        icon: Plus,
        run: () => {
          known = null;
          void changes.switch(name, true);
        },
      });
    return list;
  },
});

command(
  {
    id: "git.changes",
    title: "Commit what changed",
    also: "git source control changes stage",
    group: "Git",
    icon: GitCommitHorizontal,
    keys: "Mod+Shift+G",
    when: () => !!desk.ws,
    run: async () => {
      // It may have been put into git just now, in a terminal: what came along with the page does not know that.
      if (!some()) age("git", desk.ws!.id);
      if (!some()) await git.refresh();
      if (!some())
        return void toast("This workspace is not in git yet", {
          action: { label: "Keep it in git", run: () => void changes.start() },
        });
      ide.show("changes");
      changes.ask();
    },
  },
  {
    id: "git.push",
    title: "Push your commits",
    also: "git sync upload",
    group: "Git",
    icon: ArrowUp,
    when: () => some() && !changes.doing,
    run: () => changes.push(),
  },
  {
    id: "git.pull",
    title: "Pull new commits",
    also: "git sync fetch update",
    group: "Git",
    icon: ArrowDown,
    when: () => some() && !changes.doing,
    run: () => changes.pull(),
  },
  {
    id: "git.branch",
    title: "Change to another branch, or make one",
    also: "git checkout switch create",
    group: "Git",
    icon: GitBranch,
    when: some,
    run: () => run("palette.open", "", "branch"),
  },
  {
    id: "git.origin",
    title: "Show the commit behind this line",
    also: "git blame annotate who wrote why history",
    group: "Git",
    icon: GitCommitHorizontal,
    when: () => some() && !!ide.active && !ide.tab?.virtual && !ide.tab?.shows,
    run: () => changes.origin(),
  },
  {
    id: "git.start",
    title: "Keep this workspace in git",
    also: "initialize repository init",
    group: "Git",
    icon: GitCommitHorizontal,
    when: () => !!desk.ws && !git.repos.some((r) => !r.root),
    run: () => changes.start(),
  },
);
