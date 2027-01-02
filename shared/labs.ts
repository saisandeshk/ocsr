// The labs of the courses, as the desk works on them (server/modules/labs).

/** "06A" is called Lab 6A in the text, and C1 a capstone. */
export const nameOf = (id: string) => (/^C\d/.test(id) ? `Capstone ${id}` : `Lab ${id.replace(/^0/, "")}`);
/** What a check of a lab goes by, in the workspace of its course: its folder, whichever of its files is in front. By its id, or its ref. */
export const placeOf = (lab: string) => `labs/${lab.split("/").pop()}`;
/** The open tests of a lab are read in tabs of their own, called this. */
export const testTab = (ref: string, file: string) => `lab-tests:${ref}:${file}`;

/** What the course's own program `lab` does with one. "test": the open tests, or the open part of the score. "submit": the hidden ones
 *  too. "final": the score that counts, a few times only. "grade": a report against its rubric. */
export type LabAction = "test" | "submit" | "final" | "grade";
type Counts = {
  passed: number;
  failed: number;
  errored: number;
  skipped: number;
  /** Files of tests that could not be loaded, among the errored. */ unloaded?: number;
};
type Points = { most: number; line: number; got: number };
export type Attempt = {
  id: number;
  action: LabAction | "register";
  /** "budget": right, and it cost more than it may. */ status: "pass" | "fail" | "error" | "budget";
  started: string;
  seconds: number | null;
  /** A share of tests, or a score. */ visible: number | null;
  heldback: number | null;
  counts: { visible?: Counts; heldback?: Counts };
  /** What it cost, by the names of the lab's budgets. */ budgets: Record<string, number>;
  /** The open tests that failed, by their pytest names. */ failed: string[];
  families: { name: string; metric: string; value: number }[];
  /** How many tests of one's own count: they fail on the original and pass now. And those that do not, each with the reason. */
  own?: number | null;
  idle?: Record<string, string>;
  /** Of a report: what was looked at, and what is wrong with one's own scores. */
  checks?: { name: string; ok: boolean; says: string }[];
  problems?: string[];
  /** What those come to, and from where on the rubric is met. */ points?: Points | null;
  /** Of a predictor whose score was foretold: between which numbers, and whether that was right, and narrow enough. */
  claim?: { low: number; high: number; inside: boolean; narrow: boolean } | null;
  /** What the course's program printed about it. Older ones do not keep that. */ said?: string | null;
};
/** Something that has to hold besides the score, on all hidden data together or on each part of it. */
export type Gate = { metric: string; min?: number | null; max?: number | null; each: boolean };
export type LabState = {
  /** The workspace in which the labs of this course are worked on, once there is one. */ workspace?: string;
  begun: boolean;
  passed: boolean;
  /** Which action makes it pass. */ decides: LabAction;
  finals: number;
  used: number;
  /** Whether the solution may be read now, and if not, why. */ open: boolean;
  why: string | null;
  /** Whether the names of failed hidden tests may be seen, and if not, why; and whether somebody has seen some. */
  names?: { why: string | null; seen: boolean } | null;
  attempts: Attempt[];
  target?: { metric: string; threshold: number | null; higher: boolean; families: string[]; gates: Gate[] };
  budgets: Record<string, number>;
  /** Tests that are to be written: how many have to count, in which folder, how many there are now, and the file written in last. */
  own?: { need: number; folder: string; written: number; file: string | null };
  /** One's own scores for a report: their file, how many the rubric asks for, how many are there now, what they come to, out of what,
   *  and from where on the rubric is met. */
  report?: { file: string; items: number; scored: number; points: number; most: number; line: number } | null;
  /** What works on it now. */ running?: { action: LabAction; since: number };
  /** What the last action said, in its own words. */ said?: string;
  /** It was not done at all, and that says why. */ refused?: boolean;
  /** Which stage of the course's library it can begin with. */ stage?: string | null;
  /** Its Python is not on this machine: what to type to get it. */ lacks?: string;
  /** It runs on a machine with a graphics card, and nothing here says where that is: what the course calls it. */
  away?: string;
};
export const blankLab: Omit<LabState, "lacks" | "away"> = {
  begun: false,
  passed: false,
  decides: "submit",
  finals: 0,
  used: 0,
  open: false,
  why: null,
  attempts: [],
  budgets: {},
};
/** A pytest name in words: "tests/visible/test_x.py::test_a_short_list[3]" → "A short list: 3". */
export const spoken = (id: string) => {
  const [, base = id, one] = /([^:[]+)(?:\[(.*)\])?$/.exec(id.split("::").pop()!) ?? [];
  const said = base
    .replace(/^test_?(\d+_)?/, "")
    .replaceAll("_", " ")
    .trim();
  return said.charAt(0).toUpperCase() + said.slice(1) + (one ? `: ${one}` : "");
};
/** Names of tests in words, those of one test with many inputs in one line: "A long row: 40, 80 and 5 more". */
export function gathered(ids: string[], most = 3) {
  const by = new Map<string, string[]>();
  for (const id of ids) {
    const [, test, one] = /^(.*?)(?:\[(.*)\])?$/s.exec(id)!;
    by.set(test, [...(by.get(test) ?? []), ...(one ? [one] : [])]);
  }
  return [...by].map(([test, all]) => {
    // One left over is told, and not counted.
    const shown = all.length > most + 1 ? all.slice(0, most) : all;
    const more = all.length - shown.length;
    return spoken(test) + (shown.length ? `: ${shown.join(", ")}` : "") + (more ? ` and ${more} more` : "");
  });
}
