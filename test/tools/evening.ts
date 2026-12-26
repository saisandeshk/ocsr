// What a student waits for, on lines of every kind. Walks through an evening in a real browser, with the line of test/lib/line.ts
// between it and the desk, and says how long each step took until its result was to be seen, and what came over the line for it.
//
//   npm run build && node test/tools/evening.ts                     here, campus, home and train, each once
//   node test/tools/evening.ts home train --times 3                 the middle one of three
//   node test/tools/evening.ts home --save before.json              … and kept, to compare with later:
//   node test/tools/evening.ts home --against before.json
//   node test/tools/evening.ts train --steady                      without its pauses, which hit one step or another
//   node test/tools/evening.ts home --asks                          what was asked for in each step, and when
//
// The numbers are milliseconds from the key or the click to the picture. Between two steps the line falls silent first, as with
// somebody who reads: what is fetched ahead in that time counts for the step after it, as it does for them.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { parseArgs } from "node:util";
import { chromium, type Page } from "playwright-core";
import { findBrowser, startDesk, type Desk } from "../lib/desk.ts";
import { kinds, line } from "../lib/line.ts";
import { scratch } from "../lib/scratch.ts";

const { values: o, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    times: { type: "string", default: "1" },
    save: { type: "string" },
    against: { type: "string" },
    asks: { type: "boolean", default: false },
    only: { type: "string" },
    steady: { type: "boolean", default: false },
  },
});
type Step = { ms: number; kb: number; asked: number };
type Evening = Map<string, Step>;

/** 300 pages of words and noise, some 9 MB: as heavy as a textbook. */
function book() {
  const parts: Buffer[] = [Buffer.from("%PDF-1.4\n")];
  const at: number[] = [];
  let size = parts[0].length;
  const put = (n: number, ...body: (string | Buffer)[]) => {
    const b = Buffer.concat([`${n} 0 obj\n`, ...body, "\nendobj\n"].map((x) => Buffer.from(x as string)));
    at[n] = size;
    parts.push(b);
    size += b.length;
  };
  const pages = 300;
  // Ten pages to a branch, as those who make books write them.
  const [first, branches] = [40, pages / 10];
  put(1, "<</Type/Catalog/Pages 2 0 R>>");
  const kids = (n: number, id: (i: number) => number) => Array.from({ length: n }, (_, i) => `${id(i)} 0 R`).join(" ");
  put(2, `<</Type/Pages/Count ${pages}/Kids[${kids(branches, (i) => 4 + i)}]>>`);
  put(3, "<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>");
  for (let b = 0; b < branches; b++)
    put(4 + b, `<</Type/Pages/Parent 2 0 R/Count 10/Kids[${kids(10, (i) => first + (b * 10 + i) * 3)}]>>`);
  for (let n = 4 + branches; n < first; n++) put(n, "null");
  let seed = 7;
  const noise = () => Buffer.from(Array.from({ length: 30_000 }, () => (seed = (seed * 48271) % 2147483647) & 255));
  for (let i = 0; i < pages; i++) {
    const n = first + i * 3;
    const words = Array.from(
      { length: 30 },
      (_, k) => `BT /F1 10 Tf 60 ${560 - k * 12} Td (Page ${i + 1}, line ${k + 1}: every block carries its size) Tj ET`,
    ).join("\n");
    const text = `BT /F1 18 Tf 60 600 Td (Chapter ${i + 1}) Tj ET\n${words}\nq 100 0 0 100 60 60 cm /I Do Q`;
    put(
      n,
      `<</Type/Page/Parent ${4 + Math.floor(i / 10)} 0 R/MediaBox[0 0 468 648]/Resources<</Font<</F1 3 0 R>>/XObject<</I ${n + 2} 0 R>>>>/Contents ${n + 1} 0 R>>`,
    );
    put(n + 1, `<</Length ${text.length}>>stream\n${text}\nendstream`);
    const head =
      "<</Type/XObject/Subtype/Image/Width 100/Height 100/ColorSpace/DeviceRGB/BitsPerComponent 8/Length 30000>>";
    put(n + 2, head + "stream\n", noise(), "\nendstream");
  }
  const refs = at.slice(1).map((n) => `${String(n).padStart(10, "0")} 00000 n \n`);
  parts.push(
    Buffer.from(
      `xref\n0 ${at.length}\n0000000000 65535 f \n${refs.join("")}trailer\n<</Size ${at.length}/Root 1 0 R>>\nstartxref\n${size}\n%%EOF`,
    ),
  );
  return Buffer.concat(parts);
}

