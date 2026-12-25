// Folders that a test needs for a while. They go when the test process ends, however it ends well or badly: a day of testing
// would otherwise leave thousands behind, and /tmp has room for only so many.
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const made: string[] = [];
process.once("exit", () => made.forEach((d) => rmSync(d, { recursive: true, force: true })));
for (const s of ["SIGINT", "SIGTERM", "SIGHUP"] as const) process.once(s, () => process.exit(1));
export function scratch(name: string) {
  const d = mkdtempSync(join(tmpdir(), name + "-"));
  made.push(d);
  return d;
}
