// A map with two stations and two courses, written for the tests. Their names are those that content/links.yaml knows, so that they
// find their stations as the real ones do, and what they say was made up here: the real ones are not everywhere, and not for everybody.
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { scratch } from "./scratch.ts";

const lesson = (title: string, line: string, more = "Words, and more words.") =>
  `## ${title}\n\n*Lesson · 1 of 9*\n\n${line && `> **In one sentence**\n> ${line}\n\n`}${more}\n\n### Again\n\nThe same, once more.\n\n`;
const part = (n: number, title: string, about: string, lessons: [string, string, string?][], table = false) => {
  const slug = (s: string) => s.toLowerCase().replace(/[^\w ]/g, "").replaceAll(" ", "-"); // prettier-ignore
  const list = table
    ? `## The lessons\n\n| Lesson | Title | In one line |\n| --- | --- | --- |\n${lessons.map(([t, , line], i) => (line ? `| ${n}.${i + 1} | [${t}](#${slug(t)}) | ${line} |\n` : "")).join("")}\n`
    : "";
  return `# Part ${n}: ${title}\n\n*Part ${n} · ${lessons.length} lessons*\n\n${about}\n\n${list}## Contents\n\n${lessons.map(([t]) => `- [${t}](#${slug(t)})\n`).join("")}\n${lessons.map(([t, line]) => lesson(t, line)).join("")}`;
};

export const files: Record<string, string> = {
  "courses/index.json": "{}",
  "courses/courses/computer-systems/README.md": `# Lamps from First Principles

> **In one sentence**
> A lamp with two buttons becomes a computer, \`bit\` by *bit*.

Read [Part 0](part-00-a-lamp.md) first, and then the rest.

## The parts

- [Part 0: A Lamp](part-00-a-lamp.md): what \`one\` lamp can remember. *References: none.*
- **[Part 1: Counting Letters](part-01-counting-letters.md).** rows of lamps that count.

## Course Contents

- [Part 0: A Lamp](part-00-a-lamp.md)
`,
  "courses/courses/computer-systems/part-00-a-lamp.md": part(
    0,
    "A Lamp",
    "This part has one lamp.",
    [
      ["On and Off", "A lamp remembers one thing.", "A lamp that stays on `remembers`."],
      ["Two Buttons", "With two buttons one can ask and answer."],
    ],
    true,
  ),
  "courses/courses/computer-systems/part-01-counting-letters.md": part(1, "Counting Letters", "A row of lamps.", [
    ["A Row of Lamps", "A row of lamps is a number."],
    ["Letters in a Row", "Every letter has its lamp."],
  ]),
  // No station has this part. Whoever goes along the lines alone never comes to it.
  "courses/courses/computer-systems/part-40-far-away.md": part(
    40,
    "Far Away",
    "## Why\n\nWelcome. Dr. A. B. Lamp said it first. Nobody has been here for long. " +
      "And so it goes on. ".repeat(20),
    [["The Last Lamp", ""]],
  ),
  "courses/courses/computer-systems/appendix-words.md": "# Appendix A: Words\n\nLamp: it shines.\n",
  "courses/courses/building-ml-software/README.md":
    "# A Garden of Numbers\n\nA garden is grown here, from the first seed. It needs water.\n\n## Course Contents\n",
  "courses/courses/building-ml-software/part-00-seeds.md": part(0, "Seeds", "A seed is small.", [
    ["The First Seed", "It begins with one seed."],
  ]),
  "roadmap/research/skeleton.yaml": `paths: { core: Core }
nodes:
  - { id: dev-environment, title: Tools, scope: What one works with., paths: [core] }
  - { id: c-programming, title: Letters, scope: Programs that count., paths: [core], hard: [dev-environment] }
`,
  "roadmap/research/nodes/dev-environment.yaml": "level: beginner\nresources: []\n",
  "roadmap/research/nodes/c-programming.yaml": "level: beginner\nresources: []\n",
  "roadmap/site/content/paths.yaml": `families: [{ id: all, title: All, paths: [core] }]
paths:
  core: { short: Core, code: CO, tagline: Everything., destination: Somewhere. }
`,
};
/** What a desk is to be told so that it has this material and no other: `sources` of its config.json. */
export function material() {
  const dir = scratch("ocsr-material");
  for (const [f, text] of Object.entries(files)) {
    mkdirSync(dirname(join(dir, f)), { recursive: true });
    writeFileSync(join(dir, f), text);
  }
  const nowhere = { path: join(dir, "nowhere") };
  return {
    courses: { path: join(dir, "courses") },
    roadmap: { path: join(dir, "roadmap") },
    ...{ oser: nowhere, trentorch: nowhere, atlas: nowhere },
  };
}
/** The folder of a desk that begins with it. */
export function homeWith(sources = material()) {
  const home = scratch("ocsr-home");
  writeFileSync(join(home, "config.json"), JSON.stringify({ sources }));
  return home;
}
