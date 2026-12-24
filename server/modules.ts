// Every part of the server, in the order it starts. Later modules may use what earlier ones offer.
import type { App } from "./app.ts";
type Module = (app: App) => unknown | Promise<unknown>;
import prefs from "./modules/prefs.ts";
import workspaces from "./modules/workspaces.ts";
import files from "./modules/files.ts";
import content from "./modules/content/index.ts";
import progress from "./modules/progress.ts";
import notes from "./modules/notes.ts";
import library from "./modules/library.ts";
import history from "./modules/history.ts";
import git from "./modules/git.ts";
import find from "./modules/find.ts";
import run from "./modules/run/index.ts";
import terminal from "./modules/terminal.ts";
import tools from "./tools.ts";
import lsp from "./modules/lsp/index.ts";
import debug from "./modules/debug/index.ts";
import system from "./modules/system.ts";

export const modules: Record<string, Module> = { prefs, workspaces, files, content, progress, notes, library, history, git, find, run, terminal, tools, lsp, debug, system };
