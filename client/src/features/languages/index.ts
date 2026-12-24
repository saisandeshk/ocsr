// The editor knows your language: completion, errors, definitions, documentation. The work is done by real language servers on
// the machine; this side connects them to the editor once a file is open.
import { BookOpenText } from "@lucide/svelte";
import { serversFor } from "../../../../shared/lsp";
import { command } from "../../core/commands.svelte";
import { on } from "../../core/events.svelte";
import { registerSlot } from "../../core/registry";
import { ide } from "../../ide/ide.svelte";

on("ide", () => void import("./languages.svelte").then((l) => l.languages.start()));
registerSlot({
  place: "status",
  id: "languages",
  order: 80,
  load: () => import("./Status.svelte"),
  when: () => !!serversFor[ide.lang],
});

const known = () => !!ide.editor && !!serversFor[ide.lang];
const act = (id: string) => {
  ide.editor?.focus();
  return ide.editor?.getAction(id)?.run();
};
command(
  {
    id: "code.docs",
    title: "Look up what is under the cursor",
    also: "hover",
    group: "Code",
    icon: BookOpenText,
    keys: "Shift+F1",
    when: known,
    run: async () => (await import("./languages.svelte")).languages.lookUp(),
  },
  {
    id: "code.definition",
    title: "Go to definition",
    group: "Code",
    keys: "F12",
    when: known,
    run: () => act("editor.action.revealDefinition"),
  },
  {
    id: "code.references",
    title: "Find references",
    also: "usages callers",
    group: "Code",
    keys: "Shift+F12",
    when: known,
    run: () => act("editor.action.goToReferences"),
  },
  {
    id: "code.rename",
    title: "Rename everywhere",
    also: "symbol",
    group: "Code",
    keys: "F2",
    when: known,
    run: () => act("editor.action.rename"),
  },
  {
    id: "code.fix",
    title: "Fix or refactor",
    also: "quick fix code action",
    group: "Code",
    keys: "Mod+.",
    when: known,
    run: () => act("editor.action.quickFix"),
  },
  {
    id: "code.format",
    title: "Format this file",
    also: "document",
    group: "Code",
    keys: "Shift+Alt+F",
    when: known,
    run: () => act("editor.action.formatDocument"),
  },
);
