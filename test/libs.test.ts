// Libraries without an administrator: which package has a header, what the compiler means when it misses one, unpacking half a
// system so that it works beside the other half, and one whole way with a small package of our own.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { chmodSync, existsSync, mkdirSync, readFileSync, readlinkSync, symlinkSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { packagesIn, wanted } from "../client/src/features/run/packages.ts";
import { choose, mend, merge, parcels, whole } from "../server/libs.ts";
import { bringsMain } from "../server/modules/run/belong.ts";
import { lacks } from "../server/modules/run/lacks.ts";
import type { RunState } from "../shared/types.ts";
import { root, startDesk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";

const triple = process.arch === "arm64" ? "aarch64-linux-gnu" : "x86_64-linux-gnu";
const arch = process.arch === "arm64" ? "arm64" : "amd64";

test("which package has a header or a library", () => {
  const all = [
    ["usr/include/SDL2/SDL.h", "universe/libdevel/libsdl2-compat-dev,universe/libdevel/libsdl2-dev"],
    [`usr/include/${triple}/curl/curl.h`, "libdevel/libcurl4-gnutls-dev,libdevel/libcurl4-openssl-dev"],
    ["usr/include/boost/version.hpp", "universe/libdevel/libboost1.83-dev,libdevel/libboost1.90-dev"],
    ["usr/include/eigen3/Eigen/Dense", "universe/libdevel/libeigen3-dev"],
    ["usr/include/a/b/c/deep.h", "devel/deep-dev"],
    ["usr/include/s390x-linux-gnu/only.h", "devel/other-dev"],
    [`usr/lib/${triple}/libyaml.so`, "libdevel/libyaml-dev"],
    [`usr/lib/${triple}/libyaml-cpp.so`, "libdevel/libyaml-cpp-dev"],
  ].map(([path, p]) => ({ path, packages: p.split(",") }));
  const is = (what: string) => choose(what, all);
  assert.deepEqual(is("SDL2/SDL.h"), { package: "libsdl2-dev" });
  assert.deepEqual(is("curl/curl.h"), { package: "libcurl4-openssl-dev" });
  assert.deepEqual(is("boost/version.hpp"), { package: "libboost1.90-dev" }, "the distribution's own comes first");
  assert.deepEqual(is("Eigen/Dense"), { package: "libeigen3-dev", dir: "eigen3" });
  assert.deepEqual(is("SDL.h"), { package: "libsdl2-dev", dir: "SDL2" });
  assert.deepEqual(is("-lyaml"), { package: "libyaml-dev" });
  for (const x of ["deep.h", "only.h", "-lyam", "DL.h"]) assert.equal(is(x), null, x);
  assert.deepEqual(parcels("'http://x/a_1%2b2_amd64.deb' a_1+2_amd64.deb 180250 SHA256:ab\nReading …\n"), [
    { name: "a", size: 180250 },
  ]);
});

test("what a program lacks, from what the compiler and the linker say", () => {
  const gcc = (h: string, q = "<>") =>
    `line.c:2:10: \x1b[31mfatal error: \x1b[m${h}: No such file or directory\n    2 | #include ${q[0]}${h}${q[1]}\n      |          ^~~\n`;
  assert.equal(lacks(gcc("readline/readline.h")), "readline/readline.h");
  assert.equal(lacks(gcc("list.h", '""')), undefined, "that is a file of one's own");
  assert.equal(lacks("a.c:1:10: fatal error: 'uv.h' file not found\n    1 | #include <uv.h>\n"), "uv.h");
  assert.equal(lacks("/usr/bin/ld: cannot find -lcheck: No such file or directory\ncollect2: error"), "-lcheck");
  assert.equal(lacks(gcc("bits/libc-header-start.h")), "-m32");
  assert.equal(
    lacks(
      "g++ -m32 a.cpp\n/usr/bin/ld: skipping incompatible /usr/lib/gcc/x/15/libgcc.a when searching for -lgcc\n/usr/bin/ld: cannot find -lgcc: No such file",
    ),
    "-m32++",
  );
  assert.equal(lacks("a.c:3: error: expected ';'"), undefined);
  assert.equal(lacks("nasm -felf64 x.asm\nmake: nasm: No such file or directory\nmake: *** [x.o] Error 127"), ":nasm");
  assert.equal(lacks("/bin/sh: 1: riscv64-linux-gnu-gcc: not found\n"), ":riscv64-linux-gnu-gcc");
  assert.equal(lacks("make: *** No rule to make target 'x'.  Stop."), undefined);
  // Tests that leave main to their library are programs all the same.
  assert.ok(bringsMain("#include <gtest/gtest.h>\nTEST(Sum, adds) { EXPECT_EQ(1 + 1, 2); }\n"));
  assert.ok(!bringsMain('#include "sum.h"\nTEST(sum_adds) { CHECK_EQ(1 + 1, 2); }\n'));
});

test("what a page tells one to install", () => {
  const is = (text: string) => packagesIn(text.split("\n"));
  assert.deepEqual(is("sudo apt-get install -y git gdb-multiarch \\\n  qemu-system-misc"), [
    "git",
    "gdb-multiarch",
    "qemu-system-misc",
  ]);
  assert.deepEqual(is("sudo apt update && sudo apt install libsdl2-dev"), ["libsdl2-dev"]);
  assert.deepEqual(is("# the tools\nsudo apt install nasm\napt install nasm bochs"), ["nasm", "bochs"]);
  for (const x of [
    "sudo apt update",
    "make && sudo apt install x",
    "pip install numpy",
    "sudo apt install ./x.deb",
    "sudo apt remove x",
  ])
    assert.equal(is(x), null, x);
  assert.deepEqual(wanted("#include <ncurses.h>"), [{ what: "ncurses.h", as: "Header" }]);
  assert.deepEqual(
    wanted("valgrind").map((w) => w.what),
    [":valgrind", "-lvalgrind", "=valgrind"],
  );
  assert.deepEqual(
    wanted("sudo apt install nasm bochs").map((w) => w.what),
    ["=nasm,bochs"],
  );
});

test("a package that was divided since the course named it comes with both halves", async () => {
  const course = ["git", "qemu-system-misc"];
  assert.deepEqual(await whole(course, async () => true), [...course, "qemu-system-riscv"]);
  assert.deepEqual(await whole(course, async () => false), course, "an older system has all of it in one");
  assert.deepEqual(await whole([...course, "qemu-system-riscv"], async () => true), [...course, "qemu-system-riscv"]);
});

const put = (file: string, text: string) => {
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, text);
};
test("half a system beside the other half", () => {
  const dir = scratch("ocsr-libs");
  const [system, own, next] = ["system", "own", "next"].map((x) => join(dir, x));
  // What the system has: the library itself, and the usual part of a folder of headers.
  put(join(system, `usr/lib/${triple}/libx.so.8`), "elf");
  put(join(system, `usr/include/${triple}/gnu/stubs.h`), "usual");
  put(join(system, "usr/lib/libthere.a"), "");
  // What the package brings: a link to it, the unusual part, and texts that say where things are.
  mkdirSync(join(next, `usr/lib/${triple}/pkgconfig`), { recursive: true });
  symlinkSync("libx.so.8", join(next, `usr/lib/${triple}/libx.so`));
  symlinkSync("/usr/lib/libown.so.1", join(next, `usr/lib/libown.so`));
  put(join(next, "usr/lib/libown.so.1"), "elf");
  put(join(next, `usr/include/${triple}/gnu/stubs-32.h`), "unusual");
  put(join(next, `usr/lib/${triple}/pkgconfig/x.pc`), "prefix=/usr\nlibdir=${prefix}/lib\nother=/usr/share\n");
  put(join(next, "usr/lib32/libc.so"), "GROUP ( /usr/lib/libthere.a /usr/lib32/libc_nonshared.a )");
  put(join(next, "usr/lib32/libc_nonshared.a"), "");
  // A link stands where the package has a folder. Nothing may be written through it.
  mkdirSync(join(own, "usr"), { recursive: true });
  symlinkSync(join(system, "usr/lib"), join(own, "usr/lib"));
  merge(next, own);
  mend(own, system);
  mend(own, system); // again, as after the next package
  assert.ok(!existsSync(join(system, "usr/lib/libown.so")));
  assert.equal(readFileSync(join(own, `usr/lib/${triple}/libx.so`), "utf8"), "elf");
  assert.equal(readlinkSync(join(own, "usr/lib/libown.so")), join(own, "usr/lib/libown.so.1"));
  assert.equal(readFileSync(join(own, `usr/include/${triple}/gnu/stubs.h`), "utf8"), "usual");
  assert.equal(
    readFileSync(join(own, `usr/lib/${triple}/pkgconfig/x.pc`), "utf8"),
    `prefix=${own}/usr\nlibdir=\${prefix}/lib\nother=/usr/share\n`,
  );
  assert.equal(
    readFileSync(join(own, "usr/lib32/libc.so"), "utf8"),
    `GROUP ( /usr/lib/libthere.a ${own}/usr/lib32/libc_nonshared.a )`,
  );
});

