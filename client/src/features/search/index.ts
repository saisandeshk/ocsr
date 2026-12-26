// Search across everything there is to learn from: in the palette, and on a screen of its own.
import { Search } from "@lucide/svelte";
import { meant, type Found } from "../../../../shared/search";
import { command, run } from "../../core/commands.svelte";
import { registerFinder, registerScreen, type Found as Row } from "../../core/registry";
import { go, route } from "../../core/router.svelte";
import { ide } from "../../ide/ide.svelte";
import { ask, icons, lineOf, openHit } from "./open";

registerScreen({
  view: "search",
  title: () => (route.query.get("q") ? `Search: ${route.query.get("q")}` : "Search"),
  load: () => import("./Results.svelte"),
});
/** "Computer Systems from First Principles" is Computer Systems to anyone who reads it. */
const brief = (course?: string) => course?.replace(/(?:,)? from (?:first principles|scratch|the inside out)$/i, "");
const row = (h: Found): Row => ({
  title: h.kind === "lesson" && h.no ? `${h.no} ${h.title}` : h.title,
  note: h.kind === "word" ? h.of : h.kind === "resource" ? undefined : h.kind === "problem" ? h.part : brief(h.course),
  icon: icons[h.kind],
  path: lineOf(h),
  text: h.kind === "topic" ? undefined : h.kind === "word" ? h.text : h.head ? `${h.head}: ${h.text}` : h.text,
  run: () => openHit(h),
});
const many = (s: string) => s.trim().split(/\s+/).length;
const some = (id: string, heading: string, order: number, kinds: string[], most: number) =>
  registerFinder({
    id,
    heading,
    order,
    find: async (q, signal) => {
      const a = await ask(q, {}, signal);
      const best = a.hits[0]?.score ?? 1;
      const list = a.hits
        .filter((h) => kinds.includes(h.kind) && h.score > best * (id === "words" ? 0.5 : 0.22))
        // "git bisect run" is not what "git" means, and "Modular monolith" not what "six programs" are.
        .filter((h) => h.kind !== "word" || (many(h.title) <= many(q) && meant(h.title, a.instead ?? q)))
        .slice(0, most);
      return list.map(row);
    },
  });
// A word's meaning first, when that is what was asked for.
some("words", "Meaning", 2, ["word"], 1);
some("lessons", "Lessons", 10, ["lesson"], 5);
some("tasks", "Exercises and problems", 20, ["exercise", "problem"], 3);
some("ways", "Topics, books and videos", 30, ["topic", "resource"], 3);
registerFinder({
  id: "all",
  heading: "",
  order: 35,
  find: async (q, signal) => {
    const a = await ask(q, {}, signal);
    const n = Object.values(a.counts ?? {}).reduce((x, y) => x + y, 0);
    return n > 6 || a.building
      ? [
          {
            title: a.building
              ? `Everything about ${q} (your library is still being read: ${a.building.done} of ${a.building.total})`
              : a.instead
                ? `Everything about ${a.instead}`
                : `Everything about ${q}`,
            note: n ? `${n} results` : "",
            icon: Search,
            run: () => go("/search?q=" + encodeURIComponent(a.instead ?? q)),
          },
        ]
      : [];
  },
});

const here = () => {
  const e = ide.editor;
  const s = e?.getSelection();
  const m = e?.getModel();
  if (!e?.hasTextFocus() || !s || !m) return "";
  return (s.isEmpty() ? m.getWordAtPosition(s.getPosition())?.word : m.getValueInRange(s))?.trim().slice(0, 100) ?? "";
};
command(
  {
    id: "search.here",
    title: "Find this in your lessons",
    group: "Go",
    keys: "Alt+F1",
    where: "code",
    icon: Search,
    run: () => run("palette.open", here()),
  },
  {
    id: "search.all",
    title: "Search everything",
    group: "Go",
    keys: "Mod+Shift+K",
    icon: Search,
    run: (q?: string) => go("/search" + (typeof q === "string" && q ? "?q=" + encodeURIComponent(q) : "")),
  },
);
ide.onMenu(() => [
  {
    label: "Find in your lessons",
    icon: Search,
    keys: "Alt+F1",
    run: () =>
      void run("palette.open", here() || (ide.model()?.getWordAtPosition(ide.editor!.getPosition()!)?.word ?? "")),
  },
]);
