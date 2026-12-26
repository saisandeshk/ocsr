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

const parts = (s: string) => s.toLowerCase().match(/[\p{L}\d]+/gu) ?? [];
/** The same word in another form, or its beginning: pointers and pointer, rasterize and rasterization, tab and table. */
function alike(a: string, b: string) {
  if (a.startsWith(b) || b.startsWith(a)) return true;
  let same = 0;
  while (same < a.length && a[same] === b[same]) same++;
  return same >= Math.max(4, Math.min(a.length, b.length) - 2);
}
/** Whether a word is what was asked for: each part of its name is in the question. One that only has the asked words in its
 *  explanation is not. */
export const meant = (name: string, asked: string) => parts(name).every((w) => parts(asked).some((a) => alike(a, w)));
