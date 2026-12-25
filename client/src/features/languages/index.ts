// The editor knows your language: completion, errors, definitions, documentation. The work is done by real language servers on
// the machine; this side connects them to the editor once a file is open.
import { BookOpenText, ListOrdered, Network } from "@lucide/svelte";
import { serversFor } from "../../../../shared/lsp";
import { command } from "../../core/commands.svelte";
import { on } from "../../core/events.svelte";
import { registerPanel, registerSlot } from "../../core/registry";
import { ide } from "../../ide/ide.svelte";
import { calls } from "./calls.svelte";

let taught = false;
on("ide", () => {
  void import("./languages.svelte").then((l) => l.languages.start());
  if (taught) return;
  taught = true;
  ide.onMenu(() =>
    known() ? [{ label: "Show who calls this", keys: "Mod+Alt+H", run: () => calls.ask("calls") }] : [],
  );
});
registerSlot({
  place: "status",
  id: "languages",
  order: 80,
  load: () => import("./Status.svelte"),
  when: () => !!serversFor[ide.lang],
});

// Definitions, uses, renaming and fixes are the editor's own commands: see ide/keys.svelte.ts.
const known = () => !!ide.editor && !!serversFor[ide.lang];
const languages = async () => (await import("./languages.svelte")).languages;
command(
  {
    id: "code.docs",
    title: "Look up what is under the cursor",
    also: "hover",
    group: "Code",
    icon: BookOpenText,
    keys: "Shift+F1",
    when: known,
    run: async () => (await languages()).lookUp(),
  },
  {
    id: "code.imports",
    title: "Put the imports in order",
    also: "organize sort add missing remove unused optimize",
    group: "Code",
    icon: ListOrdered,
    keys: "Alt+Shift+O",
    where: "code",
    when: known,
    run: async () => (await languages()).imports(),
  },
  {
    id: "code.twin",
    title: "Go between header and source",
    also: "switch",
    group: "Go",
    keys: "Alt+O",
    where: "code",
    when: () => known() && ["c", "cpp"].includes(ide.lang),
    run: async () => (await languages()).twin(),
  },
  {
    id: "code.calls",
    title: "Show who calls this",
    also: "call hierarchy callers",
    group: "Go",
    keys: "Mod+Alt+H",
    when: known,
    run: () => calls.ask("calls"),
  },
  {
    id: "code.types",
    title: "Show the types above and below this one",
    also: "type hierarchy base derived subclass",
    group: "Go",
    when: () => known() && ["cpp", "go"].includes(ide.lang),
    run: () => calls.ask("types"),
  },
);
// There once it was asked for.
for (const [id, title] of [
  ["calls", "Calls"],
  ["types", "Types"],
] as const)
  registerPanel({
    id,
    title,
    icon: Network,
    order: 45,
    when: () => calls.what === id && calls.rows.length > 0,
    load: () => import("./Calls.svelte"),
  });
