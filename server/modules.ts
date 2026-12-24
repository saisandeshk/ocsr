// Every part of the server, in the order it starts. Later modules may use what earlier ones offer.
import type { App } from "./app.ts";
type Module = (app: App) => unknown | Promise<unknown>;
import prefs from "./modules/prefs.ts";
import workspaces from "./modules/workspaces.ts";
import files from "./modules/files.ts";
import run from "./modules/run/index.ts";
import terminal from "./modules/terminal.ts";

export const modules: Record<string, Module> = { prefs, workspaces, files, run, terminal };
