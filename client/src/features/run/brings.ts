// What a project's own files say can be done with it: the targets of its Makefile, the scripts of its package.json, and what
// Cargo, CMake, Go and Zig always do.

/** `line` is what is typed; `about` what the project says of it. */
export type Task = { line: string; about?: string };
const plain = (...lines: string[]): Task[] => lines.map((line) => ({ line }));

/** The targets someone calls by name: those that are not files, then the programs it makes. The first is what a bare `make` does. */
function make(text: string): Task[] {
  const phony = new Set([...text.matchAll(/^\.PHONY\s*:(.*)$/gm)].flatMap((m) => m[1].trim().split(/\s+/)));
  const found = new Map<string, string | undefined>();
  const lines = text.replace(/\\\n/g, " ").split("\n");
  lines.forEach((l, i) => {
    const m = /^(\w[\w./ -]*?)\s*::?(?!=)(.*)$/.exec(l);
    // A target that only makes the folder for the others is nothing to call.
    if (!m || /^\t@?mkdir\b/.test(lines[i + 1] ?? "")) return;
    const about = /##\s*(.+)/.exec(m[2])?.[1].trim() ?? /^#+\s*(\w.*)$/.exec(lines[i - 1] ?? "")?.[1];
    for (const t of m[1].split(/\s+/)) if (!found.has(t)) found.set(t, about);
  });
  const all = [...found].filter(([t]) => phony.has(t) || !/[./]/.test(t));
  all.sort((a, b) => Number(phony.has(b[0])) - Number(phony.has(a[0])));
  return [{ line: "make" }, ...all.map(([t, about]) => ({ line: "make " + t, ...(about ? { about } : {}) }))];
}
function scripts(text: string, by: string): Task[] {
  try {
    return Object.entries<string>(JSON.parse(text).scripts ?? {}).map(([n, about]) => ({ line: `${by} ${n}`, about }));
  } catch {
    return []; // it is being written
  }
}
/** By the name of the file. `has` tells which others lie beside it. */
export const brings: Record<string, (text: string, has: (name: string) => boolean) => Task[]> = {
  Makefile: make,
  makefile: make,
  GNUmakefile: make,
  "package.json": (text, has) =>
    scripts(
      text,
      has("pnpm-lock.yaml") ? "pnpm run" : has("yarn.lock") ? "yarn run" : has("bun.lock") ? "bun run" : "npm run",
    ),
  "Cargo.toml": () => plain("cargo build", "cargo test", "cargo clippy", "cargo run --release"),
  "CMakeLists.txt": () => plain("cmake -B build && cmake --build build", "ctest --test-dir build --output-on-failure"),
  "go.mod": () => plain("go build ./...", "go test ./...", "go vet ./..."),
  "build.zig": () => plain("zig build", "zig build test", "zig build run"),
  justfile: (text) => [...text.matchAll(/^([a-zA-Z][\w-]*)[^:=\n]*:(?!=)/gm)].map((m) => ({ line: "just " + m[1] })),
  "pyproject.toml": (text, has) => (has("tests") || has("test") ? plain("python3 -m pytest") : []),
  "pytest.ini": () => plain("python3 -m pytest"),
  "conftest.py": () => plain("python3 -m pytest"),
};
