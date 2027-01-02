// The labs of a course: something to build, with a handout to begin with and tests that judge it. They are written for labkit, the
// courses' own program `lab`, and lie in code/labs/<id>-<slug>/. Here they become pages; modules/labs works on them.
import { nameOf } from "../../../shared/labs.ts";
import type { Doc, LabInfo, LessonRef } from "../../../shared/types.ts";
import type { Course, Target } from "./courses.ts";
import { faults, fences } from "./lesson.ts";
import { parse, parseInfo, plain } from "./markdown.ts";
import { ready } from "./paint.ts";
import { Show } from "./show.ts";
import type { Tree } from "./sources.ts";

export type LabAt = LabInfo & {
  /** Where it lies in the material. */ dir: string;
  /** What its tests are about: the lab's own folder, or the library that grows through the whole course. */
  target: "lab" | "forge";
  /** The tests that the reader may see, a folder of pytest files. */ visible?: string;
  /** How long they may take, in seconds. */ limit: number;
  /** The file that is to be written, where the lab names one. */ main?: string;
  /** All that is to be written, the one to begin with first, where the lab says so: in its own folder, or in src/forge/. */
  write: string[];
};
/** As much of TOML as a lab.toml has: `key = "text"`, a number, or a list of texts in one line, under [part]. */
function toml(text: string) {
  const out: Record<string, string | string[]> = {};
  let part = "";
  for (const line of text.split("\n")) {
    const head = /^\s*\[([\w.]+)\]/.exec(line);
    if (head) part = head[1] + ".";
    const m = /^\s*([\w-]+)\s*=\s*(?:"((?:[^"\\]|\\.)*)"|(\[.*\])|([\d.]+|true|false))\s*(?:#.*)?$/.exec(line);
    if (!m) continue;
    out[part + m[1]] =
      m[3] !== undefined
        ? [...m[3].matchAll(/"((?:[^"\\]|\\.)*)"/g)].map((x) => x[1])
        : (m[2]?.replace(/\\(.)/g, "$1") ?? m[4]);
  }
  return out;
}
const KINDS = ["build", "fix", "metric", "open"] as const;

export function readLabs(tree: Tree, c: Course): LabAt[] {
  const base = `courses/${c.id}/code/labs/`;
  const files = tree.list(base).filter((f) => /^[^/]+\/lab\.toml$/.test(f.slice(base.length)));
  const lessons = new Map(c.parts.flatMap((p) => p.lessons.map((l) => [l.no, l.ref])));
  return (
    [...tree.many(files)]
      .flatMap(([file, text]) => {
        const t = toml(text);
        const [id, title, kind, part, no] = ["id", "title", "kind", "part", "lesson"].map((k) => String(t[k] ?? ""));
        const dir = file.slice(0, -"/lab.toml".length);
        if (!/^[A-Z0-9]{2,4}$/.test(id) || !KINDS.includes(kind as any) || !tree.has(`${dir}/README.md`)) return [];
        return {
          ref: `lab/${c.id}/${id}`,
          id,
          title,
          course: c.id,
          part: Number(part),
          lesson: lessons.get(no),
          kind: kind as LabAt["kind"],
          gpu: t.device === "gpu" || undefined,
          dir,
          target: t["handout.target"] === "forge" ? ("forge" as const) : ("lab" as const),
          visible: ["build", "fix"].includes(kind) ? String(t["tests.visible"] ?? "tests/visible") : undefined,
          limit: Number(t["tests.timeout"] ?? 300),
          main:
            // An "entry" only hands the lab what the reader has written.
            t["entry.module"] && t["entry.module"] !== "entry" ? `${t["entry.module"]}.py` : undefined,
          write: [t["handout.write"] ?? []].flat().filter((f) => !/^\/|(^|\/)\.\.(\/|$)/.test(f)),
        };
      })
      // The capstones, C1 and on, stand after the parts.
      .sort((a, b) => a.part - b.part || (a.id < b.id ? -1 : 1))
  );
}
export async function labDoc(
  c: Course,
  lab: LabAt,
  text: string,
  o: { link: (href: string) => Target; topics: string[]; prev?: LabAt; next?: LabAt },
): Promise<Doc> {
  // Its commands are buttons here, and its title stands above.
  const nodes = parse(
    text
      .replace(/^# .*\n/, "")
      .replace(/^The lab ID in commands .*\n/m, "")
      .replace(/^## Commands\s*\n[\s\S]*?(?=^## |$(?![\s\S]))/m, ""),
  );
  await ready(fences(nodes).map((f) => parseInfo(f.info).lang));
  const show = new Show({ link: o.link });
  const html = show.page(nodes);
  const part = c.parts.find((p) => p.number === lab.part);
  const opened = part?.lessons.find((l) => l.ref === lab.lesson);
  const first = nodes.find((n) => n.t === "text" && !/^\*\*Kind:/.test(n.raw));
  const near = (x?: LabAt): LessonRef | undefined => x && { ref: x.ref, no: nameOf(x.id), title: x.title };
  return {
    ref: lab.ref,
    kind: "lab",
    title: lab.title,
    no: nameOf(lab.id),
    course: c.id,
    courseTitle: c.title,
    part: part?.ref,
    partTitle: part?.title,
    summary: first?.t === "text" ? plain(first.kids).slice(0, 320) : undefined,
    html,
    toc: show.toc,
    cells: show.cells,
    questions: show.questions,
    needs: opened ? [{ ref: opened.ref, title: opened.title }] : [],
    prev: near(o.prev),
    next: near(o.next),
    topics: o.topics,
    lab: { kind: lab.kind, gpu: lab.gpu, tests: !!lab.visible && !lab.gpu },
    ...faults(show),
  };
}
