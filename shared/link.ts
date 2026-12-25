// What the app on the laptop says about the way to the machine (app/link.js), and what its window may ask of it.

/** A question for a person. `wrong`: what was not right about the last answer. `code`: a line to compare. */
export type Ask = {
  kind: "password" | "code" | "host" | "phrase" | "setup";
  title: string;
  text?: string;
  code?: string;
  wrong?: string;
  fields: { label: string; secret: boolean }[];
};
/** What becomes true, one after the other, when a machine is new. */
export type Step = "found" | "in" | "set" | "key" | "up";
/** A machine that is being added. */
export type Adding = {
  to: string;
  /** What its address calls it. */
  called: string;
  /** This computer, or a Linux inside of it: then there is nobody to let in. */
  near: boolean;
  done: Step[];
  /** ocsr is being set up there. */
  sets: boolean;
  /** The last lines of what the machine says while it works. */
  said: string[];
  /** Nothing happens until someone says so. */
  waits?: boolean;
  failed?: { code: string; text: string };
};
export type Status = {
  /** none: no machine is known yet. asking: a person has to answer. down: `text` says why, and it tries again by itself. */
  state: "none" | "asking" | "connecting" | "up" | "down" | "off";
  text?: string;
  name?: string;
  to?: string;
  /** What a person can do about it, with retry(true): "start" the desk, get in "again", or "renew" a desk that is older than the app. */
  offer?: "start" | "again" | "renew";
  ask?: Ask;
  add?: Adding;
};
export type Machine = { name: string; to: string; used: boolean };
/** The way to the machine, for the window: `shell.link`. */
export type Link = {
  status(): Promise<Status>;
  on(f: (s: Status) => void): void;
  add(to: string): void;
  /** Nothing: the person does not want to go on. */
  answer(words: string[] | null): void;
  /** `asked`: by a person, so that a desk that was stopped is started, and a machine that lets nobody in is asked again. */
  retry(asked?: boolean): void;
  /** The machine there was set up anew: what is known about the old one is forgotten, and it is added again. */
  anew(to: string): void;
  machines(): Promise<Machine[]>;
  use(name: string): void;
  forget(name: string): void;
};
