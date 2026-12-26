// What the guard holds back (server/modules/run/guard.c). kill(-1, …) would end every process of whoever runs these tests, so nobody
// calls it here: the guard is built with a process in its place that does not exist, and what it does then is the same.
import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { before, test } from "node:test";
import { which } from "../server/modules/run/guard.ts";
import { Files } from "../server/modules/run/problems.ts";
import { verdict } from "../server/modules/run/verdict.ts";
import { type Desk, startDesk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";

const NOBODY = "999999999"; // more than any system counts to
const dir = scratch("ocsr-guard");
const guard = join(dir, "guard");
const ask = join(dir, "ask");
const skip = (!which("gcc") && "no gcc here") || (!["x64", "arm64", "riscv64"].includes(process.arch) && "not on this processor"); // prettier-ignore
before(() => {
  if (skip) return;
  const c = (from: string, to: string, ...more: string[]) => execFileSync("gcc", ["-Wall", ...more, "-o", to, from]);
  c(join(import.meta.dirname, "../server/modules/run/guard.c"), guard, `-DEVERYBODY=${NOBODY}`);
  // ask PID SIGNAL: says what kill says. "p" is its parent. Of its own accord it asks nobody but one process.
  writeFileSync(
    join(dir, "ask.c"),
    `#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
int main(int argc, char **argv)
{
    int who = argc < 3 ? 0 : argv[1][0] == 'p' ? getppid() : atoi(argv[1]);
    if (who < 1) return 3;
    printf("%d", kill(who, atoi(argv[2])) ? errno : 0);
}
`,
  );
  c(join(dir, "ask.c"), ask);
});
const run = (...args: string[]) => {
  const r = spawnSync(guard, args, { cwd: dir, encoding: "utf8" });
  return [r.stdout, r.status, r.signal];
};
const [EPERM, ESRCH] = ["1", "3"];

test("a signal to everybody stops the program before anyone gets it; asking and other signals go on", { skip }, () => {
  assert.deepEqual(run("-k", ask, NOBODY, "15"), ["", null, "SIGSYS"]);
  assert.deepEqual(run("-k", ask, NOBODY, "0"), [ESRCH, 0, null]);
  assert.deepEqual(run("-k", ask, "999999998", "15"), [ESRCH, 0, null]);
  assert.deepEqual(run("-o", "r.json", ask, NOBODY, "9"), ["", 128 + 31, null]);
  assert.equal(JSON.parse(readFileSync(join(dir, "r.json"), "utf8")).signal, 31);
  // What the program starts is held to the same.
  assert.deepEqual(run("-k", "sh", "-c", `./ask ${NOBODY} 15; echo $?`)[0], `${128 + 31}\n`);
});
test("the desk and what watches over a program cannot be signalled by it", { skip }, () => {
  // A shell stands in for the desk.
  const r = spawnSync("sh", ["-c", `"${guard}" -k "${ask}" p 15; echo " and lives"`], { encoding: "utf8" });
  assert.equal(r.stdout, `${EPERM} and lives\n`);
  assert.deepEqual(run(ask, "p", "9"), [EPERM, 0, null]);
});
test("a program that takes more and more memory is ended with all that it has started", { skip }, () => {
  const grow = join(dir, "grow");
  writeFileSync(
    grow + ".c",
    `#include <stdlib.h>
#include <string.h>
#include <unistd.h>
int main(void)
{
    if (!fork()) for (;;) pause();
    for (;;) memset(malloc(1 << 20), 1, 1 << 20), usleep(500);
}
`,
  );
  execFileSync("gcc", ["-o", grow, grow + ".c"]);
  run("-o", "grow.json", "-m", "200000", grow);
  const r = JSON.parse(readFileSync(join(dir, "grow.json"), "utf8"));
  assert.equal(r.why, "memory");
  assert.ok(r.peakKb > 200_000 && r.peakKb < 1_500_000, `it had ${r.peakKb} kB`);
  const left = readdirSync("/proc").filter((p) => {
    try {
      return /^\d+$/.test(p) && readFileSync(`/proc/${p}/cmdline`, "utf8").split("\0")[0] === grow;
    } catch {
      return false;
    }
  });
  assert.deepEqual(left, []);
});
test("whoever is stopped there is told why", { skip }, async () => {
  const report = { code: -1, signal: 31, why: "", errno: 0, ms: 1, cpuMs: 1, peakKb: 1, sicode: 1, addr: "0" } as const;
  const v = verdict(report, { code: 159, signal: 0 }, "", new Files(dir), { lang: "c" });
  assert.equal(v.message, "Stopped by a signal to everybody");
  assert.match(v.crash!.why, /every process you have on this machine.*-1 is also what `fork` returns/s);
  // In Check too. The program sends itself what it would be sent.
  const d: Desk = await startDesk();
  try {
    const { id } = (await d.api("POST", "/workspaces", { name: "G" })).data;
    writeFileSync(join(d.home, "workspaces", id, "a.c"), "#include <signal.h>\nint main(void) { raise(SIGSYS); }\n");
    const { data } = await d.api("POST", `/check/${id}`, { path: "a.c", cases: [{ stdout: "", args: "" }] });
    assert.equal(data.passed, 0);
    assert.match(data.results[0].message, /every process you have on this machine/);
  } finally {
    await d.stop();
  }
});
