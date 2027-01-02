// Labs: things to build that belong to a course, judged by tests of which some are hidden (server/modules/labs).
import { FlaskConical, Send } from "@lucide/svelte";
import { brief } from "../../../../shared/courses";
import { nameOf } from "../../../../shared/labs";
import type { LabInfo } from "../../../../shared/types";
import { roadmap } from "../../core/atlas.svelte";
import { command } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerFinder, registerSource } from "../../core/registry";
import { asked, plain } from "../gym/words";
import { checker } from "../practice/checker.svelte";
import { openThing } from "../topic/topic";
import { labs, thingOf } from "./labs.svelte";

registerSource({ kind: "lab", label: "Lab", icon: FlaskConical, load: () => import("../lesson/Reader.svelte") });
command({
  id: "lab.submit",
  title: "Submit the lab, with its hidden tests",
  also: "hand in grade heldback final",
  group: "Practice",
  keys: "Alt+Y",
  icon: Send,
  when: () => !!desk.ws?.labs && !!checker.lab,
  run: () => {
    const x = labs.of(checker.lab);
    if (!x) return;
    // What comes of it is said on its page.
    if (desk.source?.ref !== x.ref) openThing(thingOf(x));
    void labs.judge(x.ref, x.kind === "open" ? "grade" : "submit");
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
    // First the one with this number, of the course that is open here, and then the one that was begun last.
    const near = (x: LabInfo) => 2 * Number(named(x.id)) + Number(x.course === desk.ws?.labs);
    return labs.all
      .filter((x) => named(x.id) || words.every((w) => plain(`${nameOf(x.id)} ${x.title}`).includes(" " + w)))
      .sort((a, b) => near(b) - near(a) || (labs.begun(b.ref) ?? 0) - (labs.begun(a.ref) ?? 0))
      .slice(0, 8)
      .map((x) => ({
        title: `${nameOf(x.id)}: ${x.title}`,
        note: course.get(x.course),
        icon: FlaskConical,
        run: () => labs.open(x.ref),
      }));
  },
});
