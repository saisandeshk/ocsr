// Lessons, exercises and problems on the reading side.
import { BookOpenText, CodeXml, Hammer } from "@lucide/svelte";
import { command, run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerSlot, registerSource } from "../../core/registry";

const load = () => import("./Reader.svelte");
registerSource({ kind: "lesson", label: "Lesson", icon: BookOpenText, load });
registerSource({ kind: "exercise", label: "Exercise", icon: Hammer, load });
registerSource({ kind: "problem", label: "Problem", icon: CodeXml, load });
registerSlot({
  place: "settings",
  id: "reading",
  order: 10,
  title: "Lessons",
  load: () => import("./Settings.svelte"),
});
/** Opens a document from anywhere: "computer-systems/linked-structures#step-2-walking-a-list". */
command({
  id: "read.open",
  title: "Open a lesson",
  group: "Lesson",
  run: async (to?: string) => {
    if (!to || !desk.ws) return run("palette.open");
    const { fetchDoc, thing } = await import("./docs");
    const [ref, a] = to.split("#");
    desk.add(thing(await fetchDoc(ref), a ? { a, flash: true } : undefined));
  },
});
