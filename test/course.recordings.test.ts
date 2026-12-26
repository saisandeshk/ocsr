// The recordings of a course: which video of a playlist is which lecture, in real courses and in made ones, and how a route keeps them.
import assert from "node:assert/strict";
import { mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { homedir } from "node:os";
import { join } from "node:path";
import { describe, it, test } from "node:test";
import { clean, renewed } from "../server/modules/courses/kept.ts";
import { recorded } from "../server/modules/courses/recordings.ts";
import { readList, readPanel, readShelf } from "../server/modules/web.ts";
import { courseOf, titled, type Course } from "../shared/course.ts";
import type { Outline } from "../shared/outline.ts";
import { fitting, pair, placesIn, yearIn } from "../shared/recordings.ts";
import { startDesk } from "./lib/desk.ts";

type List = { title: string; items: { id: string; title: string; seconds?: number }[] };
const fixture = (name: string) =>
  JSON.parse(readFileSync(join(import.meta.dirname, "fixtures/courses", name + ".json"), "utf8"));
const page = (name: string): Outline => fixture(name);
const list = (name: string): List => fixture("list-" + name);
const stepsOf = (c: Course) => c.stages.flatMap((g) => g.steps);

/** What the lectures of a page get out of a playlist: "Architectures < Lecture 3: Architectures", and what is left of it. */
function put(name: string, tapes: List) {
  const o = page(name);
  const c = courseOf(o);
  const { found, rest } = pair(stepsOf(c), tapes, { title: c.title, term: placesIn([o], c).term });
  const named = new Map(
    tapes.items.map((x) => [`https://www.youtube.com/watch?v=${x.id}`, x.title.split(" | ").at(-1)]),
  );
  return {
    found: found.map(({ step, links }) => `${step.title} < ${links.map((l) => named.get(l.url)).join(" + ")}`),
    called: found.map((f) => f.links[0].title),
    rest: rest.map((s) => s.title),
  };
}
/** The same for lectures and videos that are only named. How many videos are left comes last. */
function names(lectures: string[], tapes: string[], title = "Recordings", term?: string): [string[], number] {
  const steps = lectures.map((t) => {
    const { title, no, what } = titled(t);
    return { title, no, what, links: [] };
  });
  const items = tapes.map((title, i) => ({ id: `abcdefgh${String(i).padStart(3, "0")}`, title }));
  const { found, rest } = pair(steps, { title, items }, { term });
  const pairs = found.flatMap((f) =>
    f.links.map((l) => `${lectures[steps.indexOf(f.step)]} < ${tapes[Number(l.url.slice(-3))]}`),
  );
  return [pairs, rest.length];
}

describe("the videos of a playlist", () => {
  it("go to the lectures of their course", () => {
    const o = page("cs336-26");
    assert.deepEqual(placesIn([o], courseOf(o)), {
      lists: ["https://www.youtube.com/playlist?list=PLoROMvodv4rMqXOcazWaTUHhq-yembLCV"],
      term: "spring 2026",
    });
    const { found, called, rest } = put("cs336-26", list("cs336-26"));
    assert.equal(found.length, 18);
    assert.deepEqual(rest, []);
    assert.ok(
      called.every((t) => t === ""),
      "it is this year, so there is nothing to say of it",
    );
    assert.equal(found[3], "Attention alternatives and mixture of experts < Lecture 4: Attention Alternatives");
    // The eighteenth was not recorded, and the last video has no number.
    assert.equal(found[17], "Guest lecture: Dan Fu < Guest Lecture: Dan Fu");
    assert.ok(!found.some((f) => f.includes("Selsam")));
  });
  it("of another year are found where the lectures have changed places, and say their year", () => {
    const { found, rest } = put("cs231n-19", list("cs231n-17"));
    assert.equal(found.length, 12);
    for (const f of [
      "Deep Learning Hardware and Software < Lecture 8 | Deep Learning Software",
      "Training Neural Networks, part I < Lecture 6 | Training Neural Networks I",
      "Training Neural Networks, part II < Lecture 7 | Training Neural Networks II",
      "Generative Models < Lecture 13 | Generative Models",
    ])
      assert.ok(found.includes(f.replace(/< .* \| /, "< ")), f);
    assert.equal(rest.length, 3);

    const old = put("6s081-19", list("6s081"));
    assert.ok(old.called.every((t) => t.endsWith(" (2020)")));
    assert.ok(old.found.some((f) => /^sleep&wakeup < .*Lecture 13 Sleep & Wakeup/.test(f)));
    // These were about something else in that year.
    assert.ok(!old.found.some((f) => /Dynamic memory|C and gdb|Virtual memory/i.test(f)));
  });
  it("of another course fit nothing", () => {
    for (const name of ["cs231n-19", "cs224n", "missing", "cs186"]) {
      const { found, rest } = put(name, list("cs336-26"));
      assert.deepEqual([name, found, rest.length], [name, [], 18]);
    }
    assert.deepEqual(put("cs336-26", list("cs224n")).found, []);
  });
  it("are told by their number, if the titles agree with it", () => {
    const course = ["Lecture 1: Sorting", "Lecture 2: Hashing", "Lecture 3: Trees and heaps", "Lecture 4: Graphs"];
    assert.deepEqual(names(course, ["L01 Sorting", "L02 Hash tables, hashing", "L03", "L04 Graphs"]), [
      [
        "Lecture 1: Sorting < L01 Sorting",
        "Lecture 2: Hashing < L02 Hash tables, hashing",
        "Lecture 3: Trees and heaps < L03",
        "Lecture 4: Graphs < L04 Graphs",
      ],
      0,
    ]);
    // Counted from 0.
    assert.equal(names(course, ["#0 - Sorting", "#1 - Hashing", "#2 - Trees and heaps", "#3 - Graphs"])[0].length, 4);
    // The same numbers, and other things behind them.
    const other = ["Lecture 1: Cells", "Lecture 2: Genes", "Lecture 3: Proteins", "Lecture 4: Evolution"];
    assert.deepEqual(names(course, other), [[], 4]);
  });
  it("go by their order only when there are as many and nothing speaks against it", () => {
    const course = ["Sorting", "Introduction", "Trees", "Graphs"];
    assert.deepEqual(names(course, ["Sorting", "Lecture", "Trees", "Graphs"])[0].length, 4);
    assert.deepEqual(names(course, ["Sorting", "Lecture", "Trees", "Graphs", "Heaps"])[0].length, 3);
    assert.deepEqual(names(["One", "Two", "Three"], ["Cells", "Genes", "Proteins"]), [[], 3]);
  });
  it("in several parts belong to one lecture, and several years to one course", () => {
    const parts = ["1 Part 1 Intro to Sorting", "1 Part 2 Merging", "2 Part 1 Intro to Hashing", "2 Part 2 Chains"];
    const of = names(
      ["Lecture 1: Sorting", "Lecture 2: Hashing", "Lecture 3: Trees"],
      parts.map((p) => "Lecture " + p),
    )[0];
    assert.deepEqual(
      of.map((x) => x.slice(8, 9) + x.replace(/.*Lecture/, "")),
      ["1 1 Part 1 Intro to Sorting", "1 1 Part 2 Merging", "2 2 Part 1 Intro to Hashing", "2 2 Part 2 Chains"],
    );
    const years = [2025, 2024, 2023, 2014].flatMap((y) => ["Sorting", "Hashing"].map((t) => `Course 100 (${y}): ${t}`));
    assert.deepEqual(names(["Sorting", "Hashing"], years, "Course 100", "fall 2023"), [
      ["Sorting < Course 100 (2023): Sorting", "Hashing < Course 100 (2023): Hashing"],
      0,
    ]);
  });
  it("are not offered where the page has them itself", () => {
    const video = (title: string, id: string) => ({
      kind: "video" as const,
      title,
      url: "https://youtu.be/" + id,
    });
    const steps = [
      { title: "Sorting", links: [video("", "abcdefgh000")] },
      { title: "Hashing", links: [video("", "zzzzzzzzzzz")] },
      { title: "Graphs", links: [video("something to laugh about", "yyyyyyyyyyy")] },
    ];
    const items = ["Sorting", "Hashing", "Graphs", "Heaps"].map((title, i) => ({ id: "abcdefgh00" + i, title }));
    const { found, rest } = pair(steps, { title: "All", items });
    assert.deepEqual([found.map((f) => f.step.title), rest.map((s) => s.title)], [["Graphs"], ["Heaps"]]);
  });
});

describe("the playlist of a course", () => {
  it("is that of its year, and from a channel only the one that is certain", () => {
    assert.deepEqual(["Winter 2023", "https://x.edu/fa26/", "6 lectures"].map(yearIn), [2023, 2026, undefined]);
    const all = [2025, 2024].flatMap((y) => ["Lectures", "Labs"].map((x) => ({ title: `11785 Fall ${y} - ${x}` })));
    assert.equal(fitting(all, "11-785 Deep Learning", "fall 2024")?.title, "11785 Fall 2024 - Lectures");
    assert.equal(fitting(all, "11-785 Deep Learning", "fall 2023"), undefined);
    assert.equal(fitting(all, "Deep Learning", "fall 2024"), undefined);
  });
  it("gives the course its recordings, and says what is not as it should be", async () => {
    const o = page("cs336-26");
    const bare = courseOf(o);
    const asked: string[] = [];
    const from = (facts: List | null) => ({
      read: async (url: string) => (asked.push(url), facts && { by: "", chapters: [], ...facts }),
      of: async () => [],
    });
    const c = await recorded(bare, [o], from(list("cs336-26")));
    assert.deepEqual(
      stepsOf(c)[0].links.map((l) => l.kind),
      ["recording", "page"],
    );
    assert.deepEqual([c.lists, c.more, c.note], [asked, undefined, undefined]);
    const old = await recorded(bare, [o], from(list("cs336")));
    assert.equal(old.note, "The recordings are from 2025");
    assert.deepEqual(
      old.more?.steps.map((s) => s.title),
      ["Alignment - RL 1", "Alignment - RL 2"],
    );
    const none = await recorded(bare, [o], from(null));
    assert.match(none.note!, /YouTube does not show it/);
    assert.deepEqual(none.stages, bare.stages);
    // Every lecture of this one has its video on the page, so nobody asks YouTube.
    asked.length = 0;
    await recorded(courseOf(page("15445")), [page("15445")], from(null));
    assert.deepEqual(asked, []);
  });
  it("is read beyond its first hundred videos", () => {
    const html = (o: object) => `<script>var ytInitialData = ${JSON.stringify(o)};</script>`;
    const card = (id: string, title: string) => ({
      lockupViewModel: { contentId: id, metadata: { lockupMetadataViewModel: { title: { content: title } } } },
    });
    const first = readList(
      html({
        header: { x: { metadataRows: [{ metadataParts: [{ text: { content: "1,217 videos" } }] }] } },
        contents: [card("abcdefghij1", "One")],
      }),
    );
    assert.deepEqual([first.all, first.items.map((i) => i.title)], [1217, ["One"]]);
    const video = { videoId: "abcdefghij2", title: { simpleText: "Two" }, lengthText: { simpleText: "1:02" } };
    const beside = {
      playlist: { playlist: { contents: [{ playlistPanelVideoRenderer: video }] } },
      more: [card("abcdefghij9", "Something else")],
    };
    assert.deepEqual(readPanel(html({ contents: { twoColumnWatchNextResults: beside } })), [
      { id: "abcdefghij2", title: "Two", seconds: 62 },
    ]);
    const shelf = html({ all: [card("PLabcdefghij", "Lectures"), card("abcdefghij1", "One")] });
    assert.deepEqual(readShelf(shelf), [{ id: "PLabcdefghij", title: "Lectures" }]);
  });
});

describe("a route that is kept", () => {
  const link = (url: string) => ({ kind: "page" as const, title: "", url: "https://x.org/" + url });
  const first: Course = {
    url: "https://x.org/",
    title: "Course",
    sure: 1,
    stages: [
      {
        title: "Week 1",
        steps: [
          { title: "Sorting", links: [link("a")] },
          { title: "Hashing", links: [link("b")] },
          { title: "Trees", links: [] },
        ],
      },
    ],
  };
  const kept = clean(first, "c");
  const tape = (n: number, title: string) => ({ id: `abcdefgh00${n}`, title });
  const facts = (...items: List["items"]) => ({ title: "All", by: "", chapters: [], items });
  const two = facts(tape(1, "Sorting"), tape(2, "Hashing"));
  const linksOf = (k: typeof kept) => k.stages[0].steps.map((s) => s.links.map((l) => l.kind).join());

  it("keeps its recordings, and gets those that were not there yet", () => {
    const one = renewed(kept, first, "c", [two]);
    assert.deepEqual(one.more, { steps: [], links: 2 });
    assert.deepEqual(linksOf(one.kept), ["recording,page", "recording,page", ""]);
    assert.equal(one.kept.stages[0].steps[0].key, kept.stages[0].steps[0].key, "what was done stays done");
    // The page does not know of them, and the playlist cannot be read today.
    assert.deepEqual(linksOf(renewed(one.kept, first, "c").kept), linksOf(one.kept));
    const three = renewed(one.kept, first, "c", [facts(...two.items, tape(3, "Trees"))]);
    assert.deepEqual([three.more.links, linksOf(three.kept)[2]], [1, "recording"]);
  });
  it("gets the newest one of many, also from a playlist that is called otherwise", () => {
    const names = ["Sorting", "Hashing", "Trees", "Graphs", "Heaps", "Strings", "Flows", "Matching"];
    const term: Course = {
      ...first,
      title: "Algorithms",
      stages: [{ title: "", steps: names.map((title) => ({ title, links: [link(title)] })) }],
    };
    const tapes = names.map((t, i) => tape(i, t));
    const before = renewed(clean(term, "c"), term, "c", [facts(...tapes.slice(0, 7))]);
    assert.equal(before.more.links, 7);
    assert.equal(renewed(before.kept, term, "c", [facts(...tapes)]).more.links, 1);
  });
  it("does not get back what the reader has taken out", () => {
    const less = { ...kept, left: ["https://www.youtube.com/watch?v=abcdefgh001"] };
    assert.deepEqual(linksOf(renewed(less, first, "c", [two]).kept), ["page", "recording,page", ""]);
    assert.equal(renewed({ ...kept, without: ["recording"] }, first, "c", [two]).more.links, 0);
  });
});

test("on the desk they come with the page, or from a playlist that the reader has found", async () => {
  const topics = ["Lists", "Trees", "Graphs"];
  const row = (t: string, i: number) =>
    `<tr><td>Jan ${i + 2}</td><td>Lecture ${i + 1}: ${t}</td><td><a href="/s${i}.pdf">slides</a></td></tr>`;
  const url = (id: string) => "https://www.youtube.com/playlist?list=" + id;
  const [a, b] = ["PLocsrtestsA", "PLocsrtestsB"];
  const web = createServer((_, r) => {
    r.setHeader("content-type", "text/html");
    r.end(
      `<title>CS900: Tests</title><h1>CS900: Tests</h1><p>The recordings are on <a href="${url(a)}">YouTube</a>.</p><table><tr><th>Date</th><th>Topic</th><th>Materials</th></tr>${topics.map(row).join("")}</table>`,
    );
  }).listen(0, "127.0.0.1");
  await new Promise((done) => web.once("listening", done));
  const at = `http://127.0.0.1:${(web.address() as AddressInfo).port}/`;
  // What is kept of a playlist is not asked for again. So YouTube has whatever stands here.
  const cache = join(process.env.OCSR_TEST_CACHE || join(homedir(), ".cache/ocsr-work/cache"), "video");
  mkdirSync(cache, { recursive: true });
  const file = (id: string) => join(cache, `youtube-${id}.json`);
  const has = (id: string, ...titles: string[]) => {
    const items = titles.map((title) => ({ id: title.replace(/\W/g, "").padStart(11, "_").slice(-11), title }));
    writeFileSync(file(id), JSON.stringify({ title: "CS900", by: "", chapters: [], items }));
  };
  const d = await startDesk({ env: { OCSR_ALLOW_PRIVATE: "1" } });
  type Stages = { steps: { title: string; links: { kind: string }[] }[] }[];
  const kinds = (stages: Stages) => stages.flatMap((g) => g.steps.map((s) => s.links.map((l) => l.kind).join()));
  try {
    has(a, "Lecture 1: Lists", "Lecture 2: Trees", "A trailer");
    const read = (await d.api("POST", "/routes/read", { url: at })).data.course;
    assert.deepEqual(kinds(read.stages), ["recording,slides", "recording,slides", "slides"]);
    assert.deepEqual([read.lists, read.more.steps[0].title], [[url(a)], "A trailer"]);
    const r = (await d.api("POST", "/routes", read)).data;
    assert.deepEqual(kinds(r.stages), kinds(read.stages), "what is only offered is not on it");

    // One that the page does not name.
    has(b, "Lecture 3: Graphs", "Something else");
    const find = (url: unknown) => d.api("POST", `/routes/${r.id}/recordings`, { url });
    const got = (await find("https://youtu.be/abcdefghijk?list=" + b)).data;
    assert.deepEqual([got.list, got.pairs.length, got.pairs[0].said, got.rest.length], [url(b), 1, "3 Graphs", 1]);
    const steps = r.stages.flatMap((g: { steps: object[] }) => g.steps);
    assert.equal(got.pairs[0].key, steps[2].key);
    steps[2].links.push(...got.pairs[0].links);
    await d.api("PUT", "/routes/" + r.id, { ...r, lists: [got.list], changed: r.own.changed });

    // Later one looks again. What was paired stays, and the page still has nothing for the third.
    const again = (await d.api("POST", `/routes/${r.id}/again`, {})).data;
    assert.deepEqual([again.steps, again.links], [[], 0]);
    assert.deepEqual(kinds(again.route.stages), ["recording,slides", "recording,slides", "recording,slides"]);
    const saved = JSON.parse(readFileSync(join(d.home, `routes/${r.id}.json`), "utf8"));
    assert.deepEqual(saved.lists.sort(), [url(a), url(b)]);

    for (const no of ["https://youtu.be/abcdefghijk", "lists", undefined]) assert.equal((await find(no)).status, 400);
  } finally {
    for (const id of [a, b]) rmSync(file(id), { force: true });
    web.close();
    await d.stop();
  }
});
