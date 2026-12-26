// The build exercises of OSER: projects, each a row of small steps and a final one that puts them together.
import { posix } from "node:path";
import type { Token } from "markdown-it";
import type { Case, Doc, LessonRef } from "../../../shared/types.ts";
import type { Target } from "./courses.ts";
import { faults, fences } from "./lesson.ts";
import { esc, parse, parseInfo, plain, type Node } from "./markdown.ts";
import { ready } from "./paint.ts";
import { Show, lead } from "./show.ts";
import type { Tree } from "./sources.ts";

export type ExerciseAt = { ref: string; title: string; file: string; project?: string; no?: number; final?: boolean };
export type Oser = {
  /** What its refs begin with, what it is called, where its files lie, and where they can be read on the web. */
  id: string;
  title: string;
  base: string;
  site: string;
  /** folder/file.md → exercise or project */ files: Record<string, ExerciseAt>;
  refs: Record<string, ExerciseAt>;
  projects: { ref: string; title: string; folder: string; steps: string[] }[];
};
const titleOf = (text: string) =>
  plain(parse(/^# (.+)$/m.exec(text)?.[1] ?? "").flatMap((n) => (n.t === "text" ? n.kids : [])));

/** A curriculum: folders with a README.md that names its steps, and a file for each of them. */
function readAll(
  tree: Tree,
  what: Pick<Oser, "id" | "title" | "base" | "site">,
  route: (folder: string, name: string) => string,
  index = "",
): Oser {
  const all = tree.list(what.base).filter((f) => /^[^/]+\/[^/]+\.md$/.test(f.slice(what.base.length)));
  const texts = tree.many(all);
  const out: Oser = { ...what, files: {}, refs: {}, projects: [] };
  for (const [f, text] of texts) {
    const [folder, name] = f.slice(what.base.length).split("/");
    const ref = `${what.id}/${route(folder, name)}`;
    out.files[`${folder}/${name}`] = out.refs[ref] = { ref, title: titleOf(text), file: f };
  }
  const folders = [...new Set([...index.matchAll(/\]\(([\w-]+)\/README\.md\)/g)].map((m) => m[1]))];
  for (const folder of [...folders, ...Object.keys(out.files).map((f) => f.split("/")[0])]) {
    const page = out.files[`${folder}/README.md`];
    if (!page || out.projects.some((p) => p.folder === folder)) continue;
    const steps: string[] = [];
    for (const m of texts.get(page.file)!.matchAll(/^(?:\d+\. |\*\*)\[[^\]]+\]\(([\w-]+\.md)\)/gm)) {
      const s = out.files[`${folder}/${m[1]}`];
      if (!s || steps.includes(s.ref)) continue;
      s.project = page.ref;
      s.no = steps.push(s.ref);
      s.final = m[0].startsWith("**");
    }
    out.projects.push({ ref: page.ref, title: page.title, folder, steps });
  }
  return out;
}
export function readOser(tree: Tree): Oser {
  const routes = Object.fromEntries(
    Object.entries(JSON.parse(tree.read("site/paths.json")) as Record<string, string>).map(([k, v]) => [
      k.toLowerCase(),
      v,
    ]),
  );
  const base = "curriculum/";
  return readAll(
    tree,
    { id: "oser", title: "OSER", base, site: "https://github.com/sampsn/oser/blob/main/curriculum/" },
    (folder, name) => {
      const no = folder.split("-")[0].toLowerCase();
      const stem = name.replace(/\.md$/, "").toLowerCase();
      return stem === "readme" ? (routes[no] ?? folder) : (routes[stem] ?? `${routes[no] ?? folder}/${stem}`);
    },
    // The order of the curriculum's own index.
    tree.read(base + "README.md"),
  );
}
/** The exercises that were written for this desk, in content/exercises: made like those of OSER, and checked like them. */
export const readOwn = (tree: Tree): Oser =>
  readAll(
    tree,
    {
      id: "desk",
      title: "ocsr",
      base: "content/exercises/",
      site: "https://github.com/saisandeshk/ocsr/blob/main/content/exercises/",
    },
    (folder, name) => (name === "README.md" ? folder : `${folder}/${name.replace(/\.md$/, "")}`),
  );
