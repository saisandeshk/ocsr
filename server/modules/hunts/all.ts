// Every program with one mistake that there is, made out of what lies in content/hunts/ and of the material on this machine.
//   typical.yaml   mistakes that were written down beside the solutions of our own tests (content/tests/<exercise>/reference/wrong-*)
//   made.jsonl     small changes to the solutions of TrenTorch's problems, found by content/hunts/make.ts
import { createHash } from "node:crypto";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { basename, extname, join } from "node:path";
import { parse as yaml } from "yaml";
import { differing } from "../../../shared/hunts.ts";
import { langOf } from "../../../shared/syntax.ts";
import type { Lang } from "../../../shared/types.ts";
import { root } from "../../config.ts";
import type { Library } from "../content/library.ts";
import { solutionsOf } from "../content/problem.ts";

/** One line of made.jsonl. `of`: the beginning of the SHA-256 of the solution it belongs to. */
export type Made = {
  ref: string;
  of: string;
  at: number;
  old: string;
  new: string;
  level: number;
  kind: string;
  says: string;
};
export type HuntAt = {
  id: string;
  ref: string;
  title: string;
  lang: Lang;
  level: number;
  topics: string[];
  says: string;
  /** Where it is worked on, in any workspace. */ folder: string;
  file: string;
  /** Files of the exercise's tests that have to lie beside it, from content/tests. */ beside: string[];
  texts: () => { wrong: string; right: string };
};

const sha = (s: string) => createHash("sha256").update(s).digest("hex");
const dir = join(root, "content/hunts");
const stem = (ref: string) =>
  ref
    .split("/")
    .pop()!
    .replace(/^problem-/, "");
const read = (f: string) => readFileSync(f, "utf8");
/** What a hunt is called says nothing about the mistake: whoever sees "aligns-the-offset" has found it. */
const place = (ref: string, what: string, file: string) => {
  const sign = sha(what).slice(0, 4);
  return { id: `${ref}/${sign}`, folder: `hunts/${stem(ref)}-${sign}`, file };
};
/** Longer programs take longer to search, and a mistake of several lines is seen sooner than one of a letter. */
function levelOf(right: string, wrong: string) {
  const lines = right.split("\n").filter((l) => l.trim()).length;
  const size = differing(right.split("\n"), wrong.split("\n")).reduce((n, p) => n + p.was.length + p.now.length, 0);
  const n = (lines <= 45 ? 1 : lines <= 110 ? 2 : 3) + (size > 6 ? -0.5 : 0);
  return Math.max(1, Math.round(n));
}

function typical(lib: Library): HuntAt[] {
  const all: Record<string, Record<string, string>> = yaml(read(join(dir, "typical.yaml")));
  return Object.entries(all).flatMap(([ref, mistakes]) => {
    const at = lib.index.oser?.refs[ref] ?? lib.index.own?.refs[ref];
    const from = join(root, "content/tests", ref, "reference");
    if (!at || !existsSync(from)) return [];
    const files = readdirSync(from);
    return Object.entries(mistakes).flatMap(([name, says]) => {
      const wrong = files.find((f) => f.replace(/\.\w+$/, "") === `wrong-${name}`);
      const right = wrong && `solution${extname(wrong)}`;
      if (!right || !files.includes(right)) return [];
      const texts = () => ({ wrong: read(join(from, wrong)), right: read(join(from, right)) });
      const { wrong: w, right: r } = texts();
      return [
        {
          ...place(ref, name, basename(ref) + extname(wrong)),
          ref,
          title: at.title,
          lang: langOf(wrong) as Lang,
          level: levelOf(r, w),
          topics: lib.topics(ref),
          says,
          beside: files.filter((f) => !/^(solution|wrong-)/.test(f)).map((f) => join(from, f)),
          texts,
        },
      ];
    });
  });
}
function made(lib: Library): HuntAt[] {
  const file = join(dir, "made.jsonl");
  const t = lib.index.trentorch;
  const tree = lib.trees.trentorch;
  if (!t || !tree || !existsSync(file)) return [];
  const all = read(file)
    .split("\n")
    .filter(Boolean)
    .map((l) => JSON.parse(l) as Made)
    .filter((m) => t.problems[m.ref] && !t.problems[m.ref].better);
  const refs = [...new Set(all.map((m) => m.ref))];
  const solutions = solutionsOf(refs.map((ref) => t.problems[ref]), tree, lib.own); // prettier-ignore
  return all.flatMap((m) => {
    const right = solutions.get(m.ref);
    // The solution has been changed since: the sentence may say something about it that is no longer so.
    if (!right || !sha(right).startsWith(m.of) || right.slice(m.at, m.at + m.old.length) !== m.old) return [];
    return [
      {
        ...place(m.ref, `${m.at} ${m.old}\0${m.new}`, "solution.py"),
        ref: m.ref,
        title: t.problems[m.ref].title,
        lang: "python" as Lang,
        level: m.level,
        topics: lib.topics(m.ref),
        says: m.says,
        beside: [],
        texts: () => ({ right, wrong: right.slice(0, m.at) + m.new + right.slice(m.at + m.old.length) }),
      },
    ];
  });
}
export const allOf = (lib: Library): HuntAt[] => [...typical(lib), ...made(lib)];
