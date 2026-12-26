// Shapes beside the code: what every line of a program with arrays made the last time it ran.
import { Shapes } from "@lucide/svelte";
import { command } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { prefs, setPref } from "../../core/prefs.svelte";
import { hints } from "./shapes.svelte";

command({
  id: "shapes.toggle",
  title: "Shapes of arrays beside the code",
  also: "tensor size dimensions numpy torch show hide",
  group: "Run",
  icon: Shapes,
  when: () => !!desk.ws,
  run: () => setPref("shapes", !prefs.shapes),
});
hints.listen();
