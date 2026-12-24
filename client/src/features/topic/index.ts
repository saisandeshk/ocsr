import { CircleDot } from "@lucide/svelte";
import { roadmap } from "../../core/atlas.svelte";
import { registerScreen, registerSource } from "../../core/registry";
import { route } from "../../core/router.svelte";
const topic = () => (route.view === "topic" ? roadmap.topic(route.id) : undefined);
registerScreen({
  view: "topic",
  title: () => topic()?.title ?? "Topic",
  path: () => topic()?.paths[0],
  load: () => import("./Screen.svelte"),
});
registerSource({ kind: "topic", label: "Topic", icon: CircleDot, load: () => import("./Source.svelte") });
