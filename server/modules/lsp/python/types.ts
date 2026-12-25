// Types for packages that do not say theirs, or say them so that nothing can be made of them: with these, `df["a"].str.` and
// `model.fit(X, y).` have their names. The same that VS Code brings along, fetched once (pins.ts).
import { existsSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { cp, mkdir, rm } from "node:fs/promises";
import { dirname, join } from "node:path";
import type { Tools } from "../../../tools.ts";

const wanted = {
  "pandas-stubs": "pandas/pandas-stubs",
  sklearn: "more/stubs/sklearn",
  skimage: "more/stubs/skimage",
  "sympy-stubs": "more/stubs/sympy-stubs",
};
/** What is said there, and what is true: with it the parts of a split know what they are. */
const amends: [file: string, was: RegExp, is: string][] = [
  [
    "sklearn/model_selection/_split.pyi",
    /def train_test_split\(\s*\*arrays,([\s\S]*?)\) -> list: \.\.\./,
    "_T = TypeVar('_T')\ndef train_test_split(*arrays: _T,$1) -> list[_T]: ...",
  ],
];
let going: Promise<string[]> | undefined;
/** The folder to look into for them. */
export const types = (tools: Tools) =>
  (going ??= (async () => {
    const { path } = await tools.ensure("python-types");
    const dir = join(path, "chosen");
    if (existsSync(dir)) return [dir];
    // The others are older than what those packages say of themselves by now.
    const part = `${dir}.${process.pid}`;
    await mkdir(part, { recursive: true });
    for (const [to, from] of Object.entries(wanted)) {
      await mkdir(dirname(join(part, to)), { recursive: true });
      await cp(join(path, from), join(part, to), { recursive: true });
    }
    for (const [file, was, is] of amends) {
      const f = join(part, file);
      const text = readFileSync(f, "utf8");
      if (was.test(text)) writeFileSync(f, `from typing import TypeVar\n${text.replace(was, is)}`);
    }
    try {
      renameSync(part, dir);
    } catch {
      await rm(part, { recursive: true, force: true }); // another desk was quicker
    }
    return [dir];
  })().catch((e) => {
    going = undefined;
    throw e;
  }));
