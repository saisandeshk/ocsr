// What a link of a course is, in words and as a picture.
import {
  BookOpen,
  Check,
  CirclePlay,
  FileCode,
  FileText,
  NotebookPen,
  NotebookText,
  PenLine,
  Presentation,
} from "@lucide/svelte";
import type { Component } from "svelte";
import type { LinkKind } from "../../../../shared/course";
import type { RouteLink } from "../../../../shared/types";

export const looks: Record<LinkKind, { icon: Component<any>; one: string; many: string }> = {
  page: { icon: FileText, one: "Page", many: "Pages" },
  video: { icon: CirclePlay, one: "Video", many: "Videos" },
  slides: { icon: Presentation, one: "Slides", many: "Slides" },
  notes: { icon: NotebookText, one: "Notes", many: "Notes" },
  assignment: { icon: PenLine, one: "Assignment", many: "Assignments" },
  notebook: { icon: NotebookPen, one: "Notebook", many: "Notebooks" },
  code: { icon: FileCode, one: "Code", many: "Code" },
  reading: { icon: BookOpen, one: "Reading", many: "Readings" },
  solutions: { icon: Check, one: "Solutions", many: "Solutions" },
};
/** "1:02:03", "9:41". */
export const long = (s: number) => {
  const two = (n: number) => String(n).padStart(2, "0");
  const [h, m] = [Math.floor(s / 3600), Math.floor(s / 60) % 60];
  return (h ? `${h}:${two(m)}` : `${m}`) + ":" + two(Math.floor(s % 60));
};
/** What there is for a step, in a few words: "Video, slides and 3 readings". */
export function inShort(links: Pick<RouteLink, "kind">[]) {
  const all = [...Map.groupBy(links, (l) => l.kind)].map(([k, l]) =>
    l.length === 1 || looks[k].one === looks[k].many
      ? looks[k].one.toLowerCase()
      : `${l.length} ${looks[k].many.toLowerCase()}`,
  );
  const said = all.length < 2 ? (all[0] ?? "") : `${all.slice(0, -1).join(", ")} and ${all.at(-1)}`;
  return said.replace(/^./, (c) => c.toUpperCase());
}