const has = (tool: string) => (process.env.PATH ?? "").split(":").some((p) => existsSync(`${p}/${tool}`));
const suite = (() => {
  try {
    const t = readFileSync("/etc/os-release", "utf8");
    return /^UBUNTU_CODENAME="?(\w+)/m.exec(t)?.[1] ?? "";
  } catch {
    return "";
  }
})();
test(
  "a program that lacks a library gets it, and runs",
  { skip: !suite || !has("dpkg-deb") || !has("gcc") },
  async () => {
    const dir = scratch("ocsr-libs-whole");
    // A package, an archive that lists it, and an apt that knows both.
    const deb = join(dir, "deb");
    put(
      join(deb, "DEBIAN/control"),
      `Package: libocsrtri-dev\nVersion: 1.0\nArchitecture: ${arch}\nMaintainer: x <x@x>\nDescription: x\n`,
    );
    put(join(deb, "usr/include/ocsrtri/tri.h"), "int tri(int n);\n");
    mkdirSync(join(deb, `usr/lib/${triple}`), { recursive: true });
    put(join(dir, "tri.c"), "int tri(int n) { return n * (n + 1) / 2; }\n");
    execFileSync("gcc", [
      "-shared",
      "-fPIC",
      "-Wl,-soname,libocsrtri.so.1",
      "-o",
      join(deb, `usr/lib/${triple}/libocsrtri.so.1`),
      join(dir, "tri.c"),
    ]);
    symlinkSync("libocsrtri.so.1", join(deb, `usr/lib/${triple}/libocsrtri.so`));
    put(join(deb, "usr/bin/ocsrtri"), "#!/bin/sh\necho a program of the package\n");
    chmodSync(join(deb, "usr/bin/ocsrtri"), 0o755);
    const file = join(dir, `libocsrtri-dev_1.0_${arch}.deb`);
    execFileSync("dpkg-deb", ["--root-owner-group", "-b", deb, file], { stdio: "ignore" });
    put(
      join(dir, `dists/${suite}/list`),
      `usr/include/ocsrtri/tri.h  universe/libdevel/libocsrtri-dev\nusr/bin/nothing  x/y\n`,
    );
    execFileSync("sh", ["-c", `gzip -c "${dir}/dists/${suite}/list" > "${dir}/dists/${suite}/Contents-${arch}.gz"`]);
    put(
      join(dir, "bin/apt-get"),
      `#!/bin/sh\ncase "$*" in\n*indextargets*) echo "file://${dir}/ ${suite}";;\n*--print-uris*) echo "'file://${file}' $(basename ${file}) $(stat -c %s ${file}) SHA256:x";;\n*download*) cp ${file} .;;\nesac\n`,
    );
    chmodSync(join(dir, "bin/apt-get"), 0o755);
    const d = await startDesk({
      env: { OCSR_CACHE: join(dir, "cache"), PATH: `${join(dir, "bin")}:${process.env.PATH}` },
    });
    try {
      const w = (await d.api("POST", "/workspaces", { name: "Libs" })).data.id;
      const ws = new WebSocket(`${d.base.replace("http", "ws")}/ws/run/${w}`, {
        headers: { Authorization: "Bearer " + d.key },
      } as any);
      ws.binaryType = "arraybuffer";
      let text = "";
      let end: (s: RunState) => void = () => {};
      ws.onmessage = (e) => {
        if (typeof e.data !== "string") {
          text += Buffer.from(e.data as ArrayBuffer);
          return ws.send(JSON.stringify({ drawn: (e.data as ArrayBuffer).byteLength }));
        }
        const { state } = JSON.parse(e.data);
        if (state?.phase === "done") end(state);
      };
      await new Promise((go) => (ws.onopen = go));
      const run = (path: string) => {
        text = "";
        const done = new Promise<RunState>((ok) => (end = ok));
        ws.send(JSON.stringify({ do: "run", request: { path }, cols: 90, rows: 20 }));
        return done;
      };
      const write = (path: string, code: string) => d.api("PUT", `/workspaces/${w}/file/${path}`, { text: code });
      await write("a.c", '#include <stdio.h>\n#include <ocsrtri/tri.h>\nint main(void) { printf("%d\\n", tri(4)); }\n');
      assert.equal((await run("a.c")).library, "ocsrtri/tri.h");
      assert.deepEqual((await d.api("POST", "/libs/add", { what: "ocsrtri/tri.h" })).data, {
        package: "libocsrtri-dev",
      });
      const s = await run("a.c");
      assert.ok(s.ok, text);
      assert.match(text, /^10\b/m, "it is linked with it, and finds it when it runs");
      assert.equal(s.library, undefined);
      // Its programs are there for what a run starts, at once.
      await write("Makefile", "all:\n\t@ocsrtri\n");
      assert.ok((await run("Makefile")).ok, text);
      assert.match(text, /a program of the package/);
      // What no package has is said, and nothing changes.
      const none = await d.api("POST", "/libs/add", { what: "no/such.h" });
      assert.deepEqual([none.status, /has no\/such\.h/.test(none.data.error)], [404, true]);
      assert.equal((await d.api("POST", "/libs/add", { what: "../../etc/passwd" })).status, 400);
      ws.close();
      // The same from a terminal.
      const env = {
        ...process.env,
        OCSR_HOME: d.home,
        OCSR_CACHE: join(dir, "cache"),
        OCSR_PORT: String(d.port),
        PATH: `${join(dir, "bin")}:${process.env.PATH}`,
      };
      const ocsr = (...args: string[]) =>
        execFileSync("bash", [join(root, "ocsr"), "get", ...args], { env, encoding: "utf8" });
      const said = ocsr("ocsrtri/tri.h");
      assert.match(said, /ocsrtri\/tri\.h +libocsrtri-dev/);
      assert.match(said, /eval "\$\(.*get --env\)"/, "and how a shell outside the desk finds it");
      assert.match(ocsr("--env"), /^export PATH='[^']*tools\/libs\/usr\/bin/m);
    } finally {
      await d.stop();
    }
  },
);
