// Practice as a whole: a page with every set, project and mistake, one line of it on the front page, and the sets found by their names.
import { CodeXml, Dices, Dumbbell, Hammer } from "@lucide/svelte";
import { loadProgress, roadmap } from "../../core/atlas.svelte";
import { command } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerFinder, registerScreen, registerSlot } from "../../core/registry";
import { go } from "../../core/router.svelte";
import { doneIn, gym, nextIn } from "./gym.svelte";

registerScreen({ view: "practice", title: () => "Practice", load: () => import("./Practice.svelte") });
registerSlot({ place: "home", id: "gym", order: 15, load: () => import("./Home.svelte"), when: () => !!gym.next });
const all = { group: "Practice", also: "practise exercises problems projects solve build train drill" };
command(
  {
    ...all,
    id: "practice.open",
    title: "Open practice",
    keys: "Alt+Shift+P",
    icon: Dumbbell,
    run: () => go("/practice"),
  },
  {
    ...all,
    // Beside something the same keys ask for an exercise about it (features/made).
    id: "practice.here",
    title: "Something to practice",
    keys: "Alt+P",
    icon: Dumbbell,
    when: () => !desk.ws,
    run: () => go("/practice"),
  },
  {
    ...all,
    id: "practice.any",
    title: "Surprise me with a problem",
    also: "random any exercise not solved practise",
    keys: "Alt+Shift+S",
    icon: Dices,
    run: async () => {
      await Promise.all([roadmap.load(), loadProgress()]);
      const x = gym.any();
      if (x) await gym.open(x);
    },
  },
);
registerFinder({
  id: "gym",
  heading: "Practice",
  order: 14,
  find: async (q) => {
    if (q.length < 3) return [];
    await roadmap.load();
    const words = q
      .toLowerCase()
      .split(/\s+/)
      .filter((w) => !/^(practi[cs]e|problems?|exercises?|sets?)$/.test(w));
    if (!words.length) return [];
    return gym.sets
      .filter((s) => words.every((w) => ` ${s.title.toLowerCase()}`.includes(" " + w)))
      .slice(0, 4)
      .map((s) => {
        const n = doneIn(s);
        return {
          title: s.title,
          note: `${s.project ? "Project" : "Problems"}, ${n ? `${n} of ` : ""}${s.items.length}`,
          icon: s.project ? Hammer : CodeXml,
          path: s.topic.paths[0],
          run: () => gym.open(nextIn(s) ?? s.items[0]),
        };
      });
  },
});
