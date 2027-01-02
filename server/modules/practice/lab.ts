// The open tests of a lab (modules/labs), run the way its own program lays them out: the reader's code copied to `target`, the tests
// beside it, and both gone afterwards. What is hidden, what it may cost and what it scores is that program's business.
import { createHash } from "node:crypto";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, join, posix } from "node:path";
import { placeOf, testTab } from "../../../shared/labs.ts";
import type { LabAt } from "../content/labs.ts";
import { given } from "../labs/begins.ts";

const ASIDE = new Set([".git", "__pycache__", ".lab", ".pytest_cache", "solution", "visible", "visible_tests"]);
const kept = (p: string) => !ASIDE.has(basename(p)) && !/\.(pyc|egg-info)$/.test(p);
/** What is judged of a lab: its own folder, or the library that grows. */
export const under = (x: LabAt) => (x.target === "forge" ? "src/forge" : placeOf(x.id));
/** A copy of the open tests that came with the handout. */
export const opened = (x: LabAt, path: string) => new RegExp(`^labs/${x.id}/visible(_tests)?/`).test(path);

/** What is written in it, in one number: how a check from before knows whether it still is about the same. */
export function printOf(dir: string, x: LabAt) {
  const h = createHash("sha1");
  const walk = (at: string) => {
    for (const e of readdirSync(join(dir, at), { withFileTypes: true }).sort((a, b) => (a.name < b.name ? -1 : 1))) {
      const p = `${at}/${e.name}`;
      if (!kept(p)) continue;
      if (e.isDirectory()) walk(p);
      // What its programs write is nobody's change.
      else if (e.isFile() && /\.(py|c|cu|h|s|S|sh|sql|toml|md)$/.test(e.name) && statSync(join(dir, p)).size < 1 << 20)
        h.update(p + "\0").update(readFileSync(join(dir, p)));
    }
  };
  if (existsSync(join(dir, under(x)))) walk(under(x));
  return h.digest("hex");
}

/** `dir` is the workspace, `from` the lab in the material. */
export function layOut(dir: string, x: LabAt, from: string) {
  const at = mkdtempSync(join(tmpdir(), "ocsr-lab-"));
  const mine = under(x);
  const target = x.target === "forge" ? "target/forge" : "target";
  mkdirSync(join(at, "tests"));
  if (existsSync(join(dir, mine))) cpSync(join(dir, mine), join(at, target), { recursive: true, filter: kept });
  else mkdirSync(join(at, target), { recursive: true });
  const tests = join(at, "tests/visible");
  cpSync(join(from, x.visible!), tests, { recursive: true, filter: (p) => basename(p) !== "__pycache__" });
  return {
    at,
    tests,
    files: readdirSync(tests)
      .filter((f) => /^test_.*\.py$/.test(f))
      .sort(),
    env: { LAB_TARGET: join(at, target) },
    /** Files of the lab that are not the reader's to change: no mistake is ever said to be there. */
    given: (readdirSync(join(at, target), { recursive: true }) as string[])
      .filter((f) => f.endsWith(".py"))
      .map((f) => join(at, target, f))
      .filter(given),
    /** Where in the workspace a file of this copy is, seen from the tests. A test that is not there is read in a tab of its own. */
    home(p: string): string | undefined {
      const here = posix.normalize(posix.join("tests/visible", p));
      if (here.startsWith(target + "/")) return mine + here.slice(target.length);
      if (!here.startsWith("tests/visible/")) return;
      const name = here.slice("tests/visible/".length);
      const own = ["visible", "visible_tests"].map((d) => `labs/${x.id}/${d}/${name}`);
      return own.find((f) => existsSync(join(dir, f))) ?? (name.includes("/") ? undefined : testTab(x.ref, name));
    },
  };
}
