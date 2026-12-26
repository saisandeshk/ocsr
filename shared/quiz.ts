// A few questions about something one has just read or watched, whatever it is, and what one answered.

/** What the questions are about, and the way back to it. */
export type About = {
  /** The stretch: a chapter, a section, some pages. */ title: string;
  /** What it belongs to: the lecture, the paper, the website. */ of: string;
  kind: string;
  /** The source it was taken from, inside the desk or outside. */ ref?: string;
  url?: string;
  /** Its place there, as sources keep it. */ at?: Record<string, unknown>;
  /** The same stretch has the same name each time, so that it can say that it was asked about. */ scope: string;
};
export type Verdict = "right" | "partly" | "missed";
/** `say`: in one's own words. `pick`: one of four. `predict`: what a little program prints; `out` is what it really printed here. */
export type Item = {
  kind: "say" | "pick" | "predict";
  q: string;
  /** What a good answer says. */ a: string;
  options?: string[];
  right?: number;
  code?: string;
  lang?: string;
  out?: string;
  /** The time or page where it is explained. */ where?: string;
  /** What the reader answered; "" when they did not know. */
  given?: string;
  verdict?: Verdict;
  /** What is right in what they wrote, and what is missing. */ have?: string;
  missing?: string;
  /** The question in Review that came of it. */ card?: string;
};
export type Quiz = {
  id: string;
  workspace: string;
  made: number;
  about: About;
  items: Item[];
  /** Questions are still being written. */ making: boolean;
  error?: string;
};
/** One line of what was asked in a workspace. */
export type QuizLine = Pick<Quiz, "id" | "made" | "about"> & { total: number; done: number; right: number };

/** The seconds in "8:41" or "1:02:03", or the page in "page 12". */
export function placeOf(where?: string): { seconds?: number; page?: number } | null {
  const t = /(?:(\d+):)?(\d{1,3}):(\d\d)\b/.exec(where ?? "");
  if (t) return { seconds: Number(t[1] ?? 0) * 3600 + Number(t[2]) * 60 + Number(t[3]) };
  const p = /\bpage (\d+)/i.exec(where ?? "");
  return p ? { page: Number(p[1]) } : null;
}
/** What somebody says a program prints, held against what it printed: spaces and quotation marks are not the point. */
export function sameOutput(given: string, out: string) {
  const plain = (s: string) =>
    s
      .trim()
      .split("\n")
      .map((l) =>
        l
          .replace(/["'`]/g, "")
          .replace(/\s*([,()[\]{}:])\s*/g, "$1")
          .replace(/\s+/g, " ")
          .trim(),
      ) // prettier-ignore
      .filter(Boolean)
      .join("\n");
  return plain(given) === plain(out);
}
