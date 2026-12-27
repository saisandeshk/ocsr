// A course out of the lines of a page (outline.ts): the lectures of a schedule, the chapters of a book, the videos of a playlist,
// each with its links by kind, and in stages. Nothing is asked and nothing fetched: the same page always gives the same course.
// It goes from small to large: what a link is, what a title says, what stands in a cell, in a table, in a list, on the page.
import { linksOf, textOf, tidy, type Bit, type Cell, type Line, type Link, type Outline } from "./outline.ts";
import { addressOf, clipUrl, type VideoFacts } from "./web.ts";

/** In the order in which one takes them: first what explains, then what one does, then what to look up. A "recording" is the lecture
 *  itself, out of a playlist (recordings.ts). */
export const kinds = [
  "recording",
  "page",
  "video",
  "slides",
  "notes",
  "assignment",
  "notebook",
  "code",
  "reading",
  "solutions",
] as const;
export type LinkKind = (typeof kinds)[number];
/** `title` is empty where its kind says it all. */
export type CourseLink = { kind: LinkKind; title: string; url: string; seconds?: number };
export type What =
  | "lecture"
  | "lesson"
  | "chapter"
  | "section"
  | "video"
  | "tutorial"
  | "week"
  | "module"
  | "unit"
  | "lab"
  | "assignment"
  | "project"
  | "exam";
export type CourseStep = { title: string; no?: string; what?: What; links: CourseLink[] };
export type CourseStage = { title: string; steps: CourseStep[] };
/** `sure`: from 0 to 1, how much the page looks like a course at all. `term`: when it is held, as "fall 2026". `lists`: the playlists that
 *  its recordings come from. `more`: what is offered beside it, and not taken for a part of it. `note`: what could not be had. */
export type Course = {
  url: string;
  title: string;
  sure: number;
  stages: CourseStage[];
  term?: string;
  lists?: string[];
  more?: CourseStage;
  note?: string;
};
/** From here on a page is offered as a course without being asked. */
export const SURE = 0.6;

/* ── What a link is ──────────────────────────────────────────────────────── */

/** Where one signs up, asks, hands in, meets or chats. It belongs to the running of a course and is no material. */
const office = new RegExp(
  `(^|\\.)(${[
    "forms.gle|gradescope.com|edstem.org|piazza.com|campuswire.com|zoom.us|meet.google.com|calendar.google.com|calendly.com",
    "linkedin.com|twitter.com|x.com|facebook.com|instagram.com|threads.net|discord.gg|discord.com|slack.com|reddit.com|t.me|bsky.app",
    "news.ycombinator.com|lobste.rs|qualtrics.com|eventbrite.com|paypal.com|patreon.com|amazon.com|apps.apple.com|play.google.com",
    "sli.do|pollev.com|iclicker.com|creativecommons.org|autolab.andrew.cmu.edu",
  ]
    .join("|")
    .replaceAll(".", "\\.")})$|(^|\\.)(campus-?map|maps)\\.|^docs\\.google\\.com/forms`,
);
const chores =
  /^\W*(surveys?|pacing|rsvp|sign[ -]?up|register|enrol\w*|feedback( form)?|attendance|zoom( link)?|calendar|map|leaderboard|gradescope|ed|canvas|piazza|form|poll|donate|login|log in|submit\w*|hand ?in|(course )?(website|home ?page)|table of contents|toc|printing guide|(start|begin|get started)( the| this)?( course| here| learning| reading| now)?)\W*$/i;
/** Behind the door of a university. It comes after what everybody can open. */
const locked = /(^|\.)(canvas|bcourses|courseworks|blackboard|moodle)\.|instructure\.com|panopto|echo360/;

/** The name of a file says the kind of a file, and "lecture_01.py" and "lecture 3.pdf" are lectures all the same. */
const lecture = /^lec(ture)?[\s_-]*\d+\.\w+$/i;
const words: [LinkKind, RegExp][] = [
  ["solutions", /\b(solutions?|soln?s?|answers?|answer key)\b/i],
  ["notebook", /\b(colab|notebooks?|ipynb|jupyter|kaggle)\b/i],
  ["video", /\b(videos?|recordings?|recorded|watch|screencasts?|youtube|webcast)\b|🎥|▶/i],
  ["slides", /\b(slides?|deck|pptx?|powerpoint|\d ?pp|[146]-?up)\b/i],
  ["notes", /\b(notes?|scribe|transcript)\b/i],
  [
    "assignment",
    /\b(assignments?|homeworks?|hw|labs?|projects?|psets?|problem sets?|problems|exercises?|worksheets?|ws|preview|handouts?|activity|write-?ups?|quiz|spec)\b/i,
  ],
  [
    "code",
    /\b(code|repo|repository|github|starter|source|demos?|examples?|template|tar|zip|data ?sets?)\b|\.(py|c|h|s|cc|cpp|java|rs|go|js|ts|scm|sql|ml|hs|m|r|tar|zip|tgz)$/i,
  ],
  ["reading", /\b(readings?|papers?|chapters?|ch\.? ?\d|textbook|book|articles?|blog|sections?|et al)\b|§/i],
];
const wordKind = (text: string) => (lecture.test(text) ? undefined : words.find(([, w]) => w.test(text))?.[0]);

/** What a link is by its address: where that leaves no doubt, and what it probably is. */
const places: [LinkKind, RegExp][] = [
  ["video", /(^|\.)(youtube\.com|youtu\.be|vimeo\.com)\/|panopto|echo360|\.(mp4|webm|m4v)$/i],
  ["slides", /^docs\.google\.com\/presentation|slideshare\.net|speakerdeck\.com|\.(pptx?|key)$/i],
  ["notebook", /^colab\.|nbviewer|^kaggle\.com\/code|\.ipynb$/i],
  [
    "reading",
    /^(arxiv\.org|doi\.org|openreview\.net|aclanthology\.org|aclweb\.org|dl\.acm\.org|papers\.n\w+\.cc|proceedings\.)/,
  ],
];
const paths: [LinkKind, RegExp][] = [
  ["solutions", /sol(utio)?ns?\b|[-_]sols?(?![a-z])|\bsol[-_]|answers?\b/i],
  ["code", /\.(py|java|c|cc|cpp|h|rs|go|scm|sql|ml|hs|zip|tgz|tar|gz)$/i],
  ["slides", /slides?|lec(ture)?s?[-_/ ]*\d[^/]*\.pdf$/i],
  ["notes", /(^|\/)(notes?|scribes?)\b|notes?[-_\d.]|\/lec(tures?)?\/.*\.(txt|md)$/i],
  [
    "assignment",
    /(^|\/)(hw|homeworks?|assignments?|labs?|proj(ects?)?|psets?|problem-?sets?|exercises?|disc)[-_]?\d*[a-z]?(-[\w-]*)?(\/|\.|$)|handout/i,
  ],
  ["code", /^(gist\.)?git(hub|lab)\.com\//i],
  ["reading", /\.pdf$/i],
];
const placeOf = (u: URL) => {
  const path = u.pathname.replace(/%([2-7][\da-f])/gi, (_, x) => String.fromCharCode(parseInt(x, 16)));
  return u.hostname.replace(/^www\./, "") + path;
};
/** The kind of a link, by its address, its words and what stands before it. Null for what is no material. */
export function kindOf(url: string, text = "", near?: LinkKind): LinkKind | null {
  const u = URL.parse(url);
  if (!u || office.test(u.hostname) || office.test(placeOf(u)) || chores.test(text) || isPerson(u, text)) return null;
  const at = placeOf(u);
  const sure = places.find(([, p]) => p.test(at))?.[0];
  const said = text.length < 40 ? wordKind(text.replace(/[_-]/g, " ")) : undefined;
  if (said === "solutions") return said;
  if (sure === "video" && said !== "slides") return sure;
  return sure ?? said ?? near ?? paths.find(([, p]) => p.test(at))?.[0] ?? "page";
}
/** The home page of who gives the lecture. */
const isPerson = (u: URL, text: string) =>
  /^(Prof\.? |Dr\.? )?\p{Lu}[\p{L}.'-]+( \p{Lu}[\p{L}.'-]*){1,2}$/u.test(text.trim()) &&
  /^\/?(~[\w-]+\/?|(people|faculty|person|profile|authors?|team|staff)\/.*|index\.html)?$/.test(u.pathname) &&
  !u.search;

/** A link that says only what it is ("slides", "pdf", "part 2"), and not what about. */
const bare =
  /^[\W\d_]*((full|annotated|blank|alternative|alt|mirror|mediaservices|panopto|lecture|lec|class|section|recitation|regular|exam ?prep|web|here|this|links?|download|open|view|read|online|more|part|optional|original|new|old|and|the|html|pdf|txt|key|pp|up|png|la?tex|slides?|deck|pptx?|powerpoint|videos?|recordings?|watch|youtube|zoom|notes?|scribe|transcript|handouts?|outline|summary|code|repo|github|demos?|examples?|starter|templates?|rubric|faq|errata|tips|guides?|guidelines|files?|data|tar|zip|colab|notebooks?|jupyter|ipynb|readings?|papers?|book|textbook|chapters?|ch|solutions?|soln?s?|answers?|preview|leaderboard|activity|worksheets?|ws|assignment|homework|hw|lab|project|spec|instructions|write-?up|quiz|questions?|exercises?|problems?|getting started|details|website|page|py|[ivx]+|[a-d])\b[\W\d_]*)*$/i;
/** Of these, what is the title of a chapter as well. */
const weak =
  /^\W*(summary|outline|data|files?|projects?|book|class(es)?|questions?|exercises?|problems?|getting started|examples?)\W*$/i;
const isBare = (text: string) =>
  (bare.test(text) && !titled(text).no) ||
  /^[\w .-]+\.(py|pdf|pptx?|ipynb|zip|txt|html?|c|java|md)$/i.test(text.trim());

