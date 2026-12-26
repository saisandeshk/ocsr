// "Follow a course": what is found in real pages, how it is kept, and what the server makes of it. The pages in fixtures/courses are
// the lines that shared/outline.ts read in them, without long texts.
import assert from "node:assert/strict";
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { createServer, request, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { join } from "node:path";
import { after, before, describe, it, test } from "node:test";
import { courseOf, elsewhere, kindOf, playlist, summary, SURE, titled, type Course } from "../shared/course.ts";
import { outline, type Outline } from "../shared/outline.ts";
import { addressOf } from "../shared/web.ts";
import { Run } from "../client/src/features/course/run.ts";
import { clean, renewed } from "../server/modules/courses/kept.ts";
import { lineOf } from "../server/modules/courses/line.ts";
import type { Atlas } from "../shared/types.ts";
import { startDesk, type Desk } from "./lib/desk.ts";

const dir = join(import.meta.dirname, "fixtures/courses");
const page = (name: string): Outline => JSON.parse(readFileSync(join(dir, name + ".json"), "utf8"));
const stepsOf = (c: Course) => c.stages.flatMap((g) => g.steps);
/** A step in short: "3 Architectures, hyperparameters: slides". */
const told = (c: Course) =>
  stepsOf(c).map((s) => `${s.no ? s.no + " " : ""}${s.title}: ${[...new Set(s.links.map((l) => l.kind))].join(", ")}`);

describe("real courses", () => {
  // What there is, in how many stages, how the first of them is called, and some steps of it.
  const all: Record<string, [title: string, what: string, stages: number, first: string, ...steps: string[]]> = {
    cs336: [
      "CS336: Language Modeling from Scratch",
      "19 lectures and 5 assignments",
      10,
      "Week 1",
      "3 Architectures, hyperparameters: slides",
      "Assignment 1: Basics: assignment, code",
    ],
    cs224n: [
      "CS224N: Natural Language Processing with Deep Learning",
      "19 lectures, 4 assignments and 3 tutorials",
      10,
      "Week 1",
      "Word Vectors: slides, notes, reading",
    ],
    "cs231n-19": [
      "CS231n: Convolutional Neural Networks for Visual Recognition",
      "17 lectures, 4 assignments and 3 tutorials",
      9,
      "Week 1",
    ],
    cs61a: [
      "CS 61A: Structure and Interpretation of Computer Programs",
      "38 lectures, 30 assignments and 13 tutorials",
      15,
      "Week 1",
    ],
    "cs61b-24": ["CS 61B Fall 2024", "39 lectures, 20 assignments and 12 tutorials", 15, "Week 1"],
    data8: [
      "Data 8: Foundations of Data Science",
      "43 lectures and 27 assignments",
      16,
      "Week 1",
      "3 Tables: slides, code, reading",
    ],
    "xv6-22": ["6.1810: Operating System Engineering", "23 lectures and 10 labs", 13, "Week 1"],
    "6s081-19": ["6.S081: Operating System Engineering", "21 lectures and 10 labs", 14, "Week 1"],
    "15445": [
      "CMU 15-445/645: Intro to Database Systems (Fall 2024)",
      "26 lectures, 5 projects and 5 assignments",
      14,
      "Week 1",
    ],
    "15213": ["15-213/15-513/14-513 Introduction to Computer Systems", "26 lectures and 17 tutorials", 14, "Week 1"],
    fsdl: ["Full Stack Deep Learning - 2022 Course", "9 lectures, 7 labs and 1 project", 11, "Week 1"],
    nand2tetris: ["nand2tetris", "12 projects", 2, "Part I: Hardware"],
    missing: ["The Missing Semester of Your CS Education", "19 lectures", 2, "Syllabus"],
    fastai: ["Practical Deep Learning", "37 lessons", 3, "Part 1"],
    lox: ["Crafting Interpreters", "32 chapters", 4, "I. Welcome", "4 Scanning: page"],
    d2l: ["Dive into Deep Learning", "248 chapters", 31, "Preface"],
    ostep: ["Operating Systems: Three Easy Pieces", "66 chapters", 6, "Intro"],
    eloquent: ["Eloquent JavaScript", "21 chapters", 3, "Part 1: Language", "Higher-order Functions: page"],
    odin: ["Foundations Course", "43 lessons", 6, "Introduction"],
    karpathy: ["Neural Networks: Zero To Hero", "8 videos", 1, "Videos"],
    hanlab: [
      "TinyML and Efficient Deep Learning Computing",
      "23 videos, 1 lab and 1 project",
      1,
      "Videos",
      "Knowledge Distillation: video, slides",
    ],
    introdl: ["Introduction to Deep Learning", "10 lectures and 3 labs", 1, "Lectures", "2 Deep Sequence Modeling: "],
    // Every week has a small table of its own below its name.
    "cs61a-26": [
      "CS 61A: Structure and Interpretation of Computer Programs",
      "40 lectures, 26 assignments and 12 tutorials",
      15,
      "Week 1",
      "1 Welcome: page, slides",
      "5 Environments: page, video, slides",
    ],
    // Its weeks stand in the middle of a long menu.
    cs50: ["CS50’s Introduction to Computer Science", "12 weeks", 1, "Weeks", "1 C: page", "10 Cybersecurity: page"],
    cs186: [
      "CS 186",
      "26 lectures, 13 tutorials and 7 projects",
      15,
      "To begin with",
      "Discussion: B+ Trees: slides, assignment, solutions",
    ],
    "ocw6006-videos": ["Introduction to Algorithms", "21 lectures and 8 tutorials", 1, "Lectures", "4 Hashing: video"],
  };
  for (const [name, [title, what, stages, first, ...steps]] of Object.entries(all))
    it(name, () => {
      const c = courseOf(page(name));
      assert.deepEqual([c.title, summary(c.stages), c.stages.length, c.stages[0].title], [title, what, stages, first]);
      assert.ok(c.sure >= SURE, `sure is ${c.sure}`);
      for (const s of steps) assert.ok(told(c).includes(s), `${s}\nis not in\n${told(c).slice(0, 12).join("\n")}`);
      for (const s of stepsOf(c)) {
        assert.ok(s.title && s.title === s.title.trim(), "a step without a title");
        for (const l of s.links) assert.match(l.url, /^https?:/);
      }
    });
  it("the contents of a book in a page of their own, where the numbers are hidden from those who listen", () => {
    const c = courseOf(page("rusttoc"));
    assert.equal(summary(c.stages), "90 chapters");
    assert.equal(c.stages.length, 22);
  });
  it("a course that one takes elsewhere has its weeks, and is not offered without being asked", () => {
    const c = courseOf(page("coursera"));
    assert.equal(summary(c.stages), "3 weeks");
    assert.ok(c.sure < SURE);
  });
  it("a course on several pages is put together", () => {
    const home = page("ocw6006");
    assert.equal(stepsOf(courseOf(home)).length, 0);
    assert.equal(elsewhere(home).length, 4);
    const c = courseOf(home, [page("ocw6006-videos"), page("ocw6006-notes"), page("ocw6006-a")]);
    assert.equal(c.title, "Introduction to Algorithms");
    assert.ok(told(c).includes("4 Hashing: video, notes"));
    assert.deepEqual(
      c.stages.map((g) => g.title),
      ["Lectures", "Tutorials", "Assignments"],
    );
  });
  it("what is no course is not taken for one", () => {
    const not = readdirSync(dir).filter((f) => f.startsWith("not-"));
    assert.ok(not.length > 7);
    for (const f of not) {
      const { sure } = courseOf(page(f.replace(".json", "")));
      assert.ok(sure < SURE, `${f}: ${sure}`);
    }
  });
  it("links to places on the page itself are its own contents, and no steps", () => {
    const list = Array.from(
      { length: 30 },
      (_, i) => `<li><a href="#s${i}">${i + 1}.1 Shell syntax ${i}</a></li>`,
    ).join("");
    const c = courseOf(
      outline(`<title>A manual</title><h1>Table of contents</h1><ul>${list}</ul>`, "https://x.org/m.html"),
    );
    assert.equal(stepsOf(c).length, 0);
  });
  it("the first column says what the rows are, and two schedules become one by their days", () => {
    const table = (head: string[], rows: string[][]) =>
      `<table><tr>${head.map((h) => `<th>${h}</th>`).join("")}</tr>${rows.map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("")}</table>`;
    const five = [1, 2, 3, 4, 5];
    const day = (n: number) => `Monday, Sep ${2 + 7 * n - 7}`;
    const c = courseOf(
      outline(
        `<title>CS901: Tests</title><h1>CS901: Tests</h1>` +
          table(["Lecture", "Date", "Topics", "Slides"], five.map((n) => [`${n}`, day(n), `Topic ${"ABCDE"[n - 1]}`, `<a href="/lec${n}.pdf">pdf</a>`])) + // prettier-ignore
          table(["Recitation", "Date", "Topics", "Materials"], five.map((n) => [`R${n}`, day(n), `Practice ${"ABCDE"[n - 1]}`, `<a href="/r${n}.pdf">sheet</a>`])) + // prettier-ignore
          table(["Assignment", "Due", "Description", "Links"], [["HW1", "Oct 1", "Sorting", `<a href="/hw1.pdf">writeup</a>`], ["HW2", "Oct 2", "Graphs", ""], ["HW3", "Oct 3", "Flows", `<a href="/hw3.pdf">writeup</a>`], ["HW4", "Oct 4", "Cuts", `<a href="/hw4.pdf">writeup</a>`]]), // prettier-ignore
        "https://x.edu/cs901/",
      ),
    );
    assert.equal(summary(c.stages), "5 lectures, 5 tutorials and 3 assignments");
    assert.deepEqual(
      c.stages[1].steps.map((s) => s.title),
      ["Topic B", "Practice B"],
    );
    assert.ok(stepsOf(c).some((s) => s.title === "HW1: Sorting" && s.what === "assignment"));
  });
  it("a worksheet and its solution belong to the section above them", () => {
    const row = (n: number) =>
      `<tr><td>${n}</td><td><a href="/lec${n}.pdf">${n}. Topic ${"ABCD"[n]}</a></td><td>Joins ${"ABCD"[n]}<br>(<a href="/s${n}">Slides</a>)<br>(<a href="/w${n}">WS</a>) (<a href="/a${n}">Sol</a>)</td></tr>`;
    const c = courseOf(
      outline(
        `<title>CS902</title><table><tr><th>Week</th><th>Lecture</th><th>Discussion</th></tr>${[0, 1, 2, 3].map(row).join("")}</table>`,
        "https://x.edu/cs902/",
      ),
    );
    assert.deepEqual(told(c).slice(0, 2), ["0 Topic A: slides", "Discussion: Joins A: slides, assignment, solutions"]);
  });
  it("a chapter whose sections are only places on its page is itself the step", () => {
    const chapter = (n: number) =>
      `<li><a href="ch${n}.html">${n}. ${["Modules", "Classes", "Errors", "Input", "Lists"][n - 1]}</a><ul>${[1, 2, 3].map((k) => `<li><a href="ch${n}.html#s${k}">${n}.${k}. Section ${"ABC"[k - 1]}</a></li>`).join("")}</ul></li>`;
    const c = courseOf(
      outline(`<h1>The Tutorial</h1><ul>${[1, 2, 3, 4, 5].map(chapter).join("")}</ul>`, "https://x.org/tutorial/"),
    );
    assert.deepEqual([c.stages.length, summary(c.stages)], [1, "5 chapters"]);
    assert.deepEqual(told(c).slice(0, 2), ["1 Modules: page", "2 Classes: page"]);
    assert.ok(c.sure >= SURE);
  });
  it("a number on a line of its own belongs to the title below it", () => {
    const rows = Array.from(
      { length: 12 },
      (_, i) => `<li><div>0.${i + 1}</div><div><a href="/part-${i}/">Topic ${"ABCDEFGHIJKL"[i]}</a></div></li>`,
    ).join("");
    const c = courseOf(
      outline(`<title>A tutorial</title><h1>A tutorial</h1><h2>Chapter 0</h2><ul>${rows}</ul>`, "https://x.org/"),
    );
    assert.deepEqual(told(c).slice(8, 11), ["0.9 Topic I: reading", "0.10 Topic J: reading", "0.11 Topic K: reading"]);
  });
});

describe("playlists", () => {
  const list = (name: string) =>
    playlist("https://www.youtube.com/playlist?list=PLxxxxxxxxxx", page("list-" + name) as any);
  it("have their numbers, their lengths, and titles that do not all begin alike", () => {
    const c = list("cs336");
    assert.equal(summary(c.stages), "17 lectures");
    assert.deepEqual(
      stepsOf(c)
        .slice(0, 5)
        .map((s) => `${s.no} ${s.title}`),
      [
        "1 Overview and Tokenization",
        "2 Pytorch, Resource Accounting",
        "3 Architectures, Hyperparameters",
        "4 Mixture of experts",
        "5 GPUs",
      ],
    );
    for (const s of stepsOf(c)) assert.ok(s.links[0].seconds! > 600);
  });
  it("keep a title whole that belongs to one video", () => {
    assert.ok(stepsOf(list("karpathy")).some((s) => s.title === "Building makemore Part 2: MLP"));
    assert.equal(stepsOf(list("b3nn"))[0].title, "But what is a neural network?");
    assert.equal(stepsOf(list("cs224n"))[1].title, "Neural Classifiers");
  });
  it("leave out what nobody can watch", () => {
    const items = ["[Private video]", "One", "[Deleted video]", "Two", "Three"].map((title, i) => ({
      id: `abcdefghij${i}`,
      title,
    }));
    assert.deepEqual(
      stepsOf(playlist("https://x", { title: "T", items })).map((s) => s.title),
      ["One", "Two", "Three"],
    );
  });
});

describe("words and addresses", () => {
  it("titles lose their numbers, dates and deadlines", () => {
    const say = (t: string) => {
      const { title, no, what } = titled(t);
      return [title, no, what];
    };
    assert.deepEqual(say("Lecture 3: Hashing"), ["Hashing", "3", "lecture"]);
    assert.deepEqual(say("Lec 07 - Virtual Memory (due 1/19)"), ["Virtual Memory", "7", "lecture"]);
    assert.deepEqual(say("Assignment 2: Systems"), ["Assignment 2: Systems", "2", "assignment"]);
    assert.deepEqual(say("Tue, Jan 9: Overview"), ["Overview", undefined, undefined]);
    assert.deepEqual(say("3 ways to sort"), ["3 ways to sort", undefined, undefined]);
  });
  it("links are told by their address, and by their words", () => {
    const kind = (url: string, text = "") => kindOf(url, text);
    assert.equal(kind("https://youtu.be/aircAruvnKk"), "video");
    assert.equal(kind("https://x.edu/a/lec03.pdf"), "slides");
    assert.equal(kind("https://arxiv.org/abs/1706.03762", "Attention Is All You Need"), "reading");
    assert.equal(kind("https://colab.research.google.com/drive/1"), "notebook");
    assert.equal(kind("https://github.com/a/b"), "code");
    assert.equal(kind("https://x.edu/hw3-sol.pdf"), "solutions");
    assert.equal(kind("https://x.edu/lessons/problem-solving"), "page");
    for (const no of ["https://forms.gle/x", "https://x.zoom.us/j/1", "https://edstem.org/us/1"])
      assert.equal(kind(no, "here"), null);
  });
  it("the same thing has one address", () => {
    const same = (a: string, b: string) => assert.equal(addressOf(a), addressOf(b));
    same("https://youtu.be/aircAruvnKk?t=30", "https://www.youtube.com/watch?v=aircAruvnKk&list=PLZHQObOWTQDNU6R1");
    same("http://www.x.org/a/index.html#top", "https://x.org/a/");
    assert.notEqual(addressOf("https://x.org/#/lecture/2"), addressOf("https://x.org/#/lecture/3"));
  });
});

describe("which line it is on", () => {
  const topic = (title: string, paths: string[], ...at: [string, string][]) => ({
    title,
    paths,
    resources: at.map(([title, url]) => ({ title, url })),
  });
  const atlas = {
    paths: [
      { id: "core", name: "Core CS", tagline: "From programming to the operating system", topics: ["ds", "db"] },
      { id: "data", name: "Database Systems", tagline: "Storage and queries", topics: ["db", "query"] },
      { id: "plc", name: "Languages & Compilers", tagline: "Interpreters and types", topics: ["comp"] },
    ],
    topics: {
      ds: topic("Data Structures", ["core"], ["CS 61B: Data Structures", "https://fa25.structures.es/"]),
      db: topic("Databases", ["core", "data"], ["Intro to Databases, lectures 1-2", "https://db.edu/fall/schedule"]),
      query: topic("Queries", ["data"], ["Intro to Databases, the rest", "https://db.edu/fall/schedule"]),
      comp: topic("Compilers", ["plc"], ["Compilers", "https://big.edu/~ann/compilers"]),
    },
  } as unknown as Atlas;
  const line = (title: string, url: string, ...steps: string[]) =>
    lineOf(atlas, { title, url, stages: [{ title: "", steps: steps.map((title) => ({ title, links: [] })) }] });
  it("that of the stations which name it, in another term too", () => {
    assert.equal(line("Data Structures", "https://sp24.structures.es/"), "core");
    assert.equal(line("CS61B Spring 2030", "https://elsewhere.edu/"), "core");
    assert.equal(line("Intro to Databases", "https://db.edu/fall/schedule"), "data", "two of its stations are there");
  });
  it("else the one whose words it uses, and none when there are none", () => {
    assert.equal(line("Writing interpreters", "https://x.org/", "Types", "Scanning"), "plc");
    assert.equal(line("Pottery", "https://big.edu/~bob/pottery", "Clay", "Glaze"), undefined);
  });
});

it("a list in a list in a list is read in a moment, however deep it goes", () => {
  // Below a thread of comments each answer is a list in the one before.
  const html = `<ul>${Array.from({ length: 20 }, (_, i) => `<li><a href="/l${i}">Lecture ${i}: words</a><ul>`).join("")}`;
  const t = performance.now();
  courseOf(outline(html, "https://x.org/"));
  assert.ok(performance.now() - t < 1000, "and not twice as long at each level");
});

describe("a video that is watched", () => {
  const play = (r: Run, from: number, to: number, length: number) => {
    let done = false;
    for (let at = from; at <= to; at += 5) done = r.to(at, length) || done;
    return done;
  };
  it("is done near its end, and not by a leap to it", () => {
    const r = new Run();
    assert.equal(play(r, 0, 900, 1000), false);
    assert.equal(play(r, 900, 970, 1000), true);
    const leap = new Run();
    assert.equal(play(leap, 0, 20, 1000), false);
    assert.equal(play(leap, 950, 1000, 1000), false);
    assert.equal(new Run().to(0, 0), false, "its length is not known yet");
  });
  it("goes on where it was left the day before", () => assert.equal(play(new Run(), 600, 1000, 1000), true));
});

describe("a route that is kept", () => {
  const link = (url: string, title = "") => ({ kind: "page" as const, title, url });
  const course = (...stages: [string, [string, ...string[]][]][]): Course => ({
    url: "https://x.org/c",
    title: "C",
    sure: 1,
    stages: stages.map(([title, steps]) => ({
      title,
      steps: steps.map(([title, ...urls]) => ({ title, links: urls.map((u) => link("https://x.org/" + u)) })),
    })),
  });
  const first = course(
    [
      "Week 1",
      [
        ["Sorting", "a", "a.pdf"],
        ["Hashing", "b"],
      ],
    ],
    ["Week 2", [["Trees"]]],
  );
  const kept = clean(first, "c");
  const names = (k: typeof kept) => k.stages.map((g) => `${g.title}: ${g.steps.map((s) => s.title).join(", ")}`);
  it("has a name for the progress of every step, and none twice", () => {
    const keys = kept.stages.flatMap((g) => g.steps.map((s) => s.key));
    assert.deepEqual(keys, ["link/x.org-a@all", "link/x.org-b@all", "own/c/trees"]);
    const twice = clean(
      course([
        "A",
        [
          ["One", "a"],
          ["Two", "a"],
        ],
      ]),
      "c",
    );
    assert.equal(new Set(twice.stages[0].steps.map((s) => s.key)).size, 2);
    for (const k of [...keys, clean(course(["A", [["Long", "a".repeat(600)]]]), "c").stages[0].steps[0].key])
      assert.match(k, /^(?=.{1,240}$)[a-z0-9][\w.+@:-]*(\/[\w.+@:-]+)*$/i);
  });
  it("gets what is new, where it belongs", () => {
    const now = course(
      [
        "Week 1",
        [
          ["Sorting", "a", "a.pdf", "a.mp4"],
          ["Heaps", "h"],
          ["Hashing", "b"],
        ],
      ],
      ["Week 2", [["Trees", "t"]]],
      ["Week 3", [["Graphs", "g"]]],
    );
    const { kept: k, more } = renewed(kept, now, "c");
    assert.deepEqual(names(k), ["Week 1: Sorting, Heaps, Hashing", "Week 2: Trees", "Week 3: Graphs"]);
    assert.deepEqual(more, { steps: ["Heaps", "Graphs"], links: 2 });
    assert.equal(k.stages[1].steps[0].key, "own/c/trees", "the key stays when the first link comes");
    assert.deepEqual(renewed(k, now, "c").more, { steps: [], links: 0 });
  });
  it("keeps what the reader has named, moved and left out", () => {
    const [w1, w2] = structuredClone(kept.stages);
    const [sorting, hashing] = w1.steps;
    sorting.title = "Sorting, the hard one";
    const mine = clean(
      {
        ...kept,
        left: [addressOf("https://x.org/b"), addressOf("https://x.org/a.pdf")],
        stages: [
          { title: "First", steps: [] },
          { ...w2, steps: [...w2.steps, { ...sorting, links: [sorting.links[0]] }] },
        ],
      },
      "c",
      kept,
    );
    assert.ok(hashing);
    const { kept: k, more } = renewed(mine, first, "c");
    assert.deepEqual(names(k), ["First: ", "Week 2: Trees, Sorting, the hard one"]);
    assert.deepEqual(more, { steps: [], links: 0 });
    assert.equal(k.stages[1].steps[1].links.length, 1);
  });
  it("a long one is compared in a moment", () => {
    const long = (from: number) =>
      course(["A", Array.from({ length: 3000 }, (_, i) => [`Lecture about ${from + i}`, `l${from + i}`])]);
    const mine = clean(long(0), "c");
    const t = performance.now();
    assert.equal(renewed(mine, long(1500), "c").more.steps.length, 1500);
    assert.ok(performance.now() - t < 1000);
  });
  it("nothing goes away when the page has less", () => {
    assert.deepEqual(names(renewed(kept, course(["Week 2", [["Trees"]]]), "c").kept), names(kept));
  });
  it("takes only what it can use", () => {
    const odd = clean(
      {
        title: 7,
        url: "javascript:alert(1)",
        stages: [
          {
            steps: [
              {
                title: "x",
                links: [{ url: "javascript:1" }, { url: "file:///etc/passwd" }, { as: "files", ref: "a" }, null],
              },
              {},
              null,
            ],
          },
          null,
        ],
      },
      "c",
    );
    assert.equal(odd.title, "7");
    assert.equal(odd.url, undefined);
    assert.deepEqual(
      odd.stages[0].steps.map((s) => [s.title, s.links.length]),
      [["x", 0]],
    );
    assert.throws(() => clean("no", "c"));
  });
});

describe("on the desk", () => {
  let d: Desk;
  let web: Server;
  let at = "";
  let lectures = 4;
  before(async () => {
    web = createServer((q, r) => {
      r.setHeader("content-type", "text/html");
      const rows = Array.from({ length: lectures }, (_, i) => {
        const n = i + 1;
        return `<tr><td>Jan ${n * 2}</td><td>Lecture ${n}: Topic ${"ABCDEFGH"[i]}</td><td><a href="/lec${n}.pdf">slides</a> <a href="https://youtu.be/abcdefghij${n}">video</a></td></tr>`;
      }).join("");
      if (q.url === "/course")
        r.end(
          `<title>CS900: Tests</title><h1>CS900: Tests</h1><table><tr><th>Date</th><th>Topic</th><th>Materials</th></tr>${rows}</table>`,
        );
      else if (q.url === "/blank") r.end("<title>Nothing</title>");
      else r.writeHead(404).end("no");
    }).listen(0, "127.0.0.1");
    await new Promise((done) => web.once("listening", done));
    at = `http://127.0.0.1:${(web.address() as AddressInfo).port}`;
    d = await startDesk({ env: { OCSR_ALLOW_PRIVATE: "1" } });
  });
  after(async () => {
    web.close();
    await d.stop();
  });
  const follow = async () => {
    const { data } = await d.api("POST", "/routes/read", { url: at + "/course" });
    return (await d.api("POST", "/routes", { ...data.course, path: data.path })).data;
  };
  test("a page is read, followed, read again, and changed", async () => {
    const read = await d.api("POST", "/routes/read", { url: at + "/course" });
    assert.equal(summary(read.data.course.stages), "4 lectures");
    const r = await follow();
    assert.equal(r.id, "cs900-tests");
    assert.equal(r.own.url, at + "/course");
    assert.ok(existsSync(join(d.home, "routes/cs900-tests.json")));

    lectures = 5;
    const again = (await d.api("POST", `/routes/${r.id}/again`, {})).data;
    assert.deepEqual([again.steps, again.links], [["Topic E"], 0]);

    const late = await d.api("PUT", `/routes/${r.id}`, { ...r, changed: r.own.changed });
    assert.equal(late.status, 409, "it was changed meanwhile");
    const now = again.route;
    const put = await d.api("PUT", `/routes/${r.id}`, {
      ...now,
      title: "Mine",
      stages: now.stages.slice(0, 1),
      changed: now.own.changed,
    });
    assert.equal(put.data.title, "Mine");
    assert.equal(put.data.own.url, at + "/course");
  });
  test("what is open is added once, at the end", async () => {
    const { data: r } = await d.api("POST", "/routes", { title: "For the exam", stages: [] });
    const link = { kind: "video", title: "", url: "https://youtu.be/aircAruvnKk" };
    const one = (await d.api("POST", `/routes/${r.id}/add`, { link, title: "Networks" })).data;
    assert.equal(one.route.stages[0].steps[0].title, "Networks");
    const two = (
      await d.api("POST", `/routes/${r.id}/add`, {
        link: { ...link, url: "https://www.youtube.com/watch?v=aircAruvnKk&t=9s" },
      })
    ).data;
    assert.deepEqual([two.had, two.key], [true, one.key]);
    assert.equal((await d.api("POST", `/routes/${r.id}/add`, { link: { url: "about:blank" } })).status, 400);
    const own = { kind: "page", as: "lesson", ref: "computer-systems/linked-structures", title: "Linked structures" };
    assert.equal(
      (await d.api("POST", `/routes/${r.id}/add`, { link: own })).data.route.stages[0].steps[1].links[0].key,
      own.ref,
    );
  });
  test("two windows at the same moment: both things are added, and of two changes one is refused", async () => {
    const { data: r } = await d.api("POST", "/routes", { title: "Two windows", stages: [] });
    /** Over a tunnel a request arrives in pieces: first who asks for what, and then with what. */
    const slowly = (method: string, path: string, body: object) =>
      new Promise<number>((done, fail) => {
        const q = request(`${d.base}/api${path}`, { method, headers: { Authorization: "Bearer " + d.key } }, (a) =>
          a.resume().on("end", () => done(a.statusCode!)),
        );
        q.on("error", fail).flushHeaders();
        setTimeout(() => q.end(JSON.stringify(body)), 150);
      });
    const now = async () => (await d.api("GET", "/routes")).data.routes.find((x: any) => x.id === r.id);
    const add = (n: number) => slowly("POST", `/routes/${r.id}/add`, { title: "P" + n, link: { url: `${at}/${n}` } });
    assert.deepEqual(await Promise.all([add(1), add(2)]), [200, 200]);
    const { own, stages } = await now();
    assert.deepEqual(stages[0].steps.map((s: any) => s.title).toSorted(), ["P1", "P2"]);
    const put = (title: string) => slowly("PUT", "/routes/" + r.id, { title, stages, changed: own.changed });
    assert.deepEqual((await Promise.all([put("One"), put("Other")])).toSorted(), [200, 409]);
  });
  test("a page that takes long to read holds up nobody else", async () => {
    let over = false;
    const t = performance.now();
    const read = d
      .api("POST", "/routes/read", { url: at + "/x", html: "<div>".repeat(280) + "<div>x</div>".repeat(60_000) })
      .finally(() => (over = true));
    let slowest = 0;
    while (!over) {
      const from = performance.now();
      await fetch(d.base + "/health");
      slowest = Math.max(slowest, performance.now() - from);
      await new Promise((r) => setTimeout(r, 20));
    }
    assert.equal((await read).status, 200);
    const all = performance.now() - t;
    assert.ok(slowest < all / 3, `${Math.round(slowest)} of ${Math.round(all)} ms`);
  });
  test("a broken file harms no other, and says why it is not there", async () => {
    mkdirSync(join(d.home, "routes"), { recursive: true });
    writeFileSync(join(d.home, "routes/broken.json"), "{ not json");
    writeFileSync(
      join(d.home, "routes/by-hand.json"),
      JSON.stringify({ title: "By hand", stages: [{ title: "A", steps: [{ title: "B" }] }] }),
    );
    const { routes, broken } = (await d.api("GET", "/routes")).data;
    assert.ok(routes.some((r: any) => r.id === "by-hand" && r.stages[0].steps[0].key === "own/by-hand/b"));
    assert.deepEqual(
      broken.map((b: any) => b.file),
      ["routes/broken.json"],
    );
  });
  test("a deleted route goes to the trash, and its workspace stays", async () => {
    const r = await follow();
    const { data: w } = await d.api("POST", "/workspaces", {
      name: r.title,
      route: r.id,
      sources: [
        { id: "p", kind: "route", ref: r.id, title: r.title },
        { id: "s", kind: "site", url: at, title: "S" },
      ],
    });
    assert.equal((await d.api("DELETE", `/routes/${r.id}`)).status, 200);
    const left = (await d.api("GET", `/workspaces/${w.id}`)).data;
    assert.deepEqual([left.route, left.sources.map((s: any) => s.id), left.active], [undefined, ["s"], "s"]);
    assert.ok(readdirSync(join(d.home, "trash")).some((f) => f.startsWith(`route-${r.id}-`)));
    assert.equal((await d.api("DELETE", `/routes/${r.id}`)).status, 404);
    assert.equal((await d.api("DELETE", "/routes/..%2Fconfig")).status, 404);
  });
  test("a page without a course, one that is gone, and no page at all", async () => {
    const ask = (url: unknown) => d.api("POST", "/routes/read", { url });
    assert.deepEqual((await ask(at + "/blank")).data.course.stages, []);
    assert.equal((await ask(at + "/gone")).status, 502);
    assert.equal((await ask("ftp://x")).status, 400);
    assert.equal((await ask(undefined)).status, 400);
  });
  test("what was done on a route is told among the days", async () => {
    const r = await follow();
    const s = r.stages[0].steps[0];
    await d.api("PATCH", "/progress", { [s.key]: { read: true }, [s.links[0].key]: { read: true } });
    const did = (await d.api("GET", "/days")).data.days[0].did;
    assert.deepEqual(
      did.map((x: any) => [x.title, x.what]),
      [["Topic A", "read"]],
    );
  });
});
