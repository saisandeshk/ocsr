// What was done on a day: gathered by the server from what it keeps anyway, shown by features/days.
import type { SourceKind } from "./types.ts";

/** When the day began. It begins at four in the morning: whoever studies past midnight is still in yesterday. */
export function morning(now = Date.now()): number {
  const d = new Date(now);
  d.setHours(4, 0, 0, 0);
  if (d.getTime() > now) d.setDate(d.getDate() - 1);
  return d.getTime();
}
/** The beginning of the day `n` days later, or earlier. Not always 24 hours each: clocks are changed. */
export function days(from: number, n: number): number {
  const d = new Date(from);
  d.setDate(d.getDate() + n);
  return d.getTime();
}

/** Something finished: a lesson read to its end, an exercise solved, or solved once more, a mistake found, a station the reader knows. */
export type Did = {
  what: "read" | "solved" | "again" | "found" | "known";
  kind: SourceKind;
  ref: string;
  /** For a page of the web. */ url?: string;
  title: string;
  /** "Lesson 4.9", or where an exercise is from. */ by?: string;
  topic?: string;
  path?: string;
  at: number;
};
/** Something that was in front for a while: a video, a page, a book, a lesson that is not finished. */
export type Seen = {
  kind: SourceKind;
  title: string;
  by?: string;
  ref?: string;
  url?: string;
  /** Where the reader was in it. */ place?: Record<string, any>;
  /** Where it was open, and whether it still is. */ workspace: string;
  source: string;
  open: boolean;
  path?: string;
  at: number;
};
/** Files that were worked on in a workspace, the last one first. */
export type Wrote = { workspace: string; name: string; path?: string; files: string[]; notes: boolean; at: number };
export type Day = {
  /** When it began. */ at: number;
  did: Did[];
  seen: Seen[];
  wrote: Wrote[];
  /** Questions that were asked in reviews, and those that were still known. */ asked: number;
  kept: number;
};
/** Only days with something in them, the newest first. `first`: the first day of all. */
export type Days = { days: Day[]; first?: number };
