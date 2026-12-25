// What only the application on the laptop can do, and a browser does by itself: the size of everything, the whole screen, and what
// belongs to the laptop and not to the desk. In a browser there is nothing of this.
import { AppWindow, Maximize, ZoomIn, ZoomOut } from "@lucide/svelte";
import { mount } from "svelte";
import { command, run } from "../../core/commands.svelte";
import { registerSlot } from "../../core/registry";
import { helper, shell } from "../site/helper.svelte";
import Menu from "./Menu.svelte";

if (helper.app) {
  mount(Menu, { target: document.body });
  registerSlot({ place: "settings", id: "app", order: 80, title: "This app", load: () => import("./Settings.svelte") });
  registerSlot({
    place: "bar",
    id: "app",
    order: 88,
    load: () => import("./News.svelte"),
    when: () => helper.state?.update.state === "ready",
  });
  const known = () => !!helper.state;
  command(
    // A page or a book beside the code has these keys for itself.
    {
      id: "app.larger",
      title: "Everything larger",
      also: "zoom",
      group: "View",
      icon: ZoomIn,
      keys: "Mod+= Mod+Shift++",
      when: known,
      last: true,
      run: () => shell({ app: "zoom", by: 1 }),
    },
    {
      id: "app.smaller",
      title: "Everything smaller",
      also: "zoom",
      group: "View",
      icon: ZoomOut,
      keys: "Mod+-",
      when: known,
      last: true,
      run: () => shell({ app: "zoom", by: -1 }),
    },
    {
      id: "app.size",
      title: "Everything at its own size",
      also: "zoom",
      group: "View",
      keys: "Mod+0",
      when: known,
      last: true,
      run: () => shell({ app: "zoom", by: 0 }),
    },
    {
      id: "app.full",
      title: "Use the whole screen",
      also: "fullscreen",
      group: "View",
      icon: Maximize,
      keys: "F11",
      when: known,
      last: true, // a program that is stepped through has it
      run: () => shell({ app: "full" }),
    },
    {
      id: "app.open",
      title: "About this app",
      group: "This desk",
      icon: AppWindow,
      run: () => run("settings.open", "app"),
    },
  );
}
