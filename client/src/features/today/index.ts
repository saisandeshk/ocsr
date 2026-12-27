// Today: the few steps of a day, from the reviews to the last question (today.svelte.ts).
import { CalendarCheck } from "@lucide/svelte";
import { command } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerSlot } from "../../core/registry";
import { route } from "../../core/router.svelte";
import { today } from "./today.svelte";

registerSlot({ place: "bar", id: "today", order: -10, load: () => import("./Bar.svelte"), when: () => today.running });
command({
  id: "today.on",
  title: "Go on with today",
  also: "plan daily start next step session study",
  group: "Go",
  keys: "Alt+G",
  icon: CalendarCheck,
  // It wins where one of its steps is in front, and on the front page.
  here: true,
  when: () =>
    !!today.steps.length &&
    (today.running ? !!today.here || route.view === "home" : route.view === "home" && !desk.ws && !!today.now),
  run: () => today.on(),
});
command({
  id: "today.start",
  title: "Start today",
  also: "plan daily session what to do now study",
  group: "Go",
  icon: CalendarCheck,
  when: () => !!today.now,
  run: () => today.open(today.now!),
});
