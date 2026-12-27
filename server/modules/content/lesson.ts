// Lessons, the openings of parts, appendices and "About this course" as documents.
import { nameOf } from "../../../shared/labs.ts";
import type { Cell, Doc, LabInfo, LessonRef } from "../../../shared/types.ts";
import { META, NAV, headings, type Course, type CoursePart, type Lesson, type Page } from "./courses.ts";
import type { Fence, Plan } from "./cells.ts";
import { esc, parse, parseInfo, plain, walk, type Node } from "./markdown.ts";
import { ready } from "./paint.ts";
import { Show, lead, lift, type Options } from "./show.ts";

/** A lesson's own words: without its title, the generated line under it and the links that end it. */
export function lessonText(lines: string[], l: Pick<Lesson, "start" | "end">): string {
  const out = lines.slice(l.start + 1, l.end);
  const first = out.findIndex((x) => x.trim());
  if (first >= 0 && META.test(out[first].trim())) out.splice(first, 1);
  while (out.length && (!out.at(-1)!.trim() || out.at(-1)!.trim() === "---" || NAV.test(out.at(-1)!))) out.pop();
  return lift(out.join("\n")) + "\n";
}
export const fences = (nodes: Node[]): Fence[] => [...walk(nodes)].filter((n) => n.t === "fence");
export const nodesOf = (lines: string[], l: Pick<Lesson, "start" | "end">) => parse(lessonText(lines, l));

export type Place = {
  course: Course;
  link: Options["link"];
  figure: Options["figure"];
  topics: string[];
  /** Those that this lesson opens. */ labs?: LabInfo[];
};
const at = (l?: Lesson): LessonRef | undefined => l && { ref: l.ref, no: l.no, title: l.title };
const clip = (s: string, n = 320) => (s.length <= n ? s : s.slice(0, n).replace(/\s+\S*$/, "") + " …");

/** The lesson in one sentence: a box at the top of the source, the opening line of the page here. */
function takeLead(nodes: Node[]): Node[] {
  for (let i = 0; i < nodes.length && nodes[i].t !== "head"; i++) {
    const n = nodes[i];
    if (n.t !== "quote") continue;
    const first = n.kids[0];
    const l = first?.t === "text" ? lead(first.kids) : null;
    const label = l?.text.toLowerCase() ?? "";
    if (!label.startsWith("in one sentence")) {
      if (l && !label.startsWith("code note")) return [];
      continue;
    }
    nodes.splice(i, 1);
    const rest =
      l!.rest[0]?.type === "text"
        ? [{ ...l!.rest[0], content: l!.rest[0].content.replace(/^\s*[:—-]?\s*/, "") }, ...l!.rest.slice(1)]
        : l!.rest;
    return [...(rest.length ? [{ t: "text", raw: "", kids: rest } as Node] : []), ...n.kids.slice(1)];
  }
  return [];
}

/** The labs that a lesson opens, where it speaks of them. One that does not has them at its end. */
function labbed(html: string, labs: LabInfo[], show: Show) {
  if (!labs.length) return html;
  const doors = `<p class="labs">${labs
    .map(
      (x) =>
        `<a class="lab" data-ref="${x.ref}" href="#/read/${x.ref}"><b>${nameOf(x.id)}</b><span>${esc(x.title)}</span></a>`,
    )
    .join("")}</p>\n`;
  const at = /<h[23] id="your-labs?(?:-\d+)?"[^>]*>.*?<\/h[23]>\n?/.exec(html);
  if (at) return html.slice(0, at.index + at[0].length) + doors + html.slice(at.index + at[0].length);
  show.toc.push({ id: "your-lab", title: "Your lab", depth: 1 });
  return `${html}<section class="sec" data-sec="lab">\n<h2 id="your-lab">Your lab</h2>\n<p>What this lesson has shown, written by you and judged by tests.</p>\n${doors}</section>\n`;
}

export async function lessonDoc(
  where: Place,
  part: CoursePart,
  l: Lesson,
  lines: string[],
  plans: (Plan | null)[],
): Promise<Doc> {
  const nodes = nodesOf(lines, l);
  const code = fences(nodes);
  const all = where.course.parts.flatMap((p) => p.lessons);
  const i = all.indexOf(l);
  await ready(code.map((f) => parseInfo(f.info).lang));
  const cells = plans.map((p, k): Cell | null => {
    if (!p || !code[k]) return null;
    const { out, uses: _, work: __, cls: ___, db: ____, packages: _____, note: ______, ...c } = p;
    return { ...c, code: code[k].text, ...(out !== undefined ? { output: code[out].text } : {}) };
  });
  const show = new Show({ link: where.link, figure: where.figure, cells, shift: 1 });
  const opening = takeLead(nodes);
  const open = opening
    .map((n) => (n.t === "text" ? `<p class="lead">${show.line(n.kids)}</p>\n` : show.blocks([n])))
    .join("");
  const html = labbed(open + show.page(nodes), where.labs ?? [], show);
  const first = opening.find((n) => n.t === "text") ?? nodes.find((n) => n.t === "text" && !lead(n.kids));
  return {
    ref: l.ref,
    kind: "lesson",
    title: l.title,
    no: l.no,
    course: where.course.id,
    courseTitle: where.course.title,
    part: part.ref,
    partTitle: part.title,
    summary: first?.t === "text" ? clip(plain(first.kids)) : undefined,
    html,
    toc: show.toc,
    cells: show.cells,
    questions: show.questions,
    needs: show.needs,
    prev: at(all[i - 1]),
    next: at(all[i + 1]),
    topics: where.topics,
    ...faults(show),
  };
}
/** Kept beside the document for the audit; never sent. */
export type Faults = { faults?: { dead: string[]; broken: string[]; predictions: Doc["questions"] } };
export const faults = (show: Show) =>
  ({ faults: { dead: show.dead, broken: show.broken, predictions: show.predictions } }) as {};

