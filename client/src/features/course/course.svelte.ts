// Following a course: from the page that is open, or a pasted address, to a route of one's own, and what one does with it later.
import type { BookCourse } from "../../../../shared/chapters";
import type { Course } from "../../../../shared/course";
import type { Route, RouteDraft, Source } from "../../../../shared/types";
import { addressOf, clipOf, clipUrl } from "../../../../shared/web";
import { api } from "../../core/api";
import { roadmap } from "../../core/atlas.svelte";
import { desk } from "../../core/desk.svelte";
import { go } from "../../core/router.svelte";
import { dismiss, fail, toast } from "../../core/toast.svelte";
import { goal } from "../map/goal.svelte";
import { openRoute } from "../route/route.svelte";
import { openSpace } from "../topic/topic";

export const siteOf = (url: string) => URL.parse(url)?.hostname.replace(/^www\./, "") ?? url;
/** The address of the playlist that a video address names, if it does. */
export const listOf = (url: string) => {
  const c = clipOf(url);
  return c?.list ? clipUrl({ on: "youtube", id: "", list: c.list }) : undefined;
};
/** The route that was made from this page. */
export const followed = (url: string) => {
  const at = addressOf(url);
  return roadmap.own?.find((r) => r.own!.url && addressOf(r.own!.url) === at);
};

/** Whether a page is one of the site of a course that one follows. */
export function within(url: string, { own }: Route) {
  const [a, b] = [URL.parse(own?.url ?? ""), URL.parse(url)];
  return !!a && a.host === b?.host && b.pathname.startsWith(a.pathname.replace(/[^/]*$/, ""));
}

export type Found<C = Course> = { course: C; path?: string };
const found = new Map<string, Promise<Found>>();
/** The route that goes through this book. */
export const through = (book: string) =>
  roadmap.own?.find((r) => r.stages.some((g) => g.steps.some((s) => s.links?.some((l) => l.ref === book && l.at))));
/** Its chapters and sections. */
export const readBook = (book: string) => api.post<Found<BookCourse>>("/routes/read", { book });
/** The course on a page. `html`: the page as it is open here, which shows more than the server would get. */
export function read(url: string, html?: string): Promise<Found> {
  const had = found.get(url);
  if (had) return had;
  const now = api.post<Found>("/routes/read", { url, html });
  found.set(url, now);
  const forget = () => void (found.get(url) === now && found.delete(url));
  now.then(() => setTimeout(forget, 3e5), forget);
  return now;
}
export const forget = (url: string) => void found.delete(url);

/** The workspace that was made for nothing but the page: it becomes the one of the route. */
let space = "";
/** Shows what there is to follow on a page. */
export function follow(url: string, html?: string) {
  const w = desk.ws;
  space = w && !w.topic && !w.route && w.sources.length === 1 && w.sources[0].url ? w.id : "";
  void read(url, html).catch(() => {}); // the screen says what went wrong
  go("/follow?url=" + encodeURIComponent(url));
}

/** The same for a book of the library: the route goes through its chapters. */
export function followBook(book: string) {
  const w = desk.ws;
  space = w && !w.topic && !w.route && w.sources.length === 1 && w.sources[0].ref === book ? w.id : "";
  go("/follow?book=" + book);
}

/** Keeps a new route, makes it the goal, and shows its page. */
export async function keep(draft: RouteDraft) {
  const r = await api.post<Route>("/routes", draft);
  roadmap.put(r.id, r);
  if (space) {
    await api.patch("/workspaces/" + space, { route: r.id, path: r.path, name: r.title }).catch(() => {}); // else it gets one of its own
    space = "";
  }
  const was = goal.id;
  const title = goal.title;
  goal.choose("route/" + r.id);
  await openRoute(r);
  toast(
    was ? `You follow it now. Your goal was ${title}` : "You follow it now. Your next step is on the front page",
    was ? { action: { label: "Keep that goal", run: () => goal.choose(was) } } : {},
  );
  return r;
}
/** `changed` says which state of it the draft was made from: what another window has done since is not written over. */
export async function save(id: string, draft: RouteDraft, changed?: number) {
  const now = await api.put<Route>("/routes/" + id, { ...draft, changed });
  roadmap.put(now.id, now);
  return now;
}

const many = (n: number, one: string) => `${n} new ${one}${n === 1 ? "" : "s"}`;
/** Reads the page of a course that is still going on, and says what has come. `html` as above: some show nothing to a machine. */
export async function again(r: Route, html?: string) {
  const url = r.own!.url!;
  const wait = toast(`Looking again at ${siteOf(url)}`, { stay: true });
  try {
    const now = await api.post<{ route: Route; steps: string[]; links: number }>(`/routes/${r.id}/again`, { html });
    roadmap.put(r.id, now.route);
    forget(url);
    const { steps, links } = now;
    const news = [steps.length && many(steps.length, "step"), links && many(links, "link")]
      .filter(Boolean)
      .join(" and ");
    toast(
      !news
        ? `Nothing new on ${siteOf(url)}`
        : `${news}${steps.length ? `: ${steps.slice(0, 2).join(", ")}${steps.length > 2 ? " and more" : ""}` : ""}`,
    );
  } catch (e: any) {
    if (e.status !== 502 || html) return fail(e);
    const open = () => void openSpace({ name: r.title, route: r.id, path: r.path, front: page }, page);
    const page = { kind: "site" as const, url, title: r.title };
    toast(e.message, { kind: "bad", action: { label: "Open its page and look from there", run: open } });
  } finally {
    dismiss(wait);
  }
}
export async function remove(r: Route) {
  await api.del("/routes/" + r.id);
  if (goal.id === "route/" + r.id) goal.choose("");
  if (desk.ws?.route === r.id) {
    const sources = desk.sources.filter((s) => s.kind !== "route");
    desk.set({
      sources,
      active: sources.some((s) => s.id === desk.ws!.active) ? desk.ws.active : (sources[0]?.id ?? null),
    });
    desk.ws.route = undefined;
  } else if (!desk.ws) go("/", { replace: true });
  roadmap.put(r.id);
  toast(`Deleted ${r.title}. Its workspace is still there`);
}

/** What can be a step: whatever has an address, or is a part of the desk that others can open again. */
const own = ["lesson", "exercise", "problem", "topic", "notebook"];
export const canAdd = (s: Source | null) =>
  !!s && (/^https?:/.test(s.url ?? "") || (!!s.ref && [...own, "pdf"].includes(s.kind)));
export async function add(s: Source, to: Route | string) {
  const link = s.url ? { url: s.url } : { as: s.kind, ref: s.ref };
  try {
    const r =
      typeof to === "string" ? await api.post<Route>("/routes", { title: to, path: desk.ws?.path, stages: [] }) : to;
    const now = await api.post<{ route: Route; had?: true }>(`/routes/${r.id}/add`, { link, title: s.title });
    roadmap.put(r.id, now.route);
    toast(now.had ? `It is on ${r.title} already` : `Added to ${r.title}`, {
      action: { label: "Show the route", run: () => void openRoute(now.route) },
    });
  } catch (e) {
    fail(e);
  }
}