export function resolveOser(o: Oser, from: string, href: string): Target {
  if (/^[a-z][a-z0-9+.-]*:/i.test(href)) return { kind: "web", url: href };
  const [path, id] = href.split("#");
  const full = path
    ? posix.normalize(posix.join(posix.dirname(from), path)).slice(o.base.length)
    : from.slice(o.base.length);
  const hit = o.files[full];
  return hit
    ? { kind: "doc", ref: hit.ref, title: hit.title }
    : { kind: "web", url: o.site + full + (id ? "#" + id : "") };
}

type Text = Extract<Node, { t: "text" }>;
/** Lines of a paragraph that open with a bold label: "**Book** — …\ **Also** — …". */
function labeled(kids: Token[]): { label: string; rest: Token[] }[] {
  const lines: Token[][] = [[]];
  for (const k of kids) k.type === "hardbreak" ? lines.push([]) : lines.at(-1)!.push(k);
  return lines.map((x) => {
    while (x[0]?.type === "softbreak") x.shift();
    const l = lead(x);
    if (!l) return { label: "", rest: x };
    const [a, ...more] = l.rest;
    return a?.type === "text" && /^\s*—/.test(a.content)
      ? {
          label: l.text,
          rest: [{ ...a, content: a.content.replace(/^\s*—\s*/, "") } as Token, ...more].filter(
            (k) => k.type !== "text" || k.content,
          ),
        }
      : { label: "", rest: x };
  });
}
/** "*CS:APP* · §9.3.4, p. 808 · [*xv6* · §5.1, p. 51][…]" → one item for each reading. */
function cites(show: Show, kids: Token[], isBook: boolean): string {
  const items: { book: string; at: string; href: string; text: Token[] }[] = [];
  let href = "";
  let em = false;
  let open = false;
  const start = (book = "") => {
    items.push({ book, at: "", href, text: [] });
    open = true;
  };
  for (const k of kids) {
    if (k.type === "link_open") {
      href = String(k.attrGet("href") ?? "");
      start();
    } else if (k.type === "link_close") {
      href = "";
      open = false;
    } else if (k.type === "em_open") {
      if (!href) start();
      em = true;
    } else if (k.type === "em_close") em = false;
    else if (!items.length || !open)
      continue; // what separates one item from the next
    else if (em) items.at(-1)!.book += k.content;
    else items.at(-1)!.text.push(k);
  }
  return items
    .map((c, i) => {
      let at = plain(c.text).replace(/^[\s·—,]+|[\s·—,]+$/g, "");
      if (isBook && !c.book && /^(§|Ch\.|p\.|pp\.)/.test(at)) c.book = items[i - 1]?.book ?? ""; // another place in the same book
      const to = c.href ? show.anchor(c.href)[0] : "";
      const shut = to ? "</a>" : "";
      const book = c.book.trim();
      if (!book) return `<li class="cite" data-kind="link">${to}${show.line(c.text)}${shut}</li>`;
      return `<li class="cite" data-kind="book" data-book="${esc(book)}"${at ? ` data-at="${esc(at)}"` : ""}>${to}<cite>${esc(book)}</cite>${at ? ` ${esc(at)}` : ""}${shut}</li>`;
    })
    .join("\n");
}
const CITES = /^(Book|Books|Also|Read|Book background|Manual)$/;

function review(show: Show, nodes: Node[]): string {
  const asked = nodes.flatMap((n) =>
    n.t === "details"
      ? [show.question(show.blocks([{ t: "text", raw: "", kids: n.summary }]), show.blocks(n.kids), "li")]
      : [],
  );
  const myths = nodes.flatMap((n) =>
    n.t === "text"
      ? [
          `<p class="myth">${show.line(n.kids).replace(/^<strong>(.*?)<\/strong>/, '<strong class="run-in">$1</strong>')}</p>\n`,
        ]
      : [],
  );
  return (asked.length ? `<ol class="questions">\n${asked.join("")}</ol>\n` : "") + myths.join("");
}
const isReview = (n: Node) => n.t === "details" && /^Review questions/.test(plain(n.summary));