const row = (ref: string, no: string, title: string, why = "") =>
  `<li><a class="ref" data-ref="${esc(ref)}" href="#/read/${esc(ref)}"><span class="no">${esc(no)}</span> ${esc(title)}</a>${why ? ` <span class="why">${why}</span>` : ""}</li>\n`;
const list = (title: string, rows: string[]) =>
  `<section class="sec" data-sec="lessons">\n<h2 id="lessons">${title}</h2>\n<ul class="lessons">\n${rows.join("")}</ul></section>\n`;

/** The source's own table of a part gives each lesson its line. */
function tableOf(lines: string[]) {
  const out = new Map<string, string>();
  for (const x of lines) {
    const m = /^\|\s*([\d.]+)\s*\|\s*\[[^\]]*\]\(#[^)]+\)\s*\|\s*(.*?)\s*\|\s*$/.exec(x);
    if (m) out.set(m[1], m[2]);
  }
  return out;
}
/** Every lesson of a course in one line: the one from the table of its part, or else the sentence it begins with. */
export function linesOf(where: Place, read: (file: string) => string[]): Record<string, string> {
  const show = new Show({ link: where.link, figure: where.figure });
  const say = (nodes: Node[]) => show.line(nodes.flatMap((n) => (n.t === "text" ? n.kids : [])));
  const out: Record<string, string> = {};
  for (const p of where.course.parts) {
    const lines = read(p.file);
    const table = tableOf(lines.slice(0, p.lessons[0]?.start));
    for (const l of p.lessons) {
      const next = lines.findIndex((x, i) => i > l.start && i < l.end && /^###\s/.test(x));
      const text = table.has(l.no)
        ? say(parse(table.get(l.no)!))
        : say(takeLead(nodesOf(lines, { start: l.start, end: next < 0 ? l.end : next })).slice(0, 1));
      if (text) out[l.ref] = text;
    }
  }
  return out;
}

export async function pageDoc(where: Place, page: Page | CoursePart, lines: string[]): Promise<Doc> {
  const { course } = where;
  const part = "lessons" in page ? page : null;
  const about = page.ref.endsWith("/about");
  const heads = headings(lines);
  const h1 = heads.find((h) => h.level === 1);
  let text = lines.slice(
    h1 ? h1.line + 1 : 0,
    part
      ? (part.lessons[0]?.start ?? lines.length)
      : about
        ? heads.find((h) => h.text === "Course Contents")?.line
        : undefined,
  );
  const lines1 = part ? tableOf(text) : new Map<string, string>();
  if (part) {
    // The list of lessons is drawn from what there is.
    let skip = false;
    text = text.filter((x) => {
      const h = /^##\s+(.*?)\s*$/.exec(x)?.[1];
      if (h !== undefined) skip = h === "Contents" || h === "The lessons";
      return !skip;
    });
  }
  text = text.filter((x) => !NAV.test(x));
  const start = text.findIndex((x) => x.trim());
  if (start >= 0 && META.test(text[start].trim())) text.splice(start, 1);
  while (text.length && /^(---)?\s*$/.test(text.at(-1)!)) text.pop();
  const nodes = parse(lift(text.join("\n")));
  await ready(fences(nodes).map((f) => parseInfo(f.info).lang));
  const show = new Show({ link: where.link, figure: where.figure, title: h1?.text });
  const k = part ? course.parts.indexOf(part) : -1;
  let html = show.page(nodes);
  if (part)
    html += list(
      "Lessons",
      part.lessons.map((l) =>
        row(
          l.ref,
          l.no,
          l.title,
          lines1.has(l.no) ? show.line(parse(lines1.get(l.no)!).flatMap((n) => (n.t === "text" ? n.kids : []))) : "",
        ),
      ),
    );
  if (about)
    html += list(
      "Parts",
      course.parts.map((p) => row(p.ref, String(p.number), p.title)),
    );
  if (part || about) show.toc.push({ id: "lessons", title: part ? "Lessons" : "Parts", depth: 1 });
  const first = nodes.find((n) => n.t === "text");
  const near = (p?: CoursePart) => p && { ref: p.ref, no: p.no!, title: p.title };
  return {
    ref: page.ref,
    kind: "lesson",
    title: about ? course.title : page.title,
    no: page.no ?? (page.letter && `Appendix ${page.letter}`),
    course: course.id,
    courseTitle: course.title,
    summary: first?.t === "text" ? clip(plain(first.kids)) : undefined,
    html,
    toc: show.toc,
    cells: show.cells,
    questions: show.questions,
    needs: show.needs,
    prev: part ? near(course.parts[k - 1]) : undefined,
    next: part?.lessons[0] ? at(part.lessons[0]) : about ? near(course.parts[0]) : undefined,
    topics: where.topics,
    ...faults(show),
  };
}
