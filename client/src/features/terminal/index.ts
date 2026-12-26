// Real shells in the workspace folder.
import { SquareTerminal } from "@lucide/svelte";
import { command } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerPanel, registerSlot } from "../../core/registry";
import { ide } from "../../ide/ide.svelte";
import { terminals } from "./terminals.svelte";

registerPanel({
  id: "terminal",
  title: "Terminal",
  icon: SquareTerminal,
  order: 20,
  load: () => import("./Terminal.svelte"),
  tools: () => import("./Tools.svelte"),
  badge: () => (terminals.list.length > 1 ? terminals.list.length : null),
});
registerSlot({
  place: "settings",
  id: "terminal",
  order: 30,
  title: "Terminal",
  also: "font size shell",
  load: () => import("./Settings.svelte"),
});
const here = () => !!desk.ws;
const some = () => here() && !!terminals.shown;
const several = () => some() && terminals.list.length > 1;
command(
  // Shows it, goes to it, and from inside it goes back to the code.
  {
    id: "terminal.toggle",
    title: "Terminal",
    also: "shell console",
    group: "Terminal",
    keys: "Mod+Backquote",
    icon: SquareTerminal,
    when: here,
    run: () => {
      if (ide.panel !== "terminal") ide.show("terminal");
      else if (terminals.focused) {
        ide.toggle("terminal");
        ide.editor?.focus();
      } else terminals.screen?.focus();
    },
  },
  {
    id: "terminal.new",
    title: "New terminal",
    group: "Terminal",
    keys: "Mod+Shift+Backquote",
    when: here,
    run: async () => {
      const had = terminals.list.length;
      if (ide.panel !== "terminal") ide.show("terminal");
      if (had) await terminals.open();
    },
  },
  {
    id: "terminal.close",
    title: "Close this terminal",
    group: "Terminal",
    when: some,
    run: () => terminals.close(terminals.shown!.id),
  },
  {
    id: "terminal.rename",
    title: "Rename this terminal",
    group: "Terminal",
    when: several,
    run: () => {
      ide.show("terminal");
      terminals.renaming = terminals.shown!.id;
    },
  },
  {
    id: "terminal.next",
    title: "Next terminal",
    group: "Terminal",
    keys: "Mod+Shift+PageDown",
    when: several,
    run: () => terminals.step(1),
  },
  {
    id: "terminal.previous",
    title: "Previous terminal",
    group: "Terminal",
    keys: "Mod+Shift+PageUp",
    when: several,
    run: () => terminals.step(-1),
  },
  {
    id: "terminal.clear",
    title: "Clear this terminal",
    group: "Terminal",
    when: some,
    run: () => terminals.screen?.term.clear(),
  },
);
terminals.listen();
