// "Give me an exercise": one that is made for what somebody has just read or watched. Its task can be read a few seconds later; meanwhile
// its tests are tried on the solution, which must pass them, and on the empty beginning, which must not. Only then one can start.
// It is kept as plain files in ~/ocsr/made/<name>/ and is an exercise like any other from then on, under the ref "made/<name>".
//   GET    /api/made                    what there is
//   POST   /api/made/:workspace         { about, text, lang, wish }: begins one, and answers at once
//   GET    /api/made/making/:id         as far as it is; the event `made` tells every window the same
//   DELETE /api/made/making/:id         it is not wanted any more
//   DELETE /api/made/kept/:name
import { randomUUID } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { parse as yaml } from "yaml";
import type { Made, MadeLang, Making, Wish } from "../../../shared/made.ts";
import type { Checked } from "../../../shared/practice.ts";
import type { About } from "../../../shared/quiz.ts";
import { titled } from "../../../shared/tex.ts";
import type { Doc } from "../../../shared/types.ts";
import type { App } from "../../app.ts";
import { home } from "../../config.ts";
import { Fail } from "../../http.ts";
import type { Mind } from "../../mind.ts";
import { wipe } from "../../plain.ts";
import type { Content } from "../content/index.ts";
import type { Search } from "../search/index.ts";
import { blocks, section } from "../content/problem.ts";
import { fences } from "../content/lesson.ts";
import { parse, parseInfo, plain } from "../content/markdown.ts";
import { ready } from "../content/paint.ts";
import { Show } from "../content/show.ts";
import { thin } from "../quiz/index.ts";
import { MAKES, MENDS } from "./words.ts";

const ENDS: Record<MadeLang, string> = { python: "py", c: "c" };
/** How often it may be put right before we say that it did not work out. */
const MENDINGS = 2;

