// A book as a course: its chapters are the stages, its sections the steps, each from the place where it begins to the place where the
// next one does. All of it is in the outline that the library knows already.
import type { CourseStage, CourseStep } from "./course.ts";
import type { Heading, Place } from "./pdf.ts";

/** A stretch of a book of the library. */
export type Stretch = {
  kind: "reading" | "assignment";
  title: string;
  as: "pdf";
  ref: string;
  at: Place;
  to: Place;
};
export type BookCourse = {
  url: "";
  title: string;
  sure: number;
  stages: (Omit<CourseStage, "steps"> & { steps: (Omit<CourseStep, "links"> & { links: Stretch[] })[] })[];
};
type Book = { id: string; title: string; pages: number; outline: Heading[]; labels?: string[] };

/** What stands around the chapters of a book. */
const around =
  /^(?:(?:front |back )?cover|(?:half |series )?title(?: page)?|copyright.*|dedication.*|(?:brief |detailed |short |table of )?contents|contents at a glance|preface.*|foreword.*|prologue|acknowledge?ments?(?: page)?|about (?:the|this) .*|contributors?|praise.*|colophon|(?:\w+ )?index(?: of .*)?|refs|(?:selected )?bibliograph.*|references|glossary.*|list of .*|(?:summary of )?notations?|(?:photo |image )?credits.*|disclaimer|author.?s? note|edition notes?|a note on .*|errata|how to (?:read|use) .*|in memoriam.*|answers.*|solutions.*|back matter|front matter|epilogue|afterword|symbols?|abbreviations.*|acronyms.*)$/i;
/** What stands at the end of a chapter: it is read with the section before it. */
const tail =
  /^(?:(?:chapter |section |part \w+ )?(?:summary|conclusions?|recap|wrap(?:ping)?.?up|takeaways|review)|key (?:takeaways|points|terms|ideas)|references|bibliograph.*|further reading|(?:additional|more) (?:resources|reading)|resources|(?:historical |bibliographical )?(?:notes|remarks)|in (?:this chapter|summary)|summing up|looking (?:ahead|back)|what.?s next.*|final (?:thoughts|words)|credits|aside.*)$/i;
const work =
  /^(?:(?:\w+ ){0,3}exercises?.*|(?:\w+ )?problems?(?: set)?|homework.*|(?:chapter |review )questions|practice(?: problems| questions)?|quiz.*|projects?|labs?)$/i;

const counted = (h: Heading) => /^\d{1,3}$/.test(h.no ?? "");
const called = (h: Heading) => /^(?:chapter|lecture|unit|lesson|week)\s+\d+\b/i.test(h.title);
const outside = (h: Heading) => !h.no && around.test(h.title.trim());
/** Later in the book, and not only later in the list. */
const later = (a: Place, b: Place) => a.page > b.page || (a.page === b.page && (a.y ?? 0) > (b.y ?? 0));

const same = (a: string, b: string) => {
  const plain = (s: string) => s.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "");
  return plain(a) === plain(b);
};

/** The level on which the chapters are: where the numbers go 1, 2, 3. A list of three things somewhere is not the chapters. */
function levelOf(outline: Heading[]) {
  for (const says of [counted, called]) {
    const n = [0, 1, 2].map((d) => {
      const all = outline.filter((h) => h.depth === d && !outside(h));
      const with_ = all.filter(says);
      const nos = with_.map((h) => +/\d+/.exec(h.no || h.title)![0]);
      const on = nos.filter((x, i) => i && x > nos[i - 1]).length;
      return with_.length > 1 && with_.length > all.length * 0.25 && on >= (nos.length - 1) * 0.8 ? with_.length : 0;
    });
    const most = Math.max(...n);
    if (most) return n.indexOf(most);
  }
  // Where nothing is counted: the first level that has parts of its own.
  const parts = (d: number) => outline.filter((h, i) => h.depth === d && outline[i + 1]?.depth === d + 1).length;
  return [0, 1].find((d) => parts(d) > 1) ?? 0;
}

export function bookOf({ id, title, pages, outline, labels }: Book): BookCourse {
  const level = levelOf(outline);
  type At = { heading: Heading; from: Place; work: boolean };
  const chapters: { heading: Heading; steps: At[] }[] = [];
  const at = (heading: Heading, from: Place = heading): At => ({
    heading,
    from: { page: from.page, y: from.y },
    work: work.test(heading.title.trim()),
  });
  const under = (i: number) => {
    let end = i + 1;
    while (end < outline.length && outline[end].depth > outline[i].depth) end++;
    return end;
  };
  for (let i = 0; i < outline.length; i++) {
    const h = outline[i];
    // What a preface has inside is no chapter either. But some put the whole book under "Contents".
    const inside = under(i) - i - 1;
    if (h.depth <= level && (outside(h) || same(h.title, title)) && inside * 2 < outline.length) i += inside;
    // Above the chapters are parts. A chapter can stand there too, before the first part begins: it has sections, and no chapters.
    else if (
      h.depth === level ||
      (counted(h) && !outline.slice(i + 1, under(i)).some((x) => x.depth === level && counted(x)))
    ) {
      const inner = outline.slice(i + 1, under(i));
      i = under(i) - 1;
      const last = chapters.at(-1);
      const bare = !h.no && (work.test(h.title.trim()) || tail.test(h.title.trim()));
      // "Exercises" beside the chapters belong to the one before.
      if (bare && last) {
        if (work.test(h.title.trim())) last.steps.push(at(h));
        continue;
      }
      const next = Math.min(...inner.map((x) => x.depth));
      const steps = inner.filter((x) => x.depth === next && !tail.test(x.title.trim())).map((x) => at(x));
      // The pages before the first section belong to it.
      if (steps[0]) steps[0] = at(steps[0].heading, h);
      chapters.push({ heading: h, steps: steps.length ? steps : [{ ...at(h), work: false }] });
    }
  }
  const all = chapters.flatMap((c) => c.steps);
  /** Where the next thing begins, be it a section, a chapter or the bibliography. */
  const starts = [...all.map((s) => s.from), ...outline.filter((h) => h.depth <= level)].sort((a, b) =>
    later(a, b) ? 1 : later(b, a) ? -1 : 0,
  );
  const ends = (from: Place): Place => {
    const next = starts.find((x) => later(x, from));
    return next ? { page: next.page, y: next.y } : { page: pages, y: 1 };
  };
  const named = (h: Heading) => (h.no && !h.title.startsWith(h.no + " ") ? `${h.no} ${h.title}` : h.title);
  return {
    url: "",
    title,
    sure: all.length > 3 ? 1 : 0,
    stages: chapters.map((c) => ({
      title: named(c.heading),
      steps: c.steps.map((s) => ({
        title: s.heading.title,
        ...(s.heading.no ? { no: s.heading.no } : {}),
        what: s.work ? "assignment" : s.heading === c.heading ? "chapter" : "section",
        links: [
          {
            kind: s.work ? "assignment" : "reading",
            title: `p. ${labels?.[s.from.page - 1] ?? s.from.page}`,
            as: "pdf",
            ref: id,
            at: s.from,
            to: ends(s.from),
          },
        ],
      })),
    })),
  };
}
