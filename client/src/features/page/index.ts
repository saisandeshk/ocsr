// Markdown files read like pages: a README that came with some code, a course's text, one's own. One key leads to the text and back.
import { BookOpen } from "@lucide/svelte";
import { command } from "../../core/commands.svelte";
import { registerSlot } from "../../core/registry";
import { ide } from "../../ide/ide.svelte";
import { registerView, viewOf } from "../../ide/views";

registerView(/\.(md|markdown)$/i, { load: () => import("./Page.svelte"), text: true, name: "Page" });

const both = () => !!ide.active && !ide.tab?.virtual && !!viewOf(ide.active)?.text;
/** `beside`: in the other half, so that the page changes while its text is written. */
export const turn = (beside = false) =>
  void ide.open(ide.active!, { as: ide.tab?.shows ? "text" : "view", ...(beside ? { beside, focus: false } : {}) });
registerSlot({
  place: "run",
  id: "page",
  order: 4,
  load: () => import("./Turn.svelte"),
  when: () => both() && !ide.tab!.shows,
});
command({
  id: "page.turn",
  title: "From the text of this file to its page, and back",
  also: "markdown preview rendered table csv svg source",
  group: "View",
  keys: "Mod+Shift+V",
  icon: BookOpen,
  when: both,
  run: () => turn(),
});
