// Home, the map, topics, the rail and what has been done. The roadmap is a trimmed copy of the real one: all of its
// connections, the contents of three topics. The server is the real one, in this process, so that it can be given that copy.
import assert from "node:assert/strict";
import { existsSync, readFileSync, rmSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import WebSocket from "ws";
import { front, inside, match, named, place, ago } from "../client/src/features/home/words.ts";
import { before as rests, onward, way } from "../client/src/features/map/graph.ts";
import { line, route, system, type Scene } from "../client/src/features/map/layout.ts";
import { search } from "../client/src/features/map/search.ts";
import { due } from "../client/src/ui/ago.ts";
import { setsOf, standing, type Marks } from "../shared/progress.ts";
import type { Atlas, WorkspaceCard } from "../shared/types.ts";
import { type Desk, openApp, patience, root } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";

const atlas: Atlas = JSON.parse(readFileSync(join(import.meta.dirname, "fixtures/atlas.json"), "utf8"));
const home = scratch("ocsr-places");
const T = atlas.topics["data-structures"];
const lessons = T.parts.flatMap((p) => p.lessons.map((l) => l.ref));
let desk: Desk;
let progress: any;
let http: any;
let app: any;
let served = atlas;

before(async () => {
  Object.assign(process.env, { OCSR_HOME: home, OCSR_CACHE: join(home, "cache"), OCSR_PORT: "0" });
  const { createServer } = await import("node:net");
  const port = await new Promise<number>((done) => {
    const s = createServer().listen(0, "127.0.0.1", () => {
      const p = (s.address() as any).port;
      s.close(() => done(p));
    });
  });
  process.env.OCSR_PORT = String(port);
  const [{ App }, { loadConfig }, h, { Store }, { modules }] = await Promise.all([
    import("../server/app.ts"),
    import("../server/config.ts"),
    import("../server/http.ts"),
    import("../server/store.ts"),
    import("../server/modules.ts"),
  ]);
  const config = loadConfig();
  http = new h.Http(config.port, config.key);
  app = new App(config, http, new Store());
  const dist = join(root, "client/dist");
  app.route("GET", "/api/atlas", () => served);
  for (const load of Object.values(modules)) await load(app);
  let lib = {};
  try {
    lib = app.use("content");
  } catch {}
  app.offer("content", Object.defineProperty(lib, "atlas", { get: () => served }));
  progress = app.use("progress");
  http.fallback = (c: any) => {
    const f = join(dist, c.url.pathname);
    h.sendFile(c, c.url.pathname.length > 1 && existsSync(f) ? f : join(dist, "index.html"));
  };
  await http.listen();
  const base = `http://127.0.0.1:${port}`;
  const api: Desk["api"] = async (method, path, body) => {
    const r = await fetch(base + "/api" + path, {
      method,
      headers: { Authorization: "Bearer " + config.key },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    const t = await r.text();
    return { status: r.status, data: t && JSON.parse(t) };
  };
  desk = {
    base,
    key: config.key,
    home,
    port,
    api,
    log: () => "",
    stop: async () => {
      await app.close();
    },
  };
});
after(async () => {
  await desk?.stop();
  rmSync(home, { recursive: true, force: true });
  setTimeout(() => process.exit(), 200).unref();
});

/* ── what is known ── */

test("a topic's state follows from what was done in it", () => {
  const at = (m: Marks, now = 1e12) => standing(T, m, now);
  const all = Object.fromEntries(lessons.map((l) => [l, { read: 1 }]));
  const task = T.practice[0].problems[0].ref;
  assert.equal(at({}).state, "new");
  assert.equal(at({ [T.id]: { opened: 1 } }).state, "underway");
  assert.equal(at({ [lessons[0]]: { read: 1 } }).why, `1 of ${lessons.length} lessons read`);
  assert.equal(at({ [task]: { passed: 1 } }).why, "1 exercise done");
  assert.equal(at({ ...all, [task]: { passed: 1 } }).why, `All ${lessons.length} lessons, 1 exercise`);
  assert.equal(at(all).state, "underway", "reading alone is not knowing when there is something to solve");
  assert.equal(at({ ...all, [task]: { opened: 1, read: 1 } }).state, "underway");
  assert.equal(at({ ...all, [task]: { passed: 1 } }).state, "known");
  assert.equal(at({ [T.id]: { done: 1 } }).state, "known");
  assert.equal(
    at({ [T.id]: { done: 1 }, [lessons[0]]: { due: 1e12 - 2 * 864e5 } }).state,
    "known",
    "two days late is not yet fading",
  );
  assert.equal(at({ [T.id]: { done: 1 }, [lessons[0]]: { due: 1e12 - 4 * 864e5 } }).state, "fading");
  assert.equal(at({ [lessons[0]]: { due: 1 } }).state, "new");
});

test("marks are kept, taken back, announced to every window, and nonsense is refused", async () => {
  const heard: any[] = [];
  const ws = new WebSocket(`${desk.base.replace("http", "ws")}/ws/events`, {
    headers: { Authorization: "Bearer " + desk.key },
  });
  ws.on("message", (m) => {
    const e = JSON.parse(String(m));
    if (e.name === "progress") heard.push(e.data.marks);
  });
  await new Promise((ok, no) => ws.once("open", ok).once("error", no));
  const [a, b] = lessons;
  const patch = (o: unknown) => desk.api("PATCH", "/progress", o);
  assert.ok((await patch({ [a]: { read: true }, [b]: { opened: true } })).data.marks[a].read);
  const first = (await desk.api("GET", "/progress")).data.marks;
  assert.ok(first[a].read && first[a].opened && first[b].opened);
  assert.equal((await patch({ [a]: { read: true } })).data.marks[a].read, first[a].read, "the first time counts");
  assert.equal((await patch({ [a]: { read: false, opened: false } })).data.marks[a], null);
  assert.equal((await desk.api("GET", "/progress")).data.marks[a], undefined);
  for (const bad of [
    {},
    [],
    { "../x": { read: true } },
    { [a]: { read: 1 } },
    { [a]: { liked: true } },
    { [a]: { due: "soon" } },
    { [a]: null },
    { ["x".repeat(300)]: { read: true } },
  ])
    assert.equal((await patch(bad)).status, 400, JSON.stringify(bad).slice(0, 60));
  await new Promise((r) => setTimeout(r, 50));
  assert.equal(heard.length, 2, "marking the same again, or opening twice in a minute, is no news");
  assert.equal(heard[1][a], null);
  ws.close();
  progress.mark(b, "passed");
  assert.equal((await progress.topic(T.id)).state, "underway");
  assert.equal(await progress.topic("nope"), undefined);
  await patch({ [b]: { opened: false, passed: false } });
});

/* ── workspaces ── */

test("a topic has one workspace, and a card says what is in it", async () => {
  const make = () =>
    desk.api("POST", "/workspaces", {
      name: T.title,
      topic: T.id,
      path: "core",
      sources: [{ id: "t", kind: "topic", ref: T.id, title: T.title }],
    });
  const one = (await make()).data;
  const two = (await make()).data;
  assert.equal(one.id, two.id);
  await desk.api("PATCH", "/workspaces/" + one.id, {
    active: "l",
    sources: [...one.sources, { id: "l", kind: "lesson", ref: lessons[0], title: "Static arrays", at: { y: 3 } }],
    ide: { tabs: ["list.c"], active: "list.c" },
  });
  const card = (await desk.api("GET", "/workspaces")).data.find((w: WorkspaceCard) => w.id === one.id);
  assert.deepEqual(
    [card.topic, card.path, card.active, card.file, card.sources[1].at.y],
    [T.id, "core", "l", "list.c", 3],
  );
  assert.equal(front(card)?.title, "Static arrays");
  assert.equal((await desk.api("DELETE", "/workspaces/" + one.id)).status, 200);
  const next = (await make()).data;
  assert.notEqual(next.sources.length, 2, "a deleted one does not come back by itself");
  assert.notEqual(next.id, one.id, "and what is kept under its name stays its own");
  assert.equal((await desk.api("DELETE", "/workspaces/" + next.id)).status, 200);
  // The desk is empty again for the tests below, and the name is free.
  assert.equal((await desk.api("DELETE", "/trash")).status, 200);
  assert.equal((await desk.api("GET", "/workspaces")).data.length, 0);
});

test("the roadmap travels small, and only when it changed", async () => {
  const get = (h = {}) => fetch(desk.base + "/api/atlas", { headers: { Authorization: "Bearer " + desk.key, ...h } });
  const r = await get();
  const tag = r.headers.get("etag")!;
  assert.equal(r.headers.get("content-encoding"), "gzip");
  assert.deepEqual(await r.json(), atlas);
  assert.equal((await get({ "If-None-Match": tag })).status, 304);
});

/* ── the map ── */

const letters = (text: string) => text.length * 6.7;
const SIZES = [
  { w: 1366, h: 724 },
  { w: 1920, h: 1036 },
  { w: 620, h: 700, head: 134 },
];
type Box = [number, number, number, number];
const boxOf = (s: Scene, id: string): Box => {
  const p = s.spots.get(id)!;
  const x = p.x + (p.name.center ? -p.name.w / 2 : p.name.dx);
  const h = p.name.lines.length * 16;
  const y = p.name.dy > 0 ? p.y + p.name.dy : p.y + p.name.dy - h;
  return [x, y, x + p.name.w, y + h];
};
const meet = (a: Box, b: Box) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];

test("on every line, what a station needs is to its left, names never touch, and nothing runs through them", () => {
  for (const size of SIZES)
    for (const p of atlas.paths) {
      const s = line(atlas, p.id, size, letters);
      const boxes = [...s.spots.keys()].map((id) => [id, boxOf(s, id)] as const);
      for (const t of p.topics)
        for (const n of atlas.topics[t].needs)
          assert.ok(s.spots.get(n)!.x < s.spots.get(t)!.x, `${p.id}: ${n} before ${t}`);
      boxes.forEach(([a, x], i) =>
        boxes.slice(i + 1).forEach(([b, y]) => assert.ok(!meet(x, y), `${p.id} at ${size.w}: ${a} and ${b}`)),
      );
      for (const [id, [x1, y1, x2, y2]] of boxes)
        for (const t of s.tracks)
          for (let i = 0; i < t.pts.length; i += 2)
            assert.ok(
              !(t.pts[i] > x1 + 2 && t.pts[i] < x2 - 2 && t.pts[i + 1] > y1 + 3 && t.pts[i + 1] < y2 - 3),
              `${p.id} at ${size.w}: ${t.key} runs through ${id}`,
            );
      assert.ok(
        [...boxes].every(([, b]) => b[0] >= 0 && b[2] <= s.w + 1 && b[1] >= s.head - 1 && b[3] <= s.h),
        `${p.id} at ${size.w} stays inside`,
      );
      assert.ok(s.tracks.every((t) => t.pts.every(Number.isFinite)));
    }
});

test("the whole system holds every station once, each after what it needs, inside the window", () => {
  for (const size of SIZES) {
    const s = system(atlas, size, letters);
    assert.equal(s.spots.size, Object.keys(atlas.topics).length);
    for (const t of Object.values(atlas.topics))
      for (const n of t.needs) assert.ok(s.spots.get(n)!.x < s.spots.get(t.id)!.x, `${n} before ${t.id}`);
    assert.ok([...s.spots.values()].every((p) => p.x > 0 && p.x < s.w && p.y > (size.head ?? 0) && p.y < s.h));
    if (size.w > 1000) assert.ok(s.w <= size.w + 1 && s.h <= size.h + 1, "all of it fits");
  }
});

test("the way to a goal has only what is missing, in an order that can be followed", () => {
  const known = new Set(["python-programming", "discrete-math"]);
  const is = (id: string) => known.has(id);
  for (const goal of ["transformers", "data-structures", ...atlas.paths.map((p) => p.id)]) {
    const ids = way(atlas, goal, is);
    const at = new Map(ids.map((t, i) => [t, i]));
    assert.equal(at.size, ids.length, "nothing twice");
    assert.ok(!ids.some(is));
    for (const t of ids)
      for (const n of atlas.topics[t].needs)
        assert.ok(known.has(n) || at.get(n)! < at.get(t)!, `${goal}: ${n} before ${t}`);
    if (atlas.topics[goal]) {
      assert.equal(ids.at(-1), goal);
      assert.ok(ids.every((t) => t === goal || rests(atlas, goal).has(t)));
    }
    const s = route(atlas, ids, "way", SIZES[0], letters);
    const boxes = ids.map((t) => boxOf(s, t));
    boxes.forEach((x, i) => boxes.slice(i + 1).forEach((y) => assert.ok(!meet(x, y), goal)));
  }
  assert.deepEqual(way(atlas, "nope", is), []);
  assert.deepEqual(way(atlas, "python-programming", is), ["python-programming"]);
});

test("after a station comes what you are ready for, as the line goes, then what you left behind", () => {
  const known =
    (...ids: string[]) =>
    (t: string) =>
      ids.includes(t) ? "known" : "new";
  const core = atlas.paths.find((p) => p.id === "core")!.topics;
  assert.equal(onward(atlas, "core", known())[0], core[0]);
  const on = onward(atlas, "core", known("probability"), "probability");
  assert.equal(on[0], "statistics");
  assert.equal(on.length, core.length - 1);
  assert.deepEqual(onward(atlas, "core", known(...core)), []);
});

test("search finds a station by the start of a word, and takes any text", () => {
  assert.equal(search(atlas, "transf", 5)[0].id, "transformers");
  assert.equal(search(atlas, "data str", 5)[0].id, "data-structures");
  for (const q of ["(", "\\", "[a-", "*", "💥", "c++", "x".repeat(4000)])
    assert.ok(Array.isArray(search(atlas, q, 5)), q.slice(0, 9));
});

test("a day to come is said the way one says it", () => {
  const now = new Date(2026, 11, 25, 23, 30).getTime();
  assert.equal(due(now - 1e7, now), "today");
  assert.equal(due(now + 36e5, now), "tomorrow");
  assert.equal(due(now + 3 * 864e5, now), "on Monday");
  assert.equal(due(now + 9 * 864e5, now), "on 3 January");
});

test("home speaks about places, times and contents plainly", () => {
  const now = new Date(2026, 9, 14, 15, 0).getTime();
  const h = 36e5;
  assert.deepEqual(
    [now - 1e4, now - 5 * 6e4, now - 3 * h, now - 20 * h, now - 72 * h, now - 40 * 24 * h, now - 500 * 24 * h].map(
      (t) => ago(t, now),
    ),
    ["Now", "5 minutes ago", "3 hours ago", "Yesterday", "Sunday", "4 Sept", "1 Jun 2025"],
  );
  const s = (o: object) => ({ id: "a", kind: "site", title: "x", ...o }) as any;
  const card = (o: object) =>
    ({
      id: "w",
      name: "Graphs",
      created: 1,
      opened: 1,
      active: null,
      sources: [],
      files: [],
      file: null,
      ...o,
    }) as WorkspaceCard;
  assert.deepEqual(
    [
      place(s({})),
      place(s({ at: { page: 12 } })),
      place(s({ at: { spot: [7, 0.4] } })),
      place(s({ at: { seconds: 845.4 } })),
      place(s({ at: { seconds: 3725 } })),
    ],
    ["", "Page 12", "Page 7", "14:05", "1:02:05"],
  );
  assert.equal(named(card({}), s({ title: "Graphs", url: "https://www.cs.cmu.edu/a" })), "cs.cmu.edu");
  assert.deepEqual(
    inside(card({ active: "b", sources: [s({ title: "One" }), s({ id: "b", title: "Two" })], files: ["bfs.c"] })),
    ["Two", "One", "bfs.c"],
  );
  const list = [card({}), card({ id: "v", name: "Trees", files: ["graph.py"] }), card({ id: "u", name: "Heaps" })];
  assert.deepEqual(
    [
      match(list, "gra").named.length,
      match(list, "gra").other.length,
      match(list, "graph trees").other.length,
      match(list, " ").other.length,
    ],
    [1, 1, 1, 0],
  );
});

/* ── all of it, in a browser ── */

test(
  "from an empty desk to a lesson, by way of the map, and back",
  { skip: !existsSync(join(root, "client/dist/index.html")) && "run npm run build first", timeout: 40_000 * patience },
  async () => {
    const { browser, page, errors, go } = await openApp(desk, { width: 1366, height: 768 });
    const at = () => page.url().split("#")[1] ?? "";
    const until = (path: string | RegExp) =>
      page.waitForFunction(
        (p) => new RegExp(p).test(location.hash),
        typeof path === "string" ? `^#${path}$` : path.source,
      );
    page.setDefaultTimeout(6000 * patience);
    try {
      // the first run: one question, and a name is enough
      await page.getByRole("heading", { name: "What are you learning?" }).waitFor();
      await page.keyboard.type("Linked lists");
      await page.getByRole("option", { name: "Start a new workspace" }).waitFor();
      await page.keyboard.press("Enter");
      await until("/w/linked-lists");
      // the map: a line, a station, its sheet, and a step back each time
      await go("/map");
      const map = page.getByRole("listbox", { name: "Map" });
      await map.waitFor();
      await page.keyboard.press("/");
      await page.keyboard.type("data str");
      await page.keyboard.press("Enter");
      await until("/map/core/data-structures");
      await page.locator("aside").getByRole("heading", { name: "Data Structures" }).waitFor();
      await page.keyboard.press("Escape");
      await until("/map/core");
      await page.keyboard.press("Escape");
      await until("/map");
      await go("/map/core/data-structures");
      await page.locator("aside").getByRole("heading", { name: "Data Structures" }).waitFor();
      const area = (await map.boundingBox())!;
      await page.mouse.move(area.x + 420, area.y + 560);
      await page.mouse.down();
      await page.mouse.move(area.x + 300, area.y + 600, { steps: 6 });
      await page.mouse.up();
      await page.waitForTimeout(80);
      assert.equal(at(), "/map/core/data-structures", "moving the map is not a click");
      await page.getByRole("button", { name: "Show me the way" }).click();
      await until("/map/core/data-structures\\?way=data-structures");
      await page.getByRole("heading", { name: "The way to Data Structures" }).waitFor();
      // its workspace, with the line beside it
      await page.locator("aside .open").click();
      await until("/w/data-structures");
      const rail = page.getByRole("tree", { name: /Data Structures/ });
      await rail.waitFor();
      const first = T.parts[0].lessons;
      await rail.getByText(first[1].title).click();
      await page.waitForFunction(
        (t) => document.querySelector('.rail [aria-current="true"]')?.textContent?.includes(t),
        first[1].title,
      );
      await rail.getByText(first[2].title).click();
      await page.waitForFunction(
        (t) => document.querySelector('.rail [aria-current="true"]')?.textContent?.includes(t),
        first[2].title,
      );
      assert.equal(
        await page.locator("[role=tab]", { hasText: first[1].title }).count(),
        0,
        "the next lesson takes the tab of the one before",
      );
      await desk.api("PATCH", "/progress", { [first[1].ref]: { read: true } });
      await rail.locator(".did", { hasText: first[1].title }).waitFor();
      // the topic says so too, and can be marked and unmarked
      await go("/topic/data-structures");
      await page.getByText(`1 of ${lessons.length} lessons read`).waitFor();
      await page.locator(".state").click();
      await page.getByText("You said you know this").waitFor();
      await page.getByRole("button", { name: "Undo" }).click();
      await page.getByText(`1 of ${lessons.length} lessons read`).waitFor();
      // home goes on from there with one key; a workspace is renamed, deleted and taken back without a mouse
      await go("/");
      await page.getByRole("heading", { name: "Data Structures" }).waitFor();
      await page.getByText(first[2].title).first().waitFor();
      // The arrows go through all the lines, and PgDn from one part of the page to the next.
      const inRecent = () => page.evaluate(() => !!document.activeElement?.matches(".row"));
      for (let i = 0; i < 9 && !(await inRecent()); i++) await page.keyboard.press("PageDown");
      assert.ok(await inRecent());
      await page.keyboard.press("F2");
      await page.keyboard.press("Control+A");
      await page.keyboard.type("Lists");
      await page.keyboard.press("Enter");
      await page.locator(".row b", { hasText: /^Lists$/ }).waitFor();
      await page.keyboard.press("Delete");
      await page.locator(".row").first().waitFor({ state: "detached" });
      await page.getByRole("button", { name: "Undo" }).last().click();
      await page.locator(".row b", { hasText: /^Lists$/ }).waitFor();
      await page.locator(".start input").focus();
      await page.keyboard.press("Enter");
      await until("/w/data-structures");
      // an address nobody meant
      for (const odd of ["/map/%E0%A4%A", "/map/nope/nope", "/topic/nope"]) await go(odd);
      // a workspace that does not exist leads home, but not someone who has gone on before the answer came
      let slow = 0;
      await page.route("**/api/workspaces/..*", async (r) => {
        await new Promise((f) => setTimeout(f, slow));
        await r.fulfill({ status: 404, json: { error: "There is no such workspace." } });
      });
      await go("/w/..%2f..");
      await until("/");
      slow = 600;
      await go("/w/..%2f..");
      await go("/map/llm");
      await page.getByRole("heading", { name: "LLMs & NLP" }).waitFor();
      await page.waitForTimeout(900);
      assert.equal(at(), "/map/llm");
      // the roadmap is not on the machine yet, and then it is
      served = { ...atlas, paths: [], topics: {} };
      await go("/");
      await page.reload();
      await page.locator(".home.alone .last").waitFor();
      assert.ok(
        await page.locator(".home.alone").evaluate((e) => e.scrollHeight <= e.clientHeight),
        "nothing empty to scroll to",
      );
      await go("/map/llm");
      await page.getByRole("heading", { name: "The map is not here yet" }).waitFor();
      app.emit("content", { source: "roadmap", progress: 0.5 });
      served = atlas;
      app.emit("content");
      await page.getByRole("heading", { name: "LLMs & NLP" }).waitFor();
      assert.deepEqual(
        errors.filter((e) => !/status of 40[04]|no such workspace|not a workspace|frame/.test(e)),
        [],
      );
    } finally {
      await browser.close();
    }
  },
);

test(
  "what is marked or chosen in the last moment arrives, though the page goes at once",
  { skip: !existsSync(join(root, "client/dist/index.html")) && "run npm run build first", timeout: 40_000 * patience },
  async () => {
    await desk.api("PATCH", "/progress", { [T.id]: { done: false } });
    await desk.api("PATCH", "/prefs", { theme: "dark" });
    const { browser, page, go } = await openApp(desk);
    try {
      await go("/topic/" + T.id);
      await page.getByRole("button", { name: "I know this" }).waitFor();
      await page.keyboard.press("Control+,");
      await page.getByRole("button", { name: "Light", exact: true }).waitFor();
      await page.evaluate(() => {
        for (const name of ["I know this", "Light"])
          [...document.querySelectorAll("button")].find((b) => b.innerText.trim() === name)!.click();
        location.reload();
      });
      const there = async () => [
        !!(await desk.api("GET", "/progress")).data.marks[T.id]?.done,
        (await desk.api("GET", "/prefs")).data.theme,
      ];
      for (const end = Date.now() + 4000 * patience; Date.now() < end && !(await there())[0];)
        await new Promise((r) => setTimeout(r, 50));
      assert.deepEqual(await there(), [true, "light"]);
    } finally {
      await browser.close();
    }
  },
);

test("a station with few problems shows them in one list, the first steps first; of many, small groups stand together", () => {
  const problem = (ref: string, level: string) => ({ ref, title: ref, level });
  const set = (title: string, ...problems: ReturnType<typeof problem>[]) => ({ ref: title, title, problems });
  const sets = (...practice: ReturnType<typeof set>[]) =>
    setsOf({ id: "t", practice } as any).map((s) => [s.title, s.problems.map((p) => p.ref).join(" ")]);
  const hard = set("Trees", problem("a", "Advanced"), problem("b", "Beginner"));
  const soft = set("Lists", problem("c", "Intermediate"), problem("d", "Beginner"), problem("a", "Advanced"));
  assert.deepEqual(sets(hard, soft), [["Problems", "b d c a"]], "each once, by level and then as they came");
  assert.deepEqual(sets(hard), [["Trees", "a b"]], "a single group keeps its name and its order");
  assert.deepEqual(sets(), []);
  const many = (title: string, n: number) =>
    set(title, ...Array.from({ length: n }, (_, i) => problem(title + i, "Mastery")));
  assert.deepEqual(
    sets(hard, many("x", 14), set("Heaps", problem("e", "Beginner")), many("y", 3)).map(([t, l]) => [
      t,
      l.split(" ").length,
    ]),
    [
      ["x", 14],
      ["y", 3],
      ["Others", 3],
    ],
  );
  assert.deepEqual(
    sets(many("x", 14), hard, many("y", 3)).map(([t]) => t),
    ["x", "Trees", "y"],
    "one small group alone stays where it is",
  );
  assert.deepEqual(
    sets(many("x", 10), set("Same", problem("f", "")), many("y", 9), set("Same", problem("g", ""), problem("h", ""))),
    [
      [
        "x",
        many("x", 10)
          .problems.map((p) => p.ref)
          .join(" "),
      ],
      ["Same", "f g h"],
      [
        "y",
        many("y", 9)
          .problems.map((p) => p.ref)
          .join(" "),
      ],
    ],
    "two of one name are one",
  );
});
