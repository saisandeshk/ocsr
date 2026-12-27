// Labs: things to build that belong to a course, judged by tests of which some are hidden (server/modules/labs).
import { FlaskConical, Send } from "@lucide/svelte";
import { command } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerSource } from "../../core/registry";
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
