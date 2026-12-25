// What every line of a program costs: instructions, cache misses and wrong guesses, counted; for Python how often and how long.
import { Gauge } from "@lucide/svelte";
import { command } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerPanel } from "../../core/registry";
import { ide } from "../../ide/ide.svelte";
import { runner } from "../run/run.svelte";
import { costs } from "./costs.svelte";

registerPanel({
  id: "cost",
  title: "Cost",
  icon: Gauge,
  order: 55,
  load: () => import("./Cost.svelte"),
  when: () => !!costs.now || ide.panel === "cost",
});
command({
  id: "cost.count",
  title: "Count what each line costs",
  also: "profile performance cache misses instructions slow hot valgrind callgrind time",
  group: "Run",
  keys: "Mod+Alt+Enter",
  icon: Gauge,
  when: () => !!desk.ws && (costs.can(runner.path) || !!costs.now),
  run: () => costs.count(),
});
costs.listen();
