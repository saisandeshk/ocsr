// Cells: a Python file cut up by "# %%" lines, or a notebook, worked on piece by piece in a session that stays alive.
import { CircleQuestionMark, Variable } from "@lucide/svelte";
import { command } from "../../core/commands.svelte";
import { registerPanel, registerSlot } from "../../core/registry";
import { ide } from "../../ide/ide.svelte";
import { ways } from "../run/run.svelte";
import { front } from "./front.svelte";
import type { After } from "./stage.svelte";

ide.onEditor((g, ed) => front.attach(g, ed));

const group = "Cells";
const on = () => !!front.stage && front.stage.book.cells.length > 0;
const run = (id: string, title: string, keys: string, after: After) => ({
  id,
  title,
  group,
  keys,
  where: "code" as const,
  typing: true,
  when: on,
  run: () => front.stage!.run(after),
});
const all = () => front.book!.cells;
const here = () => front.stage!.here!;
command(
  run("cells.next", "Run this cell and go to the next", "Shift+Enter", "next"),
  run("cells.stay", "Run this cell", "Mod+Enter", "stay"),
  run("cells.new", "Run this cell and make a new one", "Alt+Enter", "new"),
  { id: "cells.all", title: "Run all cells", group, when: on, run: () => front.stage!.start(all()) },
  {
    id: "cells.above",
    title: "Run all cells above",
    group,
    when: on,
    run: () => front.stage!.start(all().slice(0, all().indexOf(here()))),
  },
  {
    id: "cells.below",
    title: "Run this cell and all below",
    group,
    when: on,
    run: () => front.stage!.start(all().slice(Math.max(0, all().indexOf(here())))),
  },
  {
    id: "cells.stop",
    title: "Stop the running cell",
    also: "interrupt",
    group,
    keys: "Shift+F5",
    here: true,
    when: () => on() && front.book!.busy,
    run: () => front.book!.stop(),
  },
  {
    id: "cells.afresh",
    title: "End the session and start afresh",
    also: "restart kernel",
    group,
    when: () => on() && !["none", "ended"].includes(front.book!.session.phase),
    run: () => front.book!.end(),
  },
  { id: "cells.insert", title: "New cell below", group, when: on, run: () => front.stage!.insert(here(), "after") },
  {
    id: "cells.text",
    title: "New text below",
    also: "markdown",
    group,
    when: on,
    run: () => front.stage!.insert(here(), "after", true),
  },
  {
    id: "cells.split",
    title: "Split the cell at the cursor",
    group,
    keys: "Mod+Shift+-",
    where: "code",
    when: on,
    run: () => front.stage!.split(here()),
  },
  {
    id: "cells.turn",
    title: "Turn the cell into text, or into code",
    group,
    when: on,
    run: () => front.stage!.turn(here()),
  },
  { id: "cells.up", title: "Move the cell up", group, when: on, run: () => front.stage!.move(here(), -1) },
  { id: "cells.down", title: "Move the cell down", group, when: on, run: () => front.stage!.move(here(), 1) },
  {
    id: "cells.delete",
    title: "Delete the cell",
    group,
    when: on,
    run: () => front.stage!.remove(front.stage!.picked()),
  },
  { id: "cells.clear", title: "Clear the results of all cells", group, when: on, run: () => front.book!.clear(all()) },
);
ways.set("notebook", {
  title: "Run all cells",
  run: () => on() && front.stage!.start(all()),
  stop: () => front.book?.stop(),
  busy: () => !!front.book?.busy,
});
registerPanel({
  id: "names",
  title: "Names",
  icon: Variable,
  order: 30,
  load: () => import("./Names.svelte"),
  when: on,
});
registerPanel({
  id: "about",
  title: "About",
  icon: CircleQuestionMark,
  order: 31,
  load: () => import("./About.svelte"),
  when: () => on() && !!front.book!.about,
});
registerSlot({ place: "status", id: "cells", order: 5, load: () => import("./Status.svelte"), when: on });
