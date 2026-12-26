// What reviews are made of, for the server and the client.
import type { About } from "./quiz.ts";
export type Grade = 1 | 2 | 3 | 4;
export const grades = ["Missed", "Hard", "Good", "Easy"] as const;
/** A question that comes back. `ref` is where it was asked; an own card has the place it was made at, if any. */
export type Card = {
  id: string;
  ref: string;
  own: boolean;
  topic?: string;
  path?: string;
  /** Never answered before. */ fresh: boolean;
  /** Forgotten more than a few times. */ leech: boolean;
};
/** Its text, sent when it is about to be asked. `next`: when it would come back, by grade. */
export type Asked = Card & {
  q: string;
  a: string;
  title: string;
  course?: string;
  no?: string;
  anchor?: string;
  /** What of the reader's own it is about, and where that is explained. */
  about?: About & { where?: string; workspace?: string };
  next: [string, string, string, string];
};
/** Something solved before, to be built once more from its empty starter. */
export type Rebuild = {
  ref: string;
  title: string;
  kind: string;
  /** Where it was solved, and the file. */ workspace: string;
  path: string;
  last: number;
  times: number;
  begun: boolean;
};
export type Session = { cards: Card[]; /** Due, but more than a day should hold. */ later: number; done: number };
export type Summary = {
  due: number;
  fresh: number;
  done: number;
  /** When the next one falls due, if none is due now. */ next?: number;
  total: number;
};
export type Knowledge = {
  /** Questions that have been answered, and how many of them are remembered now. */ asked: number;
  remembered: number;
  due: number;
  /** 0 to 1. */ strength: number;
};
/** "10 min", "4 days", "3 weeks", "5 months". */
export function span(ms: number): string {
  const m = ms / 60_000;
  const d = ms / 86_400_000;
  const n = (x: number, one: string) => {
    const r = Math.round(x);
    return `${r} ${one}${r === 1 ? "" : "s"}`;
  };
  return m < 1.5
    ? "1 min"
    : m < 55
      ? `${Math.round(m)} min`
      : d < 0.95
        ? n(m / 60, "hour")
        : d < 13
          ? n(Math.max(1, d), "day")
          : d < 60
            ? n(d / 7, "week")
            : d < 700
              ? n(d / 30.4, "month")
              : n(d / 365, "year");
}
