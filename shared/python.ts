// What both sides must read the same way in a Python program.
/** What a program imports, first names only. */
export const imports = (text: string) => [
  ...new Set(
    [...text.matchAll(/^[ \t]*(?:from[ \t]+(\w+)[\w.]*[ \t]+import\b|import[ \t]+([\w., \t]+))/gm)]
      .flatMap((m) => (m[1] ? [m[1]] : m[2].split(",").map((s) => s.trim().split(/[\s.]/)[0])))
      .filter(Boolean),
  ),
];
/** A Python on this machine, as the reader sees it. */
export type Known = {
  python: string;
  /** "ml", "the desk's own", or the title of the course that it belongs to. */ name: string;
  course?: boolean;
  version: string;
  /** What a program imports and this one does not have. */ missing?: string[];
};
/** Which Python runs a file. `chosen`: the reader has said so, for the whole workspace. */
export type Which = Known & { chosen?: boolean; all?: Known[] };
