// Every part of the server, in the order it starts. Later modules may use what earlier ones offer.
import type { App } from "./app.ts";
type Module = (app: App) => unknown | Promise<unknown>;
import prefs from "./modules/prefs.ts";
import workspaces from "./modules/workspaces.ts";
import files from "./modules/files.ts";
import tools from "./tools.ts";
import lsp from "./modules/lsp/index.ts";

export const modules: Record<string, Module> = { prefs, workspaces, files, tools, lsp };
