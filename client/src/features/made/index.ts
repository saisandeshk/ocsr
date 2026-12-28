// Exercises that are made for the reader, from what they have just read or watched.
import { Hammer } from "@lucide/svelte";
import { fuzzy } from "../../../../shared/fuzzy";
import { command, run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerFinder, registerLookup, registerSource } from "../../core/registry";
import { fail } from "../../core/toast.svelte";
import { quizzes } from "../quiz/quiz.svelte";
import { makings } from "./made.svelte";

registerSource({ kind: "making", label: "Exercise", icon: Hammer, load: () => import("./Making.svelte") });
registerLookup({
  id: "made",
  placeholder: "An exercise for a part of it, or about something: say what",
  none: "Nothing is open that one could be made for.",
  find: (q) => {
    const [now] = quizzes.scopes;
    const found = quizzes.scopes
      .map((s, n) => ({ s, n, f: q ? fuzzy(q, s.title) : { score: 0, marks: [] } }))
      .filter((x) => x.f)
      .sort((a, b) => b.f!.score - a.f!.score || a.n - b.n)
      .map(({ s, f }) => ({
        title: s.title,
        note: s.note,
        marks: f!.marks,
        icon: Hammer,
        run: () => void makings.start(s).catch(fail),
      }));
    // Whoever types something else says what they want to practice.
    return q.length > 5 && now
      ? [
          ...found,
          {
            title: `An exercise about “${q}”`,
            note: now.title,
            icon: Hammer,
            run: () => void makings.start(now, { words: q }).catch(fail),
          },
        ]
      : found;
  },
});
registerFinder({
  id: "made",
  heading: "Made for you",
  order: 25,
  find: async (q) => {
    if (!makings.all.length) await makings.load();
    return makings.all
      .map((m) => ({ m, f: fuzzy(q, m.title) ?? fuzzy(q, `${m.about.title} ${m.about.of}`) }))
      .filter((x) => x.f && x.f.score > 0)
      .sort((a, b) => b.f!.score - a.f!.score)
      .slice(0, 4)
      .map(({ m }) => ({
        title: m.title,
        note: m.about.of,
        icon: Hammer,
        run: () => makings.open(m),
      }));
  },
});
const here = () => !!desk.ws && quizzes.scopes.length > 0;
command(
  {
    id: "made.start",
    title: "Give me an exercise for this",
    also: "practise practice task problem",
    group: "Learn",
    keys: "Alt+P",
    icon: Hammer,
    when: here,
    off: quizzes.none,
    run: () => makings.start(quizzes.scopes[0]),
  },
  {
    id: "made.choose",
    title: "Give me an exercise for another part, or about something",
    group: "Learn",
    icon: Hammer,
    when: here,
    run: () => run("palette.open", "", "made"),
  },
);
makings.listen();
