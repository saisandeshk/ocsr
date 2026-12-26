// Answers that go out together with another one, before anybody has asked for them: see shared/next.ts.
import { front, nextOf } from "../shared/next.ts";
import type { Workspace } from "../shared/types.ts";
import type { Http } from "./http.ts";

/** Whoever takes longer is asked by the window itself: what is ready does not wait for it. */
const SOON = 120;
/** So much is no small thing along with another. */
const MUCH = 400_000;

/** By their address, as the window would ask for them. */
export async function along(http: Http, paths: string[]) {
  const late = new Promise<undefined>((done) => setTimeout(() => done(undefined), SOON));
  const all = await Promise.all(
    [...new Set(paths)].map(async (p) => [p, await Promise.race([http.ask(p), late])] as const),
  );
  return Object.fromEntries(all.filter(([, v]) => v !== undefined && JSON.stringify(v).length < MUCH));
}

/** With the page itself: all that it needs to be complete. `place`: where in the desk it opens, "/w/lists". */
export async function first(http: Http, place: string) {
  const [, view, id] = /^\/(\w+)\/([\w-]+)$/.exec(place) ?? [];
  const w = view === "w" ? ((await http.ask("/workspaces/" + id)) as Workspace | undefined) : undefined;
  return {
    ...(w && { [`/workspaces/${id}?along=1`]: w }),
    ...(await along(http, ["/prefs", "/atlas/version", ...(w ? nextOf(w) : front)])),
  };
}
