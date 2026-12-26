// Find the mistake: programs that are right but for one place, to be found by reading, running and debugging them.
import { Bug } from "@lucide/svelte";
import type { Hunt } from "../../../../shared/hunts";
import { langName } from "../../../../shared/syntax";
import { api } from "../../core/api";
import { command } from "../../core/commands.svelte";
import { registerFinder, registerSlot, registerSource } from "../../core/registry";
import { toast } from "../../core/toast.svelte";
import { hunts, openHunt } from "./hunts.svelte";

registerSource({ kind: "hunt", label: "Find the mistake", icon: Bug, load: () => import("./Hunt.svelte") });
registerSlot({
  place: "home",
  id: "hunt",
  order: 20,
  load: () => import("./Home.svelte"),
  when: () => !!hunts.today,
});
command({
  id: "hunt.open",
  title: "Find a mistake",
  group: "Practice",
  icon: Bug,
  run: async () => {
    await hunts.load();
    const { today } = hunts;
    if (today) return openHunt(today.hunt.id);
    toast("There is nothing to find here yet. The exercises are fetched the first time ocsr runs.");
  },
});
// They would stand in the way of whoever looks for an exercise, so they come only when they are asked for.
const ASKED = /\b(hunts?|mistakes?|bugs?)\b/gi;
registerFinder({
  id: "hunts",
  heading: "Find the mistake",
  order: 15,
  find: async (q, signal) => {
    if (q.search(ASKED) < 0) return [];
    const about = q
      .replace(ASKED, " ")
      .replace(/\b(find|the|an?|in|of|with|for)\b/gi, " ")
      .trim();
    const list = about
      ? await api.get<Hunt[]>("/hunts/find?q=" + encodeURIComponent(about), { signal })
      : hunts.today
        ? [hunts.today.hunt]
        : [];
    return list.map((h) => ({
      title: h.title,
      note: h.state === "found" ? `${langName[h.lang]}, found` : langName[h.lang],
      icon: Bug,
      run: () => openHunt(h.id),
    }));
  },
});
hunts.listen();
