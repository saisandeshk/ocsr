// A program must not notice that it is recorded, and nothing it starts may outlive the recording.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { root } from "./lib/desk.ts";
import { record, recordPy } from "./lib/record.ts";

const head =
  "#define _GNU_SOURCE\n#include <errno.h>\n#include <signal.h>\n#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n#include <sys/wait.h>\n#include <unistd.h>\n";
const text = (l: { text: string }[]) => l.map((o) => o.text).join("");
const c = (body: string, o = {}) => record({ "a.c": `${head}int main(int argc, char **argv) {\n${body}\n}\n` }, o);

/** What each prints at a terminal, tried there. `held`: what is still in its buffer when it ends, which a terminal never shows. */
const terminal: [what: string, body: string, prints: string, held?: string][] = [
  ["a fork copies what waits", 'printf("hello ");\nif (!fork()) return 0;\nwait(NULL);\nreturn 0;', "hello hello "],
  ["_exit throws it away", 'printf("sent\\n");\nprintf("never ");\nprintf("seen");\n_exit(3);', "sent\n", "never seen"],
  ["so does a crash", 'printf("lost");\nint *p = NULL;\nreturn *p;', "", "lost"],
  ["write goes first", 'printf("one ");\nwrite(1, "two ", 4);\nprintf("three\\n");\nreturn 0;', "two one three\n"],
  ["both streams in order", 'fprintf(stderr, "a"); puts("b"); fprintf(stderr, "c");\nreturn 0;', "ab\nc"],
  ["the group is its own", 'kill(0, SIGWINCH);\nprintf("%d %d\\n", getpgrp() == getpid(), setsid());\nreturn 0;', "1 -1\n"],
  ["the first file is 3", 'printf("%d\\n", dup(0));\nreturn 0;', "3\n"],
  ["its buffer lies in the heap", 'char *a = malloc(32);\nputs("x");\nchar *b = realloc(a, 64);\nprintf("%d\\n", a == b);\nreturn 0;', "x\n0\n"],
  ["it knows its name", 'printf("%s %d\\n", argv[0], argc);\nreturn 0;', "./tool 2\n"],
]; // prettier-ignore
for (const [what, body, prints, held = ""] of terminal)
  test("it prints what it prints at a terminal: " + what, async () => {
    const { t } = await c(body, { name: "./tool", args: ["x"] });
    assert.equal(text(t.printedBefore(Infinity)), prints);
    assert.equal(text(t.held(Infinity)), held);
  });

test("text that waits in the buffer belongs to the line that printed it", async () => {
  const { t } = await c('for (int i = 1; i < 4; i++)\n    printf("%d ", i);\nputs("!");\nreturn 0;');
  const at = Array.from({ length: t.length }, (_, n) => text(t.printedBefore(n)) + "|" + text(t.held(n)));
  assert.deepEqual([...new Set(at)], ["|", "|1 ", "|1 2 ", "|1 2 3 ", "1 2 3 !\n|"]);
  assert.deepEqual(
    t.printedBefore(Infinity).map((o) => [o.text, t.line(o.by - 1)]),
    [["1 ", 11], ["2 ", 11], ["3 ", 11], ["!\n", 12]], // prettier-ignore
  );
});

test("Python: the same files, name and order, a child that ends quietly, and a sudden end", async () => {
  const { t } = await recordPy({
    "a.py":
      "import os, sys\nprint(open('/dev/null').fileno(), sys.argv[0], file=sys.stderr)\nif os.fork() == 0:\n    sys.exit(0)\nos.wait()\nprint('é'); os._exit(4)\n",
  });
  assert.equal(text(t.printedBefore(Infinity)), "3 a.py\né\n");
  assert.equal(t.ending?.code, 4);
  assert.equal(t.line(t.length - 1), 6);
});

/** Processes that carry a mark in their environment. */
const marked = (mark: string) =>
  readdirSync("/proc").filter((p) => {
    try {
      return /^\d+$/.test(p) && readFileSync(`/proc/${p}/environ`, "latin1").includes("OCSR_MARK=" + mark);
    } catch {
      return false;
    }
  });
/** They are ended at once, but it takes the system a moment to be done with it. */
const gone = async (mark: string) => {
  for (let i = 0; i < 60 && marked(mark).length; i++) await new Promise((r) => setTimeout(r, 50));
  return marked(mark).length === 0;
};
for (const [what, body] of [
  ["a daemon", "daemon(1, 0);\nfor (;;) pause();"],
  [
    "a grandchild in a session of its own",
    "if (!fork()) {\n    setsid();\n    if (!fork()) for (;;) pause();\n    _exit(0);\n}\nwait(NULL);\nreturn 0;",
  ],
  ["what a shell left in the background", 'return system("setsid sleep 1000 & sleep 1001 &");'],
  ["a child of a program that crashed", "if (!fork()) for (;;) pause();\nabort();"],
] as const)
  // prettier-ignore
  test("nothing stays behind: " + what, async () => {
    const mark = `${process.pid}-${what.length}`;
    await c(body, { env: { OCSR_MARK: mark } });
    assert.ok(await gone(mark));
  });

test("nothing stays behind when the desk itself is killed in the middle", async () => {
  const mark = process.pid + "-desk";
  const program = `${head}int main(void) {\n    if (!fork()) {\n        setsid();\n        for (;;) pause();\n    }\n    for (;;) pause();\n}\n`;
  const desk = spawn(
    process.execPath,
    [
      "--input-type=module",
      "-e",
      `const { record } = await import(${JSON.stringify(join(root, "test/lib/record.ts"))}); await record({ "a.c": ${JSON.stringify(program)} }, { env: { OCSR_MARK: "${mark}" } });`,
    ],
    { stdio: "ignore" },
  );
  for (let i = 0; i < 400 && marked(mark).length < 4; i++) await new Promise((r) => setTimeout(r, 25));
  assert.equal(marked(mark).length, 4, "the guard, the recorder, the program and its child");
  desk.kill("SIGKILL");
  assert.ok(await gone(mark));
});

test("no files stay behind", async () => {
  const { dir } = await c('puts("x");\nreturn 0;', { stdin: "input\n" });
  assert.deepEqual(readdirSync(dir), ["a.c"]);
  const cache = process.env.OCSR_CACHE!;
  const left = (at: string) => (existsSync(join(cache, at)) ? readdirSync(join(cache, at)) : []);
  assert.deepEqual(
    left("trace").filter((f) => f.startsWith(`out-${process.pid}-`)),
    [],
  );
});
