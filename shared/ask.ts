// A question about what is in front of the reader, and its answer.

/** Something the reader sees, as it goes along with the question. */
export type Part = {
  kind: "passage" | "page" | "moment" | "code" | "output" | "problems" | "tests" | "state";
  title: string;
  text: string;
};
export type Question = {
  id: string;
  /** Questions that belong together, so that "and why?" is understood. */ thread: string;
  question: string;
  parts: Part[];
  /** Who is asked, and how thoroughly. Where it is missing, what the settings say. */ using?: string;
  how?: How;
  /** They want to see it: the answer is a picture, with a sentence. */ draw?: boolean;
  /** Nobody has asked: it stays beside them and says one thing after a check. That is not kept. */ beside?: boolean;
};
export type Asked = {
  id: string;
  thread: string;
  at: number;
  question: string;
  /** What was sent along, by name. */ saw: string[];
  answer: string;
  error?: string;
};
/** What arrives while it is being answered, one to a line. */
export type AskEvent = { text: string } | { thinking: true } | { done: true } | { error: string };

/** How much thought goes into an answer. */
export type How = "quick" | "balanced" | "thorough";
/** Who can answer on this machine. `own`: a program named in config.json, which reads the question and writes the answer. */
export type Answerers = { found: string[]; own?: string };
