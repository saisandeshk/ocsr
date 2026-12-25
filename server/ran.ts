// Whether the reader has run something in a workspace, and so has said that its programs may run.
//
// A repository from the web is read before it is trusted. Until its owner has run a program, a notebook, a test or a terminal there,
// nothing in it is started by itself: rust-analyzer does not build it (no build.rs, no procedural macro, no `cargo check`), zls does
// not run its build.zig, and a `.venv` that came along is not asked what it has. From the first run on, the editor's tools do for it
// all that they do for one's own code.
//
// The mark is a file in the workspace's own .ocsr. No archive and no repository can bring one: what is unpacked never goes in there
// (take/archive.ts), and a clone gets a folder of its own below the workspace.
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const mark = (workspace: string) => join(workspace, ".ocsr", "ran");
export const ran = (workspace: string) => existsSync(mark(workspace));

const heard = new Set<(workspace: string) => void>();
/** Hears of the first run in a workspace: more is known of it from then on. */
export const onFirstRun = (f: (workspace: string) => void) => void heard.add(f);
/** The reader runs something here. */
export function ranHere(workspace: string) {
  if (ran(workspace)) return;
  try {
    mkdirSync(join(workspace, ".ocsr"), { recursive: true });
    writeFileSync(mark(workspace), "");
  } catch {
    return; // it is on its way out
  }
  heard.forEach((f) => f(workspace));
}
