// What can be done with one cell, as its menu lists it.
import {
  ArrowDown,
  ArrowDownToLine,
  ArrowUp,
  ArrowUpToLine,
  BetweenHorizontalEnd,
  BetweenHorizontalStart,
  Code,
  Eraser,
  ListEnd,
  ListStart,
  Play,
  Split,
  Trash2,
  Type,
} from "@lucide/svelte";
import { keysOf } from "../../core/commands.svelte";
import type { Item } from "../../ui/Menu.svelte";
import type { Cell } from "./book.svelte";
import type { Stage } from "./stage.svelte";

export function itemsFor(stage: Stage, c: Cell): Item[] {
  const { book } = stage;
  const { cells } = book;
  const i = cells.indexOf(c);
  const code = c.at.kind === "code";
  const has = (l: Cell[]) => l.some((c) => c.facts.phase || c.outputs.length);
  const some = (l: Cell[]) => l.some((c) => c.at.kind === "code" && c.source.trim());
  const key = (id: string) => keysOf(id).split(" ")[0] || undefined;
  return [
    ...((code
      ? [{ label: "Run it", icon: Play, keys: key("cells.stay"), disabled: c.busy, run: () => stage.start([c]) }]
      : []) as Item[]),
    {
      label: "Run all above",
      icon: ListStart,
      disabled: !some(cells.slice(0, i)),
      run: () => stage.start(cells.slice(0, i)),
    },
    {
      label: "Run from here on",
      icon: ListEnd,
      disabled: !some(cells.slice(i)),
      run: () => stage.start(cells.slice(i)),
    },
    "line",
    { label: "New cell above", icon: BetweenHorizontalStart, run: () => stage.insert(c, "before") },
    { label: "New cell below", icon: BetweenHorizontalEnd, run: () => stage.insert(c, "after") },
    { label: "New text below", icon: Type, run: () => stage.insert(c, "after", true) },
    "line",
    { label: code ? "Turn it into text" : "Turn it into code", icon: code ? Type : Code, run: () => stage.turn(c) },
    {
      label: "Split it at the cursor",
      icon: Split,
      keys: key("cells.split"),
      disabled: stage.here !== c || stage.rests(c),
      run: () => stage.split(c),
    },
    { label: "Move up", icon: ArrowUp, disabled: i < 1 || !cells[i - 1].at.mark, run: () => stage.move(c, -1) },
    {
      label: "Move down",
      icon: ArrowDown,
      disabled: i === cells.length - 1 || !c.at.mark,
      run: () => stage.move(c, 1),
    },
    "line",
    { label: "Clear its results", icon: Eraser, disabled: !has([c]), run: () => book.clear([c]) },
    {
      label: "Clear all below",
      icon: ArrowDownToLine,
      disabled: !has(cells.slice(i + 1)),
      run: () => book.clear(cells.slice(i + 1)),
    },
    { label: "Clear all", icon: ArrowUpToLine, disabled: !has(cells), run: () => book.clear(cells) },
    { label: "Delete it", icon: Trash2, danger: true, run: () => stage.remove([c]) },
  ];
}
