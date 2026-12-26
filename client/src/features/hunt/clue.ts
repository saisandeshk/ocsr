// The first step of help: the first test that fails, in words.
import type { Checked } from "../../../../shared/practice";

export type Clue = {
  /** What does not hold: "Take finds a track by its title". */ name: string;
  /** What was called, what came back and what should have. Left out where they are too long for a sentence. */
  call?: string;
  got?: string;
  want?: string;
  /** What it stopped with instead of an answer. */ stops?: string;
};
const LONG = 90;
/** Where something lies in memory is another place each time, and says nothing. */
const plain = (s: string) => s.replace(/\b0x[0-9a-f]{6,}\b/g, "an address");
const short = (s?: string | null) => {
  const t = s === undefined || s === null ? "" : plain(s).trim();
  return t && t.length <= LONG && !t.includes("\n") ? t : undefined;
};
export function clueOf(r?: Checked): Clue | undefined {
  const t = r?.results.find((x) => x.ok === false);
  if (!t) return;
  const [got, want] = [short(t.got), short(t.want)];
  return {
    name: plain(t.name).slice(0, 160),
    call: short(t.call),
    // Two that look alike here differ in what was left out.
    ...(got && want && got !== want ? { got, want } : {}),
    stops: t.got === undefined ? short(t.error) : undefined,
  };
}