export type Parts = {
  title: string;
  task: string;
  hints: string[];
  starter: string;
  solution: string;
  tests: string;
  /** Numbers of exercises the desk has about the same (`near`). */ also?: number[];
};
type Near = { ref: string; title: string; part?: string };
const COMMON = new Set(
  "about above after again against because before being between could different doing during every example first follow given going might never other place really right second should something still their there these thing things think those three through under using value values where which while whole without would years".split(
    " ",
  ),
);
/** The words that a text is about: those it says most often, long ones before short ones. */
export function topics(text: string, most = 6): string[] {
  const n = new Map<string, number>();
  for (const [w] of text.toLowerCase().matchAll(/\p{L}[\p{L}\p{N}-]{4,}/gu))
    if (!COMMON.has(w)) n.set(w, (n.get(w) ?? 0) + 1);
  return [...n]
    .filter(([, k]) => k > 1)
    .sort((a, b) => b[1] * Math.sqrt(b[0].length) - a[1] * Math.sqrt(a[0].length))
    .slice(0, most)
    .map(([w]) => w);
}
/** An answer by its parts. While it is still being written, the last one is not complete. */
export function partsOf(text: string): Partial<Parts> & { nothing?: string; last: string } {
  const out: ReturnType<typeof partsOf> = { last: "" };
  const nothing = /^\s*NOTHING:\s*(.*)/.exec(text);
  if (nothing) return { nothing: nothing[1].trim(), last: "" };
  const title = /^TITLE:[ \t]*(.+)\n/m.exec(text);
  if (title) out.title = titled(title[1].replace(/^[*#\s]+|[*\s.]+$/g, "")).slice(0, 80);
  const marks = [...text.matchAll(/^={3,}[ \t]*(TASK|HINT|STARTER|SOLUTION|TESTS|ALSO)[ \t]*$/gm)];
  marks.forEach((m, i) => {
    let body = text.slice(m.index + m[0].length, marks[i + 1]?.index);
    if (i === marks.length - 1) body = body.replace(/\n={1,3}[ \t]*\w*$/, ""); // the next line between two parts, as far as it is there
    body = body.replace(/^\s*\n/, "").trimEnd();
    const code = !/TASK|HINT/.test(m[1]);
    if (code) body = body.replace(/^```\w*\n/, "").replace(/\n```$/, "") + "\n";
    const key = m[1].toLowerCase() as "task" | "starter" | "solution" | "tests";
    if (m[1] === "HINT") (out.hints ??= []).push(body);
    else if (m[1] === "ALSO") return void (out.also = (body.match(/\d+/g) ?? []).map(Number).slice(0, 3));
    else out[key] = body;
    out.last = key;
  });
  return out;
}

const HEADERS = new Set(
  "assert ctype errno float inttypes limits math stdalign stdarg stdbool stddef stdint stdio stdlib string strings tgmath uchar wchar wctype complex iso646".split(
    " ",
  ),
);
/** Why a piece of C may not be compiled and run here before somebody has read it, or nothing. The box keeps it from everything else. */
export function lookC(text: string): string | null {
  for (const [, what] of text.matchAll(/^[ \t]*#[ \t]*(?:include|import|include_next)\b[ \t]*(.*)$/gm)) {
    const h = /^<([\w]+)\.h>/.exec(what)?.[1];
    if (!(h && HEADERS.has(h)) && !/^"check\.h"/.test(what)) return `it includes ${what.slice(0, 60)}`;
  }
  const odd =
    /#[ \t]*(?:embed|pragma)\b|\b(?:asm|__asm\w*|_Pragma|__attribute__|system|popen|exec[lv]\w*|v?fork|clone|syscall|dlopen|ptrace|mmap|kill|raise|signal|open|openat|creat|fopen|freopen|remove|rename|unlink|socket|getenv|setenv|scanf|getchar|gets)\s*\(/.exec(
      text,
    );
  return odd ? `it uses ${odd[0].replace(/\s*\($/, "")}` : null;
}

type Asked = { about: About; text: string; lang: MadeLang; wish?: Wish };
export class Maker {
  private app: App;
  private now = new Map<string, Making>();
  private stops = new Map<string, AbortController>();
  /** What is being made at this moment, by what was asked for: whoever presses twice gets one, and pays for one. */
  private going = new Map<string, Making>();
  /** What was asked for, as long as `now` knows it. */
  private wishes = new Map<string, Asked>();
  readonly dir: string;
  constructor(app: App) {
    this.app = app;
    this.dir = join(home, "made");
    app.use<Content>("content").made = () => this;
    app.onClose(() => this.stops.forEach((s) => s.abort()));
  }

  /* ── What is kept ──────────────────────────────────────────────────────── */
  private file = (name: string, f: string) => join(this.dir, name, f);
  has(ref: string) {
    const name = /^made\/([\w-]+)$/.exec(ref)?.[1];
    return !!name && existsSync(this.file(name, "exercise.md"));
  }
  private read(ref: string) {
    if (!this.has(ref)) throw new Fail(404, "This exercise is not here any more.");
    const name = ref.slice(5);
    const text = readFileSync(this.file(name, "exercise.md"), "utf8");
    const head = /^---\n([\s\S]*?)\n---\n?/.exec(text);
    const meta = (head ? yaml(head[1]) : {}) as {
      title?: string;
      lang?: MadeLang;
      made?: string;
      about?: About;
      also?: Near[];
    };
    const [task, ...hints] = text.slice(head?.[0].length ?? 0).split(/^## Hint[ \t]*$/m);
    const lang: MadeLang = meta.lang === "c" ? "c" : "python";
    const code = (f: string) => {
      const p = this.file(name, `${f}.${ENDS[lang]}`);
      return existsSync(p) ? readFileSync(p, "utf8") : "";
    };
    return {
      name,
      ref,
      lang,
      title: String(meta.title ?? name),
      made: Date.parse(String(meta.made)) || 0,
      about: (meta.about ?? { title: "", of: "", kind: "", scope: "" }) as About,
      also: Array.isArray(meta.also) ? meta.also : [],
      task: task.trim(),
      hints: hints.map((h) => h.trim()),
      code,
    };
  }
  list(): Made[] {
    if (!existsSync(this.dir)) return [];
    return readdirSync(this.dir)
      .filter((n) => this.has("made/" + n))
      .flatMap((n) => {
        try {
          const { ref, title, lang, made, about } = this.read("made/" + n);
          return [{ ref, title, lang, made, about }];
        } catch {
          return []; // one that somebody has written into and broken does not take the others along
        }
      })
      .sort((a, b) => b.made - a.made);
  }
  /** Where the tests of one in C lie. Those in Python stand beside the reader's file, as with other problems. */
  tests(ref: string) {
    const d = this.has(ref) ? join(this.dir, ref.slice(5)) : "";
    return d && existsSync(join(d, "tests.c")) ? d : null;
  }
  async doc(ref: string): Promise<Doc> {
    const x = this.read(ref);
    const task = parse(x.task);
    const hints = x.hints.map((h) => parse(h));
    await ready([...fences([...task, ...hints.flat()]).map((f) => parseInfo(f.info).lang), x.lang]);
    const show = new Show({
      link: (url) => (/^https?:/i.test(url) ? { kind: "web", url } : { kind: "dead", why: "It leads nowhere." }),
    });
    let html = section(show, "task", "What to build", () => blocks(show, task));
    if (hints.length)
      html += section(show, "hints", "Hints", () =>
        hints
          .map((h, i) => `<details class="hint"><summary>Hint ${i + 1}</summary>\n${show.blocks(h)}</details>\n`)
          .join(""),
      );
    const first = task.find((n) => n.t === "text");
    const end = ENDS[x.lang];
    return {
      ref,
      kind: "problem",
      title: x.title,
      by: "Made for you",
      course: "made",
      courseTitle: x.about.of,
      summary: first?.t === "text" ? plain(first.kids).slice(0, 320) : undefined,
      html,
      toc: show.toc,
      cells: show.cells,
      questions: [],
      needs: [],
      topics: [],
      files: [
        { path: `solution.${end}`, text: x.code("starter"), role: "starter" },
        ...(x.lang === "python" ? [{ path: "tests.py", text: x.code("tests"), role: "tests" as const }] : []),
      ],
      made: { ...x.about, ...(x.also.length ? { also: x.also.map(({ ref, title }) => ({ ref, title })) } : {}) },
    };
  }
  solution(ref: string) {
    const x = this.read(ref);
    return { files: [{ path: `solution.${ENDS[x.lang]}`, text: x.code("solution") }], html: "" };
  }
  /** Exercises and problems the desk has already that may be about the same. Which of them are, the one who thinks along says. */
  private async near(title: string, text: string, lang: MadeLang): Promise<Near[]> {
    const search = this.app.use<Search>("search");
    const out = new Map<string, Near>();
    for (const q of [title.replace(/^[\d.]+\s*/, ""), ...topics(text)]) {
      await new Promise((r) => setTimeout(r, 5)); // each takes some thirty milliseconds, and others want an answer too
      for (const h of search.query(q, { kind: "problem,exercise", limit: 12 }).hits.slice(0, 5))
        // Those of TrenTorch are in Python; the others say themselves what they are for.
        if (!(lang === "c" && h.ref.startsWith("trentorch/")) && !(lang === "python" && h.ref.startsWith("oser/")))
          out.set(h.ref, { ref: h.ref, title: h.title, part: h.part });
    }
    return [...out.values()].slice(0, 18);
  }
  private keep(p: Parts, m: Making, text: string, near: Near[]): string {
    const stem =
      p.title
        .normalize("NFKD")
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, "-")
        .replace(/^-|-$/g, "")
        .slice(0, 48)
        .replace(/-$/, "") || "exercise";
    // Its folder in a workspace is practice/<name>, where the problems of the other collection are as well.
    const taken = (n: string) =>
      existsSync(join(this.dir, n)) ||
      ["", "problem-"].some((x) => this.app.use<Content>("content").index.trentorch?.problems[`trentorch/${x}${n}`]);
    let name = stem;
    for (let n = 2; taken(name); n++) name = `${stem}-${n}`;
    const end = ENDS[m.lang];
    const head = [
      `title: ${JSON.stringify(p.title)}`,
      `lang: ${m.lang}`,
      `made: ${new Date().toISOString()}`,
      `about: ${JSON.stringify(m.about)}`,
      ...(p.also?.some((n) => near[n - 1])
        ? [`also: ${JSON.stringify(p.also.flatMap((n) => (near[n - 1] ? [near[n - 1]] : [])))}`]
        : []),
    ];
    const files = {
      "exercise.md": `---\n${head.join("\n")}\n---\n\n${p.task.trim()}\n${p.hints.map((h) => `\n## Hint\n\n${h.trim()}\n`).join("")}`,
      [`starter.${end}`]: p.starter,
      [`solution.${end}`]: p.solution,
      [`tests.${end}`]: p.tests,
      // So that another one can be made of the same.
      "material.txt": text,
    };
    mkdirSync(this.dir, { recursive: true });
    const at = mkdtempSync(join(this.dir, ".new-"));
    for (const [f, text] of Object.entries(files)) writeFileSync(join(at, f), text);
    renameSync(at, join(this.dir, name));
    return "made/" + name;
  }
  drop(name: string) {
    if (!this.has("made/" + name)) throw new Fail(404, "This exercise is not here any more.");
    wipe(join(this.dir, name));
  }

  /* ── Making one ────────────────────────────────────────────────────────── */
  making(id: string) {
    const m = this.now.get(id);
    if (!m) throw new Fail(404, "This was interrupted. Ask for it once more.");
    return m;
  }
  stop(id: string) {
    this.stops.get(id)?.abort();
    this.now.delete(id);
    for (const [key, m] of this.going) if (m.id === id) this.going.delete(key);
  }
  /** The same once more, for one that did not work out. */
  again(id: string) {
    this.making(id);
    return this.start(this.wishes.get(id)!);
  }
  start(o: Asked): Making {
    this.app.use<Mind>("mind").ready();
    const key = JSON.stringify([o.about.scope, o.lang, o.wish, o.text]);
    const same = this.going.get(key);
    if (same) return same;
    const id = randomUUID().slice(0, 12);
    const m: Making = { id, about: o.about, lang: o.lang, step: "writing" };
    this.now.set(id, m);
    this.going.set(key, m);
    this.wishes.set(id, o);
    while (this.now.size > 40) this.now.delete(this.now.keys().next().value!);
    for (const k of this.wishes.keys()) if (!this.now.has(k)) this.wishes.delete(k);
    const stop = new AbortController();
    this.stops.set(id, stop);
    let told = 0;
    const tell = (change: Partial<Making>, now = true) => {
      Object.assign(m, change);
      if (stop.signal.aborted || (!now && Date.now() - told < 90)) return;
      told = Date.now();
      this.app.emit("made", m);
    };
    void this.make(m, o, tell, stop.signal)
      .catch((e: Error) => tell({ step: "failed", why: e.message }))
      .finally(() => {
        this.stops.delete(id);
        if (this.going.get(key) === m) this.going.delete(key);
      });
    return m;
  }
  private async make(
    m: Making,
    o: { about: About; text: string; wish?: Wish },
    tell: (change: Partial<Making>, now?: boolean) => void,
    signal: AbortSignal,
  ) {
    const mind = this.app.use<Mind>("mind");
    const system = MAKES(m.lang);
    const quote = (s: string) => s.replace(/["<>\n]/g, " ").slice(0, 200);
    const like = o.wish?.like && this.has(o.wish.like) ? this.read(o.wish.like) : null;
    const near = await this.near(o.about.title, o.text, m.lang);
    const text = [
      `<material title="${quote(o.about.title)}" from="${quote(o.about.of)}">\n${o.text}\n</material>`,
      like &&
        `They have solved this one already:\nTITLE: ${like.title}\n=== TASK\n${like.task}\n=== STARTER\n${like.code("starter")}`,
      like &&
        {
          easier:
            "It was too hard. Make another one that comes before it: one step of it, or the idea at its smallest.",
          harder:
            "It was too easy. Make another one that goes a step further: one that needs the idea, and more than one thought.",
          same: "Make another one that needs the same idea in quite another place.",
        }[o.wish?.level ?? "same"],
      o.wish?.words && `What they wish for, in their own words: ${o.wish.words.slice(0, 500)}`,
      near.length &&
        `The desk has these exercises already:\n${near.map((n, i) => `${i + 1}. ${n.title}${n.part ? ` (${n.part})` : ""}`).join("\n")}\nMake one of your own all the same, and not the same as one of these. At the very end, after the tests, add the line === ALSO and under it the numbers of up to three of them that let one practise the same idea, the best first. Most of them have nothing to do with it: then write 0.`,
      "Make the exercise.",
    ]
      .filter(Boolean)
      .join("\n\n");
    let said = "";
    const first = await mind.think(
      { system, text, signal },
      {
        text: (more) => {
          said += more;
          const p = partsOf(said);
          tell({ title: p.title, task: p.task, part: p.last }, false);
        },
      },
    );
    if (signal.aborted) return;
    let p = partsOf(first.answer);
    if (p.nothing) return tell({ step: "none", why: p.nothing });
    if (first.wrong) return tell({ step: "failed", why: first.wrong });
    for (let round = 0; ; round++) {
      const missing = (["title", "task", "starter", "solution", "tests"] as const).filter((k) => !p[k]?.trim());
      const whole = { hints: [], ...p } as unknown as Parts;
      if (!missing.length) {
        tell({ step: "trying", title: p.title, task: p.task, part: "" });
        const wrong = await this.tried(whole, m.lang, signal);
        if (signal.aborted) return;
        if (!wrong) {
          this.now.set(m.id, m);
          return tell({ step: "ready", ref: this.keep(whole, m, o.text, near) });
        }
        if (process.env.OCSR_DEBUG) console.error(`made ${m.id}: ${wrong}`);
        if (round >= MENDINGS)
          return tell({
            step: "failed",
            why: "Its tests and its solution did not agree, also after they were put right twice.",
          });
        tell({ step: "mending" });
        const again = await mind.think({
          system,
          text: `${text}\n\nYou wrote:\n${written(whole)}\n\n${MENDS}\n\n${wrong}`,
          signal,
        });
        if (signal.aborted) return;
        if (again.wrong) return tell({ step: "failed", why: again.wrong });
        const { last: _, nothing: __, ...change } = partsOf(again.answer);
        p = { ...p, ...change };
      } else if (round >= MENDINGS || !p.last) return tell({ step: "failed", why: "What came was no exercise." });
      else {
        const again = await mind.think({ system, text, signal });
        if (signal.aborted) return;
        if (again.wrong) return tell({ step: "failed", why: again.wrong });
        p = partsOf(again.answer);
      }
    }
  }
  /** Tries the tests on the solution and on the empty beginning, in a box. What is not right, in words for the one who wrote it. */
  private async tried(p: Parts, lang: MadeLang, signal: AbortSignal): Promise<string> {
    const { rehearse } = this.app.use<{
      rehearse: (dir: string, lang: MadeLang, code: string, tests: string, signal: AbortSignal) => Promise<Checked>;
    }>("practice");
    if (lang === "c")
      for (const k of ["starter", "solution", "tests"] as const) {
        const why = lookC(p[k]);
        if (why) return `Nothing was run, because of the ${k}: ${why}. That is not allowed here.`;
      }
    const go = async (code: string) => {
      const dir = mkdtempSync(join(tmpdir(), "ocsr-made-"));
      try {
        return await rehearse(dir, lang, code, p.tests, signal);
      } finally {
        wipe(dir);
      }
    };
    const [good, empty] = await Promise.all([go(p.solution), go(p.starter)]);
    if (good.broken) return `The tests could not be run on your own solution:\n${good.broken}${problems(good)}`;
    const bad = good.results.filter((r) => !r.ok);
    if (bad.length)
      return `Your own solution did not pass these tests:\n${bad
        .map((r) =>
          [
            `- ${r.id}`,
            r.call && `  called ${r.call}`,
            r.got !== undefined && `  got ${r.got}`,
            r.want !== undefined && `  expected ${r.want}`,
            (r.error || r.message) && `  ${[r.error, r.message].filter(Boolean).join(": ")}`,
          ]
            .filter(Boolean)
            .join("\n"),
        )
        .join("\n")
        .slice(0, 5000)}`;
    if (good.total < 3) return "There are fewer than three tests.";
    if (empty.broken) return `The empty starter cannot be loaded with the tests:\n${empty.broken}${problems(empty)}`;
    const free = empty.results.filter((r) => r.ok);
    if (free.length > Math.floor(empty.total / 3))
      return `These tests pass although nothing has been written yet, so they check nothing:\n${free.map((r) => "- " + r.id).join("\n")}`;
    if (good.ms > 15_000) return "The tests take too long.";
    return "";
  }
}
const problems = (c: Checked) =>
  c.problems?.length ? "\n" + c.problems.map((x) => `line ${x.line}: ${x.message}`).join("\n") : "";
const written = (p: Parts) =>
  `TITLE: ${p.title}\n=== TASK\n${p.task}\n${p.hints.map((h) => `=== HINT\n${h}\n`).join("")}=== STARTER\n${p.starter}=== SOLUTION\n${p.solution}=== TESTS\n${p.tests}`;

export default function (app: App) {
  const maker = new Maker(app);
  app.offer("made", maker);
  app.route("GET", "/api/made", () => maker.list());
  app.route("GET", "/api/made/making/:id", (c) => maker.making(c.params.id));
  app.route("POST", "/api/made/making/:id/again", (c) => maker.again(c.params.id));
  app.route("DELETE", "/api/made/making/:id", (c) => (maker.stop(c.params.id), { ok: true }));
  app.route("DELETE", "/api/made/kept/:name", (c) => (maker.drop(c.params.name), { ok: true }));
  app.route("POST", "/api/made", async (c) => {
    const { about, text, quiz, lang, wish } = await c.json<{
      about: About;
      text?: string;
      quiz?: string;
      lang: MadeLang;
      wish?: Wish;
    }>();
    if (typeof about?.title !== "string" || typeof about.scope !== "string") throw new Fail(400, "About what?");
    const kept = wish?.like && maker.has(wish.like) ? join(maker.dir, wish.like.slice(5), "material.txt") : "";
    const material =
      text ??
      (quiz && app.use<{ text: (id: string) => string | undefined }>("quiz").text(String(quiz))) ??
      (kept && existsSync(kept) ? readFileSync(kept, "utf8") : "");
    if (material.trim().length < 200)
      throw new Fail(422, "There is too little text here to make an exercise of. Choose a longer stretch.");
    return maker.start({ about, text: thin(material), lang: lang === "c" ? "c" : "python", wish });
  });
}