function concept(show: Show, item: Node[]): string {
  const [name, ...rest] = item;
  const kids = (name as Text).kids;
  const key = kids.map((k) => /<!--\s*use\s+([\w-]+)/.exec(k.content)?.[1]).find(Boolean);
  const l = lead(kids);
  const title = (l?.bold ?? kids).map((k, i) =>
    i === 0 && k.type === "text" ? ({ ...k, content: k.content.replace(/^Optional · /, "") } as Token) : k,
  );
  const optional = /^Optional\b/.test(l?.text ?? "");
  const text = plain(title);
  const id = `concept-${key ?? text.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`;
  show.toc.push({ id, title: text[0].toUpperCase() + text.slice(1), depth: 2 });
  let body = "";
  let read = "";
  let asks = "";
  for (const n of rest) {
    if (isReview(n)) asks += review(show, (n as Extract<Node, { t: "details" }>).kids);
    else if (n.t === "text") {
      const lines = labeled(n.kids);
      const words = lines.filter((x) => !CITES.test(x.label)).flatMap((x) => x.rest);
      body += show.blocks([{ t: "text", raw: n.raw, kids: words }]);
      read += lines
        .filter((x) => CITES.test(x.label))
        .map((x) => cites(show, x.rest, x.label.startsWith("Book")))
        .join("\n");
    } else body += show.blocks([n]);
  }
  const html = show.line(title);
  return `<article class="concept" id="${esc(id)}"${optional ? " data-optional" : ""}>\n<h3>${html[0].toUpperCase() + html.slice(1)}</h3>\n${body}${read ? `<ul class="cites">\n${read}\n</ul>\n` : ""}${asks}</article>\n`;
}

const section = (sec: string, title: string, html: string) =>
  `<section class="sec" data-sec="${sec}">\n<h2 id="${sec}">${title}</h2>\n${html}</section>\n`;
/** Where the exercise says to use the website's own editor, this desk is meant. */
const here = (s: string) =>
  s.replace(/ · Workshop or a local compiler/g, "").replace(/^\*\*In the editor\*\* — .*\n/gm, "");

/** What we add to an exercise so that it can be checked: what its tests expect of a program, something to begin with, and what
    its programs read. */
type Given = { path: string; text: string };
export type Extras = { about?: string; starters: Given[]; data?: Given[] };

