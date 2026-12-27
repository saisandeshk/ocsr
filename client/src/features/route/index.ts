// Routes: ways through the map that were put together by hand, with few steps, and something made at the end of every stage.
import { Milestone } from "@lucide/svelte";
import { roadmap } from "../../core/atlas.svelte";
import { command } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerFinder, registerScreen, registerSlot, registerSource } from "../../core/registry";
import { go, route } from "../../core/router.svelte";
import { current, goOn, here, listen, openRoute, openStep, routeOf } from "./route.svelte";

registerScreen({
  view: "route",
  title: () => (route.view === "route" && routeOf(route.id)?.title) || "Route",
  path: () => (route.view === "route" ? routeOf(route.id)?.path : undefined),
  load: () => import("./Screen.svelte"),
});
registerSource({ kind: "route", label: "Route", icon: Milestone, load: () => import("./Source.svelte") });
listen();
const on = () => !!here.route;
registerSlot({ place: "rail", id: "route", order: 10, when: on, load: () => import("./Rail.svelte") });
registerSlot({
  place: "guide",
  id: "route",
  order: 10,
  // A lesson of a course says itself where it is in it, and what comes next.
  when: () => on() && !here.route!.course && !!desk.source && desk.source.kind !== "route",
  load: () => import("./Guide.svelte"),
});
command(
  {
    id: "route.on",
    title: "Go on with the route, or the course",
    group: "Route",
    also: "done next step lesson",
    keys: "Alt+G",
    icon: Milestone,
    when: on,
    run: () => {
      const p = here.place;
      if (p) return goOn(p);
      const next = current(here.route!);
      return next ? openStep(next) : openRoute(here.route!);
    },
  },
  {
    id: "route.open",
    title: "Show the route",
    group: "Route",
    also: "steps stages what to do next",
    icon: Milestone,
    when: on,
    run: () => openRoute(here.route!),
  },
);
registerFinder({
  id: "routes",
  heading: "Routes",
  order: 9,
  find: async (q) => {
    await roadmap.load();
    const words = q.toLowerCase().split(/\s+/);
    return roadmap.routes
      .filter((r) => words.every((w) => `${r.title} ${r.asked ?? ""} route`.toLowerCase().includes(w)))
      .slice(0, 4)
      .map((r) => ({
        title: r.title,
        note: r.asked ?? (r.own ? r.text : undefined),
        icon: Milestone,
        path: r.path,
        run: () => go("/route/" + r.id),
      }));
  },
});
