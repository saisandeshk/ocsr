// All that is gone through from its first page to its last: the courses of the material, and those from elsewhere that one follows.
import type { Route } from "../../../../shared/types";
import { roadmap } from "../../core/atlas.svelte";
import { go } from "../../core/router.svelte";
import { current, doneOn, lastOn, openStep, placesOf, type Place } from "../route/route.svelte";

export type Row = { route: Route; done: number; all: number; now: Place | null; last: number };
const row = (route: Route): Row => ({
  route,
  done: doneOn(route),
  all: placesOf(route).length,
  now: current(route),
  last: lastOn(route),
});
class Shelf {
  courses = $derived(roadmap.courses.map(row));
  followed = $derived((roadmap.own ?? []).map(row));
  /** Those that are under way, the last one first. */
  begun = $derived(
    [...this.courses, ...this.followed].filter((r) => r.last && r.done < r.all).sort((a, b) => b.last - a.last),
  );
}
export const shelf = new Shelf();
export const see = (r: Route) => go("/route/" + r.id);
/** On to where one was in it. One that is not begun shows first what it is. */
export const goOn = (r: Row) => (r.last && r.now ? void openStep(r.now) : see(r.route));

const plain = (s: string) => " " + s.toLowerCase().replace(/[^\p{L}\p{N}+#]+/gu, " ") + " ";
/** Every word is in its title or in its short name: "ml software" finds "Building Machine Learning Software". */
export function named(q: string) {
  const words = plain(q).trim().split(" ");
  const has = (r: Route) => {
    const all = plain(`${r.title} ${r.course ? r.id : ""} course`);
    return words.every((w) => all.includes(" " + w));
  };
  return roadmap.courses.filter(has);
}
/** The parts of courses that are called like it. */
export function partsNamed(q: string) {
  const words = plain(q).trim().split(" ");
  return roadmap.courses.flatMap((route) =>
    route.stages.flatMap((g, stage) => {
      const title = plain(g.title);
      return words.every((w) => title.includes(" " + w)) ? [{ route, g, stage }] : [];
    }),
  );
}
