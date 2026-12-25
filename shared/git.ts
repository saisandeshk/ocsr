// What the server says about a repository, and what the Changes panel shows.

/** M changed, A new and staged, U new and unknown to git, D deleted, R renamed, C in conflict. */
export type Letter = "M" | "A" | "U" | "D" | "R" | "C";
export type GitState = {
  repos: { root: string; branch: string; ahead: number; behind: number }[];
  changes: Record<string, Letter>;
  ignored: string[];
};
/** One file on one side: in what the next commit takes, or in what it does not take yet. */
export type Change = {
  path: string;
  state: Letter;
  /** Its name before it was renamed. */ from?: string;
  /** Lines. Neither is there for a file that is no text, or new to git. */ added?: number;
  removed?: number;
};
export type Commit = {
  hash: string;
  at: number;
  who: string;
  title: string;
  /** Only here so far. */ unsent?: boolean;
};
export type Repo = {
  root: string;
  /** Empty when no branch is checked out. */ branch: string;
  /** Where the branch goes when it is pushed, and what has come and gone since the two last met. */ upstream: string;
  ahead: number;
  behind: number;
  /** The other place it knows, usually "origin". */ remote: string;
  staged: Change[];
  open: Change[];
  /** How many more files there are than these lists hold. */ more: number;
  commits: Commit[];
  /** Something git began and waits to finish, and the message it suggests. */ under?: {
    what: "merge" | "rebase" | "cherry-pick" | "revert";
    message: string;
  };
};
/** What a file was before it was put back: a version in the history, or nothing when there was no file. */
export type Before = { path: string; version: number | null };
