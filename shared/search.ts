// What a search in the library answers.
/** `text` is the passage, with the matched words between \x02 and \x03. */
export type Passage = { anchor: string; head: string; text: string; score: number };
export type Found = Passage & {
  kind: "lesson" | "exercise" | "problem" | "word" | "topic" | "resource";
  /** A document, or the id of a topic. */ ref: string;
  title: string;
  /** The lesson that explains a word; the topic that names a book. */ of?: string;
  no?: string;
  course?: string;
  part?: string;
  topics: string[];
  more: Passage[];
};
export type SearchAnswer = {
  hits: Found[];
  counts?: Record<string, number>;
  /** What was looked for instead of a word that nobody wrote. */ instead?: string;
  ms: number;
  building?: { done: number; total: number };
};
/** A passage as pieces: [text, is it a match]. */
export const pieces = (text: string): [string, boolean][] =>
  text
    .split("\x02")
    .flatMap((p, i) => {
      if (!i) return [[p, false]] as [string, boolean][];
      const [hit, rest = ""] = p.split("\x03");
      return [
        [hit, true],
        [rest, false],
      ] as [string, boolean][];
    })
    .filter(([t]) => t);
