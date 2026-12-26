// Which line of the map a course is on: that of the station which names it, or whose words it uses most. It only gives the color.
import type { Course } from "../../../shared/course.ts";
import type { Atlas } from "../../../shared/types.ts";
import { addressOf } from "../../../shared/web.ts";

const small = new Set(
  "with from into this that your what about introduction intro course courses lecture lectures part modern advanced foundations systems system science computer computing engineering programming learning using their work week first applications principles theory".split(
    " ",
  ),
);
const words = (s: string) =>
  (s.toLowerCase().match(/[\p{L}+#]{3,}/gu) ?? []).filter((w) => !small.has(w)).map((w) => w.replace(/s$/, ""));
/** Sites on which many have their courses. */
const shared =
  /(^|\.)(youtube\.com|youtu\.be|github\.(com|io)|coursera\.org|edx\.org|ocw\.mit\.edu|medium\.com|udacity\.com|mit\.edu)$/;
const site = (url: string) => URL.parse(url)?.hostname.replace(/^www\./, "") ?? "";

export function lineOf(atlas: Atlas, course: Pick<Course, "url" | "title" | "stages">): string | undefined {
  const topics = Object.values(atlas.topics);
  const at = addressOf(course.url);
  const host = site(course.url);
  const near = (url: string) =>
    addressOf(url) === at || (!shared.test(host) && site(url) === host) || at.startsWith(addressOf(url) + "/");
  const known = topics.find((t) => t.resources.some((r) => near(r.url)));
  if (known) return known.paths[0];
  // A word that few lines use says more than one that is on all of them.
  const used = new Map(
    atlas.paths.map((p) => [
      p.id,
      new Set(words([p.name, p.tagline, ...p.topics.map((id) => atlas.topics[id]?.title ?? "")].join(" "))),
    ]),
  );
  const weight = (w: string) => {
    const n = [...used.values()].filter((s) => s.has(w)).length;
    return n ? 1 / n : 0;
  };
  const score = new Map<string, number>();
  const count = (text: string, times: number) => {
    for (const w of new Set(words(text)))
      for (const [id, s] of used) if (s.has(w)) score.set(id, (score.get(id) ?? 0) + times * weight(w));
  };
  const steps = course.stages.flatMap((g) => g.steps);
  count(course.title, Math.max(4, steps.length / 3));
  for (const s of steps) count(s.title, 1);
  const [best] = [...score].sort((a, b) => b[1] - a[1]);
  return best && best[1] >= 2 ? best[0] : undefined;
}
