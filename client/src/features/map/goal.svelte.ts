// The goal: a line or a station the reader wants to get to, and what is still in between, or a route ("route/unsure") that they
// are on. It is one of the preferences, so every window and every laptop has the same one. The front page and the end of each
// topic lead along this way.
import { latest, roadmap, standingOf } from "../../core/atlas.svelte";
import { prefs, setPref } from "../../core/prefs.svelte";
import { isDone, placesOf, routeOf } from "../route/route.svelte";
import { way } from "./graph";

export const isKnown = (id: string) => ["known", "fading"].includes(standingOf(id).state);
const asRoute = (id: string) => (id.startsWith("route/") ? routeOf(id.slice(6)) : undefined);
class Goal {
  /** Empty when none was chosen, and when the map does not have it any more. */
  id = $derived(prefs.goal && this.called(prefs.goal) ? String(prefs.goal) : "");
  route = $derived(asRoute(this.id));
  title = $derived(this.called(this.id));
  /** The stations that are left, in an order that can be followed. */
  left = $derived(this.to(this.id));
  /** The same as the reader takes them: where they are comes first, whatever else is open. A route goes on by its steps, and not
      from station to station. */
  next = $derived.by(() => {
    if (this.route) return [];
    const here = latest();
    return this.left.includes(here) ? [here, ...this.left.filter((t) => t !== here)] : this.left;
  });
  called(id: string) {
    return roadmap.topic(id)?.title ?? roadmap.path(id)?.name ?? asRoute(id)?.title ?? "";
  }
  /** For a route these are the stations it still passes through. */
  to(id: string) {
    const r = asRoute(id);
    if (r)
      return [
        ...new Set(
          placesOf(r)
            .filter((p) => p.at.topic && !isDone(p.at))
            .map((p) => p.at.topic),
        ),
      ];
    return id && roadmap.atlas ? way(roadmap.atlas, id, isKnown) : [];
  }
  choose(id: string) {
    setPref("goal", id);
  }
  /** The way on the map, with its next station open beside it. */
  address(id = this.id) {
    if (asRoute(id)) return "/" + id;
    const line = roadmap.path(id) ? id : roadmap.home(id);
    const first = id === this.id ? this.next[0] : this.to(id)[0];
    return `/map/${line}${first ? "/" + first : ""}?way=${id}`;
  }
}
export const goal = new Goal();
