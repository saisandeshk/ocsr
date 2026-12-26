// Which line of the map a course is on: that of the stations which name it, or whose words it uses most. It only gives the color.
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
/** Whose pages these are, without the term that some have in front: "sp24.datastructur.es". A university has many under one name. */
const site = (url: string) => {
  const u = URL.parse(url);
  if (!u) return "";
  const own = u.pathname.match(/^\/(~[^/]+|(class|classes|courses?|people|teaching)\/[^/]+)/)?.[0] ?? "";
  return u.hostname.replace(/^(www|(sp|su|fa|wi|spring|summer|fall|winter)?\d\d+)\./, "") + own;
};
/** How a university calls it: "CS 61B", "6.S081", "15-445". */
const codes = (s: string) =>
  (s.match(/\b([A-Z]{2,5}[ -]?\d{2,4}[A-Z]{0,2}|\d{1,2}[.-][A-Z]?\d{2,4})\b/g) ?? []).map((c) =>
    c.replace(/[ -]/g, ""),
  );

export function lineOf(atlas: Atlas, course: Pick<Course, "url" | "title" | "stages">): string | undefined {
  const at = addressOf(course.url);
  const host = site(course.url);
  const code = codes(course.title);
  // The closest that names it: this very page, then the same site, then the same course elsewhere.
  for (const names of [
    (url: string) => at === addressOf(url) || at.startsWith(addressOf(url) + "/"),
    (url: string) => !shared.test(host) && site(url) === host,
    (_: string, title: string) => codes(title).some((c) => code.includes(c)),
  ]) {
    const by = Object.values(atlas.topics).filter((t) => t.resources.some((r) => names(r.url, r.title)));
    const lines = most(by.flatMap((t) => t.paths.map((id): [string, number] => [id, 1])));
    if (lines) return lines[0];
  }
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
  const count = (text: string, times: number) =>
    [...new Set(words(text))].flatMap((w) =>
      [...used].filter(([, s]) => s.has(w)).map(([id]): [string, number] => [id, times * weight(w)]),
    );
  const steps = course.stages.flatMap((g) => g.steps);
  const best = most([
    ...count(course.title, Math.max(4, steps.length / 3)),
    ...steps.flatMap((s) => count(s.title, 1)),
  ]);
  return best && best[1] >= 2 ? best[0] : undefined;
}

/** The one that gets most; of equals, the first. */
function most(votes: [string, number][]): [string, number] | undefined {
  const sum = new Map<string, number>();
  for (const [id, n] of votes) sum.set(id, (sum.get(id) ?? 0) + n);
  return [...sum].sort((a, b) => b[1] - a[1])[0];
}
