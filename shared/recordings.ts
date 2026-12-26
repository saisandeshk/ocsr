// The recordings of a course: which playlists its page names, and which of their videos is which lecture. A video goes to a lecture only
// where that is certain, since a wrong one is worse than none: what does not fit stays apart. Nothing is fetched here.
import { code, videos, type Course, type CourseLink, type CourseStep, type LinkKind, type What } from "./course.ts";
import { linksOf, textOf, type Outline } from "./outline.ts";
import { addressOf, clipOf, clipUrl, type VideoFacts } from "./web.ts";

/* ── Where they are ──────────────────────────────────────────────────────── */

/** The year that a text names: "Winter 2023", ".../fa26/". */
export function yearIn(text: string): number | undefined {
  const year = /(?<!\d)(20[0-4]\d)(?!\d)/.exec(text)?.[1];
  const short = /(?:^|[/.\s])(?:sp|fa|su|wi|au)(\d\d)(?=\W|$)/i.exec(text)?.[1];
  return year ? Number(year) : short ? 2000 + Number(short) : undefined;
}
const seasonIn = (text: string) => /\b(spring|fall|autumn|winter|summer)\b/i.exec(text)?.[1].toLowerCase();

/** When a course is held, as its page says near its top or in its address: "spring 2026". */
export function termOf(o: Outline): string | undefined {
  const top = o.lines
    .filter((l) => l.as !== "row")
    .slice(0, 14)
    .map((l) => textOf(l.bits))
    .filter((t) => t.length < 160);
  const said = [o.title, ...top, o.url].find((t) => yearIn(t) && !/©|copyright/i.test(t));
  return said && [seasonIn(said), yearIn(said)].filter((x) => x).join(" ");
}