/** What has been done here before this evening. */
async function furnish(d: Desk) {
  const space = async (name: string, files: Record<string, string>, source?: object, more: object = {}) => {
    const { id } = (await d.api("POST", "/workspaces", { name, sources: source ? [{ id: "s", ...source }] : [] })).data;
    await d.api("POST", `/workspaces/${id}/files`, { do: "write", path: "", files });
    const [first] = Object.keys(files);
    await d.api("PATCH", "/workspaces/" + id, {
      active: source ? "s" : null,
      ide: { tabs: first ? [first] : [], active: first ?? null },
      ...more,
    });
    return id as string;
  };
  const lines = Array.from({ length: 900 }, (_, i) => ({ at: i * 4, for: 4, text: `This is what is said at ${i}.` }));
  await d.api("PUT", "/web/lines/aircAruvnKk", { lang: "en", lines });
  const url = "https://www.youtube.com/watch?v=aircAruvnKk";
  await d.api("GET", "/web/video?url=" + encodeURIComponent(url)); // what YouTube takes for its answer is not our line
  const pdf = (
    await (
      await fetch(`${d.base}/api/library?name=Three+hundred.pdf`, {
        method: "POST",
        headers: { Authorization: "Bearer " + d.key },
        body: book(),
      })
    ).json()
  ).id;
  const cells = Array.from({ length: 12 }, (_, i) => ({
    ...{ cell_type: "code", execution_count: i + 1, metadata: {}, id: "c" + i },
    source: [`x${i} = ${i} * 2\n`, `x${i}`],
    outputs: [
      { output_type: "execute_result", execution_count: i + 1, metadata: {}, data: { "text/plain": [String(i * 2)] } },
    ],
  }));
  const problem = (await d.api("GET", "/doc/trentorch/linear-regression-mse-loss")).data;
  const solution = "practice/linear-regression-mse-loss/solution.py";
  const c = `#include <stdio.h>\n#include <string.h>\n\nint main(void) {\n  puts("it runs");\n  \n  return 0;\n}\n`;
  return {
    lesson: await space(
      "Lists",
      { "list.c": c },
      { kind: "lesson", ref: "computer-systems/linked-structures", title: "Linked structures" },
    ),
    problem: await space(
      "Loss",
      Object.fromEntries(problem.files.map((f: any) => [`practice/linear-regression-mse-loss/${f.path}`, f.text])),
      { kind: "problem", ref: "trentorch/linear-regression-mse-loss", title: "Loss" },
      { ide: { tabs: [solution], active: solution } },
    ),
    notebook: await space("Numbers", {
      "numbers.ipynb": JSON.stringify({ cells, metadata: {}, nbformat: 4, nbformat_minor: 5 }),
    }),
    pdf: await space("Book", {}, { kind: "pdf", ref: pdf, title: "Three hundred", at: { page: 150 } }),
    video: await space("Lecture", { "notes.txt": "-\n" }, { kind: "video", url, title: "A lecture" }),
    code: await space("Code", { "main.c": c }, undefined, { view: "code" }),
  };
}

