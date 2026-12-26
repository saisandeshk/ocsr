// Exercises that are made for one reader, from what they have just read or watched. What they are kept as is an exercise like any other,
// under the ref "made/<name>".
import type { About } from "./quiz.ts";
export type MadeLang = "python" | "c";
/** One that is being made. The task can be read while its tests are still being written and tried. */
export type Making = {
  id: string;
  about: About;
  lang: MadeLang;
  /** `writing`, then `trying` its tests on a solution and on the empty beginning, `mending` what was wrong; at the end `ready`, or `none`:
   *  there is nothing in it that one could learn by programming, or `failed`. */
  step: "writing" | "trying" | "mending" | "ready" | "none" | "failed";
  title?: string;
  /** Its text, as far as it is written, and which part is being written now. */ task?: string;
  part?: string;
  /** Why there is none. */ why?: string;
  ref?: string;
};
export type Made = { ref: string; title: string; lang: MadeLang; made: number; about: About };
/** What the reader asks for beyond "an exercise": words of their own, or one like another. */
export type Wish = { words?: string; like?: string; level?: "easier" | "harder" | "same" };
