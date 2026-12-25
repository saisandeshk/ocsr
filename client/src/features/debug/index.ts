// The debugger: stop a program where you like, look around, go on.
import { Bug } from "@lucide/svelte";
import { langOf } from "../../../../shared/syntax";
import { command } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerPanel, registerSlot } from "../../core/registry";
import { ide } from "../../ide/ide.svelte";
import "./marks.css";
import { runner } from "../run/run.svelte";
import { dbg, debugs } from "./debugger.svelte";

const here = () => !!desk.ws;
const mine = () => here() && !!runner.path && debugs.has(langOf(runner.path));
registerPanel({
  id: "debug",
  title: "Debug",
  icon: Bug,
  order: 60,
  share: 0.55,
  load: () => import("./Debug.svelte"),
  when: () => dbg.live || ide.panel === "debug" || mine(),
});
registerSlot({
  place: "bar",
  id: "debug-edit",
  order: 0,
  load: () => import("./PointEdit.svelte"),
  when: () => !!dbg.edit,
});
command(
  {
    id: "debug.start",
    title: "Debug this file, or go on",
    also: "continue launch",
    group: "Debug",
    keys: "F5",
    icon: Bug,
    // Also for what cannot be debugged: it says so, where a key that does nothing leaves one guessing.
    when: () => here() && (dbg.live || !!dbg.state.path || !!runner.path),
    run: (o?: { path?: string; first?: boolean }) =>
      dbg.stopped && !o ? dbg.go("continue") : dbg.live && !o ? undefined : dbg.launch(o?.first, o?.path),
  },
  {
    id: "debug.pause",
    title: "Pause the program",
    group: "Debug",
    keys: "F6",
    when: () => dbg.state.phase === "running",
    run: () => dbg.pause(),
  },
  {
    id: "debug.stop",
    title: "Stop debugging",
    group: "Debug",
    keys: "Shift+F5",
    when: () => dbg.live,
    run: () => dbg.stop(),
  },
  {
    id: "debug.restart",
    title: "Debug from the beginning again",
    group: "Debug",
    keys: "Mod+Shift+F5",
    when: () => dbg.live || dbg.state.phase === "ended",
    run: () => dbg.restart(),
  },
  {
    id: "debug.over",
    title: "Next line, over any call",
    also: "step over",
    group: "Debug",
    keys: "F10",
    when: () => dbg.stopped,
    run: () => dbg.go("over"),
  },
  {
    id: "debug.into",
    title: "Into the call",
    also: "step into",
    group: "Debug",
    keys: "F11",
    when: () => dbg.stopped,
    run: () => dbg.go("into"),
  },
  {
    id: "debug.out",
    title: "Out of this function",
    also: "step out",
    group: "Debug",
    keys: "Shift+F11",
    when: () => dbg.stopped,
    run: () => dbg.go("out"),
  },
  {
    id: "debug.point",
    title: "Stop at this line, or not any more",
    also: "breakpoint",
    group: "Debug",
    keys: "F9",
    when: mine,
    run: () => dbg.toggle(ide.active!, ide.cursor.line),
  },
  {
    id: "debug.when",
    title: "Stop at this line only when …",
    also: "conditional breakpoint condition hit count",
    group: "Debug",
    keys: "Shift+F9",
    when: mine,
    run: () => dbg.shape(ide.active!, ide.cursor.line),
  },
  {
    id: "debug.print",
    title: "Print something at this line instead of stopping",
    also: "logpoint breakpoint",
    group: "Debug",
    when: mine,
    run: () => dbg.shape(ide.active!, ide.cursor.line, true),
  },
  {
    id: "debug.to",
    title: "Run to this line",
    also: "run to cursor",
    group: "Debug",
    keys: "Mod+F10",
    when: () => dbg.stopped && mine(),
    run: () => dbg.to(ide.active!, ide.cursor.line),
  },
);
dbg.listen();
