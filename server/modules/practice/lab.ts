// The open tests of a lab (modules/labs), run the way its own program lays them out: the reader's code copied to `target`, the tests
// beside it, and both gone afterwards. What is hidden, what it may cost and what it scores is that program's business.
import { cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, join, posix } from "node:path";
import type { LabAt } from "../content/labs.ts";

const ASIDE = new Set([".git", "__pycache__", ".lab", ".pytest_cache", "solution", "visible"]);
const kept = (p: string) => !ASIDE.has(basename(p)) && !/\.(pyc|egg-info)$/.test(p);

/** `dir` is the workspace, `from` the lab in the material. */
export function layOut(dir: string, x: LabAt, from: string, only?: string) {
  const at = mkdtempSync(join(tmpdir(), "ocsr-lab-"));
  const mine = x.target === "forge" ? "src/forge" : `labs/${x.id}`;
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
      .filter((f) => /^test_.*\.py$/.test(f) && (!only || f === only))
      .sort(),
    env: { LAB_TARGET: join(at, target) },
    /** Where in the workspace a file of this copy is, seen from the tests. */
    home(p: string): string | undefined {
      const here = posix.normalize(posix.join("tests/visible", p));
      if (here.startsWith(target + "/")) return mine + here.slice(target.length);
      const own = `labs/${x.id}/visible/${here.slice("tests/visible/".length)}`;
      return here.startsWith("tests/visible/") && existsSync(join(dir, own)) ? own : undefined;
    },
  };
}