async function evening(name: keyof typeof kinds, d: Desk, w: Awaited<ReturnType<typeof furnish>>): Promise<Evening> {
  const { away, wide } = kinds[name];
  const way = await line(d.port, o.steady ? { away, wide } : name);
  const done: Evening = new Map();
  const profile = scratch("ocsr-evening");
  // Its cache has to outlive a window, as the app's does. (Playwright's own way to answer for a site would switch it off.) Nothing
  // outside is reached, and without a graphics card the terminal draws letters that can be read here.
  const context = await chromium.launchPersistentContext(profile, {
    executablePath: findBrowser(),
    viewport: { width: 1536, height: 864 },
    args: [
      ...["--headless=new", "--no-sandbox", "--disable-3d-apis"],
      "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
    ],
  });
  let page!: Page;
  let asks: string[] = [];
  let began = 0;
  const window = async () => {
    page = await context.newPage();
    page.setDefaultTimeout(45_000);
    page.on("request", (r) => {
      if (r.url().startsWith(way.base))
        asks.push(
          `${String(Math.round(performance.now() - began)).padStart(6)} ${r.method()} ${r.url().slice(way.base.length)}`,
        );
    });
    page.on("websocket", (s) =>
      asks.push(`${String(Math.round(performance.now() - began)).padStart(6)} WS ${new URL(s.url()).pathname}`),
    );
  };
  /** Until nothing has come for a while. */
  const quiet = async () => {
    for (let last = -1, n = 0, end = performance.now() + 12_000; n < 5 && performance.now() < end;) {
      const { up, down } = way.sent;
      n = Math.abs(up + down - last) < 600 ? n + 1 : 0;
      last = up + down;
      await new Promise((r) => setTimeout(r, Math.max(120, kinds[name].away)));
    }
  };
  /** `before`: what belongs to it and nobody waits for, such as all letters but the last. `on`: the clock of the step before runs on. */
  const step = async (
    what: string,
    act: () => unknown,
    seen: () => Promise<unknown>,
    { before = () => {}, on = false }: { before?: () => unknown; on?: boolean } = {},
  ) => {
    if (o.only && !new RegExp(o.only).test(what)) {
      await before();
      await act();
      return void (await seen());
    }
    if (!on) await quiet();
    await before();
    const { down, opened } = way.sent;
    asks = [];
    if (!on) began = performance.now();
    let ms = NaN;
    try {
      await act();
      const own = await seen();
      ms = typeof own === "number" ? own : performance.now() - began;
    } catch (e) {
      console.error(`${name}: ${what}: ${String(e).split("\n")[0]}`);
    }
    done.set(what, {
      ms: Math.round(ms),
      kb: Math.round((way.sent.down - down) / 1024),
      asked: way.sent.opened - opened,
    });
    if (o.asks) console.log(`── ${what}: ${Math.round(ms)} ms\n${asks.join("\n")}`);
  };
  /** Looks with every frame. Playwright by itself looks after 100, 200, 700 milliseconds. */
  const see =
    (css: string, text: RegExp | string = "") =>
    () =>
      page.waitForFunction(
        ([css, source, flags]) => {
          const like = new RegExp(source, flags);
          return [...document.querySelectorAll(css)].some((e) => like.test(e.textContent!) && e.checkVisibility());
        },
        [css, typeof text === "string" ? text : text.source, typeof text === "string" ? "" : text.flags],
      );
  /** Reads for a while: longer than some servers keep a connection that nobody uses. */
  const read = { before: () => new Promise((r) => setTimeout(r, 5500)) };
  const go = (hash: string) => () => page.evaluate((h) => void (location.hash = h), hash);
  /** Types one letter, and waits in the page itself until it stands there. */
  const letter = async (key: string, css: string) => {
    await page.evaluate((css) => {
      const read = () => document.querySelector(css)!.textContent!;
      (window as any).letter = new Promise<number>((done) =>
        addEventListener(
          "keydown",
          () => {
            const had = read();
            const at = performance.now();
            const look = () => (read() !== had ? done(performance.now() - at) : requestAnimationFrame(look));
            requestAnimationFrame(look);
          },
          { once: true, capture: true },
        ),
      );
    }, css);
    await page.keyboard.press(key);
    return page.evaluate(() => (window as any).letter as Promise<number>);
  };
  try {
    await window();
    await step("Open the desk, the first time", () => page.goto(`${way.base}/?key=${d.key}`), see(".home .last"));
    await quiet();
    await page.close();
    await window();
    await step("Open the desk, every other time", () => page.goto(way.base), see(".home .last"));
    await step(
      "A workspace with a lesson",
      go("/w/" + w.lesson),
      async () => {
        await see(".doc, article", /\w/)();
        await see(".view-line", /it.runs/)();
      },
      read,
    );
    await step("The front page", go("/"), see(".home .last"), read);
    await step(
      "A problem",
      go("/w/" + w.problem),
      async () => {
        await see(".doc, article", /\w/)();
        await see(".view-line", "mse")();
      },
      read,
    );
    await step("A notebook", go("/w/" + w.notebook), see(".head .n", /\[1\]/));
    const page150 = '.page[data-page="150"]';
    await step("A book of 300 pages, to read", go("/w/" + w.pdf), see(`${page150}:is(.early, .drawn)`), read);
    await step("A book of 300 pages, to mark", () => {}, see(page150 + ".drawn"), { on: true });
    await step(
      "Ten pages on",
      () =>
        page
          .locator(".reader .page input")
          .fill("160")
          .then(() => page.keyboard.press("Enter")),
      see('.page.drawn[data-page="160"]'),
    );
    await step("A video with its transcript", go("/w/" + w.video), see(".said p"), read);
    await step("The map", go("/map"), see(".map svg"), read);
    await step("Back in the code", go("/w/" + w.code), see(".view-line", /it.runs/));
    const type = (text: string) => ({ before: () => page.keyboard.type(text, { delay: 60 }) });
    await page.keyboard.press("Control+k");
    await step(
      "Search, from the last letter",
      () => page.keyboard.press("e"),
      see("#found [role=option]", /hash.?table/i),
      type("hash tabl"),
    );
    await page.keyboard.press("Escape");
    // The language server reads the headers first, which has nothing to do with the line.
    await new Promise((r) => setTimeout(r, 1500));
    await page.locator(".view-line", { hasText: "it runs" }).click();
    await page.keyboard.press("End");
    await page.keyboard.press("Enter");
    const list = see(".suggest-widget.visible .monaco-list-row");
    await step("The first suggestion", () => page.keyboard.press("s"), list);
    await page.keyboard.press("Escape");
    await page.keyboard.press("Backspace");
    await step("The next suggestion", () => page.keyboard.press("s"), list);
    await page.keyboard.press("Escape");
    await page.keyboard.press("Backspace");
    await step(
      "Hover",
      () => page.locator(".view-line span span", { hasText: /^puts$/ }).hover(),
      see(".monaco-hover", "puts"),
    );
    await page.mouse.move(5, 5);
    await step(
      "Save, until the machine has it",
      () => page.keyboard.press("Control+s"),
      () => page.waitForResponse((r) => r.request().method() === "PUT"),
      type(" "),
    );
    await step(
      "Run, until its first line",
      () => page.keyboard.press("Control+Enter"),
      see(".out .xterm-rows", /it.runs/),
    );
    await step("A terminal", () => page.keyboard.press("Control+Backquote"), see(".shell .xterm-rows", /\$|%|#|❯/));
    await quiet();
    await page.keyboard.type("echo ", { delay: 150 });
    await quiet();
    const rows = ".shell:not([hidden]) .xterm-screen";
    const some: number[] = [];
    const letters = async () => {
      for (const c of "the quick brown fox ") some.push(await letter(c === " " ? "Space" : c, rows));
      return some[0];
    };
    await step("A letter in the terminal, the first after a pause", () => {}, letters);
    done.set("A letter in the terminal, the slowest of the next 19", {
      ms: Math.round(Math.max(...some.slice(1))),
      kb: 0,
      asked: 0,
    });
    await page.keyboard.press("Control+c");
    await step("Switch to another workspace", go("/w/" + w.problem), see(".view-line", "mse"), read);
    await page.locator(".view-line", { hasText: "mse" }).first().click();
    await step("Check, until its result", () => page.keyboard.press("Alt+t"), see(".tests .list .test"));
  } catch (e) {
    console.error(`${name}: ${e}`);
  } finally {
    await context.close();
    way.close();
  }
  return done;
}

const names = (positionals.length ? positionals : ["here", "campus", "home", "train"]) as (keyof typeof kinds)[];
const middle = (all: Evening[]) =>
  new Map(
    [...all[0].keys()].map((k) => {
      const steps = all.map((e) => e.get(k)).filter((s) => !!s);
      return [k, steps.sort((a, b) => a.ms - b.ms)[steps.length >> 1]];
    }),
  );
const run = async (name: keyof typeof kinds) => {
  const all: Evening[] = [];
  for (let n = 0; n < Number(o.times); n++) {
    const d = await startDesk();
    try {
      all.push(await evening(name, d, await furnish(d)));
    } finally {
      await d.stop();
    }
  }
  return [name, middle(all)] as const;
};
// Two at once at most, so that they do not take the processor from each other.
const results: Record<string, Record<string, Step>> = {};
const left = [...names];
const work = async () => {
  for (let n = left.shift(); n; n = left.shift()) {
    const [name, e] = await run(n);
    results[name] = Object.fromEntries(e);
  }
};
await Promise.all([work(), work()]);

const old: typeof results = o.against ? JSON.parse(readFileSync(o.against, "utf8")) : {};
const steps = [...new Set(names.flatMap((n) => Object.keys(results[n])))];
console.log(`| | ${names.join(" | ")} |\n|---|${names.map(() => "--:|").join("")}`);
for (const s of steps) {
  const cell = (n: string) => {
    const now = results[n][s];
    const was = old[n]?.[s];
    return now ? `${was ? `${was.ms} → ` : ""}${now.ms} (${now.kb} KB)` : "";
  };
  console.log(`| ${s} | ${names.map(cell).join(" | ")} |`);
}
if (o.save) {
  const had = existsSync(o.save) ? JSON.parse(readFileSync(o.save, "utf8")) : {};
  mkdirSync(dirname(resolve(o.save)), { recursive: true });
  writeFileSync(o.save, JSON.stringify({ ...had, ...results }, null, 1));
}
process.exit(0);