export type Places = {
  /** The addresses of playlists, the likeliest first. */ lists: string[];
  /** A channel, where no playlist is named. */ channel?: string;
  term?: string;
};
/** The playlists that the pages of a course name beside its schedule. One in the row of a lecture belongs to that lecture. */
export function placesIn(pages: Outline[], course: Course): Places {
  const term = termOf(pages[0]);
  const held = yearIn(term ?? "");
  const listOf = (url: string) => clipOf(url)?.list;
  const taken = new Set(
    course.stages.flatMap((g) => g.steps.flatMap((s) => s.links.map((l) => listOf(l.url)))).filter((x) => !!x),
  );
  const lists = new Map<string, number>();
  let channel: string | undefined;
  for (const o of pages)
    for (const l of o.lines) {
      if (l.as === "row") continue;
      const text = textOf(l.bits);
      for (const x of linksOf(l.bits)) {
        const id = listOf(x.url);
        if (id) {
          const year = yearIn(x.text) ?? (text.length < 300 ? yearIn(text) : undefined);
          const near = held && year ? 10 - Math.abs(held - year) : 5;
          const said = /\b(lectures?|recordings?|recorded|videos?)\b/i.test(text) ? 1 : 0;
          lists.set(id, Math.max(lists.get(id) ?? 0, near + said));
        } else if (/^https?:\/\/(www\.)?youtube\.com\/(@|channel\/|c\/|user\/)[\w.%-]+/.test(x.url)) channel ??= x.url;
      }
    }
  // A list out of which single videos are linked in the schedule is the one of the course, whatever is said of it.
  const all = [...lists].sort((a, b) => Number(taken.has(b[0])) - Number(taken.has(a[0])) || b[1] - a[1]);
  return {
    lists: all.slice(0, 3).map(([list]) => clipUrl({ on: "youtube", id: "", list })),
    ...(channel && !all.length
      ? { channel: /^https?:\/\/[^/]+\/(channel\/|c\/|user\/)?[^/?#]+/.exec(channel)![0] }
      : {}),
    ...(term ? { term } : {}),
  };
}
/** Of the playlists of a channel the one that this course is in, if it is only one. */
export function fitting<L extends { title: string }>(all: L[], title: string, term = ""): L | undefined {
  const flat = (s: string) => s.toLowerCase().replace(/[^a-z0-9]/g, "");
  const name = code.exec(title)?.[0];
  if (!name) return;
  const mine = all.filter(
    (l) =>
      flat(l.title).includes(flat(name)) &&
      !/\b(labs?|boot ?camps?|recitations?|discussions?|sections?|tutorials?|homeworks?|hw|exams?|projects?|office)\b/i.test(
        l.title,
      ),
  );
  const [year, season] = [yearIn(term), seasonIn(term)];
  const now = year ? mine.filter((l) => yearIn(l.title) === year && (!season || seasonIn(l.title) === season)) : [];
  return now.length === 1 ? now[0] : mine.length === 1 ? mine[0] : undefined;
}

/* ── Which is which ──────────────────────────────────────────────────────── */

/** Words that say nothing about what a lecture is about. */
const empty = new Set(
  "a an the and or of to in on for with by at from as is are be how what why who your our its via vs using use into about more part pt lecture lectures lec guest speaker talk session class course recording intro introduction overview wrap up live old new clip".split(
    " ",
  ),
);
const roman = ["", "i", "ii", "iii", "iv", "v", "vi"];
const stem = (w: string) =>
  w.length < 5
    ? w.replace(/(?<=\w\w)s$/, "")
    : w.replace(/(?<=\w{3})(ations?|ization|isation|ings?|ers?|ies|ed|es|s|e|y)$/, "");
type Words = {
  all: string[];
  /** "Joins 2", "Indexes II". */ nth?: number;
  /** "rnn" for "recurrent neural networks". */ short: Map<string, string[]>;
};
function wordsOf(whole: string): Words {
  // "Video 3: Hashing", and "L03" with nothing behind it.
  const title = whole.replace(/^\W*(?:video|recording)s?\s*(?:#?\d+\W*|[:–-]\s*|$)|^\W*l(?:ec|ect)?\W*\d+\W*$/i, "");
  const raw =
    title
      .toLowerCase()
      .normalize("NFKD")
      .replace(/\p{M}/gu, "")
      .match(/[\p{L}\d+#]+/gu) ?? [];
  // The last number that stands behind a word, and is not one of its own: "Generative models 2", "part II: trees".
  const at = raw.findLastIndex(
    (w, i) => i > 0 && (/^[1-9]$/.test(w) || (roman.indexOf(w) > 0 && (i === raw.length - 1 || raw[i - 1] === "part"))),
  );
  const nth = at < 0 ? undefined : roman.indexOf(raw[at]) > 0 ? roman.indexOf(raw[at]) : Number(raw[at]);
  let all = raw.filter((w, i) => i !== at && !empty.has(w)).map(stem);
  // "Course overview" and "Introduction" are the same lecture, where nothing else is said.
  if (!all.length && /\b(intro(duction)?|overview|welcome)\b/i.test(title)) all = ["intro"];
  const short = new Map<string, string[]>();
  for (let i = 0; i < all.length; i++)
    for (let n = 2; n < 5 && i + n <= all.length; n++)
      short.set(
        all
          .slice(i, i + n)
          .map((w) => w[0])
          .join(""),
        all.slice(i, i + n),
      );
  return { all: [...new Set(all)], ...(nth ? { nth } : {}), short };
}

/** What can be compared: a lecture, or a video, or several that are its parts. */
type Thing = { no?: number; words: Words };
type Tape = {
  what: "lecture" | "tutorial" | "work";
  /** 0 where nobody says it. */ year: number;
  no?: number;
  part?: string;
  link: CourseLink;
  title: string;
  said: string;
};
/** What a step of a route must have to get a recording. */
export type Lecture = {
  title: string;
  as?: string;
  no?: string;
  what?: What;
  links: { kind: LinkKind; title: string; url?: string }[];
};
const work = (w?: What) => w === "assignment" || w === "lab" || w === "project" || w === "exam";

/** How much two titles say the same: `share` of the shorter one, `both` of the two together. Rare words count more. */
type Alike = {
  share: number;
  both: number;
  /** One of them says nothing. */ blank: boolean;
  /** "Joins 1" and "Joins 2". */ other: boolean;
  /** They are the same but for words that say nothing. */ equal: boolean;
};
function measure(a: Thing[], b: Thing[], course: Words) {
  const times = new Map<string, number>();
  for (const x of [...a, ...b]) for (const w of x.words.all) times.set(w, (times.get(w) ?? 0) + 1);
  const n = a.length + b.length;
  // What the course itself is called says little of a lecture: "NLP" in a course on natural language processing.
  const usual = (w: string) => course.all.includes(w) || course.short.has(w) || /^20\d\d$/.test(w);
  const weight = (l: Iterable<string>) =>
    [...l].reduce((sum, w) => sum + Math.log(1 + (usual(w) ? 1 : n / (times.get(w) ?? 1))), 0);
  return ({ words: x }: Thing, { words: y }: Thing): Alike => {
    const [p, q] = [new Set<string>(), new Set<string>()];
    for (const w of x.all) if (y.all.includes(w)) (p.add(w), q.add(w));
    const long = (from: Words, to: Words, own: Set<string>, others: Set<string>) => {
      for (const w of from.all)
        for (const s of [w, w.replace(/s$/, "")])
          if (s.length > 1 && !to.all.includes(w) && to.short.has(s))
            (own.add(w), to.short.get(s)!.forEach((v) => others.add(v)));
    };
    long(x, y, p, q);
    long(y, x, q, p);
    const [wx, wy, same] = [weight(x.all), weight(y.all), (weight(p) + weight(q)) / 2];
    return {
      share: Math.min(1, same / Math.min(wx, wy) || 0),
      both: Math.min(1, (2 * same) / (wx + wy) || 0),
      blank: !x.all.length || !y.all.length,
      other: !!x.nth && !!y.nth && x.nth !== y.nth,
      equal:
        x.nth === y.nth &&
        x.all.length === y.all.length &&
        p.size === x.all.length &&
        x.all.every((w) => y.all.includes(w)),
    };
  };
}
const score = (x: Alike) => (x.blank || x.other ? 0 : (x.share + x.both) / 2);

/** How surely the lectures and the videos are of one term. In another one lectures change their places, and one word in common is not
 *  enough. */
type Term = "same" | "unsaid" | "other";
/** Which video (an index in `tapes`) is which lecture. */
function match(lectures: Thing[], tapes: Thing[], course: Words, term: Term): Map<number, number> {
  const pairs = new Map<number, number>();
  if (!lectures.length || !tapes.length) return pairs;
  const agrees = (x: Alike) => !x.blank && !x.other && x.share >= (term === "other" ? 0.6 : 0.3);
  const how = measure(lectures, tapes, course);
  const table = lectures.map((l) => tapes.map((t) => how(l, t)));
  const used = new Set<number>();
  const take = (i: number, j: number) => {
    pairs.set(i, j);
    used.add(j);
  };
  /** The next best for either of them, beside each other. */
  const beside = (i: number, j: number) =>
    Math.max(
      0,
      ...table[i].map((x, k) => (k === j ? 0 : score(x))),
      ...table.map((r, k) => (k === i ? 0 : score(r[j]))),
    );

  // By their numbers. A page may count from 0 and the videos from 1, and what one of them counts the other may leave out. So the
  // numbers mean the same only if the titles agree with them on the whole.
  const counted = lectures.filter((l) => l.no !== undefined).length >= lectures.length / 2;
  const noOf = (l: Thing, i: number) => (counted ? l.no : i + 1);
  const numbered = tapes.filter((t) => t.no !== undefined).length;
  const tries = [0, -1, 1, -2, 2].map((by) => {
    const at = lectures.flatMap((l, i) => {
      const hits = tapes.flatMap((t, j) => (t.no !== undefined && noOf(l, i) === t.no + by ? [j] : []));
      return hits.map((j) => ({ i, j, x: table[i][j], alone: hits.length === 1 }));
    });
    const told = at.filter((p) => !p.x.blank);
    const yes = told.filter((p) => agrees(p.x)).length;
    return { by, at, yes, told: told.length, rate: told.length ? yes / told.length : 0 };
  });
  const best = tries.reduce((a, b) => (b.yes > a.yes ? b : a));
  const mute =
    best.by === 0 &&
    !best.told &&
    best.at.length > 2 &&
    best.at.length >= numbered * 0.8 &&
    numbered >= tapes.length * 0.6;
  if (mute ? term !== "other" : best.told > 1 && best.rate >= 0.6)
    for (const { i, j, x, alone } of best.at) {
      if (pairs.has(i) || used.has(j)) continue;
      const elsewhere = beside(i, j) > Math.max(0.6, score(x) + 0.25);
      // A title that says nothing goes by its number. One that says something else does so only between two that are right.
      const between = [i - 1, i + 1].every((k) => !lectures[k] || best.at.some((p) => p.i === k && agrees(p.x)));
      const close = term === "same" || (term === "unsaid" && best.rate >= 0.9 && best.told > 4);
      const by = alone && !elsewhere && !x.other && (x.blank ? term !== "other" : close && between);
      if (agrees(x) ? !elsewhere || (alone && score(x) > 0.6) : by) take(i, j);
    }

  // By their words: the same title, if there is only one of it, or one that is the best for the other, and clearly so. A lecture that
  // has its video already still counts. Every course begins with an introduction, so that one comes last, and never alone.
  const only = (i: number, j: number) =>
    table[i][j].equal && table[i].filter((x) => x.equal).length === 1 && table.filter((r) => r[j].equal).length === 1;
  const near = (i: number, j: number) =>
    score(table[i][j]) >= 0.6 &&
    score(table[i][j]) - beside(i, j) >= 0.2 &&
    (term !== "other" || table[i][j].both >= 0.5);
  const first = (l: Thing) => l.words.all[0] === "intro";
  for (const now of [false, true])
    for (const fits of [only, near])
      if (!now || pairs.size)
        lectures.forEach((l, i) => {
          const j = first(l) !== now || pairs.has(i) ? -1 : tapes.findIndex((_, j) => !used.has(j) && fits(i, j));
          if (j >= 0) take(i, j);
        });

  // By their order, only when there are as many of the ones as of the others, no video has a number, and no title speaks against it.
  if (term !== "other" && lectures.length === tapes.length && lectures.length > 2 && !numbered) {
    const row = lectures.map((_, i) => table[i][i]);
    const told = row.filter((x) => !x.blank);
    const astray = [...pairs].some(([i, j]) => i !== j);
    if (!astray && told.length > 1 && told.every(agrees))
      row.forEach((x, i) => !pairs.has(i) && !used.has(i) && (x.blank || agrees(x)) && take(i, i));
  }
  return pairs;
}

/** What the parts of one lecture are about: "Intro to Buffer Management", if the first one says it. */
const topic = (parts: string[]) =>
  (parts.length > 1 && /^intro(?:duction)? to (.+)/i.exec(parts[0])?.[1]) || parts.join(" ");
/** "7" and "L07". */
const numberOf = (no = "") => {
  const n = /^(?:l(?:ec)?)?(\d{1,3})$/i.exec(no)?.[1];
  return n ? Number(n) : undefined;
};
export type Paired<S> = {
  /** What each lecture gets, in the order of the parts. */ found: {
    step: S;
    links: CourseLink[];
    /** What the videos are called. */ said: string;
  }[];
  /** Videos that are no lecture of this course for certain. */ rest: CourseStep[];
  /** The other terms that recordings are from: "2023", "Fall 2024". */ from: string[];
};
const own = (s: Lecture) => s.links.filter((l) => /^(video|recording)$/.test(l.kind) && l.url && clipOf(l.url));
/** It has its recording: a video that is called nothing else. */
const has = (s: Lecture) => own(s).some((l) => !l.title || l.kind === "recording");
/** Whether it is a lecture that was perhaps recorded, and one does not see where. */
export const lacks = (s: Lecture) => !work(s.what) && !has(s);
/** The videos of a playlist and the lectures of a course. A step that has the video already, or another one of its own, gets none. */
export function pair<S extends Lecture>(
  steps: S[],
  facts: Pick<VideoFacts, "title" | "items">,
  { title = "", term: held = title }: { title?: string; term?: string } = {},
): Paired<S> {
  const said = videos(facts);
  // What the title of the list does not say, its videos may: "Fall 2020 Lecture 4", and once only "Lecture 5".
  const named = new Set(said.flatMap((v) => yearIn(v.said) ?? []));
  const of = yearIn(facts.title) ?? (named.size === 1 ? [...named][0] : undefined);
  const [year, season, then] = [yearIn(held), seasonIn(held), seasonIn(facts.title)];
  const course = wordsOf(facts.title);
  const tapes = said.map((v): Tape => {
    // "Part 2 What" of lecture 1.
    const part = v.what === "lecture" ? /^(?:part|pt\.?)\s*(\d+)\b[\s:.–-]*(.*)$/i.exec(v.title) : null;
    const help =
      v.what === "tutorial" ||
      /\b(recitation|problem session|discussion|tutorial|review session|bootcamp|office hours?)\b/i.test(v.title);
    return {
      what:
        work(v.what) || /\b(homework|assignment|hw|lab|project) ?\d/i.test(v.title)
          ? "work"
          : help
            ? "tutorial"
            : "lecture",
      year: yearIn(v.said.replace(v.title, "")) ?? yearIn(/\(.*?\)/.exec(v.said)?.[0] ?? "") ?? of ?? 0,
      no: numberOf(v.no),
      ...(part ? { part: part[1] } : {}),
      link: { ...v.links[0], kind: "recording" },
      title: part ? part[2] : v.title,
      said: v.title,
    };
  });
  const at = new Map(steps.flatMap((s) => own(s).map((l) => [addressOf(l.url!), s] as const)));
  const known = (t: Tape) => at.has(addressOf(t.link.url));
  const found = new Map<S, { links: CourseLink[]; said: string }>();
  const gone = new Set<Tape>(tapes.filter(known));
  /** With those that have their recording already. */
  const fits = new Set(tapes.flatMap((t) => at.get(addressOf(t.link.url)) ?? []));
  const from = new Set<string>();
  // A playlist can hold the course of several years, and each counts from 1. The year of the course goes first, then what names no year,
  // for that is the present one, then the latest. Too long ago it was another course.
  const editions = [...new Set(tapes.map((t) => t.year))].sort(
    (a, b) => Number(b === year) - Number(a === year) || (b || 1e4) - (a || 1e4),
  );
  const latest = year ?? Math.max(...editions);
  const years = editions.filter((y) => editions.length < 3 || !y || Math.abs(y - latest) < 5);
  const term = (y: number): Term => {
    if (!year) return y === editions[0] ? "unsaid" : "other";
    return !y ? "unsaid" : y !== year || (season && then && season !== then) ? "other" : "same";
  };
  const used = new Set<number>();
  for (const what of ["lecture", "tutorial"] as const) {
    const pool = steps.filter((s) => !work(s.what) && (s.what === "tutorial") === (what === "tutorial"));
    for (const y of years) {
      const mine = tapes.filter((t) => t.what === what && t.year === y);
      // The parts of one lecture are one.
      const units = [...Map.groupBy(mine, (t) => (t.part && t.no !== undefined ? `${t.no}` : t)).values()];
      const lectures = pool.map((s) => ({
        no: numberOf(s.no ?? /^\D*(\d{1,3})\b/.exec(what === "tutorial" ? s.title : "")?.[1]),
        words: wordsOf(s.as ?? s.title),
      }));
      const things = units.map((u) => ({ no: u[0].no, words: wordsOf(topic(u.map((t) => t.title))) }));
      for (const [i, j] of match(lectures, things, course, term(y))) {
        const s = pool[i];
        if (found.has(s)) continue;
        fits.add(s);
        for (const t of units[j]) gone.add(t);
        if (has(s)) continue;
        // One of another term is called as it was then, for not everything in it is the same.
        const was = [y === year && then && then[0].toUpperCase() + then.slice(1), y].filter(Boolean).join(" ");
        const old = (t: Tape) => (term(y) === "other" ? `${t.title} (${was})` : "");
        used.add(y);
        if (term(y) === "other") from.add(was);
        const parts = units[j].length > 1;
        found.set(s, {
          links: units[j].map((t) => ({
            ...t.link,
            title: parts ? [`Part ${t.part}`, t.title].filter((x) => x).join(": ") : old(t),
          })),
          said: `${units[j][0].no ?? ""} ${parts ? units[j].map((t) => t.title).join(", ") : units[j][0].said}`.trim(),
        });
      }
    }
  }
  // In the playlist of another course a lecture or two may be called alike by chance. If it is none of this one by its name, a good part
  // of it has to fit: courses change their names and numbers.
  const [mine, its] = [title, facts.title].map((t) => code.exec(t)?.[0].toLowerCase().replace(/\W/g, ""));
  const name = wordsOf(title).all;
  const kin = mine && its ? mine === its : name.filter((w) => course.all.includes(w)).length >= name.length * 0.6;
  if (!kin && fits.size < Math.min(steps.length, tapes.length) * 0.2) {
    for (const x of [found, from, gone]) x.clear();
    for (const t of tapes.filter(known)) gone.add(t);
  }
  return {
    found: steps.flatMap((step) => (found.has(step) ? [{ step, ...found.get(step)! }] : [])),
    rest: tapes
      .filter((t) => !gone.has(t) && (editions.length < 4 || !used.size || used.has(t.year)))
      .map(({ link, said, no }) => ({
        title: said,
        ...(no === undefined ? {} : { no: `${no}` }),
        what: "video",
        links: [{ ...link, kind: "video" }],
      })),
    from: [...from],
  };
}
