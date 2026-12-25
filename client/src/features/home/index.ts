import { AppWindow } from "@lucide/svelte";
import type { WorkspaceCard } from "../../../../shared/types";
import { api } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { registerFinder, registerScreen } from "../../core/registry";
import { go } from "../../core/router.svelte";
import { inside, match } from "./words";
registerScreen({ view: "home", title: () => "Desk", load: () => import("./Home.svelte") });

// The other workspaces, the last one first: Ctrl+K and Enter go back and forth between two. The list is kept here, so that it is
// there at once.
let list: WorkspaceCard[] = [];
const load = () =>
  api.get<WorkspaceCard[]>("/workspaces").then(
    (l) => void (list = l),
    () => {},
  );
for (const e of ["desk", "workspaces", "reconnected"]) on(e, load);
requestIdleCallback(() => void load(), { timeout: 3000 });
registerFinder({
  id: "workspaces",
  heading: "Workspaces",
  order: 0,
  first: true,
  find(q) {
    if (!q) void load(); // for what is typed next
    const others = list.filter((w) => w.id !== desk.ws?.id);
    const { named, other } = match(others, q);
    return (q ? [...named, ...other] : others).slice(0, 5).map((w) => ({
      title: w.name,
      note: inside(w)[0],
      icon: AppWindow,
      path: w.path,
      run: () => go("/w/" + w.id),
    }));
  },
});
