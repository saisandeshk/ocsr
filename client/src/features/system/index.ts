// This desk about itself: a page of the settings, a word in the bar when there is a newer version, and both by name.
import { Archive, HardDriveDownload, Laptop, Server } from "@lucide/svelte";
import { command, run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerSlot } from "../../core/registry";
import { here } from "./here.svelte";

registerSlot({
  place: "settings",
  id: "system",
  order: 90,
  title: "This desk",
  load: () => import("./Settings.svelte"),
});
registerSlot({
  place: "bar",
  id: "update",
  order: 90,
  load: () => import("./News.svelte"),
  when: () => !desk.ws && !!here.update?.behind,
});
command(
  {
    id: "system.open",
    title: "About this desk",
    group: "This desk",
    icon: Server,
    run: () => run("settings.open", "system"),
  },
  {
    id: "system.update",
    title: "Look for a newer version",
    group: "This desk",
    icon: HardDriveDownload,
    run: () => {
      void here.look(true);
      void run("settings.open", "system");
    },
  },
  { id: "system.backup", title: "Back up this desk", group: "This desk", icon: Archive, run: () => here.backup() },
  {
    id: "system.laptop",
    title: "Set up another laptop",
    group: "This desk",
    icon: Laptop,
    run: () => {
      here.adding = true;
      void run("settings.open", "system");
    },
  },
);
here.listen();
