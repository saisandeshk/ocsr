// Which line of the map a course is on: that of the stations which name it, or whose words it uses most. It only gives the color.
import type { Course } from "../../../shared/course.ts";
import type { Atlas, Topic } from "../../../shared/types.ts";
import { addressOf } from "../../../shared/web.ts";

const small = new Set(
  "and for the with from into this that your what about introduction intro course lecture part modern advanced foundation system science computer computing engineering programming learning using their work week first application principle theory chapter video note edition assignment lab homework project session overview".split(
    " ",
  ),
);
/** Its words, and two that stand together. Of a pair that is `known`, only the pair: "deep learning" has nothing to do with "deep RL". */
function words(s: string, known?: Map<string, unknown>) {
  const all = (s.toLowerCase().match(/[\p{L}+#]{2,}/gu) ?? []).map((w) => w.replace(/(?<=\w\w)s$/, ""));
  const pairs = all.slice(1).flatMap((w, i) => (small.has(w) && small.has(all[i]) ? [] : [`${all[i]} ${w}`]));
  const said = new Set(pairs.filter((p) => known?.has(p)).flatMap((p) => p.split(" ")));
  return new Set([...all.filter((w) => w.length > 2 && !small.has(w) && !said.has(w)), ...pairs]);
}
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
  // A word that one line uses often, and the others do not, says more than one that is on all of them.
  const often = new Map<string, [line: string, share: number][]>();
  for (const p of atlas.paths) {
    const texts = p.topics.flatMap((id) => said(atlas.topics[id]));
    const times = new Map<string, number>();
    // A long line has more of everything, and is likelier too: its size counts by half. What it says of itself is about all of it.
    const size = Math.sqrt(texts.length);
    for (const t of texts) for (const w of words(t)) times.set(w, (times.get(w) ?? 0) + 1 / size);
    for (const w of words(p.name + ". " + p.tagline)) times.set(w, (times.get(w) ?? 0) + size);
    for (const [w, share] of times) often.set(w, [...(often.get(w) ?? []), [p.id, share]]);
  }
  const count = (text: string, much: number) =>
    [...words(text, often)].flatMap((w) => {
      const by = often.get(w) ?? [];
      const all = by.reduce((n, [, share]) => n + share, 0);
      return by.map(([id, share]): [string, number] => [id, (much * share) / all]);
    });
  const steps = course.stages.flatMap((g) => g.steps);
  const best = most([
    ...count(course.title, Math.max(4, steps.length / 3)),
    ...steps.flatMap((s) => count(s.title, 1)),
  ]);
  return best && best[1] >= 2 ? best[0] : undefined;
}
/** What a station is about: its name counts more than what there is to read at it. */
const said = (t?: Topic) => (t ? [t.title, t.title, t.title, ...t.resources.map((r) => r.title)] : []);

/** The one that gets most; of equals, the first. */
function most(votes: [string, number][]): [string, number] | undefined {
  const sum = new Map<string, number>();
  for (const [id, n] of votes) sum.set(id, (sum.get(id) ?? 0) + n);
  return [...sum].sort((a, b) => b[1] - a[1])[0];
}
