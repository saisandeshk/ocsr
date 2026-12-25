// What the desk says about itself: GET /api/system and its parts.

export type System = {
  /** The machine: its name, what it runs, and who the desk runs as. */
  name: string;
  user: string;
  os: string;
  cores: number;
  memory: number;
  version: string;
  commit: string;
  date: string;
  started: number;
  port: number;
  home: string;
  cache: string;
  /** "service": systemd starts it. "background": it runs until the machine restarts. `boot`: it starts with the machine. */
  runs: "service" | "background";
  boot: boolean;
  /** What to paste on a laptop, for each kind there is a way for. */
  /** `tab`: for a browser on a laptop where nothing is installed. */
  lines: { windows?: string; linux?: string; tab?: string };
  laptops: string[];
  /** How the last update ended, for a while after it: what it brought, or why it failed. */
  updated: (UpdateEnd & { changes: string[] }) | null;
};
export type Disk = {
  work: { workspaces: number; library: number; history: number; progress: number; trash: number };
  cache: number;
  free: number;
};
export type Tool = {
  name: string;
  sign: string;
  version: string;
  /** The command that installs it here, when it is missing. Empty when ocsr fetches it by itself. */ get: string;
};
export type Tools = {
  tools: Tool[];
  /** What else ocsr fetched: language servers and the like. */ own: { name: string; version: string }[];
};
export type Update = { behind: number; changes: string[]; /** Why this copy cannot update itself. */ why: string };
export type UpdateEnd = { state: "updated" | "same" | "failed"; text: string; at: number };
