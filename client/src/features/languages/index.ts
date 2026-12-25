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

// Definitions, uses, renaming and fixes are the editor's own commands: see ide/keys.svelte.ts.
const known = () => !!ide.editor && !!serversFor[ide.lang];
command({
  id: "code.docs",
  title: "Look up what is under the cursor",
  also: "hover",
  group: "Code",
  icon: BookOpenText,
  keys: "Shift+F1",
  when: known,
  run: async () => (await import("./languages.svelte")).languages.lookUp(),
});
