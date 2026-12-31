// The shape of the courses, read from their files: parts, lessons, appendices, and where every heading ends up.
// The rules are those of the course repository's own tools (AGENTS.md, tools/fpa), so an anchor means the same here.
import { posix } from "node:path";
import { readable } from "../../../shared/tex.ts";
import type { Tree } from "./sources.ts";

export type Lesson = { ref: string; no: string; title: string; start: number; end: number };
export type Page = { ref: string; file: string; title: string; no?: string; letter?: string };
export type CoursePart = Page & {
  number: number;
  lessons: Lesson[];
  /** What it is about, in a sentence or two. */ text: string;
};
export type Course = {
  id: string;
  title: string;
  /** What it is about, in a sentence or two. */ text: string;
  hidden: boolean;
  parts: CoursePart[];
  pages: Page[];
  /** file → heading slug → [ref of the document it is in, id there]. */
  anchors: Record<string, Record<string, [string, string?]>>;
};

const FENCE = /^ {0,3}(`{3,}|~{3,})/;
const HEADING = /^(#{1,6})[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$/;
/** The generated italic line under a heading, and the generated line of links that ends a lesson. */
export const META = /^\*(?:Lesson|Chapter|Milestone|Capstone|Appendix|Part|Unit|Glossary|Reference)\b[^*]*\*\s*$/;
export const NAV = /^\s*<sub>.*<\/sub>\s*$/;

/** GitHub's rule for heading anchors, as VS Code and the course tools apply it. */
export const slug = (text: string) =>
  text
    .replace(/!\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/<[^>]+>/g, "")
    .replaceAll("`", "")
    .trim()
    .toLowerCase()
    .replace(/[^\p{L}\p{N} _-]/gu, "")
    .replaceAll(" ", "-");
export class Slugger {
  private seen = new Map<string, number>();
  slug(text: string) {
    const base = slug(text);
    let out = base;
    while (this.seen.has(out)) {
      const n = this.seen.get(base)! + 1;
      this.seen.set(base, n);
      out = `${base}-${n}`;
    }
    this.seen.set(out, 0);
    return out;
  }
}

export type Heading = { line: number; level: number; text: string };
export function headings(lines: string[]): Heading[] {
  const out: Heading[] = [];
  let fence = "";
  lines.forEach((line, i) => {
    const f = FENCE.exec(line)?.[1];
    if (fence) {
      if (f && f[0] === fence[0] && f.length >= fence.length && line.trim() === f[0].repeat(line.trim().length))
        fence = "";
    } else if (f) fence = f;
    else if (line[0] === "#") {
      const m = HEADING.exec(line);
      if (m) out.push({ line: i, level: m[1].length, text: m[2].trim() });
    }
  });
  return out;
}

/** As much of a text as there are whole sentences in `most` signs. */
function sentences(text: string, most = 230) {
  let out = "";
  for (const s of text.split(/(?<=[.!?])(?<!\b\p{Lu}\.)\s+(?=[\p{Lu}`“"(])/u)) {
    if (out && out.length + s.length >= most) break;
    out += (out && " ") + s;
  }
  return out.length <= most + 90 ? out : out.slice(0, most).replace(/[\s,;:]+\S*$/, "") + " …";
}
/** The words of a line without what only its page needs: links, stress, formulas. Code stays code. */
const words = (md: string) =>
  md
    .replace(/!?\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/\$([^$]+)\$/g, (_, x) => readable(x))
    .replace(/(\*\*|__)(.+?)\1/g, "$2")
    .replace(/(^|[\s(“])[*_]([^*_]+)[*_](?=[\s).,;:!?”]|$)/g, "$1$2")
    .replace(/\s+/g, " ")
    .trim();
const capital = (s: string) => s.slice(0, 1).toUpperCase() + s.slice(1);
/** What a page begins with: its one sentence, where it has such a box, or else its first paragraph, wherever that stands. */
function opening(lines: string[]) {
  const box = lines.findIndex((x) => /^>\s*\*\*In one sentence\*\*/i.test(x));
  const two = lines.findIndex((x) => /^##\s/.test(x));
  if (box >= 0 && (two < 0 || box < two)) {
    const rest = lines.slice(box).map((x) => /^>\s?(.*)$/.exec(x)?.[1]);
    const text = rest.slice(0, rest.indexOf(undefined) < 0 ? undefined : rest.indexOf(undefined)).join(" ");
    return sentences(words(text.replace(/^\*\*In one sentence\*\*\s*[:—-]?/i, "")));
  }
  const end = lines.findIndex((x) => /^##\s+(The lessons|(Course )?Contents|The .*parts)\s*$/i.test(x));
  const first = lines.findIndex((x) => /^[^\s#>|*<\-`]/.test(x) && !/^\d+[.)]\s/.test(x));
  if (first < 0 || (end >= 0 && end < first)) return "";
  const rest = lines.slice(first);
  const stop = rest.findIndex((x) => !x.trim());
  return sentences(words(rest.slice(0, stop < 0 ? undefined : stop).join(" ")).replace(/^Welcome[.!]\s+/, ""));
}
/** What the course says of a part where it lists them: behind the link to it, in a list or in a table. */
function said(readme: string[], file: string) {
  for (const x of readme) {
    if (/^##\s+Course Contents/.test(x)) return "";
    const at = x.indexOf(`](${file})`);
    // In a sentence the link may stand anywhere, and what follows is about something else.
    if (at < 0 || !/^[\s\-*|\d.]*$/.test(x.slice(0, x.lastIndexOf("[", at)))) continue;
    const rest = x
      .slice(at + file.length + 3)
      .replace(/^[\s*|.:—–-]+|[\s|]+$/g, "")
      .replace(/\s*\*References?:.*$/, "");
    if ((rest.match(/\p{L}{2,}/gu) ?? []).length > 2) return sentences(capital(words(rest)));
  }
  return "";
}

export function readCourse(tree: Tree, id: string, hidden: boolean): Course {
  const base = `courses/${id}/`;
  const files = tree
    .list(base)
    .map((f) => f.slice(base.length))
    .filter((f) => !f.includes("/") && f.endsWith(".md"));
  const texts = tree.many(files.map((f) => base + f));
  const lines = (f: string) => texts.get(base + f)!.split("\n");
  const course: Course = { id, title: id, text: "", hidden, parts: [], pages: [], anchors: {} };
  const readme = files.includes("README.md") ? lines("README.md") : [];
  course.text = opening(readme);
  for (const f of files
    .filter((f) => /^(?:part|module)-\d+-[a-z0-9-]+\.md$/.test(f))
    .sort((a, b) => parseInt(a.split("-")[1]) - parseInt(b.split("-")[1]))) {
    const text = lines(f);
    const heads = headings(text);
    const h1 = heads.find((h) => h.level === 1);
    const m = /^(?:Part|Module) (\d+): (.+)$/.exec(h1?.text || "");
    const number = Number(m?.[1] ?? f.split("-")[1]);
    const two = heads.filter((h) => h.level === 2);
    const contents = two.findIndex((h) => h.text === "Contents");
    const starts = two.slice(contents + 1);
    const part: CoursePart = {
      ref: `${id}/part-${String(number).padStart(2, "0")}`,
      file: f,
      number,
      no: `Part ${number}`,
      title: m?.[2] ?? h1?.text ?? f,
      lessons: [],
      text: said(readme, f) || opening(text),
    };
    const all = new Slugger();
    const at: Course["anchors"][string] = (course.anchors[f] = {});
    let here: Lesson | null = null;
    let local = new Slugger();
    for (const h of heads) {
      const s = all.slug(h.text);
      const k = starts.indexOf(h);
      if (h.level === 1) {
        local.slug(h.text);
        at[s] = [part.ref];
      } else if (k >= 0) {
        here = {
          ref: `${id}/${s}`,
          no: `${number}.${k + 1}`,
          title: h.text,
          start: h.line,
          end: starts[k + 1]?.line ?? text.length,
        };
        part.lessons.push(here);
        local = new Slugger();
        at[s] = [here.ref];
      } else if (!here && h.text === "Contents") at[s] = [part.ref, "lessons"];
      else at[s] = [here ? here.ref : part.ref, local.slug(h.text)];
    }
    course.parts.push(part);
  }
  // Two lessons of a course may share a title. The last keeps the plain ref, as on the course website; the others add their number.
  const last = new Map(course.parts.flatMap((p) => p.lessons.map((l) => [l.ref, l.no])));
  for (const p of course.parts)
    for (const l of p.lessons)
      if (last.get(l.ref) !== l.no) {
        const old = l.ref;
        l.ref += `~${l.no}`;
        for (const a of Object.values(course.anchors[p.file])) if (a[0] === old) a[0] = l.ref;
      }
  for (const f of files.filter((f) => f === "README.md" || /^appendix-[a-z0-9-]+\.md$/.test(f))) {
    const about = f === "README.md";
    const heads = headings(lines(f));
    const h1 = heads.find((h) => h.level === 1)?.text ?? f;
    const m = /^Appendix ([A-Z]): (.+)$/.exec(h1);
    const all = new Slugger();
    if (about) course.title = h1;
    const page: Page = {
      ref: `${id}/${about ? "about" : f.slice(0, -3)}`,
      file: f,
      title: about ? "About this course" : (m?.[2] ?? h1),
      letter: m?.[1],
    };
    course.pages.push(page);
    course.anchors[f] = {};
    for (const h of heads) {
      const s = all.slug(h.text);
      course.anchors[f][s] = h.level === 1 || (about && h.text === "Course Contents") ? [page.ref] : [page.ref, s];
    }
  }
  course.pages.sort((a, b) => (a.letter ?? "~").localeCompare(b.letter ?? "~") || a.file.localeCompare(b.file));
  return course;
}

export type Target =
  | { kind: "doc"; ref: string; id?: string; title?: string; no?: string }
  | { kind: "file"; path: string }
  | { kind: "figure"; path: string }
  | { kind: "web"; url: string }
  | { kind: "dead"; why: string };
/** Where a link written in a course file leads. */
export function resolve(
  courses: Map<string, Course>,
  tree: Tree,
  from: { course: string; file: string },
  href: string,
): Target {
  if (/^[a-z][a-z0-9+.-]*:/i.test(href)) return { kind: "web", url: href };
  const [path, frag] = [
    href.split("#")[0],
    href.includes("#") ? decodeURIComponent(href.slice(href.indexOf("#") + 1)) : "",
  ];
  const full = path
    ? posix.normalize(posix.join(`courses/${from.course}`, posix.dirname(from.file), decodeURIComponent(path)))
    : `courses/${from.course}/${from.file}`;
  const [top, id, ...more] = full.split("/");
  const file = more.join("/");
  const course = courses.get(id);
  if (top !== "courses" || !course) return { kind: "dead", why: "This page does not exist." };
  if (course.hidden && id !== from.course) return { kind: "dead", why: `${course.title} is not on this desk yet.` };
  if (!file) return { kind: "doc", ref: `${id}/about` };
  if (file === "code" || file.startsWith("code/")) {
    // An AI fixture's project is its request's workspace with final/ laid over it, so what final/ names may be there.
    const alt = /^code\/fixtures\/ai\/([^/]+)\/final\/(.+)$/.exec(file);
    const rest = [file, ...(alt ? [`code/fixtures/ai/requests/${alt[1]}/workspace/${alt[2]}`] : [])]
      .map((f) => f.replace(/\/$/, ""))
      .find((f) => tree.has(`courses/${id}/${f}`));
    return rest !== undefined
      ? { kind: "file", path: `${id}/${rest.slice(5)}`.replace(/\/$/, "") }
      : { kind: "dead", why: "This file does not exist." };
  }
  if (file.startsWith("assets/"))
    return tree.has(full)
      ? { kind: "figure", path: `${id}/${file.slice(7)}` }
      : { kind: "dead", why: "This figure does not exist." };
  const page = course.parts.find((p) => p.file === file) || course.pages.find((p) => p.file === file);
  if (!page) return { kind: "dead", why: "This page does not exist." };
  if (!frag) return { kind: "doc", ref: page.ref, title: page.title, no: page.no };
  const hit = Object.hasOwn(course.anchors[file], frag) ? course.anchors[file][frag] : null;
  const l = hit && (page as CoursePart).lessons?.find((l) => l.ref === hit[0]);
  return hit
    ? { kind: "doc", ref: hit[0], id: hit[1], title: (l || page).title, no: (l || page).no }
    : "lessons" in page
      ? { kind: "dead", why: "This section does not exist." }
      : { kind: "doc", ref: page.ref };
}
