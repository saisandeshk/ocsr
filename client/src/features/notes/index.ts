import { NotebookPen } from "@lucide/svelte";
import type { EditorState } from "@codemirror/state";
import type { NoteGroup } from "../../../../shared/notes";
import { api } from "../../core/api";
import { command, run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { registerFinder, registerScreen, registerSlot, registerSource } from "../../core/registry";
import { go } from "../../core/router.svelte";
import { answer, fail, toasts } from "../../core/toast.svelte";
import { engine, loaded, notes } from "./notes.svelte";

registerSource({ kind: "notes", label: "Notes", icon: NotebookPen, load: () => import("./Tab.svelte") });
registerSlot({
  place: "reading",
  id: "notes",
  order: 10,
  load: () => import("./Drawer.svelte"),
  when: () => notes.drawer,
});
registerSlot({ place: "bar", id: "notes", order: 50, load: () => import("./Open.svelte") });
registerScreen({ view: "notes", title: () => "All notes", load: () => import("./All.svelte") });
registerFinder({
  id: "notes",
  heading: "Notes",
  order: 60,
  find: async (q, signal) =>
    (await import("./found")).found(
      await api.get<NoteGroup[]>(`/notes?limit=2&q=${encodeURIComponent(q)}`, { signal }),
      q,
    ),
});

// What is done to the text happens at once: with the cursor in the notes, the editor is there.
const here = () => notes.focused;
const act = (name: "bold" | "italic" | "code" | "strike" | "link" | "check") => () => void loaded?.act[name]();
command(
  {
    id: "notes.open",
    title: "Notes",
    group: "Notes",
    keys: "Mod+Shift+N",
    icon: NotebookPen,
    when: () => !!desk.ws,
    run: () => notes.toggle(),
  },
  {
    id: "notes.add",
    title: "Add selection to notes",
    group: "Notes",
    keys: "Mod+Shift+C",
    when: () => !!desk.ws && !notes.focused,
    run: () => notes.addSelection(),
  },
  {
    id: "notes.thought",
    title: "Add a thought to what was just noted",
    group: "Notes",
    keys: "Alt+Enter",
    when: () => toasts.some((t) => t.field),
    run: answer,
  },
  {
    id: "notes.all",
    title: "All notes",
    group: "Notes",
    keys: "Alt+Shift+N",
    icon: NotebookPen,
    run: () => go("/notes"),
  },
  {
    id: "notes.tab",
    title: "Open the notes as a tab",
    group: "Notes",
    when: () => !!desk.ws,
    run: () => notes.openTab(),
  },
  {
    id: "notes.copy",
    title: "Copy the notes as Markdown",
    group: "Notes",
    when: () => !!desk.ws,
    run: async () => (await import("./export")).copy(desk.ws!),
  },
  {
    id: "notes.download",
    title: "Download the notes as Markdown",
    group: "Notes",
    when: () => !!desk.ws,
    run: async () => (await import("./export")).download(desk.ws!),
  },
  {
    id: "notes.print",
    title: "Print the notes, or save them as a PDF",
    group: "Notes",
    when: () => !!desk.ws,
    run: async () => (await import("./export")).print(desk.ws!),
  },
  { id: "notes.bold", title: "Bold", group: "In the notes", keys: "Mod+B", here: true, when: here, run: act("bold") },
  {
    id: "notes.italic",
    title: "Italic",
    group: "In the notes",
    keys: "Mod+I",
    here: true,
    when: here,
    run: act("italic"),
  },
  { id: "notes.code", title: "Code", group: "In the notes", keys: "Mod+E", here: true, when: here, run: act("code") },
  {
    id: "notes.strike",
    title: "Strike through",
    group: "In the notes",
    keys: "Mod+Shift+X",
    here: true,
    when: here,
    run: act("strike"),
  },
  {
    id: "notes.save",
    title: "Save the notes now",
    group: "In the notes",
    keys: "Mod+S",
    here: true,
    when: here,
    run: () => void loaded?.save(),
  },
  // Without a selection the same keys search, as they do everywhere.
  {
    id: "notes.link",
    title: "Make the selection a link",
    group: "In the notes",
    keys: "Mod+K",
    here: true,
    when: () => notes.focused && notes.picked,
    run: act("link"),
  },
  {
    id: "notes.check",
    title: "Check an item, or make one to check",
    group: "In the notes",
    keys: "Alt+X",
    here: true,
    when: here,
    run: act("check"),
  },
  {
    id: "notes.card",
    title: "Make a review card of the selection",
    group: "In the notes",
    keys: "Alt+C",
    here: true,
    when: () => notes.focused && notes.picked,
    run: () => run("review.make", asCard(loaded!.view.state)),
  },
  {
    id: "notes.follow",
    title: "Go to where the link at the cursor leads",
    group: "In the notes",
    keys: "Alt+Enter",
    here: true,
    when: here,
    run: () => loaded?.follow(),
  },
);

/** The first selected line asks when it is a heading or a question; otherwise all of it is the answer. */
function asCard(s: EditorState) {
  const { from, to } = s.selection.main;
  const text = s.sliceDoc(from, to).trim();
  const [, sign, first, rest] = /^(#{1,6}\s+|[-*+]\s+|\d+[.)]\s+)?(.+)\n+([\s\S]+)$/.exec(text) ?? [];
  return rest && (sign?.startsWith("#") || /\?\s*$/.test(first))
    ? { front: first.trim(), back: rest.replace(/^ {1,4}/gm, "").trim() }
    : { front: "", back: text };
}

on(
  "capture",
  (c) =>
    void engine()
      .then((e) => e.capture(c))
      .catch(fail),
);
// The editor and the notes come while nothing else is going on; at once when the drawer was left open.
on("desk", ({ id }) => {
  const start = () =>
    void engine()
      .then((e) => {
        if (desk.ws?.id === id) return e.open(id).then(() => e.sync(id));
      })
      .catch(fail);
  if (desk.ws?.sizes.notes === 1) start();
  else
    requestIdleCallback(
      () => {
        start();
        void import("./Drawer.svelte");
      },
      { timeout: 1500 },
    );
});
on("files", (e) => {
  if (e.paths.includes("notes.md")) loaded?.sync(e.workspace);
});
on("reconnected", () => loaded?.sync());
addEventListener("visibilitychange", () => void (document.hidden ? loaded?.save() : loaded?.sync()));
addEventListener("pagehide", () => loaded?.keep());