export async function exerciseDoc(
  o: Oser,
  at: ExerciseAt,
  tree: Tree,
  cases: Record<string, Case[]>,
  topics: string[],
  extras: Extras = { starters: [] },
): Promise<Doc> {
  const nodes = parse(here(tree.read(at.file))).filter((n) => !(n.t === "head" && n.level === 1));
  const show = new Show({ link: (h) => resolveOser(o, at.file, h) });
  await ready(fences(nodes).map((f) => parseInfo(f.info).lang));
  const own: Record<string, Node[]> = {};
  const project = o.projects.find((p) => p.ref === at.project);
  const about = project && o.refs[project.ref];
  let now = "task";
  let behavior = "Expected behavior";
  let platform = "";
  let table: Case[] = [];
  const put = (k: string, n: Node) => (own[k] ??= []).push(n);
  for (const n of nodes) {
    if (n.t === "head") {
      const h = plain(n.kids);
      now = /^Description/.test(h)
        ? "task"
        : /^(Expected|Example)/.test(h)
          ? "behavior"
          : /^Concepts/.test(h)
            ? "concepts"
            : /tests$/i.test(h)
              ? "tests"
              : now;
      if (now === "behavior") behavior = h;
      continue;
    }
    const l = n.t === "text" ? labeled(n.kids)[0] : null;
    const strip = () => ({ ...n, kids: l!.rest }) as Node;
    if (l?.label === "Platform") platform = `<p class="platform">${show.line(l.rest)}</p>\n`;
    else if (l?.label === "Try first") put("try", strip());
    else if (l?.label === "Scope") put("scope", strip());
    else if (l?.label === "Go on") put("onward", strip());
    else put(now, n);
  }
  let html = section("task", "What to build", platform + show.blocks(own.task ?? []));
  show.toc.push({ id: "task", title: "What to build", depth: 1 });
  const add = (sec: string, title: string, make: () => string) => {
    show.toc.push({ id: sec, title, depth: 1 });
    html += section(sec, title, make());
  };
  if (own.behavior) add("behavior", behavior, () => show.blocks(own.behavior));
  if (extras.about) {
    const said = parse(extras.about);
    await ready(fences(said).map((f) => parseInfo(f.info).lang));
    add("expect", "What the tests expect", () => show.blocks(said));
  }
  if (own.try) add("try", "Try first", () => show.blocks(own.try));
  if (own.concepts)
    add("concepts", "Concepts", () =>
      own.concepts
        .map((n) =>
          n.t === "list"
            ? n.items.map((i) => concept(show, i)).join("")
            : isReview(n)
              ? review(show, (n as Extract<Node, { t: "details" }>).kids)
              : show.blocks([n]),
        )
        .join(""),
    );
  if (own.tests) {
    add("tests", "Tests", () => show.blocks(own.tests));
    for (const n of own.tests)
      if (n.t === "table")
        table = n.rows.map(([a, b, c]) => ({
          name: plain(a.kids),
          stdin: plain(b.kids) + "\n",
          stdout: plain(c.kids) + "\n",
          stderr: "",
          code: 0,
        }));
  }
  const ready_ = cases[at.ref.slice(o.id.length + 1)] ?? [];
  if (ready_.length)
    add(
      "tests",
      "Tests",
      () =>
        `<div class="table"><table class="cases">\n<thead><tr><th scope="col">Case</th><th scope="col">Arguments</th><th scope="col">Input</th><th scope="col">Expected</th></tr></thead>\n<tbody>\n${ready_
          .map(
            (c) =>
              `<tr>${[
                esc(c.name),
                quote(c.args),
                quote(
                  c.stdin ||
                    Object.entries(c.files ?? {})
                      .filter(([, v]) => v !== null)
                      .map(([k, v]) => `${k}: ${JSON.stringify(v)}`)
                      .join("\n"),
                  !c.stdin,
                ),
                quote(
                  c.stdout ||
                    c.lines?.join("\n") ||
                    Object.entries(c.expect ?? {})
                      .map(([k, v]) => `${k}: ${JSON.stringify(v)}`)
                      .join("\n"),
                  !c.stdout,
                ),
              ]
                .map((x) => `<td>${x}</td>`)
                .join("")}</tr>\n`,
          )
          .join("")}</tbody></table></div>\n`,
    );
  if (own.scope) add("scope", "Scope", () => show.blocks(own.scope));
  if (own.onward) add("onward", "Go on", () => show.blocks(own.onward));
  const steps = project?.steps ?? [];
  const k = steps.indexOf(at.ref);
  const step = (r?: string): LessonRef | undefined => {
    const s = r && o.refs[r];
    return s ? { ref: s.ref, no: s.final ? "Final" : String(s.no), title: s.title } : undefined;
  };
  return {
    ref: at.ref,
    kind: "exercise",
    title: at.title,
    no: at.final ? "Final" : at.no ? String(at.no) : undefined,
    by: o.title,
    course: o.id,
    courseTitle: o.title,
    part: project?.ref,
    partTitle: about?.title,
    summary: first(own.task),
    html,
    toc: show.toc,
    cells: show.cells,
    questions: show.questions,
    needs: [],
    prev: step(steps[k - 1]) ?? (project && { ref: project.ref, no: "", title: project.title }),
    next: step(steps[k + 1]),
    topics,
    ...(ready_.length || table.length ? { cases: ready_.length ? ready_ : table } : {}),
    ...(extras.starters.length
      ? {
          files: [
            ...extras.starters.map((f) => ({ ...f, role: "starter" as const })),
            ...(extras.data ?? []).map((f) => ({ ...f, role: "data" as const })),
          ],
        }
      : {}),
    ...faults(show),
  };
}
const first = (nodes?: Node[]) => {
  const n = nodes?.find((n) => n.t === "text") as Text | undefined;
  return n && plain(n.kids).slice(0, 320);
};
/** A value with its invisible characters shown, as a C string would. */
const quote = (s = "", asIs = false) =>
  s
    ? `<code class="long">${esc(asIs ? s : JSON.stringify(s).slice(1, -1).replaceAll('\\"', '"').replaceAll("\\u0000", "\\0"))}</code>`
    : "—";

