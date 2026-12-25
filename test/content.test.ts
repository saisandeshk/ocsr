import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { readFileSync, rmSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { brief, pieces } from "../client/src/features/topic/prose.ts";
import type { Atlas, Doc } from "../shared/types.ts";
import { startDesk, type Desk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";

// Needs the material on this machine (content/sources.json says where from). Without it there is nothing to test.
let d: Desk;
let atlas: Atlas;
let here = false;
before(async () => {
  d = await startDesk();
  const s = (await d.api("GET", "/content")).data;
  here = s.sources.every((x: any) => x.here);
  atlas = (await d.api("GET", "/atlas")).data;
});
after(() => d.stop());
const doc = async (ref: string) => {
  const r = await d.api("GET", "/doc/" + ref.split("/").map(encodeURIComponent).join("/"));
  assert.equal(r.status, 200, `${ref}: ${JSON.stringify(r.data).slice(0, 200)}`);
  return r.data as Doc;
};
const run = (cmd: string, args: string[], cwd: string) =>
  new Promise<{ code: number; out: string }>((done) =>
    execFile(cmd, args, { cwd, timeout: 20000, env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1" } }, (e, out, err) =>
      done({ code: e ? ((e as any).code ?? 1) : 0, out: out + err }),
    ),
  );

test("the map holds every topic, and every link on it exists", async (t) => {
  if (!here) return t.skip("the material is not on this machine");
  const topics = Object.values(atlas.topics);
  assert.ok(topics.length >= 139);
  assert.ok(atlas.paths.length >= 15);
  assert.deepEqual((await d.api("GET", "/content")).data.missing, []);
  for (const p of atlas.paths) for (const id of p.topics) assert.ok(atlas.topics[id], `${p.id} names ${id}`);
  for (const x of topics) for (const n of x.needs) assert.ok(atlas.topics[n], `${x.id} needs ${n}`);
  const python = atlas.topics["python-in-depth"].resources.find((r) => r.title === "Practical Python Programming")!;
  assert.match(python.url, /^https:\/\/web\.archive\.org\//, "what is gone leads to where it is kept");
  assert.match(python.use!, /taken the course off the web/);
});

test("addresses in a sentence become links under short names", () => {
  const cut = (text: string) => pieces(text).map((p) => (p.url ? `<${p.text}>` : p.text));
  const u = "https://x.org/a/b/06-policy-gradients.html";
  assert.deepEqual(cut(`Ch. 6 (gradients, ${u}), then more`), [
    "Ch. 6 (gradients, ",
    "<x.org/…/06-policy-gradients>",
    "), then more",
  ]);
  assert.equal(pieces(`(see ${u}).`)[1].url, u);
  assert.equal(
    pieces("https://en.wikipedia.org/wiki/C_(language).")[0].url,
    "https://en.wikipedia.org/wiki/C_(language)",
  );
  assert.deepEqual(cut("[the files](https://x.org/f.zip) too"), ["<the files>", " too"]);
  assert.deepEqual(pieces("run `uv sync`."), [{ text: "run " }, { text: "uv sync", code: true }, { text: "." }]);
  assert.deepEqual(
    [
      "https://arxiv.org/abs/1409.0473",
      "https://youtu.be/zduSFxRajkE",
      "https://www.youtube.com/playlist?list=PL",
      "https://github.com/o/r/tree/main/x",
      "https://d2l.ai/chapter_x/index.html",
      "https://x.org/",
    ].map(brief),
    ["arXiv 1409.0473", "YouTube", "YouTube playlist", "o/r", "d2l.ai/chapter_x", "x.org"],
  );
});

test("a lesson, a part, an exercise, a project and a problem all open", async (t) => {
  if (!here) return t.skip();
  const lesson = await doc("computer-systems/linked-structures");
  assert.equal(lesson.kind, "lesson");
  assert.ok(lesson.questions.length > 3);
  assert.ok(lesson.cells.some((c) => c.mode === "run" || c.mode === "part"));
  assert.match(lesson.html, /<section class="sec"/);
  assert.ok(lesson.prev && lesson.next);
  assert.ok(!("faults" in lesson));
  // How a word is said stands beside it only where that is not how it is written.
  const words = (await doc("mathematics-from-scratch/what-probability-means")).html;
  assert.match(words, /id="w-dutch-book">.*<td><\/td><\/tr>/);
  assert.match(words, /id="w-odds">.*three to seven/);
  const part = await doc("computer-systems/part-04");
  assert.match(part.html, /data-ref="computer-systems\/linked-structures"/);
  const project = await doc("oser/lru-cache");
  const step = await doc("oser/lru-cache/linked-list");
  assert.equal(step.kind, "exercise");
  assert.match(step.html, /data-sec="task"/);
  assert.ok((await doc("oser/unix/cat")).cases!.length > 1);
  assert.ok(project.credit?.url, "work of others is credited");
  const p = await doc("trentorch/linear-regression-mse-loss");
  assert.equal(p.kind, "problem");
  assert.ok(p.files!.find((f) => f.path === "tests.py"));
  assert.ok(!p.html.includes('class="explanation"'));
  const s = (await d.api("GET", "/doc/trentorch/linear-regression-mse-loss/solution")).data;
  assert.ok(s.files[0].text.includes("def "));
  assert.equal((await d.api("GET", "/doc/computer-systems/no-such-lesson")).status, 404);
});

test("a question is found by its id, wherever it was asked", async (t) => {
  if (!here) return t.skip();
  const q = (await doc("computer-systems/linked-structures")).questions[0];
  const [ref, at] = q.id.split("#");
  const got = (await d.api("GET", `/question/${ref}?at=${at}`)).data;
  assert.equal(got.q, q.q);
  assert.ok(got.title);
});

test("figures are redrawn for the dark, and nothing outside the material can be read", async (t) => {
  if (!here) return t.skip();
  const src = /src="\/api(\/figure\/[^"]+\.svg)"/.exec((await doc("computer-systems/linked-structures")).html)![1];
  const light = await d.api("GET", src);
  const dark = await d.api("GET", src + "?theme=dark");
  assert.match(light.data, /<svg/);
  assert.match(dark.data, /<svg/);
  assert.notEqual(light.data, dark.data);
  for (const bad of [
    "/figure/..%2f..%2f..%2fetc%2fpasswd",
    "/course-file/..%2f..%2f..%2fetc%2fpasswd",
    "/course-file/computer-systems/..%2f..%2f..%2f..%2f..%2fetc%2fpasswd",
    "/doc/..%2f..%2fetc%2fpasswd",
  ])
    assert.ok((await d.api("GET", bad)).status >= 400, bad);
});

test("blocks prepared from lessons print what the lessons say they print", async (t) => {
  if (!here) return t.skip();
  const want: [string, string[]][] = [
    [
      "c",
      [
        "computer-systems/linked-structures",
        "computer-systems/structures",
        "computer-systems/pointers-to-pointers-and-const",
        "computer-systems/why-c-and-what-c-is-close-to",
        "data-structures-and-algorithms/variables-values-references-and-pointers",
      ],
    ],
    [
      "python",
      [
        "mathematics-from-scratch/what-a-proof-is",
        "data-structures-and-algorithms/what-an-algorithm-and-a-data-structure-really-are",
        "data-structures-and-algorithms/why-we-count-steps-instead-of-seconds",
        "mathematics-for-llms/loss-as-a-single-number-to-shrink",
        "building-ml-software/decorators",
        "system-design/thundering-herds-stampedes-and-hot-keys",
      ],
    ],
  ];
  const jobs: Promise<void>[] = [];
  let ran = 0;
  for (const [lang, refs] of want)
    for (const ref of refs) {
      const x = await doc(ref);
      for (const c of x.cells
        .filter(
          (c) =>
            c.lang === lang &&
            (c.mode === "run" || c.mode === "part") &&
            c.output !== undefined &&
            !Object.keys(c.attrs).length,
        )
        .slice(0, 4))
        jobs.push(
          (async () => {
            const f = (await d.api("GET", `/cell/${ref}?cell=${c.id}`)).data;
            const dir = scratch("ocsr-cell");
            const w = (await d.api("POST", "/workspaces", { name: `cell ${lang} ${c.id} ${ref.split("/")[1]}` })).data
              .id;
            try {
              const made = (await d.api("POST", "/cell/" + ref, { workspace: w, folder: "lesson", cell: c.id })).data;
              assert.equal(made.main, f.main);
              const at = join(d.home, "workspaces", w, "lesson");
              assert.ok(readFileSync(join(at, f.main), "utf8").length > 5);
              let r = { code: 0, out: "" };
              if (lang === "c") {
                r = await run(
                  "gcc",
                  [
                    "-std=c17",
                    "-g",
                    "-o",
                    join(dir, "a"),
                    ...f.files.filter((x: any) => x.path.endsWith(".c")).map((x: any) => x.path),
                    "-lm",
                  ],
                  at,
                );
                assert.equal(r.code, 0, r.out);
                r = await run("setarch", ["-R", join(dir, "a")], at);
              } else r = await run("python3", [f.main], at);
              // Where the stack starts depends on the environment of whoever runs it; everything else must match to the letter.
              const same = (s: string) => s.replace(/0x7ff[0-9a-f]+/g, "0x7ff…").trim();
              assert.equal(same(r.out), same(c.output!), `${ref}#${c.id}`);
              ran++;
            } finally {
              rmSync(dir, { recursive: true, force: true });
            }
          })(),
        );
    }
  const ends = await Promise.allSettled(jobs);
  for (const e of ends) if (e.status === "rejected") throw e.reason;
  assert.ok(ran >= 10, `only ${ran} blocks ran`);
});
