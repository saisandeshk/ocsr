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
  SquarePlay,
} from "@lucide/svelte";
import type { Component } from "svelte";
import type { LinkKind } from "../../../../shared/course";
import type { RouteLink, RouteStep } from "../../../../shared/types";

export const looks: Record<LinkKind, { icon: Component<any>; one: string; many: string }> = {
  recording: { icon: SquarePlay, one: "Recording", many: "Recordings" },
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
/** "Lecture 4", where the page has numbered it. */
export const rankOf = (s: RouteStep) => (s.no && s.what ? `${s.what[0].toUpperCase()}${s.what.slice(1)} ${s.no}` : "");
/** Whether there is more to say of a step than its name: one page behind it says nothing new. */
export const tells = (links: Pick<RouteLink, "kind">[] = []) =>
  links.length > 1 || (!!links[0] && links[0].kind !== "page");
/** As wide as the longest number of the steps, or nothing where none has one. */
export const room = (steps: { no?: string }[]) => {
  const most = Math.max(0, ...steps.map((s) => s.no?.length ?? 0));
  // In signs of the 12px mono they are set in, for what stands under them has another font.
  return most ? `${(most * 7.2 + 14).toFixed(1)}px` : "0px";
};
/** What there is for a step, in a few words: "Video, slides and 3 readings". */
export function inShort(links: Pick<RouteLink, "kind" | "title" | "at">[]) {
  if (!tells(links)) return "";
  // A section of a book: its page.
  if (links.length === 1 && links[0].at) return links[0].title;
  const all = [...Map.groupBy(links, (l) => l.kind)].map(([k, l]) =>
    l.length === 1 || looks[k].one === looks[k].many
      ? looks[k].one.toLowerCase()
      : `${l.length} ${looks[k].many.toLowerCase()}`,
  );
  const said = all.length < 2 ? (all[0] ?? "") : `${all.slice(0, -1).join(", ")} and ${all.at(-1)}`;
  return said.replace(/^./, (c) => c.toUpperCase());
}
