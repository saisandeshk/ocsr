// Following a course: a page with a schedule, a playlist or the contents of a book becomes a route of one's own.
import { ListPlus, Milestone, PenLine, Plus, RotateCw, SquarePlay } from "@lucide/svelte";
import { roadmap } from "../../core/atlas.svelte";
import { command, run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerFinder, registerLookup, registerScreen, registerSlot, type Found } from "../../core/registry";
import { go, route } from "../../core/router.svelte";
import { here, routeOf } from "../route/route.svelte";
import { add, again, canAdd, follow, followBook, listOf, through } from "./course.svelte";
import { listen } from "./done.svelte";

registerScreen({
  view: "follow",
  title: () =>
    route.view !== "follow" || !route.id
      ? route.query.has("url") || route.query.has("book")
        ? "Follow a course"
        : "A new route"
      : "Change a route",
  path: () => routeOf(route.id)?.path,
  load: () => import("./Follow.svelte"),
});
registerSlot({ place: "bar", id: "recordings", order: 0, load: () => import("./Recordings.svelte") });
listen();
const list = () => (desk.source?.kind === "video" && listOf(desk.source.url ?? "")) || "";
const mine = () => here.route?.own;
command(
  {
    id: "course.list",
    title: "Follow this playlist as a course",
    group: "Route",
    also: "track progress lectures videos",
    icon: Milestone,
    when: () => !!list(),
    run: () => follow(list()),
  },
  {
    id: "course.book",
    title: "Follow this book, chapter by chapter",
    group: "Route",
    also: "track progress read sections plan pdf",
    icon: Milestone,
    when: () => desk.source?.kind === "pdf" && !!desk.source.ref && !through(desk.source.ref),
    run: () => followBook(desk.source!.ref!),
  },
  {
    id: "course.begin",
    title: "Begin a route of your own",
    group: "Route",
    also: "new plan exam course list create",
    icon: Plus,
    run: () => go("/follow"),
  },
  {
    id: "course.add",
    title: "Add what is open here to a route",
    group: "Route",
    also: "plan step save for later",
    icon: ListPlus,
    when: () => canAdd(desk.source),
    run: async () => {
      await roadmap.load();
      await run("palette.open", "", "course.add");
    },
  },
  {
    id: "course.change",
    title: "Change this route",
    group: "Route",
    also: "edit rename remove move steps stages",
    icon: PenLine,
    when: () => !!mine(),
    run: () => go("/follow/" + here.route!.id),
  },
  {
    id: "course.recordings",
    title: "Add recordings to this route",
    group: "Route",
    also: "playlist youtube videos lectures",
    icon: SquarePlay,
    when: () => !!mine() && !listOf(mine()!.url ?? ""),
    run: async () => (await import("./Recordings.svelte")).addRecordings(here.route!),
  },
  {
    id: "course.again",
    title: "Look again for new lectures",
    group: "Route",
    also: "refresh update course",
    icon: RotateCw,
    when: () => !!mine()?.url,
    run: () => again(here.route!),
  },
);
// A playlist that is pasted is followed at once, if one wants to.
registerFinder({
  id: "course",
  heading: "Course",
  order: 50,
  find: () => [],
  link: (url) =>
    listOf(url)
      ? { title: "Follow the whole playlist as a course", icon: Milestone, run: () => follow(listOf(url)!) }
      : undefined,
});
registerLookup({
  id: "course.add",
  placeholder: "Which route? Or a name for a new one",
  find: (q): Found[] => {
    const s = desk.source;
    if (!s) return [];
    const words = q.toLowerCase().split(/\s+/);
    const routes = (roadmap.own ?? []).filter((r) => words.every((w) => r.title.toLowerCase().includes(w)));
    // The route that one is on comes first.
    routes.sort((a, b) => Number(b.id === desk.ws?.route) - Number(a.id === desk.ws?.route));
    return [
      ...routes.map((r) => ({ title: r.title, icon: Milestone, path: r.path, run: () => add(s, r) })),
      { title: q || "My plan", note: "A new route", icon: Plus, run: () => add(s, q || "My plan") },
    ];
  },
});
