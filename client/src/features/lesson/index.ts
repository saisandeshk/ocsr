// Lessons, exercises and problems on the reading side.
import { BookOpenText, CodeXml, Hammer, Rows3 } from "@lucide/svelte";
import { notebookAt } from "../../../../shared/notebooks";
import { portOf } from "../../../../shared/ports";
import type { Source } from "../../../../shared/types";
import { api } from "../../core/api";
import { command, run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerSlot, registerSource } from "../../core/registry";

const load = () => import("./Reader.svelte");
registerSource({ kind: "lesson", label: "Lesson", icon: BookOpenText, load });
registerSource({ kind: "exercise", label: "Exercise", icon: Hammer, load });
registerSource({ kind: "problem", label: "Problem", icon: CodeXml, load });
/** A notebook on GitHub, in Colab, on Kaggle or anywhere else. One that nobody may read is left to its own page, which says so. */
async function claim(url: URL): Promise<Partial<Source> | undefined> {
  if (portOf(url) || !notebookAt(url.href)) return;
  return api.get<Partial<Source>>("/cells/web?url=" + encodeURIComponent(url.href)).catch(() => undefined);
}
registerSource({ kind: "notebook", label: "Notebook", icon: Rows3, load, claim });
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
