// Labs: things to build that belong to a course, judged by tests of which some are hidden (server/modules/labs).
import { FlaskConical, Send } from "@lucide/svelte";
import { brief } from "../../../../shared/courses";
import { nameOf } from "../../../../shared/labs";
import { roadmap } from "../../core/atlas.svelte";
import { command } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerFinder, registerSource } from "../../core/registry";
import { asked, plain } from "../gym/words";
import { checker } from "../practice/checker.svelte";
import { labs } from "./labs.svelte";

registerSource({ kind: "lab", label: "Lab", icon: FlaskConical, load: () => import("../lesson/Reader.svelte") });
/** The one that is meant: that of the file in front, or the page that is open. */
export const inFront = () => {
  const page = desk.ws?.sources.find((s) => s.id === desk.ws!.active);
  return checker.what?.lab?.ref ?? (page?.kind === "lab" ? page.ref : undefined);
};
command({
  id: "lab.submit",
  title: "Submit the lab, with its hidden tests",
  also: "hand in grade heldback final",
  group: "Practice",
  keys: "Alt+Y",
  icon: Send,
  when: () => !!desk.ws?.labs && !!inFront(),
  run: () => {
    const ref = inFront();
    const x = labs.of(ref);
    if (x) void labs.judge(x.ref, x.kind === "open" ? "grade" : "submit");
  },
});

registerFinder({
  id: "labs",
  heading: "Labs",
  order: 13,
  find: async (q) => {
    await roadmap.load();
    // "06A" and "6a" are the same one. Every course has its own.
    const words = asked(q)
      .filter((w) => !/^labs?$/.test(w))
      .map((w) => w.replace(/^0+(?=\d)/, ""));
    if (words.join("").length < 2) return [];
    const course = new Map(roadmap.atlas?.courses.map((c) => [c.id, brief(c.title)]));
    const named = (id: string) => words.every((w) => plain(nameOf(id)).split(" ").includes(w));
    return labs.all
      .filter((x) => named(x.id) || words.every((w) => plain(`${nameOf(x.id)} ${x.title}`).includes(" " + w)))
      .sort((a, b) => Number(named(b.id)) - Number(named(a.id)))
      .slice(0, 5)
      .map((x) => ({
        title: `${nameOf(x.id)}: ${x.title}`,
        note: course.get(x.course),
        icon: FlaskConical,
        run: () => labs.open(x.ref),
      }));
  },
});
