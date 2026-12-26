// What is new here: a page, and one line on the front page until it was read.
import { PackageOpen } from "@lucide/svelte";
import { command } from "../../core/commands.svelte";
import { registerScreen, registerSlot } from "../../core/registry";
import { go } from "../../core/router.svelte";
import { news } from "./news.svelte";

registerScreen({ view: "new", title: () => "What is new", load: () => import("./News.svelte") });
registerSlot({ place: "home", id: "news", order: 90, load: () => import("./Home.svelte"), when: () => news.fresh });
command({
  id: "news.open",
  title: "What is new here",
  also: "changes version features release",
  group: "This desk",
  icon: PackageOpen,
  run: () => go("/new"),
});
