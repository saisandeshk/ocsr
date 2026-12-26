// A walk through a program: from place to place in the order in which one understands it best, each with a few lines of its code.
export type Stop = {
  title: string;
  /** From the top of the workspace, and the lines it is about. */ path: string;
  from: number;
  to: number;
  /** How the first of them reads, without the spaces around it. Files change, and lines move. */ see: string;
  text: string;
  /** Something to find out in these lines, and what one finds. */ ask?: string;
  answer?: string;
  /** Somebody has been there. */ seen?: boolean;
};
export type Walk = {
  id: string;
  workspace: string;
  made: number;
  /** The folder or the file it goes through; "" for all that is in the workspace. */ root: string;
  /** What they wanted to understand; "" for the whole of it. */ wish: string;
  /** What this program is, and which way goes through it. */ what: string;
  stops: Stop[];
  /** Small changes to make, and what to watch for then. */ tries: string[];
  /** What else in it is worth a walk, as one would ask for it. */ next: string[];
  /** What was read for it, out of how many files. */ reads: string[];
  of: number;
  /** It is still being written. */ making: boolean;
  error?: string;
};
/** One line of the walks in a workspace. */
export type WalkLine = Pick<Walk, "id" | "made" | "root" | "wish" | "making"> & { total: number; seen: number };

/** What a folder or a file is called. */
export const lastName = (path: string) => path.split("/").at(-1) ?? "";
/** What a walk is called: what they asked, or what it goes through. */
export const titleOf = (w: Pick<Walk, "root" | "wish">, workspace: string) =>
  w.wish || `Around ${lastName(w.root) || workspace}`;

/** Where the lines of a stop are by now: the same first line, the one that is nearest to where it was. */
export function whereIs(lines: string[], s: Pick<Stop, "from" | "to" | "see">): { from: number; to: number } | null {
  const see = s.see.trim();
  let from = 0;
  for (let off = 0; off < lines.length && !from; off++)
    for (const n of [s.from - off, s.from + off])
      if (lines[n - 1]?.trim() === see) {
        from = n;
        break;
      }
  return from && see ? { from, to: Math.min(lines.length, from + Math.max(0, s.to - s.from)) } : null;
}
const names = (line = "") => line.match(/[a-z_]\w*/gi) ?? [];
const NEAR = 60;
/** The same after somebody has changed something: a first line that has one name more or less, or another number in it, is still the
 *  same line. Another function that looks like it is not. */
export function whereNow(lines: string[], s: Pick<Stop, "from" | "to" | "see">) {
  const there = whereIs(lines, s);
  if (there) return there;
  const old = names(s.see);
  const same = (line?: string) => {
    const now = names(line);
    if (Math.min(old.length, now.length) < 2 || old[0] !== now[0] || old[1] !== now[1]) return false;
    const [few, many] = old.length < now.length ? [old, now] : [now, old];
    let n = 0;
    for (const w of many) if (w === few[n]) n++;
    return n === few.length;
  };
  for (let off = 0; off <= NEAR; off++)
    for (const n of [s.from - off, s.from + off])
      if (same(lines[n - 1]))
        return whereIs(lines, { ...s, to: n + Math.max(0, s.to - s.from), from: n, see: lines[n - 1] });
  return null;
}
