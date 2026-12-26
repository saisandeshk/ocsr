// The recordings of a course: the playlists that its pages name are read, and every lecture gets what is certainly its own.
import { inOrder, type Course } from "../../../shared/course.ts";
import type { Outline } from "../../../shared/outline.ts";
import { fitting, lacks, pair, placesIn, yearIn } from "../../../shared/recordings.ts";
import { addressOf, clipUrl, type VideoFacts } from "../../../shared/web.ts";

export type Playlists = {
  /** What is in one. Null when YouTube does not show it. */ read(url: string): Promise<VideoFacts | null>;
  /** Those on the page of a channel. */ of(channel: string): Promise<{ id: string; title: string }[]>;
};
/** What to say of recordings that are not all there, or not of the same term. */
export function noteOn({ missing: n }: VideoFacts, from: string[] = []) {
  const note = [
    from.length && `The recordings are from ${from.join(" and ")}`,
    n && `${n} more videos are in this playlist, and YouTube did not hand them out`,
  ].filter((x) => x);
  return note.length ? { note: note.join(". ") } : {};
}

export async function recorded(course: Course, pages: Outline[], from: Playlists): Promise<Course> {
  const { lists, channel, term } = placesIn(pages, course);
  const out: Course = { ...course, ...(term ? { term } : {}) };
  const steps = course.stages.flatMap((g) => g.steps);
  if (!steps.some(lacks)) return out;
  if (channel) {
    const list = fitting(await from.of(channel), course.title, term);
    if (list) lists.push(clipUrl({ on: "youtube", id: "", list: list.id }));
  }
  if (!lists.length) return out;
  const all = (
    await Promise.all(
      lists.map(async (url) => {
        const facts = await from.read(url);
        return facts?.items?.length ? [{ url, facts, ...pair(steps, facts, out) }] : [];
      }),
    )
  ).flat();
  if (!all.length)
    return { ...out, note: "The page names a playlist with recordings, and YouTube does not show it at the moment" };
  const best = all.reduce((a, b) => (b.found.length > a.found.length ? b : a));
  if (!best.found.length) return out;
  // Beside the lectures there may be a playlist of the same term for the recitations. One of another year has only the same once more.
  const links = new Map(best.found.map((f) => [f.step, f.links]));
  const taken = all.filter((x) => {
    if (x === best) return true;
    const more = yearIn(x.facts.title) === yearIn(best.facts.title) ? x.found.filter((f) => !links.has(f.step)) : [];
    for (const f of more) links.set(f.step, f.links);
    return more.length > 0;
  });
  const used = new Set([...links.values()].flat().map((l) => addressOf(l.url)));
  const rest = taken.flatMap((x) => x.rest).filter(({ links: [l] }) => !used.has(l.url) && used.add(l.url));
  return {
    ...out,
    stages: course.stages.map((g) => ({
      ...g,
      steps: g.steps.map((s) => (links.has(s) ? { ...s, links: inOrder([...links.get(s)!, ...s.links], s.what) } : s)),
    })),
    lists: taken.map((x) => x.url),
    ...(rest.length ? { more: { title: "More recordings", steps: rest } } : {}),
    ...noteOn(best.facts, best.from),
  };
}
