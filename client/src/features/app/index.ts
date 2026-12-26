// What only the application on the laptop can do, and a browser does by itself: the size of everything, the whole screen, and what
// belongs to the laptop and not to the desk. In a browser there is nothing of this.
import { AppWindow, Maximize, ZoomIn, ZoomOut } from "@lucide/svelte";
import { mount } from "svelte";
import { api } from "../../core/api";
import { command, run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { registerSlot } from "../../core/registry";
import { go } from "../../core/router.svelte";
import { fail } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import { helper, shell } from "../site/helper.svelte";
import Lost from "./Lost.svelte";
import Menu from "./Menu.svelte";

/** Files that were dropped on the icon: books go to the library and open, everything else into the workspace. */
type Sent = { name: string; data: Uint8Array<ArrayBuffer> };
async function receive(sent: Sent[]) {
  const pdf = (n: string) => /\.pdf$/i.test(n);
  const all = sent.map((f) => new File([f.data], f.name, pdf(f.name) ? { type: "application/pdf" } : {}));
  const books = all.filter((f) => pdf(f.name));
  const rest = all.filter((f) => !pdf(f.name));
  if (books.length) {
    const { addFiles, openPdf } = await import("../pdf/open");
    for (const b of await addFiles(books)) await openPdf(b);
  }
  if (!rest.length) return;
  if (!desk.ws) {
    const { id } = await api.post("/workspaces", { name: rest[0].name.replace(/\.\w+$/, "") });
    const there = new Promise<void>((done) => {
      const off = on("desk", () => {
        off();
        done();
      });
    });
    go("/w/" + id);
    await there;
  }
  const { bring } = await import("../../ide/upload");
  const d = new DataTransfer();
  for (const f of rest) d.items.add(f);
  const [first] = await bring(d, "");
  if (first) await ide.open(first);
}

if (helper.app) {
  mount(Menu, { target: document.body });
  on("app-files", (m: { files: Sent[] }) => void receive(m.files).catch(fail));
  registerSlot({
    place: "settings",
    id: "app",
    order: 80,
    title: "This app",
    also: "zoom scale",
    load: () => import("./Settings.svelte"),
  });
  registerSlot({
    place: "bar",
    id: "lost",
    order: 1,
    load: async () => ({ default: Lost }), // it is here from the beginning: later there is no machine to load it from
    when: () => !!helper.state?.lost?.offer,
  });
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
      keys: "Mod+= Mod+Shift+=",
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