/** Adds a link where it is not yet. The same slides as a PDF and for PowerPoint are one, and the PDF can be read here. */
function give(to: CourseLink[], l: Link, near?: LinkKind, seconds?: number) {
  const kind = kindOf(l.url, l.text, near);
  if (!kind || to.some((x) => addressOf(x.url) === addressOf(l.url))) return;
  const link = { kind, title: isBare(l.text) ? "" : trim(l.text), url: l.url, ...(seconds ? { seconds } : {}) };
  const file = (u: string) => u.replace(/\.(pdf|pptx?|key)$/i, "");
  const twin = to.findIndex((x) => x.kind === "slides" && x.url !== file(x.url) && file(x.url) === file(l.url));
  if (twin < 0) to.push(link);
  else if (/\.pdf$/i.test(l.url)) to[twin] = { ...link, kind: "slides" };
}

/* ── What a title says ───────────────────────────────────────────────────── */

const months = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"];
const MONTH =
  "(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\\.?";
const DAY =
  "(?:mon(?:day)?|tue(?:s(?:day)?)?|wed(?:nesday|s)?|thu(?:r(?:s(?:day)?)?)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?)\\.?";
const weekday = new RegExp(`^\\W*${DAY}\\W*$`, "i");
const date = new RegExp(
  `^[\\s([]*(?:(${DAY})[\\s,/]+)?(?:(${MONTH})\\s+(\\d{1,2})(?:st|nd|rd|th)?\\b|(\\d{1,2})\\s+(${MONTH})(?=\\W|$)|((?:19|20)\\d\\d)[./-](\\d{1,2})[./-](\\d{1,2})\\b|(\\d{1,2})/(\\d{1,2})\\b)(?:,?\\s+(?:19|20)\\d\\d\\b|/\\d{2,4}\\b)?[\\s)\\]]*`,
  "i",
);
/** The day of the year that something begins with, the Monday before it where the weekday is said, and what follows. */
function dated(text: string): { day: number; monday?: number; rest: string } | null {
  const m = date.exec(text);
  if (!m) return null;
  const name = m[2] ?? m[5];
  const month = name ? months.indexOf(name.slice(0, 3).toLowerCase()) : Number(m[7] ?? m[9]) - 1;
  const of = Number(m[3] ?? m[4] ?? m[8] ?? m[10]);
  if (month < 0 || month > 11 || of < 1 || of > 31) return null;
  const day = Math.round((Date.UTC(2024, month, of) - Date.UTC(2024, 0, 1)) / 864e5);
  const week = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"].indexOf((m[1] ?? "").slice(0, 3).toLowerCase());
  return {
    day,
    ...(week < 0 ? {} : { monday: day - week }),
    rest: text.slice(m[0].length).replace(/^\s*[:–—-]\s*/, ""),
  };
}

const labels: [What, string][] = [
  ["lecture", "lectures?|lec|class|sessions?|ses"],
  ["lesson", "lessons?"],
  ["week", "weeks?"],
  ["module", "modules?"],
  ["unit", "units?"],
  ["chapter", "chapters?|ch|appendix"],
  ["video", "videos?|episodes?|ep"],
  [
    "tutorial",
    "discussions?|disc|recitations?|rec|sections?|tutorials?|problem sessions?|review sessions?|bootcamps?|workshops?|seminars?",
  ],
  ["lab", "pre-?labs?|labs?"],
  ["project", "projects?|proj"],
  [
    "assignment",
    "assignments?|homeworks?|hw|problem sets?|psets?|ps|pa|mp|checkpoints?|exercises?|exercise sheets?|worksheets?",
  ],
];
/** One letter is a word for it only before a number: "L2", "A1:". */
const letter: Record<string, What> = { l: "lecture", a: "assignment", p: "project", r: "tutorial" };
const numbered = labels.map(
  ([what, l]) =>
    [
      what,
      // A number, or a letter that stands alone: "Homework 0A", "Appendix B: …".
      new RegExp(
        `^(?:(?:written|programming|coding|software|theory|optional|final|graded|mini|warm-?up)[ -])?(?:${l})(?:[\\s._#-]*(\\d{1,3}(?:\\.\\d+)*[a-z]?)(?![\\w/])|\\s+([A-Z]\\d{0,2})(?=\\W*$|[:.]))`,
        "i",
      ),
    ] as const,
);
const worded = labels.map(([what, l]) => [what, new RegExp(`^(?:${l})\\s+\\p{L}`, "iu")] as const);
/** Nothing but the word: "Lab", with its title in the link behind it. */
const alone = new RegExp(`^\\W*(${labels.map(([, l]) => l).join("|")})\\W*$`, "i");
/** A name of a stage: "Week 3", "Module 1: Neural networks", "Part II". */
const group =
  /^(week|wk|module|mod|unit|part|block|topic|theme|phase|stage|level|section|chapter|volume|semester|course)\.?\s*#?\s*(\d{1,2}(\.\d+)?|[ivx]{1,5}|one|two|three|four|five|six|seven|eight|nine|ten)\b(?![./]\d)/i;
