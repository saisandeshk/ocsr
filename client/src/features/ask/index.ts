import { Hand } from "@lucide/svelte";
import { command } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { registerSlot } from "../../core/registry";
import { notes } from "../notes/notes.svelte";
import { asking, type Wanted } from "./ask.svelte";
import { beside } from "./beside.svelte";
import { watch } from "./sights";

registerSlot({
  place: "reading",
  id: "ask",
  order: 20,
  load: () => import("./Drawer.svelte"),
  when: () => asking.open,
});
registerSlot({ place: "bar", id: "ask", order: 45, load: () => import("./Open.svelte") });
registerSlot({ place: "bar", id: "who", order: 0, load: () => import("./Who.svelte") });
registerSlot({
  place: "settings",
  id: "ask",
  order: 45,
  title: "Asking",
  also: "who helps help me answers helper assistant claude codex account",
  load: () => import("./Settings.svelte"),
});

command({
  id: "ask.open",
  title: "Ask about what is in front of you",
  group: "Ask",
  keys: "Alt+Q",
  icon: Hand,
  when: () => !!desk.ws,
  run: () => {
    // Words selected in a lesson, or lines of code. Books and websites know their own selection and send it.
    const c = notes.selection();
    asking.toggle(
      c?.text && c.kind !== "code" ? { part: { kind: "passage", title: "the selected words", text: c.text } } : {},
    );
  },
});
/** "Ask" in the menu of a selection, "Hint" beside a test. */
on("ask", (w: Wanted) => void asking.show(w));
watch();
beside.listen();
