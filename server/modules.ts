// Every part of the server, in the order it starts. Later modules may use what earlier ones offer.
import type { App } from "./app.ts";
type Module = (app: App) => unknown | Promise<unknown>;
import prefs from "./modules/prefs.ts";
import workspaces from "./modules/workspaces.ts";
import history from "./modules/history.ts";
import files from "./modules/files.ts";
import git from "./modules/git.ts";
import find from "./modules/find.ts";
import snippets from "./modules/snippets.ts";

export const modules: Record<string, Module> = { prefs, workspaces, history, files, git, find, snippets };
