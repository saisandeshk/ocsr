import { CircleDot, Flag } from "@lucide/svelte";
import { roadmap } from "../../core/atlas.svelte";
import { command } from "../../core/commands.svelte";
import { registerFinder, registerScreen } from "../../core/registry";
import { go, route } from "../../core/router.svelte";
import { goal } from "./goal.svelte";
import { search } from "./search";
registerScreen({
  view: "map",
  title: () => (route.view === "map" && roadmap.path(route.id)?.name) || "Map",
  path: () => roadmap.path(route.id)?.id,
  load: () => import("./Map.svelte"),
});
command(
  {
    id: "map.goal",
    title: "Choose a goal",
    group: "Map",
    also: "plan where to get what to learn",
    icon: Flag,
    run: () => go("/map?goal"),
  },
  {
    id: "map.mine",
    title: "The way to my goal",
    group: "Map",
    icon: Flag,
    when: () => !!goal.id,
    run: () => go(goal.address()),
  },
);
registerFinder({
  id: "stations",
  heading: "Stations",
  order: 10,
  find: async (q) => {
    await roadmap.load();
    return roadmap.atlas
      ? search(roadmap.atlas, q, 5).map((m) => ({
          title: m.title,
          note: m.line ? "Line" : roadmap.path(m.path)?.short,
          icon: CircleDot,
          path: m.path,
          score: m.score,
          run: () => go(m.line ? "/map/" + m.id : "/topic/" + m.id),
        }))
      : [];
  },
});