export async function projectDoc(o: Oser, at: ExerciseAt, tree: Tree, topics: string[]): Promise<Doc> {
  const nodes = parse(here(tree.read(at.file))).filter((n) => !(n.t === "head" && n.level === 1));
  const show = new Show({ link: (h) => resolveOser(o, at.file, h) });
  const project = o.projects.find((p) => p.ref === at.ref)!;
  await ready(fences(nodes).map((f) => parseInfo(f.info).lang));
  const task: Node[] = [];
  const attempt: Node[] = [];
  const read: Node[] = [];
  let platform = "";
  let needs: Doc["needs"] = [];
  let after = "";
  for (const n of nodes) {
    if (n.t === "head" && /^(Project steps|Practice projects)$/.test(plain(n.kids))) continue;
    if (n.t !== "text") {
      if (n.t === "list" && n.ordered) continue;
      task.push(n);
      continue;
    }
    if (/^\*\*\[Final project/.test(n.raw)) continue;
    const lines = labeled(n.kids);
    let kept = false;
    for (const l of lines) {
      const p: Node = { t: "text", raw: "", kids: l.rest };
      if (l.label === "Path") after ||= plain(l.rest);
      else if (l.label === "Environment") platform = show.line(l.rest);
      else if (l.label === "Builds on")
        needs = l.rest.flatMap((k, i) => {
          const to = k.type === "link_open" ? resolveOser(o, at.file, String(k.attrGet("href"))) : null;
          return to?.kind === "doc" ? [{ ref: to.ref, title: plain([l.rest[i + 1]]) }] : [];
        });
      else if (l.label === "Before you start") attempt.push(p);
      else if (l.label === "First pass") task.push(p);
      else if (l.label === "Read and investigate") read.push(p);
      else if (!kept) {
        task.push(n);
        kept = true;
      }
    }
  }
  const list = needs.length
    ? `<nav class="needs"><p class="needs-name">Builds on</p>\n<ul>\n${needs.map((x) => `<li><a class="ref" data-ref="${esc(x.ref)}" href="#/read/${esc(x.ref)}">${esc(x.title)}</a></li>\n`).join("")}</ul>\n</nav>\n`
    : "";
  let html = "";
  const add = (sec: string, title: string, make: () => string) => {
    show.toc.push({ id: sec, title, depth: 1 });
    html += section(sec, title, make());
  };
  const head: Node[] = task.map((n) => (n.t === "head" ? { ...n, level: 3 } : n));
  add(
    "task",
    "What to build",
    () => (platform ? `<p class="platform">${platform}</p>\n` : "") + list + show.blocks(head, true),
  );
  if (attempt.length) add("try", "Before you start", () => show.blocks(attempt));
  if (project.steps.length)
    add(
      "steps",
      "Steps",
      () =>
        `<ol class="steps">\n${project.steps
          .map((r) => {
            const s = o.refs[r];
            return `<li${s.final ? ' class="final"' : ""}><a class="ref" data-ref="${esc(r)}" href="#/read/${esc(r)}">${esc(s.title)}</a></li>\n`;
          })
          .join("")}</ol>\n`,
    );
  if (read.length) add("read", "Read and investigate", () => show.blocks(read));
  const one = o.refs[project.steps[0]];
  return {
    ref: at.ref,
    kind: "exercise",
    title: at.title,
    by: o.title,
    course: o.id,
    courseTitle: o.title,
    summary: first(task),
    html,
    toc: show.toc,
    cells: show.cells,
    questions: show.questions,
    needs,
    next: one && { ref: one.ref, no: "1", title: one.title },
    topics,
    ...faults(show),
  };
}
