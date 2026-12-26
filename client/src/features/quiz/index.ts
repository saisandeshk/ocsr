// "Quiz me" on whatever is open: a chapter of a lecture, a section of a paper, a page. One answers in one's own words.
import { CircleQuestionMark } from "@lucide/svelte";
import { command, run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { fuzzy } from "../../../../shared/fuzzy";
import { registerLookup, registerSlot, registerSource } from "../../core/registry";
import { fail } from "../../core/toast.svelte";
import { quizzes } from "./quiz.svelte";

registerSource({ kind: "quiz", label: "Questions", icon: CircleQuestionMark, load: () => import("./Quiz.svelte") });
registerSlot({
  place: "bar",
  id: "quiz",
  order: 44, // before the others: it comes and goes, and they stay where they are
  load: () => import("./Open.svelte"),
  when: () => !!desk.ws && quizzes.scopes.length > 0,
});
registerLookup({
  id: "quiz",
  placeholder: "Quiz me on",
  none: "Nothing like that in what is open.",
  find: (q) =>
    quizzes.scopes
      .map((s, n) => ({ s, n, f: q ? fuzzy(q, s.title) : { score: 0, marks: [] } }))
      .filter((x) => x.f)
      .sort((a, b) => b.f!.score - a.f!.score || a.n - b.n)
      .map(({ s, f }) => {
        const had = quizzes.about(s.id);
        return {
          title: s.title,
          note: had?.total
            ? had.done < had.total
              ? `${had.done} of ${had.total} answered`
              : `${had.right} of ${had.total}`
            : s.note,
          marks: f!.marks,
          icon: CircleQuestionMark,
          run: () => void quizzes.start(s).catch(fail),
        };
      }),
});
const here = () => !!desk.ws && quizzes.scopes.length > 0;
command(
  {
    id: "quiz.start",
    title: "Quiz me on this",
    also: "test me check understanding questions exam",
    group: "Learn",
    keys: "Alt+Shift+Q",
    icon: CircleQuestionMark,
    when: here,
    off: quizzes.none,
    run: () => quizzes.start(quizzes.scopes[0]),
  },
  {
    id: "quiz.choose",
    title: "Quiz me on another part",
    group: "Learn",
    icon: CircleQuestionMark,
    when: here,
    run: async () => {
      await quizzes.load();
      return run("palette.open", "", "quiz");
    },
  },
);
quizzes.listen();
