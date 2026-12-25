// What was done, day by day: seven of them on the front page, all of them on a screen of their own. Told, never judged: a day with
// nothing in it is only empty.
import { CalendarDays } from "@lucide/svelte";
import { command } from "../../core/commands.svelte";
import { registerScreen } from "../../core/registry";
import { go } from "../../core/router.svelte";

registerScreen({ view: "days", title: () => "Your days", load: () => import("./Days.svelte") });
command({
  id: "days.open",
  title: "What I have done",
  group: "Go",
  also: "days week history progress diary log",
  icon: CalendarDays,
  run: () => go("/days"),
});