const ends = /^[\s:.,;|/–—•*)\]-]+|[\s:,;|/–—•*([-]+$/g;
const trim = (s: string) =>
  s
    .replace(/[\u200b-\u200f\ufeff\u{1f000}-\u{1faff}\u2190-\u21ff\u2600-\u27bf\u25a0-\u25ff\ufe0f\ue000-\uf8ff]/gu, "")
    .replace(/\(\s*\)|\[\s*\]|¶/g, "")
    .replace(/\s+/g, " ")
    // "[slides]", or a bracket whose other half was a link.
    .replace(/^\s*\[([^[\]]*)\]\s*$/, "$1")
    .replace(ends, "")
    .trim();
/** When it is due, and when it is handed out: "(due 1/19)", "Assignment 2 out". */
const due = /\s*[([]?\s*\b(early due|due|checkpt|deadline)\b.*$/i;
const out = /\s*[([]?\s*\b(is )?(released|assigned|out|posted|available)\b[\s)\]:.]*((on|by|at) .*)?$/i;
const handed = /^(\w+ )?(assignment|homework|hw|lab|project|pset|ps|problem set|proposal|a\d|l\d|p\d)\b/i;
/** No meeting on that day, or nothing to learn from it. */
const nothing =
  /^\W*(no (class|lecture|section|discussion|lab|recitation|school|meeting)|(\w+ ){0,3}(holiday|recess|vacation)\b|(spring|fall|autumn|winter|summer|thanksgiving|mid-?semester|term) break|thanksgiving|labor day|veteran'?s'? day|memorial day|juneteenth|presidents'? day|indigenous|martin luther|mlk|independence day|democracy day|reading (week|period|days?)\b|rrr|dead week|finals? (week|period)|tb[ad]\b|to be (announced|determined)|coming soon|hacking day|add date|drop date|last day|reg day|catch-?up|ongoing|n\/a|none$|(spring|fall|autumn|winter|summer) (quarter |semester |term )?20\d\d\W*$)|\bno (class|lecture|school|meeting)\b|\b(class|lecture)(es)? (cancelled|canceled)\b|\bposter session\b|\b(office hours?|participation|attendance)\b/i;
const exam =
  /^\W*((in-?class |take-?home |practice |the )?(mid-?terms?|finals?|final exam(ination)?s?|exams?|prelims?|quiz(zes)?|tests?)( exams?| mid-?terms?| finals?| \d+| [ivx]+| weeks?)*)\s*($|[^\w\s]|\d|in class|(?!projects?|reports?|review)\w+day)/i;

type Said = { title: string; no?: string; what?: What; /** Nothing but a label and a number. */ only?: true };
/** A title without its date, its number and its deadline, and what they told. */
export function titled(raw: string): Said {
  let t = trim(raw);
  t = trim(dated(t)?.rest || t);
  t = trim(t.replace(due, "")) || t;
  if (handed.test(t)) t = trim(t.replace(out, "")) || t;
  const no = (n: string) => n.replace(/^0+(?=\d)/, "");
  const one = /^([lapr])(\d{1,2})(?=\W*$|\s*[:(]|\s+[-–])/i.exec(t);
  const m = numbered
    .map(([what, l]) => [what, l.exec(t)] as const)
    .find(([, x]) => x?.[1] || /^[A-Z]/.test(x?.[2] ?? ""));
  if (one || m) {
    const what = one ? letter[one[1].toLowerCase()] : m![0];
    const n = no(one ? one[2] : (m![1]![1] ?? m![1]![2]));
    // "LEC 1 (rtm): Introduction": who gives it says nothing about what it is.
    const by = /^\s*\([\w ,/&.]{1,20}\)\s*(?=:|$)/;
    const rest = trim(t.slice((one ?? m![1]!)[0].length).replace(by, ""));
    if (one && /^appendix\b/i.test(rest)) return { title: rest, what: "chapter" };
    if (!rest) return { title: t.replace(/\s*\([\w ,/&.]{1,20}\)$/, ""), no: n, what, only: true };
    // Whoever has forty lectures needs the number, and not the word forty times. An assignment is called by its name.
    return { title: counts(what) ? rest : t, no: n, what };
  }
  const n =
    /^(\d{1,3}(?:\.\d{1,3})*[a-z]?|[A-Z]\d{1,2}|[ivx]{1,5}(?=\.))(?:[.):\]·]+\s*|\s+[-–—·]\s+|\s+)(?=["'“‘(\p{L}])/iu.exec(
      t,
    );
  const rest = n ? t.slice(n[0].length) : "";
  // "6 modules" is no title, and "6. Modules" is one. "3D vision" has no number.
  if (
    n &&
    !/^\dd$/i.test(n[1]) &&
    (/^\w+[.:]/.test(n[0]) ||
      !/^(st|nd|rd|th|x|d|hours?|minutes?|mins?|points?|days?|weeks?|modules?|percent|to|and|or|ways|steps?)\b/i.test(
        rest,
      ))
  )
    return { title: trim(rest), no: no(n[1]) };
  const what =
    worded.find(([, l]) => l.test(t))?.[0] ??
    (/\b(tutorial|review|problem) session$/i.test(t) ? "tutorial" : undefined);
  return { title: t, ...(what && !counts(what) ? { what } : {}) };
}
/** What is counted through a course, and so shown by its number. The others are called "Lab 3: Traps". */
const counts = (w?: What) => !!w && /^(lecture|lesson|week|module|unit|chapter|video)$/.test(w);
const isWork = (w?: What) => w === "assignment" || w === "lab" || w === "project";
const letters = (s: string) => s.replace(/[^\p{L}\d]/gu, "").length;

/* ── What stands in a cell or an item ────────────────────────────────────── */

type Step = CourseStep & {
  /** The stage that the page itself names for it. */ in?: string;
  day?: number;
  monday?: number;
  /** The address that its title leads to. */ main?: string;
  /** What speaks for it being part of a course: a number, a date, material. */ proof: number;
};
type As = {
  near?: LinkKind;
  what?: What;
  /** How the page calls what is in it: "Discussion". */ word?: string;
  /** It holds things to hand in or to go to, one below the other. */ work?: boolean;
};
type Got = { steps: Step[]; stage?: string; day?: number; monday?: number };

/** "Videos [YouTube], [Panopto]": what the word before the links says that they are. */
const nearOf = ([front, next]: Bit[]) =>
  typeof front === "string" && typeof next === "object" && isBare(front) ? wordKind(front) : undefined;
const linesOf = (bits: Bit[]) => {
  const all: Bit[][] = [[]];
  for (const b of bits)
    if (typeof b === "string")
      b.split("\n").forEach((s, i) => {
        if (i) all.push([]);
        all[all.length - 1].push(s);
      });
    else all[all.length - 1].push({ ...b, text: b.text.replaceAll("\n", " ") });
  return all.map(tidy).filter((l) => l.length);
};
const firstOf = (bits: Bit[]) => trim(textOf(linesOf(bits)[0] ?? []));
/** "Suggested readings:", "Homework:": what the links behind it are. */
const label =
  /^\W*(?:(?:suggested|additional|required|optional|recommended|further|extra|lecture|main|background|class|in-class)\s+)?(slides?|notes?|videos?|recordings?|readings?|papers?|preparation|prep|textbooks?|chapters?|code|demos?|notebooks?|materials?|resources?|references?|homeworks?|hw|assignments?|projects?|labs?|due|flash talk|speakers?|guest|instructors?|location|time|handouts?|links?|background|supplement\w*|see also)\s*:\s*/i;
const labelKind: [LinkKind | "work" | "none", RegExp][] = [
  ["work", /^(homework|hw|assignment|project|lab)/i],
  ["none", /^(due|flash|speaker|guest|instructor|location|time)/i],
  ["reading", /^(reading|paper|prep|textbook|chapter|reference|background|supplement|see)/i],
];
/** A title that goes on in the link behind it: "Guest lecture by [somebody]". */
const goesOn = /(^|\s)(by|with|on|of|to|in|for|from|the|a|an|and|&|using|via|vs\.?)\s*$/i;
const length = /^(?:(\d+)\s?h)?\s?(?:(\d+)\s?m(?:in(?:utes)?)?)?$|^(?:(\d+):)?(\d+):(\d\d)$/;
/** What the address says that something to hand in is, where its title is only "Hog". */
const workAt = (url: string): [What, string] | undefined =>
  /\/proj(ects?)?\b/i.test(url)
    ? ["project", "Project"]
    : /\/labs?\b/i.test(url)
      ? ["lab", "Lab"]
      : /\/(hw|homeworks?|psets?)\b/i.test(url)
        ? ["assignment", "Homework"]
        : undefined;

/** Reads what stands in one place as steps: mostly one, with its links. */
function read(bits: Bit[], as: As = {}): Got {
  const steps: Step[] = [];
  let stage: string | undefined;
  let day: number | undefined;
  let monday: number | undefined;
  let seconds: number | undefined;
  let mode: LinkKind | "work" | "none" | undefined;
  let word = "";
  /** The number of a section, on a line of its own before its title: "4.10". */
  let ahead = "";
  /** After another day of the week a new title may come. */
  let fresh = true;
  const add = (l: Link, near = as.near ?? (as.work ? "assignment" : undefined)) => {
    if (steps.length) give(steps[steps.length - 1].links, l, near, seconds);
    seconds = undefined;
  };
  const begin = (raw: string, main?: Link, what?: What) => {
    const said = ahead ? { ...titled(raw), title: trim(raw), no: ahead } : titled(raw);
    // "Week 1: C" has a title.
    if (
      letters(said.title) < (said.no && said.what ? 1 : 2) ||
      nothing.test(trim(raw)) ||
      (main && chores.test(trim(raw)))
    )
      return false;
    const at = main && as.work && !said.what && !what ? workAt(main.url) : undefined;
    const is = said.what ?? what ?? at?.[0];
    // What is called only "Hog" or only "2. Lists" needs to be said what it is.
    const name = as.word && !said.what ? `${as.word}${said.no ? " " + said.no : ""}` : at?.[1];
    const s: Step = {
      title: name ? `${name}: ${said.title}` : said.title,
      ...(said.no ? { no: said.no } : {}),
      ...(is ? { what: is } : {}),
      ...(stage ? { in: stage } : {}),
      ...(day !== undefined ? { day, monday } : {}),
      links: [],
      proof: (said.no ? 1 : 0) + (is ? 1 : 0) + (day !== undefined ? 1 : 0),
    };
    steps.push(s);
    if (main) {
      const kind = isWork(is) ? "assignment" : as.near;
      give(s.links, { url: main.url, text: isBare(main.text) ? main.text : "" }, kind, seconds);
      seconds = undefined;
      if (s.links.length) s.main = addressOf(main.url);
      if (s.links.some((l) => !/^(page|code)$/.test(l.kind))) s.proof++;
    }
    fresh = false;
    return true;
  };
  /** Something to hand in that stands under "Homework:" and is called only "SQL". */
  const hand = (x: Link) => {
    if (/^question/i.test(x.text.trim())) return;
    if (isBare(x.text) && isWork(steps.at(-1)?.what)) return add(x);
    const name = word ? word[0].toUpperCase() + word.slice(1).toLowerCase().replace(/s$/, "") : "";
    begin(
      titled(x.text).what || !name ? x.text : isBare(x.text) ? name : `${name}: ${x.text}`,
      x,
      titled(word + " 1").what,
    );
  };
  for (let line of linesOf(bits)) {
    const links = () => linksOf(line);
    let front = typeof line[0] === "string" ? line[0] : "";
    if (!steps.length && line.length === 1 && /^\s*\d{1,3}(\.(\d{1,3}|x))+\s*$/.test(front)) {
      ahead = front.trim();
      continue;
    }
    const d = dated(front || (line.length === 1 ? textOf(line) : ""));
    if (d) {
      ({ day, monday } = d);
      fresh = true;
      line = tidy([d.rest, ...line.slice(1)]);
      front = d.rest;
      if (!line.length) continue;
    }
    const all = trim(textOf(line));
    const long = length.exec(all);
    if (weekday.test(all)) fresh = true;
    else if (all && long)
      seconds = [long[1] ?? long[3], long[2] ?? long[4], long[5]].reduce((n, x) => n * 60 + Number(x ?? 0), 0);
    if (!links().length && (!all || long || weekday.test(all))) continue;
    // "Week 1" stands above what comes, and "[Week 1] Scratch" is itself what one opens.
    const named = all.replace(/^\(([^()]*)\)?$/, "$1");
    if (group.test(named) && !links().length) {
      const said = titled(named);
      // Below a title it is only its number.
      if (!steps.length) stage ??= stageName(named);
      else if (said.only || /^\w+ \d+$/.test(named)) {
        steps[steps.length - 1].no ??= said.no ?? /\d+/.exec(named)?.[0];
        steps[steps.length - 1].proof++;
      }
      continue;
    }
    const l = label.exec(front);
    if (l || /^\W*[\w ]*\bdue\b[^:]*:/i.test(front)) {
      word = l?.[1] ?? "due";
      const now = labelKind.find(([, w]) => w.test(word))?.[0] ?? wordKind(word);
      const rest = linksOf(line);
      // Alone on its line it goes for all that follow.
      mode = tidy([l ? front.slice(l[0].length) : "", ...line.slice(1)]).length ? undefined : now;
      if (now === "work") rest.forEach(hand);
      else if (now !== "none") for (const x of rest) add(x, now);
      continue;
    }
    if (mode) {
      if (mode === "work") links().forEach(hand);
      else if (mode !== "none") for (const x of links()) add(x, mode);
      continue;
    }
    // Its title goes up to the first link that only says what it is.
    let title = "";
    let main: Link | undefined;
    let open = true;
    const more: Link[] = [];
    for (const b of line) {
      const empty = !title.trim() || titled(title).only || letters(titled(title).title) < 2 || /^[\W\d]*$/.test(title);
      if (typeof b === "string") {
        if (!open) continue;
        const cut = b.search(/[([|]\s*$/);
        title += cut < 0 ? b : b.slice(0, cut);
        if (cut >= 0 && title.trim()) open = false;
      } else if (open && empty && (!isBare(b.text) || (weak.test(b.text) && (/\d/.test(title) || line.length === 1)))) {
        if (main) more.push(b);
        else main = b;
        // "Homework 1A [Sorting]" is written with a colon.
        title =
          title.trim() && titled(title).only ? `${title.replace(/[\s:.]+$/, "")}: ${b.text}` : `${title} ${b.text}`;
        // What follows belongs to the title only where the link was no more than a number: "[Week 0] Scratch".
        if (!titled(b.text).only) open = false;
      } else if (open && !main && alone.test(title) && !isBare(b.text)) {
        main = b;
        title = titled(b.text).what ? b.text : `${trim(title)}: ${b.text}`;
        open = false;
      } else if (open && !isBare(b.text) && goesOn.test(title)) {
        // Whoever gives the lecture belongs to its title and is no material.
        if (!/\b(by|with)\s*$/i.test(title)) more.push(b);
        title += b.text;
      } else {
        open = false;
        more.push(b);
      }
    }
    const said = titled(title);
    const own = !!main || letters(said.title) > 2;
    const before = steps.at(-1);
    // Only the first line is a title. After it one is when it says so: "Assignment 1 out", "LEC 5: …".
    const starts =
      own &&
      (!before ||
        (fresh && letters(said.title) > 2) ||
        (as.work && !!main) ||
        (!!said.no && said.what === "lecture") ||
        (!!said.what && said.what !== before.what && (!!main || (!!said.no && said.what !== "chapter"))));
    if (starts && (main || !due.test(title) || /\bout\b/i.test(title))) {
      const taken = begin(title, main, as.what);
      if (!taken && !steps.length && !as.work) return { steps, stage, day, monday };
    } else if (main) add(main);
    for (const x of more) add(x);
  }
  return { steps, stage, day, monday };
}
const stageName = (text: string) => {
  const t = trim(text)
    .replace(/^wk\b\.?/i, "Week")
    .replace(/^([IVX]+|\d+|[A-Z]\d?)\.(?=\p{L})/u, "$1. ");
  const short = t.replace(/\s*\([^)]*\d[^)]*\)$/, "") || t;
  return short.replace(/^\p{Ll}/u, (c) => c.toUpperCase());
};

/* ── A table ─────────────────────────────────────────────────────────────── */

type Role = "week" | "date" | "no" | "what" | "title" | "links" | "work" | "none" | LinkKind;
/** What a column holds, by what stands above it. The first that fits is it. */
const roles: [Role, RegExp][] = [
  ["week", /^(week|wk|module|unit)s?\b(?!.*(topic|title))/i],
  ["date", /^(dates?|days?|when|time)\b/i],
  ["no", /^(#|no\.?|nr\.?|number|(lec(ture)?|ses(sion)?|class|lesson)\.?\s*(#|no\.?|number))$/i],
  ["what", /^(event|event type|type|kind|activity type)$/i],
  [
    "none",
    /^(instructors?|lecturers?|speakers?|staff|presenters?|who|tas?\b|location|room|status|points|weight|authors?|language)\b/i,
  ],
  ["video", /\b(videos?|recordings?|watch|screencasts?|youtube)\b/i],
  ["slides", /\bslides?\b/i],
  ["notes", /\bnotes?\b/i],
  [
    "title",
    /^(topics?|lectures?|titles?|subjects?|description|contents?|lessons?|sessions?|class|theme|agenda)\b(?!.*\b(materials?|links?)\b)/i,
  ],
  [
    "work",
    /\b(homeworks?|hw|assignments?|labs?|projects?|problems?( sets?)?|psets?|exercises?|coursework|deadlines?|due|events?|discussions?|sections?|recitations?|tutorials?|logistics)\b/i,
  ],
  ["links", /\b(materials?|resources?|links?|handouts?)\b/i],
  [
    "reading",
    /\b(readings?|textbooks?|books?|chapters?|papers?|text|preparation|references?|background|pre-?class)\b/i,
  ],
];
const roleOf = (bits: Bit[]) => {
  const text = textOf(bits).trim();
  if (!text || text.length > 40) return;
  return roles.find(([, r]) => r.test(text.split("\n")[0].trim()))?.[0] ?? roles.find(([, r]) => r.test(text))?.[0];
};
type Row = { cells: Cell[]; head?: true };
const filled = (r: Row) => r.cells.filter((c) => c.bits.length);

/** What the columns hold, by what is in them. */
function guess(rows: Row[]): Role[] {
  const width = Math.max(...rows.map((r) => r.cells.length));
  const share = (i: number, what: (first: string, c: Cell) => boolean) => {
    const own = rows.map((r) => r.cells[i]).filter((c) => c && !c.again && c.bits.length);
    return own.length < 2 ? 0 : own.filter((c) => what(firstOf(c.bits), c)).length / own.length;
  };
  const found = Array.from({ length: width }, (_, i): Role => {
    if (share(i, (t, c) => !!dated(t) || !!dated(textOf(c.bits).replaceAll("\n", " "))) > 0.6) return "date";
    if (share(i, (t) => /^(week\s*)?\d{1,2}$/i.test(t) || group.test(t)) > 0.6)
      return rows.some((r) => r.cells[i]?.again) || share(i, (t) => group.test(t)) > 0.6 ? "week" : "no";
    if (
      share(i, (t) => /^(no )?(lab|hw|homework|project|assignment|pset|discussion|section|recitation)\b/i.test(t)) > 0.4
    )
      return "work";
    return share(i, (t) => /^(ch(ap(ter)?s?)?\.?\s*\d|§|read)/i.test(t)) > 0.4 ? "reading" : "links";
  });
  // The title is the first of the others that says something in most of its rows. Behind it, what has titles of its own is work.
  const at = found.findIndex((r, i) => r === "links" && share(i, (t) => /\p{L}{3}/u.test(t) && !isBare(t)) > 0.5);
  if (at < 0) return found;
  found[at] = "title";
  const titles = (i: number) =>
    share(i, (t, c) => !isBare(t) && (nearOf(linesOf(c.bits)[0]) ?? "assignment") === "assignment") > 0.5 &&
    share(i, (_, c) => linksOf(c.bits).length > 1) > 0.3;
  return found.map((r, i) => (r === "links" && i > at && titles(i) ? "work" : r));
}

type Plan = { steps: Step[]; /** How much it looks like the plan of a course: from 3 on it does. */ plan: number };
const none: Plan = { steps: [], plan: 0 };
function table(rows: Row[]): Plan {
  const days = rows.slice(0, 2).findIndex((r) => r.cells.filter((c) => weekday.test(textOf(c.bits))).length > 2);
  if (days >= 0) return calendar(rows.slice(days + 1));
  const top = rows.findIndex(
    (r, i) => i < 3 && r.cells.filter((c) => roleOf(c.bits)).length > 1 && !r.cells.some((c) => dated(textOf(c.bits))),
  );
  const book = top < 0 && parted(rows);
  if (book) return book;
  const body = rows.slice(top + 1).filter((r) => !r.head || filled(r).length < 3);
  if (body.length < 3) return none;
  const found = guess(body.filter((r) => filled(r).length > 1));
  let is = found;
  let are: What | undefined;
  if (top >= 0) {
    // One heading over three columns: all of them hold a part of it. Where there is none it is found out.
    let over: { role: Role; left: number } | undefined;
    is = rows[top].cells.map((c, i): Role => {
      const role = c.bits.length ? (roleOf(c.bits) ?? "links") : (found[i] ?? "links");
      if (c.wide) over = { role, left: c.wide };
      if (over && over.left-- > 0) return over.role;
      return role === "week" && found[i] === "date" ? "date" : role;
    });
    // "Assignment | Released | Due": the first column says what the rows are, and how each is called.
    const column = body.flatMap((r) => (r.cells[0]?.bits.length && !r.cells[0].again ? [r.cells[0].bits] : []));
    const plain = column.filter((b) => !linksOf(b).length && !isBare(firstOf(b))).length > column.length * 0.7;
    if (is[0] === "work" && column.length > body.length * 0.7) {
      are = titled(textOf(rows[top].cells[0].bits).replace(/s$/, "") + " 1").what;
      if (are && !is.includes("title")) is[0] = "title";
      else if (are && plain) is[0] = "what";
      else are = undefined;
    }
    if (!is.includes("title")) {
      const at = found.findIndex((r, i) => r === "title" && is[i] !== "date");
      if (at >= 0) is[at] = "title";
    }
  }
  if (!is.includes("title")) return none;
  // "No lab" in some of its rows says what stands in the others.
  const named = is.map((r, i): As => {
    if (r !== "work") return {};
    const names = [
      ...(top >= 0 ? [textOf(rows[top].cells[i]?.bits ?? [])] : []),
      ...body.map((x) => textOf(x.cells[i]?.bits ?? []).trim()).flatMap((t) => /^no (\w+)$/i.exec(t)?.[1] ?? []),
    ].filter((n) => /^\w+$/.test(n.trim()) && titled(n + " 1").what);
    const all = new Set(names.map((n) => titled(n + " 1").what));
    if (all.size !== 1) return { work: true };
    const word = names[0].trim().replace(/s$/, "");
    return { work: true, what: [...all][0], word: word[0].toUpperCase() + word.slice(1).toLowerCase() };
  });
  const steps: Step[] = [];
  let stage: string | undefined;
  let last: Step | undefined;
  for (const row of body) {
    const { cells } = row;
    const [only, ...others] = filled(row);
    // One cell over the whole width is a heading.
    if (!others.length && !only.again && (only.wide ?? 1) > cells.length / 2 && !linksOf(only.bits).length) {
      const t = trim(textOf(only.bits));
      if (t.length < 90 && !nothing.test(t) && !exam.test(t)) stage = stageName(t);
      continue;
    }
    let no: string | undefined;
    let kind = "";
    const dates: string[] = [];
    is.forEach((r, i) => {
      const c = cells[i];
      if (!c?.bits.length) return;
      const text = textOf(c.bits).trim();
      if (r === "week") {
        const t = firstOf(c.bits);
        stage = /^\d+(\.\d+)?$/.test(t) ? `Week ${t}` : stageName(t);
      } else if (r === "date") {
        for (const l of text.split("\n"))
          if (group.test(l.trim())) stage = stageName(l);
          else dates.push(l);
      } else if (r === "no") no = /^\D{0,8}(\d{1,3}[a-z]?)\b/i.exec(text)?.[1];
      else if (r === "what") kind = text.split("\n")[0];
    });
    const d = dated(dates.join(" "));
    const put = (s: Step) => {
      if (stage) s.in ??= stage;
      if (d && s.day === undefined) Object.assign(s, { day: d.day, monday: d.monday });
      steps.push(s);
    };
    // "A1 due", "Midterm": such a row holds at most what is to be handed in.
    const late = due.test(kind) || nothing.test(kind) || exam.test(kind);
    let mine: Step | undefined;
    const own: Step[] = [];
    is.forEach((r, i) => {
      const c = cells[i];
      if (r !== "title" || !c?.bits.length) return;
      if (c.again) return void (mine ??= last);
      const got = read(c.bits).steps;
      if (late) return void own.push(...got.filter((s) => isWork(s.what) && s.links.length));
      const [first, ...more] = got;
      own.push(...more);
      if (!first || mine || (exam.test(first.title) && !first.links.some((l) => /\.pdf$/i.test(l.url)))) return;
      // What a row is called in its own column goes before what its title seems to be.
      const said = kind ? titled(/\d/.test(kind) ? kind : kind + " 1") : undefined;
      if (are || said?.what) first.what = are ?? said!.what;
      if (/\d/.test(kind) ? said?.no : no) first.no ??= /\d/.test(kind) ? said?.no : no;
      if (are && kind && isWork(are) && !first.title.includes(kind)) first.title = `${kind}: ${first.title}`;
      mine = first;
      // Of work that nobody else can open, only the lecture remains.
      if (!are || !isWork(are)) put(first);
    });
    is.forEach((r, i) => {
      const c = cells[i];
      if (!c?.bits.length || c.again || /^(title|week|date|no|what|none)$/.test(r)) return;
      if (r === "work" || late) {
        const got = read(c.bits, late ? { work: true } : named[i]).steps;
        // Without a link it is worth a line only when it has just come out: its text is somewhere, and one knows that it is there.
        return void own.push(
          ...got.filter((s) =>
            s.links.length ? s.what || r === "work" : s.no && isWork(s.what) && /\bout\b/i.test(textOf(c.bits)),
          ),
        );
      }
      if (!mine) return;
      const near =
        r === "links" ? (/^\W*(\w+ )?(reading|paper)/i.test(textOf(c.bits)) ? "reading" : undefined) : (r as LinkKind);
      // Every link in it belongs to the lecture, but what is to be handed in stands for itself.
      for (const line of linesOf(c.bits)) {
        const w = titled(textOf(line));
        if (r === "links" && isWork(w.what) && w.no && linksOf(line).length)
          own.push(...read(line, { work: true }).steps);
        else for (const l of linksOf(line)) give(mine.links, l, nearOf(line) ?? near);
      }
    });
    if (mine && are && isWork(are) && mine.links.length) put(mine);
    own.forEach(put);
    last = mine ?? last;
  }
  const has = (...r: Role[]) => r.filter((x) => is.includes(x)).length;
  const plan =
    1 +
    Math.min(1, has("week", "date", "no")) +
    Math.min(2, has("slides", "video", "notes", "reading", "work", "links"));
  return { steps, plan: top >= 0 ? plan + 1 : plan };
}

/** The days of the week beside each other, and in every cell what there is on that day. */
function calendar(rows: Row[]): Plan {
  const steps: Step[] = [];
  for (const c of rows.flatMap((r) => r.cells))
    if (!c.again) {
      const { steps: got, day, monday } = read(c.bits);
      for (const s of got)
        if (!exam.test(s.title) && (s.what || s.links.length)) steps.push({ ...s, day: day ?? s.day, monday });
    }
  return { steps, plan: 5 };
}

/** The parts of a book beside each other, with the chapters below: every column is a stage. */
function parted(rows: Row[]): Plan | undefined {
  const [head, ...body] = rows;
  const names = head.cells.map((c) => (linksOf(c.bits).length ? "" : trim(textOf(c.bits))));
  const cells = body.flatMap(filled);
  const chapters = cells.filter((c) => {
    const [first, ...more] = linksOf(c.bits);
    return first && more.length < 3 && textOf(c.bits).length < 90 && !(isBare(first.text) && !weak.test(first.text));
  });
  if (names.filter(Boolean).length < 3 || names.some((n) => n.length > 60) || body.length < 3) return;
  if (chapters.length < cells.length * 0.8 || chapters.length < 6) return;
  const steps: Step[] = [];
  names.forEach((_, i) => {
    let name = names.slice(0, i + 1).findLast(Boolean);
    for (const r of body) {
      const bits = r.cells[i]?.bits ?? [];
      // A name between the chapters begins another part.
      if (bits.length && !linksOf(bits).length) name = stageName(textOf(bits));
      else for (const s of read(bits).steps) steps.push({ ...s, what: "chapter", in: name });
    }
  });
  return { steps, plan: 4 };
}

/* ── Lists and headings ──────────────────────────────────────────────────── */

type Item = { bits: Bit[]; deep: number; /** It is no item, only a line of text. */ loose?: true; kids: Item[] };
type Part = { title: string; bits: Bit[]; size: number; items: Item[]; parts: Part[] };
/** What a page says about a course, and no lecture is in. */
const about =
  /^((additional|other|more|useful|related|external) )?(resources|links|pages)$|\b(staff|instructors?|teaching (team|assistants?)|teachers?|TAs?|people|office hours|logistics|polic(y|ies)|grading|grades|prerequisites?|pre-?reqs|faqs?|frequently asked|questions|contact|acknowledge?ments?|translations?|announcements?|news|(previous|past|other|earlier) (offerings|versions|iterations|courses|semesters)|related courses|honou?r code|accommodations?|sponsors?|partners?|reviews?|testimonials?|explore more|social|community|departments?|skills|license|on this page|download|support|participants)\b/i;

/** The page as parts under their headings. "Module 1: …" on a line of its own is a heading too, however it is written. */
function parts(lines: Line[]): Part {
  const top: Part = { title: "", bits: [], size: 0, items: [], parts: [] };
  const path = [top];
  const under: Item[] = [];
  const head = (bits: Bit[], size: number) => {
    while (path[path.length - 1].size >= size) path.pop();
    const p: Part = { title: trim(textOf(bits)), bits, size, items: [], parts: [] };
    under.length = 0;
    // "Hashing", and right below it in smaller letters "Lecture 3": both are one heading.
    const over = path[path.length - 1];
    if (
      titled(p.title).only &&
      size < 7 &&
      over.title &&
      !over.items.length &&
      !over.parts.length &&
      !titled(over.title).no
    ) {
      over.bits = [`${p.title}: `, ...over.bits];
      over.title = `${p.title}: ${over.title}`;
      return;
    }
    over.parts.push(p);
    path.push(p);
  };
  for (const l of lines) {
    if (l.as === "row") {
      under.length = 0;
      continue;
    }
    if (l.as === "head") {
      head(l.bits, l.size);
      continue;
    }
    const [first] = linesOf(l.bits);
    if (!first) continue;
    const text = trim(textOf(first));
    const deep = l.as === "item" ? l.deep : 1;
    const named = group.test(text) || (l.as === "text" && l.nav && /^\d{1,2}\.\s+\S/.test(text));
    if (deep === 1 && named && text.length < 90 && !linksOf(l.bits).some((x) => x.text)) {
      head(first, 7);
      continue;
    }
    // Nothing but links beside each other: each is one of its own.
    const links = linksOf(l.bits);
    const apart =
      links.length > 1 &&
      links.every((x) => !isBare(x.text)) &&
      !letters(textOf(l.bits.filter((b) => typeof b === "string")));
    for (const bits of apart ? links.map((x) => [x]) : [l.bits]) {
      const item: Item = { bits, deep, kids: [], ...(l.as === "text" ? { loose: true } : {}) };
      while (under.length && under[under.length - 1].deep >= deep) under.pop();
      if (under.length) under[under.length - 1].kids.push(item);
      else path[path.length - 1].items.push(item);
      under.push(item);
    }
  }
  return top;
}

/** The steps under a heading and the headings in it. */
function fromParts(p: Part, page: string, inside?: string): Step[] {
  if (p.title.length < 90 && about.test(p.title)) {
    // Not every page closes such a part before its lessons begin.
    const steps = fromParts({ ...p, title: "" }, page, inside).filter((s) => s.no || lesson.test(s.main ?? ""));
    return steps.length > 2 ? steps : [];
  }
  const all = p.items.flatMap((i) => [i, ...i.kids]).filter((i) => linksOf(i.bits).length);
  const said = titled(p.title);
  // "Lecture 3: Hashing" as a heading, or only "Hashing", with its slides and its video below.
  const told =
    p.size > 1 &&
    p.title.length < 90 &&
    all.some((i) =>
      linksOf(i.bits).some((l) => isBare(l.text) && /^(video|slides)$/.test(kindOf(l.url, l.text) ?? "")),
    );
  if (
    p.bits.length &&
    !p.parts.length &&
    !group.test(trim(p.title)) &&
    (said.what || told || (said.no && linksOf(p.bits).length))
  ) {
    const [step] = read(p.bits).steps;
    if (step && !exam.test(step.title) && all.filter((i) => !isBare(linksOf(i.bits)[0].text)).length < 4) {
      const [work, own] = [true, false].map((w) => p.items.filter((i) => isWork(titled(firstOf(i.bits)).what) === w));
      for (const l of own.flatMap((i) => [i, ...i.kids]).flatMap((i) => linksOf(i.bits))) give(step.links, l);
      if (step.links.length) step.proof++;
      const mine = step.links.length || step.what === "lecture" ? [step] : [];
      return [...mine, ...fromItems(work, {}, page)].map((s) => ({ ...s, in: inside }));
    }
  }
  const name = p.title && p.title.length < 90 ? stageName(p.title) : inside;
  const near = wordKind(p.title);
  // "Lecture notes", "Homework": what is below such a heading is one.
  const what =
    near &&
    (labels.find(([, l]) => new RegExp(`^(${l})\\b`, "i").test(p.title))?.[0] ??
      (near === "assignment" ? near : undefined));
  const as: As = { near, ...(what ? { what } : {}) };
  return [
    ...fromItems(p.items, as, page).map((s) => ({ ...s, in: s.in ?? name })),
    ...p.parts.flatMap((k) => fromParts(k, page, name)),
  ];
}
/** The steps in a list. An item with a list in it is a step with its links, or a stage with its steps. */
function fromItems(items: Item[], as: As, page: string): Step[] {
  const steps: Step[] = [];
  let stage: string | undefined;
  for (const i of items) {
    const links = linksOf(i.bits);
    // In running text only what begins with a link, or with a number and a link, can be a step.
    if (i.loose) {
      const text = textOf(i.bits);
      if (!links[0]) continue;
      const front = text.slice(0, text.indexOf(links[0].text));
      const named = !/\p{L}/u.test(front) || titled(front).only;
      // Or a title with its slides and its video: "TCP [slides] [notes]".
      const told =
        front.length < 90 && links.every((l) => isBare(l.text) && wordKind(l.text)) && /[\])\s]*$/.test(text);
      if (named ? links[0].text.length * 2 < text.split("\n")[0].length : !told) continue;
    }
    const got = read(i.bits, as);
    stage = got.stage ?? stage;
    const [first] = got.steps;
    // "Suggested reading: …" belongs to the lecture above it.
    if (!first && links.length && label.test(textOf(i.bits)) && steps.length) {
      const near = wordKind(textOf(i.bits).split(":")[0]);
      for (const l of links) give(steps[steps.length - 1].links, l, near);
      continue;
    }
    // The sections of a chapter that are only places on its page are no steps of their own, but they tell that it is one.
    // They are read once: twice at each level would be a million times in a list twenty levels deep.
    const below = fromItems(i.kids, as, page).filter((k) => k.links.length);
    const here = (k: Step) => !!first?.main && k.main === first.main;
    const [places, kids] = [below.filter(here), below.filter((k) => !here(k))];
    if (first && places.length) {
      first.proof++;
      if (first.no) first.what ??= "chapter";
    }
    if (!first && got.day !== undefined) {
      // A day, and below it what there is on it.
      steps.push(
        ...kids.map((k) => ({ ...k, day: k.day ?? got.day, monday: k.monday ?? got.monday, proof: k.proof + 1 })),
      );
      continue;
    }
    // "Lecture 1" with a list of papers is one step, and "Part 1" with its lessons is a stage.
    const whole = !!first?.no && !!first.what && first.what !== "chapter" && !group.test(firstOf(i.bits));
    if (kids.length > 1 && !whole) {
      const name = stageName(firstOf(i.bits));
      if (!about.test(name)) steps.push(...kids.map((k) => ({ ...k, in: k.in ?? name })));
      continue;
    }
    if (first)
      for (const l of i.kids.flatMap((k) => linksOf(k.bits))) give(first.links, l, whole ? "reading" : undefined);
    for (const s of got.steps) {
      if (!s.links.length || exam.test(s.title) || s.main === addressOf(page)) continue;
      // A page in the folder of this one says a little for it.
      if (s.main?.startsWith(folder(page) + "/") || lesson.test(s.main ?? "")) s.proof += 0.5;
      steps.push(stage ? { ...s, in: stage } : s);
    }
  }
  return steps;
}
/** An address that says that it leads to a lesson. */
const lesson = /\/(lessons?|lectures?|lec|chapters?)\b/i;
const folder = (url: string) =>
  addressOf(url)
    .replace(/(\/\/.*\/)[^/]*\.\w+$/, "$1")
    .replace(/\/$/, "");

/** Weeks or modules that have a title and nothing to open: the page of a course that one takes elsewhere. */
function bareUnits(p: Part, small: boolean): Step[] {
  const said = group.test(p.title) && (small || p.size < 7) ? titled(p.title) : undefined;
  const own: Step[] = said?.no && !said.only && counts(said.what) ? [{ ...said, links: [], proof: 1 }] : [];
  return [...own, ...p.parts.flatMap((k) => bareUnits(k, small))];
}

/* ── The whole page ──────────────────────────────────────────────────────── */

/** Chapters with sections: "4 Ownership" is the stage of "4.1 What is ownership". */
function nest(steps: Step[]): Step[] {
  const over = (s: Step) => /^(\w+)\.\d+$/.exec(s.no ?? "")?.[1];
  const sub = steps.filter(over);
  if (sub.length < 4 || sub.length < steps.length * 0.4) return steps;
  const names = new Map(steps.filter((s) => s.no && !s.no.includes(".")).map((s) => [s.no, s]));
  const used = new Set(sub.map((s) => names.get(over(s))));
  return steps.flatMap((s) => {
    const at = names.get(over(s));
    if (used.has(s)) return [];
    return at ? { ...s, what: "chapter", in: `${at.no}. ${at.title}` } : { ...s, what: "chapter" };
  });
}

/** The same step found twice becomes one, with the links of both and the better title. */
function join(steps: Step[]): Step[] {
  const all: Step[] = [];
  const at = new Map<string, Step>();
  for (const s of steps) {
    const names = [s.main, s.no && isWork(s.what) ? `${s.what} ${s.no}` : ""].filter((n) => !!n) as string[];
    const same = names.map((n) => at.get(n)).find((x) => x && (x.no === s.no || !x.no || !s.no || x.main === s.main));
    for (const n of names) if (!at.has(n)) at.set(n, same ?? s);
    if (!same) {
      all.push(s);
      continue;
    }
    if (same.title.length < s.title.length && s.title.startsWith(same.title)) same.title = s.title;
    same.no ??= s.no;
    same.what ??= s.what;
    for (const l of s.links) if (!same.links.some((x) => addressOf(x.url) === addressOf(l.url))) same.links.push(l);
  }
  return all;
}

/** "Overview (Percy)", "GPUs [Tatsu]": who it is by, where that stands behind several titles. */
function unnamed(steps: Step[]) {
  const by = /\s*[([](\p{Lu}[\p{L}.'-]+(?:\s\p{Lu}[\p{L}.'-]+){0,2})[)\]]$/u;
  const name = (s: Step) => by.exec(s.title)?.[1] ?? "";
  const times = Map.groupBy(steps, name);
  for (const s of steps)
    if (name(s) && times.get(name(s))!.length > 1 && !/^(Part|Optional|Cont|Review|Guest|Bonus)/i.test(name(s)))
      s.title = s.title.replace(by, "");
}

/** Two schedules below each other, the lectures and the recitations: they become one, by their days. */
function woven(free: Step[]): Step[] {
  const since = (a: number, b: number) => ((b - a + 366 + 183) % 366) - 183;
  const runs: Step[][] = [[]];
  let last: number | undefined;
  for (const s of free) {
    if (last !== undefined && s.day !== undefined && since(last, s.day) < -14) runs.push([]);
    last = s.day ?? last;
    runs.at(-1)!.push(s);
  }
  if (runs.length < 2 || runs.length > 3 || runs.some((r) => r.length < 5)) return free;
  const first = (r: Step[]) => r.find((s) => s.day !== undefined)!.day!;
  const all = runs.flatMap((r) => {
    let at = since(first(runs[0]), first(r));
    return r.map((s) => {
      if (s.day !== undefined) at = Math.max(at, since(first(runs[0]), first(r)) + ((s.day - first(r) + 366) % 366));
      return { s, at };
    });
  });
  return all.sort((a, b) => a.at - b.at).map((x) => x.s);
}

/** The stages that the page names, or else the weeks of its days, or else one. */
function staged(steps: Step[]): CourseStage[] {
  const free = woven(steps.filter((s) => !s.in));
  let i = 0;
  steps = steps.map((s) => (s.in ? s : free[i++]));
  const days = free.filter((s) => s.day !== undefined);
  if (free.length > steps.length / 2 && days.length > free.length * 0.6 && days.length > 5) {
    // From the Monday before the first day. A year may end between two of them.
    const from = days.slice(0, 3).find((s) => s.monday !== undefined)?.monday ?? days[0].day!;
    let week = 1;
    for (const s of free) {
      if (s.day !== undefined) week = Math.max(week, Math.floor(((s.day - from + 366) % 366) / 7) + 1);
      s.in = `Week ${week}`;
    }
    // One meeting a week makes stages of one step each, which are none.
    if (free.length < new Set(free.map((s) => s.in)).size * 1.5) for (const s of free) s.in = undefined;
  }
  const groups = [...Map.groupBy(steps, (s) => s.in ?? "")];
  return groups.map(([title, own]) => ({
    title:
      groups.length > 1 && title ? title : groups.length > 1 ? "To begin with" : plural(mostly(own) ?? "step", true),
    steps: own.map(({ title, no, what, links }) => ({
      // "Problem Set 3 Questions": the paper itself, and not something about it.
      title: title.replace(/(?<=\d)\s+(questions|notes|handouts?|\(?pdf\)?)$/i, ""),
      ...(no && (counts(what) || !what) && !titled(title).only ? { no } : {}),
      ...(what ? { what } : {}),
      // "Project 01" says nothing more under "Project 1: Boolean logic".
      links: inOrder(
        links.map((l) => (titled(l.title).only ? { ...l, title: "" } : l)),
        what,
      ),
    })),
  }));
}
/** A title without what differs from page to page: signs, blanks, large letters. */
export const plain = (s: string) =>
  s
    .toLowerCase()
    .replace(/[^\p{L}\d]+/gu, " ")
    .trim();
/** What names a step that has no address yet, among those that were left out. */
export const tokenOf = (title: string) => "~" + plain(title);
/** The links of a step as one takes them. Of something to hand in, that comes first. */
export function inOrder<L extends { kind: LinkKind; url?: string }>(links: L[], what?: What): L[] {
  const at = (l: L) =>
    isWork(what) && l.kind === "assignment" ? -1 : kinds.indexOf(l.kind) + (locked.test(l.url ?? "") ? 0.5 : 0);
  return links.toSorted((a, b) => at(a) - at(b));
}
/** What most of them are. */
const mostly = (steps: CourseStep[]) =>
  [...Map.groupBy(steps, (s) => s.what)].sort((a, b) => b[1].length - a[1].length)[0]?.[0];
const plural = (w: string, large = false) => (large ? w[0].toUpperCase() + w.slice(1) : w) + "s";

/** Words by which a page says that it is a course, a book or a tutorial. */
const said =
  /\b(courses?|lectures?|syllabus|schedule|lessons?|curriculum|semester|(spring|fall|autumn|winter|summer) (quarter |semester |term )?20\d\d|20\d\d (spring|fall|autumn|winter|summer)|table of contents|textbook|bootcamp|handbook|tutorial|introduction to)\b/i;
/** "CS336", "15-445", "6.1810". */
export const code = /\b((?!ISO|HTTP)[A-Z]{2,5}[ -]?(?!19\d\d|20\d\d)\d{2,3}\w?|\d{1,2}[.-](\d{3,4}|S\d{2,3}))\b/;
const teaches = { test: (t: string) => said.test(t) || code.test(t) };
const section =
  /^(home|index|main|welcome|schedule|syllabus|calendar|overview|(schedule|syllabus|calendar) (and|&) \w+|lectures?|(lecture|course|class) (overview|videos|notes|slides|schedule|syllabus|materials?|outline|info\w*)|lectures? and .*|assignments?|materials?|resources|projects?|contents?|table of contents|introduction|readings?|modules|curriculum)$/i;
/** What the course is called: its own heading, or the title of the page without the name of the site and of this page in it. */
function nameOf(o: Outline) {
  const clean = (t: string) =>
    trim(
      t
        .replace(/\s*::\s*/g, ": ")
        .replace(/\s*\b(last )?updated\b.*$/i, "")
        .replace(/:\s*(schedule|syllabus|calendar|lectures?)$/i, "")
        .replace(/^welcome to (?:the )?(.{8,}?)!?$/i, "$1"),
    );
  const good = (t: string) => t.length > 3 && t.length < 100 && !section.test(t) && !nothing.test(t);
  const pieces = o.title
    .split(/\s+[|·»•]\s+|\s+[–—-]\s+(?=[A-Z])/)
    .map(clean)
    .filter(good);
  const main = o.lines.filter((l) => !l.nav);
  const heads = main
    .flatMap((l) => (l.as === "head" && l.size < 3 ? clean(textOf(l.bits)) : []))
    .slice(0, 3)
    .filter(good);
  const texts = main
    .filter((l) => l.as === "text")
    .slice(0, 5)
    .map((l) => clean(textOf(l.bits)))
    .filter((t) => good(t) && t.length < 60);
  const name =
    heads.find((h) => teaches.test(h) || pieces.some((p) => p.includes(h) || h.includes(p))) ??
    pieces.find((p) => teaches.test(p)) ??
    pieces[0] ??
    heads[0] ??
    texts.find((t) => teaches.test(t)) ??
    (trim(o.title) || URL.parse(o.url)?.hostname || o.url);
  // "6.1810 / Fall 2022" is said better by the link to its front: "6.1810: Operating System Engineering".
  const short =
    /^(?:this is )?([A-Z]{2,5}[ -]?\d{2,4}\w?|\d{1,2}\.\w{3,5})(?=\W+(spring|fall|autumn|winter|summer|20\d\d)|$)/i.exec(
      name,
    )?.[1];
  const full =
    short &&
    o.lines
      .slice(0, 20)
      .map((l) => (l.as === "row" ? "" : trim(textOf(l.bits))))
      .find((t) => (t.startsWith(short + ":") || t.startsWith(short + "’s ")) && t.length < 90);
  return full || name;
}

/** The rows of each table. Where every week has one of its own, below its name, they are one, and the names are rows in it. */
function tables(lines: Line[]): Row[][] {
  const all: { of: number; name?: Bit[]; rows: Row[] }[] = [];
  let name: Bit[] | undefined;
  for (const l of lines) {
    if (l.as === "head") name = l.bits;
    if (l.as !== "row") continue;
    if (all.at(-1)?.of !== l.table) all.push({ of: l.table, name, rows: [] });
    all.at(-1)!.rows.push(l);
    name = undefined;
  }
  const weeks = all.filter((t) => t.name && group.test(trim(textOf(t.name))));
  const wide = new Set(weeks.map((t) => Math.max(...t.rows.map((r) => r.cells.length))));
  if (weeks.length < 3 || wide.size > 1) return all.map((t) => t.rows);
  const one = [
    ...weeks[0].rows.filter((r) => r.head).slice(0, 1),
    ...weeks.flatMap((t) => [{ cells: [{ bits: t.name!, wide: 2 }] }, ...t.rows.filter((r) => !r.head)]),
  ];
  return [one, ...all.filter((t) => !weeks.includes(t)).map((t) => t.rows)];
}

function stepsOf(lines: Line[], page: string): Plan {
  const plans = tables(lines)
    .map(table)
    .filter((t) => t.steps.length > 2);
  const good = plans.filter((t) => t.plan > 2 || t.steps.filter((s) => s.proof > 0.9).length > t.steps.length / 2);
  const planned = good.flatMap((t) => t.steps);
  const listed = nest(fromParts(parts(lines), page));
  // A stage out of a list stays when enough in it speaks for a course. Beside a plan it must say outright what it is.
  const kept = [...Map.groupBy(listed, (s) => s.in)].flatMap(([name, own]) => {
    const share = (what: (s: Step) => boolean) => own.filter(what).length / own.length;
    if (planned.length > 5) {
      if (share((s) => !!s.no && !!s.what) < 0.6) return [];
      for (const s of own) s.in ??= plural(s.what!, true);
      return own;
    }
    const stage = group.test(name ?? "") || /^\d+\. /.test(name ?? "");
    if (stage || share((s) => s.proof >= 1) > 0.5 || (own.length > 2 && share((s) => s.proof > 0) > 0.7)) return own;
    // The weeks can stand in the middle of a long menu.
    const told = own.filter((s) => s.no && counts(s.what));
    return told.length > 5 && told.every((s) => s.what === told[0].what) ? told : [];
  });
  // Some pages set a list in two columns, and the numbers say how it goes on.
  for (const own of Map.groupBy(kept, (s) => s.in).values())
    if (own.length > 2 && own.every((s) => /^\d+$/.test(s.no ?? "") && s.what === own[0].what)) {
      const at = own.map((s) => kept.indexOf(s));
      own.toSorted((a, b) => Number(a.no) - Number(b.no)).forEach((s, i) => (kept[at[i]] = s));
    }
  return { steps: [...planned, ...kept], plan: Math.max(0, ...good.map((t) => t.plan)) };
}

/** The course in a page, and in others that belong to it: its schedule on one, the videos on the next. */
export function courseOf(page: Outline, more: Outline[] = []): Course {
  const [o, ...others] = [page, ...more].map(outward);
  const main = o.lines.filter((l) => !l.nav);
  let { steps, plan } = stepsOf(main, o.url);
  // A schedule may say of the last weeks only what comes then. One without any material is none.
  const useful = (all: Step[]) =>
    all.filter((s) => s.links.length).length < all.length * 0.2 ? all.filter((s) => s.links.length) : all;
  steps = useful(join(steps));
  let sure = sureOf(o, steps, plan);
  if (sure < SURE && !others.length) {
    // The contents of a book mostly stand at its side.
    const menu = join(
      stepsOf(
        o.lines.filter((l) => l.nav),
        o.url,
      ).steps,
    ).filter((s) => s.links.some((l) => s.no || l.kind === "page" || l.kind === "video"));
    const of = menu.filter((s) => s.no).length > menu.length * 0.4 ? sureOf(o, menu, 0) : 0;
    if (of > sure) [steps, sure, plan] = [menu, of, 0];
  }
  for (const x of others)
    steps = beside(
      steps,
      stepsOf(
        x.lines.filter((l) => !l.nav),
        x.url,
      ).steps,
      x,
    );
  if (others.length) sure = Math.max(sure, sureOf(o, steps, plan));
  if (steps.length < 3) {
    const units =
      [main, o.lines.filter((l) => l.nav)].map((l) => bareUnits(parts(l), l !== main)).find((l) => l.length > 2) ?? [];
    if (units.length > 2) [steps, sure] = [units, 0.5];
  }
  unnamed(steps);
  const video = steps.filter((s) => s.links.some((l) => l.kind === "video")).length > steps.length * 0.7;
  const at = (name: RegExp) => steps.filter((s) => name.test(s.main ?? "")).length > steps.length / 2;
  const usual: What | undefined =
    plan > 2 || at(/\/lec(ture)?s?\b/i)
      ? "lecture"
      : (mostly(steps.filter((s) => s.what && !isWork(s.what))) ??
        (at(/\/lessons?\b/i)
          ? "lesson"
          : video
            ? "video"
            : isBook(o)
              ? "chapter"
              : steps.some((s) => s.day !== undefined)
                ? "lecture"
                : undefined));
  for (const s of steps) s.what ??= usual;
  // A lecture without material is one that comes. A tutorial without any is over.
  steps = steps.filter((s) => s.links.length || s.what !== "tutorial");
  return { url: o.url, title: nameOf(o), sure, stages: staged(steps) };
}
/** A link to a place on the page itself is only its words. */
function outward(o: Outline): Outline {
  const own = addressOf(o.url);
  const plain = (bits: Bit[]) =>
    bits.some((b) => typeof b !== "string" && addressOf(b.url) === own)
      ? tidy(bits.map((b) => (typeof b !== "string" && addressOf(b.url) === own ? b.text : b)))
      : bits;
  const lines = o.lines.map((l) =>
    l.as === "row"
      ? { ...l, cells: l.cells.map((c) => ({ ...c, bits: plain(c.bits) })) }
      : { ...l, bits: plain(l.bits) },
  );
  return { ...o, lines };
}
const isBook = (o: Outline) =>
  /\b(contents|chapters?|book|textbook|handbook|appendix)\b/i.test(
    [o.title, ...o.lines.flatMap((l) => (l.as === "head" ? textOf(l.bits) : []))].join("\n"),
  );

/** What another page of the course has: to the lecture that it is about, or as a step of its own. */
function beside(steps: Step[], more: Step[], page: Outline): Step[] {
  const near = wordKind(page.title.split(/\s[|–—·-]\s/)[0]);
  const kind = (s: Step) => (isWork(s.what) || s.what === "tutorial" ? s.what : "lecture");
  const saidIn = (s: Step) => new Set(s.title.toLowerCase().match(/\p{L}{4,}/gu));
  const alike = (a: Step, b: Step) => saidIn(a).intersection(saidIn(b)).size > 0;
  const byNo = (s: Step) => (s.no ? steps.find((x) => x.no === s.no && kind(x) === kind(s)) : undefined);
  // The third video may be the fourth session, where an exam lies between them. So the numbers count only if the titles agree.
  const pairs = more.map((s) => [s, byNo(s)] as const).filter(([, x]) => x);
  const trust = pairs.filter(([s, x]) => alike(s, x!)).length >= pairs.length * 0.5;
  const rest: Step[] = [];
  for (const s of more) {
    for (const l of s.links) if (l.kind === "page" && near) l.kind = near;
    const title = s.title.toLowerCase();
    const same =
      steps.find((x) => x.title.toLowerCase() === title && kind(x) === kind(s)) ?? (trust ? byNo(s) : undefined);
    if (!same) {
      if (s.links.length) rest.push(s.what && s.what !== "chapter" ? { ...s, in: plural(s.what, true) } : s);
    } else
      for (const l of s.links) if (!same.links.some((x) => addressOf(x.url) === addressOf(l.url))) same.links.push(l);
  }
  return join([...steps, ...rest]);
}

function sureOf(o: Outline, steps: Step[], plan: number) {
  const n = steps.length;
  if (n < 3) return 0;
  const share = (what: (s: Step) => unknown) => steps.filter(what).length / n;
  const main = o.lines.flatMap((l) => (l.nav || l.as === "row" ? [] : { as: l.as, text: textOf(l.bits) }));
  const heads = main.filter((l) => l.as === "head").slice(0, 12);
  const first = main.slice(0, 8).filter((l) => l.text.length < 120);
  const u = URL.parse(o.url);
  const says =
    [o.title, ...[...heads, ...first].map((l) => l.text)].some((t) => teaches.test(t)) ||
    isBook(o) ||
    /\b(courses?|class|teaching|lectures?|syllabus|schedule|tutorials?|book)\b/i.test(
      (u?.hostname ?? "") + u?.pathname,
    );
  // Its numbers, the names of its stages, or its days, if the page says that it is a course.
  const days = steps.flatMap((s) => s.day ?? []);
  // A blog goes back in time.
  const on = days.filter((d, i) => i && d >= days[i - 1]).length >= (days.length - 1) * 0.6;
  const counted = share(
    (s) => s.no || group.test(s.in ?? "") || lesson.test(s.main ?? "") || (says && on && s.day !== undefined),
  );
  const material = share((s) => s.links.some((l) => !/^(page|code|reading)$/.test(l.kind)));
  const chapters = share((s) => s.no && (s.what === "chapter" || s.no.includes(".")));
  const sure =
    (says ? 0.3 : 0) + 0.35 * counted + 0.35 * material + 0.3 * chapters + (plan > 3 ? 0.3 : plan > 2 ? 0.15 : 0);
  return Math.round(Math.min(1, n < 5 ? sure / 2 : sure + Math.min(0.1, n / 100)) * 100) / 100;
}

/** "19 lectures and 5 assignments": what there is, in the words of the course. */
export function summary(stages: { steps: Pick<CourseStep, "what">[] }[]) {
  const all = stages.flatMap((g) => g.steps);
  const few = new Set(all.map((s) => s.what)).size < 4;
  // More than three kinds make a list that nobody reads. Labs and projects are assignments too.
  const count = Map.groupBy(all, (s) => (!few && isWork(s.what) ? "assignment" : (s.what ?? "step")));
  const each = [...count]
    .sort(([v, a], [w, b]) => Number(v === "step") - Number(w === "step") || b.length - a.length)
    .map(([w, l]) => `${l.length} ${w === "step" && count.size > 1 ? "more " : ""}${l.length === 1 ? w : plural(w)}`);
  return each.length < 2 ? (each[0] ?? "nothing yet") : `${each.slice(0, -1).join(", ")} and ${each.at(-1)}`;
}

/** The pages on which a course goes on, where this one is only its front: its videos, its schedule, its notes. */
export function elsewhere(o: Outline): string[] {
  const names = [
    /^((lecture|course|class) )?videos?( lectures?)?$/i,
    /^((course|class|lecture|weekly|full) )?(schedule|calendar)( (and|&) \w+)?$|^lectures?( schedule)?$|^syllabus (and|&) schedule$/i,
    /^(lecture|course|class) (notes|slides)( .*)?$|^lectures? ?[/&] ?\w+$/i,
    /^(assignments|homeworks?|problem sets|labs|projects)( and .*)?$/i,
  ];
  const found = new Map<string, number>();
  for (const l of o.lines)
    for (const x of l.as === "row" ? l.cells.flatMap((c) => linksOf(c.bits)) : linksOf(l.bits)) {
      const rank = names.findIndex((r) => r.test(trim(x.text)));
      const u = URL.parse(x.url);
      if (
        rank < 0 ||
        !u ||
        u.host !== URL.parse(o.url)?.host ||
        addressOf(x.url) === addressOf(o.url) ||
        /\.(pdf|zip)$/i.test(u.pathname)
      )
        continue;
      u.hash = "";
      if (!found.has(u.href)) found.set(u.href, rank);
    }
  return [...found]
    .sort((a, b) => a[1] - b[1])
    .slice(0, 4)
    .map(([url]) => url);
}

/** "Fall 2020", "2023". */
const term = /^\W*((spring|fall|autumn|winter|summer)\W*)?(19|20)\d\d\W*$/i;
/** "6 S081 Fall 2020 Lecture 4 Page Tables": what stands before the number of the lecture belongs to the course, if a title follows. */
function fromLabel(title: string) {
  const at = title.search(/\blec(ture)?\b\.?\s*#?\d/i);
  const rest = title.slice(Math.max(0, at));
  const said = titled(rest.replace(/\s*[|([]\s*[^|([]*$/, ""));
  return at > 0 && !said.only && letters(said.title) > 2 ? rest : title;
}
/** The videos of a playlist, with what their titles say of them beside what all of them say. `said` is the whole title. */
export function videos(facts: Pick<VideoFacts, "title" | "items">): (Step & { said: string })[] {
  const list = (facts.items ?? [])
    .filter((x) => !/^\[(private|deleted) video\]$/i.test(x.title))
    .map((x) => ({
      ...x,
      said: x.title,
      title: fromLabel(x.title.replace(/^\s*#\s*(?=\d)(\d+)\s*[-–—:.]?\s*/, "$1. ")),
    }));
  // "Course | Spring 2021 | Lecture 3 - Hashing": what stands in most of the titles is said once, above them.
  const pieces = (title: string) => title.split(/(\s*\|\s*|\s+[–—-]+\s+|:\s+|\s*[[\]()]\s*)/);
  const same = (piece: string) => piece.toLowerCase().replace(/\d+/g, "#").trim();
  const times = new Map<string, number>();
  for (const x of list) for (const p of new Set(pieces(x.title).map(same))) times.set(p, (times.get(p) ?? 0) + 1);
  const above = new Set(facts.title.toLowerCase().match(/[\p{L}\d.]+/gu));
  const often = (piece: string) => {
    if (term.test(piece)) return true;
    if (list.length < 3 || !/[a-z]/i.test(piece)) return false;
    if (times.get(same(piece))! > list.length * 0.45) return true;
    const own = piece.toLowerCase().match(/[\p{L}\d.]+/gu)!;
    return own.length > 1 && own.filter((w) => above.has(w)).length > own.length * 0.7;
  };
  return list.map(({ id, title, said: whole, seconds }) => {
    const all = pieces(title);
    const own = all.filter((p, i) => (i % 2 ? !often(all[i - 1]) : !often(p))).join("");
    const label = all.map(titled).find((s) => s.only);
    // Where only the number of the course is its own, the whole says more.
    const said = titled(letters(own.replace(code, "")) ? own : title);
    // "Deep learning chapter 3" says a number as well, if every title says another.
    const no =
      said.no ??
      label?.no ??
      all.filter(often).flatMap((p) => /\b(?:chapter|part|lecture|lesson|episode)\s+(\d+)$/i.exec(p)?.[1] ?? [])[0];
    const link: CourseLink = {
      kind: "video",
      title: "",
      url: clipUrl({ on: "youtube", id }),
      ...(seconds ? { seconds } : {}),
    };
    const stage = all.find((p) => group.test(p) && !titled(p).only && !/^(chapter|part)/i.test(p));
    return {
      title: said.title || "Video",
      ...(no ? { no } : {}),
      what: said.what ?? label?.what ?? "video",
      ...(stage ? { in: stageName(stage) } : {}),
      links: [link],
      proof: 1,
      said: whole,
    };
  });
}
/** A playlist as a course: its videos in their order, by the weeks or parts that their titles name. */
export function playlist(url: string, facts: Pick<VideoFacts, "title" | "items">): Course {
  const steps = videos(facts).map(({ said: _, ...s }): Step => s);
  return { url, title: trim(facts.title) || "Playlist", sure: steps.length > 2 ? 1 : 0, stages: staged(nest(steps)) };
}
