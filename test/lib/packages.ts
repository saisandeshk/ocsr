// Packages to try things with, in every language, without a network: npm speaks to a registry of our own, cargo takes a crate from
// a folder, Go has a module in the desk's own project already. They are in a cache of their own, which takes the tools of all
// tests and nothing else, so that what is there and what is missing is known.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { chmodSync, existsSync, mkdirSync, readdirSync, readFileSync, symlinkSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { scratch } from "./scratch.ts";

export const put = (path: string, text: string) => {
  mkdirSync(dirname(path), { recursive: true });
  writeFileSync(path, text);
};
const shared = process.env.OCSR_TEST_CACHE || join(homedir(), ".cache/ocsr-work/cache");
/** Whether a tool is on this machine. */
export const here = (tool: string) => existsSync(join(shared, "tools", tool));

/** A Python with a library that has functions of these names, in a folder of environments. Nothing without python3. */
export function pythonWith(names: string[]) {
  const envs = scratch("ocsr-words");
  const python = join(envs, "mine/bin/python");
  try {
    execFileSync("python3", ["-m", "venv", "--without-pip", join(envs, "mine")], { stdio: "ignore" });
    const site = execFileSync(python, ["-c", "import site; print(site.getsitepackages()[0])"], { encoding: "utf8" });
    put(join(site.trim(), "words/__init__.py"), names.map((n) => `def ${n}(x): ...\n`).join("") + `__all__ = ${JSON.stringify(names)}\n`); // prettier-ignore
    return { envs, python };
  } catch {}
}

/** What a desk is started with. npm has lodash, cargo has colored, Go has example.com/greet. */
export async function packaged() {
  const cache = scratch("ocsr-modules");
  mkdirSync(join(cache, "tools"), { recursive: true });
  for (const t of existsSync(join(shared, "tools")) ? readdirSync(join(shared, "tools")) : [])
    if (!t.startsWith("libs")) symlinkSync(join(shared, "tools", t), join(cache, "tools", t));

  // npm: one package, whose name the desk knows.
  const box = scratch("ocsr-npm");
  put(join(box, "package/package.json"), '{ "name": "lodash", "version": "1.0.0", "main": "i.js", "types": "i.d.ts" }');
  put(join(box, "package/i.js"), "exports.chunk = (all, n) => [all.slice(0, n), all.slice(n)];\n");
  put(join(box, "package/i.d.ts"), "/** Splits a list into parts of a size. */\nexport function chunk<T>(all: T[], size: number): T[][];\n"); // prettier-ignore
  execFileSync("tar", ["-czf", join(box, "lodash.tgz"), "-C", box, "package"]);
  const ball = readFileSync(join(box, "lodash.tgz"));
  const integrity = "sha512-" + createHash("sha512").update(ball).digest("base64");
  const registry = createServer((q, a) => {
    if (q.url === "/lodash.tgz") return void a.end(ball);
    a.statusCode = q.url === "/lodash" ? 200 : 404;
    const dist = { tarball: `http://${q.headers.host}/lodash.tgz`, integrity };
    const one = { name: "lodash", version: "1.0.0", main: "i.js", types: "i.d.ts", dist };
    a.setHeader("content-type", "application/json");
    a.end(JSON.stringify(q.url === "/lodash" ? { name: "lodash", "dist-tags": { latest: "1.0.0" }, versions: { "1.0.0": one } } : {})); // prettier-ignore
  });
  await new Promise<void>((ok) => registry.listen(0, "127.0.0.1", ok));

  // yarn: only that it is there.
  put(join(box, "bin/yarn"), "#!/bin/sh\nexit 1\n");
  chmodSync(join(box, "bin/yarn"), 0o755);

  // cargo: a folder of crates instead of the one that all of them are in.
  const crates = join(cache, "crates");
  put(join(cache, "cargo/config.toml"), `[source.crates-io]\nreplace-with = "own"\n[source.own]\ndirectory = "${crates}"\n[net]\noffline = true\n`); // prettier-ignore
  put(join(crates, "colored/Cargo.toml"), '[package]\nname = "colored"\nversion = "3.0.0"\nedition = "2021"\n');
  put(join(crates, "colored/src/lib.rs"), "/// Words in colour.\npub trait Colorize {\n    /// Makes it red.\n    fn red(&self) -> String;\n}\nimpl Colorize for &str {\n    fn red(&self) -> String {\n        format!(\"<{self}>\")\n    }\n}\n"); // prettier-ignore
  put(join(crates, "colored/.cargo-checksum.json"), '{"files":{}}');

  // Go: the desk's own project, with a module that it has already got.
  const go = join(cache, "packages/go");
  put(join(go, "greet/go.mod"), "module example.com/greet\n\ngo 1.21\n");
  put(join(go, "greet/greet.go"), "// Package greet says hello.\npackage greet\n\n// Hello greets somebody by name.\nfunc Hello(name string) string { return \"hello \" + name }\n"); // prettier-ignore
  put(join(go, "go.mod"), "module ocsr.local/kept\n\ngo 1.21\n\nrequire example.com/greet v1.0.0\n\nreplace example.com/greet => ./greet\n"); // prettier-ignore
  put(join(go, "go.work"), "go 1.21\n\nuse .\n");

  return {
    cache,
    env: {
      OCSR_CACHE: cache,
      PATH: `${join(box, "bin")}:${process.env.PATH}`,
      npm_config_registry: `http://127.0.0.1:${(registry.address() as any).port}/`,
      CARGO_HOME: join(cache, "cargo"),
      GOPATH: join(cache, "gopath"),
      GOFLAGS: "-modcacherw",
      GOPROXY: "off",
    },
    stop: () => void registry.close(),
  };
}
