// Every part of the server, in the order it starts. Later modules may use what earlier ones offer.
import type { App } from "./app.ts";
type Module = (app: App) => unknown | Promise<unknown>;
import prefs from "./modules/prefs.ts";
import workspaces from "./modules/workspaces.ts";
import tools from "./tools.ts";
import libs from "./libs.ts";
import packages from "./packages.ts";
import history from "./modules/history.ts";
import files from "./modules/files.ts";
import git from "./modules/git.ts";
import find from "./modules/find.ts";
import content from "./modules/content/index.ts";
import progress from "./modules/progress.ts";
import marks from "./modules/marks.ts";
import notes from "./modules/notes.ts";
import library from "./modules/library.ts";
import cost from "./modules/cost/index.ts";
import kernel from "./modules/kernel/index.ts";
import run from "./modules/run/index.ts";
import pythons from "./python.ts";
import labs from "./modules/labs/index.ts";
import practice from "./modules/practice/index.ts";
import hunts from "./modules/hunts/index.ts";
import terminal from "./modules/terminal.ts";
import lsp from "./modules/lsp/index.ts";
import debug from "./modules/debug/index.ts";
import trace from "./modules/trace/index.ts";
import learn from "./modules/learn/index.ts";
import search from "./modules/search/index.ts";
import system from "./modules/system.ts";
import days from "./modules/days.ts";
import snippets from "./modules/snippets.ts";
import web from "./modules/web.ts";
import courses from "./modules/courses/index.ts";
import said from "./modules/said.ts";
import chapters from "./modules/chapters.ts";
import ports from "./modules/ports.ts";
import cells from "./modules/cells/index.ts";
import mind from "./mind.ts";
import ask from "./modules/ask/index.ts";
import quiz from "./modules/quiz/index.ts";
import made from "./modules/made/index.ts";
import walks from "./modules/walks/index.ts";
import take from "./modules/take/index.ts";

export const modules: Record<string, Module> = {
  prefs,
  workspaces,
  tools,
  libs,
  packages,
  history,
  files,
  git,
  find,
  content,
  progress,
  marks,
  notes,
  library,
  cost,
  kernel,
  run,
  pythons,
  labs,
  practice,
  hunts,
  terminal,
  lsp,
  debug,
  trace,
  learn,
  days,
  search,
  system,
  snippets,
  web,
  courses,
  said,
  ports,
  cells,
  mind,
  ask,
  quiz,
  made,
  walks,
  chapters,
  take,
};
