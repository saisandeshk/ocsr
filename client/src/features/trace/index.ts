// The time machine: record a whole run, then move through it in both directions.
import { History } from "@lucide/svelte";
import { command } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { registerPanel } from "../../core/registry";
import { ide } from "../../ide/ide.svelte";
import { runner } from "../run/run.svelte";
import { machine, type Watched } from "./machine.svelte";

const mine = () => !!desk.ws && machine.can(runner.path);
registerPanel({
  id: "trace",
  title: "Time machine",
  icon: History,
  order: 50,
  share: 0.46,
  load: () => import("./Machine.svelte"),
  when: () => !!machine.timeline || ide.panel === "trace" || mine(),
});
command(
  {
    id: "trace.record",
    title: "Record this program",
    also: "leak step back",
    group: "Time machine",
    keys: "Mod+Shift+Enter",
    icon: History,
    when: () => mine() || (!!desk.ws && !!machine.path),
    run: (path?: string, test?: Watched) => machine.record(typeof path === "string" ? path : undefined, test),
  },
  {
    id: "trace.play",
    title: "Play the recording, or pause it",
    group: "Time machine",
    when: () => machine.count > 0,
    run: () => machine.toggle(),
  },
  {
    id: "trace.back",
    title: "One line back in the recording",
    group: "Time machine",
    when: () => machine.count > 0,
    run: () => machine.step(-1),
  },
  {
    id: "trace.on",
    title: "One line on in the recording",
    group: "Time machine",
    when: () => machine.count > 0,
    run: () => machine.step(1),
  },
);
on("saved", ({ path }) => {
  if (desk.ws?.ide.record && machine.timeline?.sources[path] !== undefined && machine.front && machine.stale)
    void machine.record(machine.path);
});
machine.listen();
