// Remembering what was learned: a few questions a day, just before they would be forgotten.
import { GalleryVerticalEnd } from "@lucide/svelte";
import { command } from "../../core/commands.svelte";
import { registerScreen, registerSlot } from "../../core/registry";
import { go } from "../../core/router.svelte";
import { review } from "./review.svelte";

registerScreen({
  view: "review",
  title: () => "Review",
  load: () => import("./Review.svelte"),
  badge: () => review.waiting || undefined,
});
registerSlot({
  place: "home",
  id: "review",
  order: 10,
  load: () => import("./Home.svelte"),
  when: () => review.waiting > 0,
});
registerSlot({
  place: "home",
  id: "again",
  order: 12,
  load: () => import("./Again.svelte"),
  when: () => !!review.build,
});
registerSlot({
  place: "settings",
  id: "review",
  order: 40,
  title: "Reviews",
  also: "cards",
  load: () => import("./Settings.svelte"),
});
registerSlot({ place: "bar", id: "make-card", order: 0, load: () => import("./Make.svelte") });
command(
  {
    id: "review.start",
    title: "Review what you have learned",
    group: "Review",
    keys: "Alt+R",
    icon: GalleryVerticalEnd,
    run: () => go("/review"),
  },
  {
    id: "review.make",
    title: "Make a card of your own",
    group: "Review",
    keys: "Alt+C",
    run: async (o) => (await import("./Make.svelte")).make(o && typeof o === "object" && "front" in o ? o : {}),
  },
);
review.listen();
