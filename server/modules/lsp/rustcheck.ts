// Run by rust-analyzer after a save, for folders without Cargo: compiles the program the saved file belongs to, without
// keeping the result, and passes on what rustc says. Arguments: rustc, edition, workspace folder, saved file.
import { spawnSync } from "node:child_process";
import { readdirSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { rustRoots } from "./servers.ts";

const [rustc, edition, dir, saved] = process.argv.slice(2);
const out = join(tmpdir(), `ocsr-check-${process.pid}.rmeta`);
const roots = rustRoots(
  (readdirSync(dir, { recursive: true }) as string[])
    .filter((f) => f.endsWith(".rs") && !/(^|\/)(target|\.ocsr|\.git)\//.test(f))
    .map((f) => join(dir, f)),
);
// The file itself when it is a program; otherwise the nearest program that could include it.
const root = roots.includes(saved)
  ? saved
  : (roots.filter((r) => saved.startsWith(dirname(r) + "/")).sort((a, b) => b.length - a.length)[0] ?? saved);
const kind = /\bfn\s+main\b/.test(readFileSync(root, "utf8")) ? "bin" : "lib";
const r = spawnSync(
  rustc,
  ["--edition", edition, "--crate-type", kind, "--error-format=json", "--emit=metadata", "-o", out, root],
  { cwd: dir, encoding: "utf8", maxBuffer: 32 << 20 },
);
rmSync(out, { force: true });
process.stdout.write(r.stderr || "");
