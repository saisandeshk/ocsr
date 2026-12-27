// The courses as a whole: a page with all of them, and each of them found by its name and by the names of its parts.
import { GraduationCap } from "@lucide/svelte";
import { many } from "../../../../shared/progress";
import { roadmap } from "../../core/atlas.svelte";
import { command } from "../../core/commands.svelte";
import { registerFinder, registerScreen } from "../../core/registry";
import { desk } from "../../core/desk.svelte";
import { ahead, go, route } from "../../core/router.svelte";
import { goal } from "../map/goal.svelte";
import { current, isDone, openStep, placesOf, routeOf } from "../route/route.svelte";
import { linesOf } from "./lines";
import { named, partsNamed, see, shelf } from "./shelf.svelte";

registerScreen({ view: "courses", title: () => "Courses", load: () => import("./Courses.svelte") });
/** Where Alt+G leads when no workspace is open: on in the course or the route that one looks at, or else in the last one. */
const next = () => {
  const at = route.view === "route" ? routeOf(route.id) : undefined;
  return at ? current(at) : ((goal.route && current(goal.route)) ?? shelf.begun[0]?.now ?? null);
};
command({
  id: "courses.on",
  title: "Go on with the course",
  also: "next lesson continue read",
  group: "Go",
  keys: "Alt+G",
  icon: GraduationCap,
  when: () => !desk.ws && !!next(),
  run: () => openStep(next()!),
});
command({
  id: "courses.open",
  title: "Open the courses",
  also: "lessons read whole textbook syllabus",
  group: "Go",
  keys: "Alt+U",
  icon: GraduationCap,
  run: () => go("/courses"),
});
// The page of a course begins with what its lessons are about.
ahead.set("route", async (id) => {
  await roadmap.load();
  if (routeOf(id)?.course) await linesOf(id);
});
registerFinder({
  id: "shelf",
  heading: "Courses",
  order: 8,
  find: async (q) => {
    if (q.length < 2) return [];
    await roadmap.load();
    return [
      ...named(q)
        .slice(0, 4)
        .map((r) => ({
          title: r.title,
          note: `Course, ${many(placesOf(r).length, "lesson")}`,
          icon: GraduationCap,
          path: r.path,
          run: () => see(r),
        })),
      ...partsNamed(q)
        .slice(0, 4)
        .map(({ route, g, stage }) => ({
          title: g.title,
          note: `${route.title}, part ${g.no}`,
          icon: GraduationCap,
          path: route.path,
          // To its first lesson that has not been read, or to its beginning.
          run: () => {
            const all = placesOf(route).filter((p) => p.stage === stage);
            const at = all.find((p) => !isDone(p.at)) ?? all[0];
            return at ? openStep(at) : see(route);
          },
        })),
    ];
  },
});
