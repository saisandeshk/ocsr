// Which files make one program. In a learner's folder every exercise has its own main() and some share a helper file.
// The file being run stands alone with the files it needs: the .c beside a header it includes, and files that define a
// function it calls. Read from the text, not from object files, so a broken neighbour does not get in the way.
import { readdirSync, readFileSync, statSync } from "node:fs";
import { basename, dirname, extname, join, relative } from "node:path";

const source = /\.(c|cc|cpp|cxx|C|s|S)$/;
const header = /\.(h|hh|hpp|hxx|inc)$/;
const skip = new Set([".ocsr", ".git", "node_modules", "target", "build", ".cache"]);
export const isCpp = (p: string) => /\.(cc|cpp|cxx|C|hh|hpp|hxx)$/.test(p);
export const isAsm = (p: string) => /\.[sS]$/.test(p);

type Unit = {
  path: string;
  at: number;
  main: boolean;
  defines: Set<string>;
  calls: Set<string>;
  words: Set<string>;
  includes: string[];
  systems: string[];
};
const known = new Map<string, Unit>();

/** Comments and the insides of strings become blanks. Lines and columns stay. */
export const bare = (s: string) =>
  s.replace(/\/\*[\s\S]*?\*\/|\/\/[^\n]*|"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'/g, (m) =>
    m[0] === "/" ? m.replace(/[^\n]/g, " ") : m[0] + " ".repeat(Math.max(0, m.length - 2)) + m[0],
  );
const notCalls = new Set(
  "if for while switch return sizeof catch defined alignof typeof static_assert _Static_assert decltype noexcept alignas __attribute__ asm".split(
    " ",
  ),
);

function read(path: string): Unit | null {
  const s = statSync(path, { throwIfNoEntry: false });
  if (!s?.isFile() || s.size > 4 << 20) return null;
  const old = known.get(path);
  if (old?.at === s.mtimeMs) return old;
  const raw = readFileSync(path, "utf8");
  const u: Unit = {
    path,
    at: s.mtimeMs,
    main: false,
    defines: new Set(),
    calls: new Set(),
    words: new Set(),
    includes: [],
    systems: [],
  };
  for (const m of raw.matchAll(/^[ \t]*#[ \t]*include[ \t]*(?:"([^"\n]+)"|<([^>\n]+)>)/gm))
    (m[1] ? u.includes : u.systems).push(m[1] || m[2]);
  if (isAsm(path)) {
    const t = raw.replace(/#[^\n]*/g, "");
    for (const m of t.matchAll(/^\s*\.glob(?:a)?l\s+([\w.$, ]+)/gm))
      for (const n of m[1].split(/[,\s]+/)) if (n) u.defines.add(n);
    for (const m of t.matchAll(/\b(?:call|callq|jmp|bl)\s+([A-Za-z_]\w*)/g)) u.calls.add(m[1]);
    for (const m of t.matchAll(/[A-Za-z_]\w*/g)) u.words.add(m[0]);
    u.main = u.defines.has("main") || u.defines.has("_start");
    known.set(path, u);
    return u;
  }
  const t = bare(raw);
  const code = t.replace(/^[ \t]*#(?:[^\n\\]|\\\n|\\.)*/gm, (m) => m.replace(/[^\n]/g, " "));
  const c = code
    .replace(/\bextern\s*("C"|" ")?\s*\{/g, (m) => " ".repeat(m.length - 1) + ";")
    .replace(/\bnamespace\s*[\w:]*\s*\{/g, (m) => " ".repeat(m.length - 1) + ";");
  for (const m of t.matchAll(/[A-Za-z_]\w*/g)) u.words.add(m[0]);
  for (const m of code.matchAll(/\b([A-Za-z_]\w*)\s*\(/g)) if (!notCalls.has(m[1])) u.calls.add(m[1]);
  for (const m of code.matchAll(/\bextern\b[^;(){]*?([A-Za-z_]\w*)\s*(?:\[[^\]]*\]\s*)*;/g)) u.calls.add(m[1]);
  // Walk the outermost level: what stands before a "{" with parentheses is a function, what ends in ";" may be a variable.
  let depth = 0;
  let from = 0;
  for (let i = 0; i < c.length; i++) {
    const ch = c[i];
    if (ch === "{") {
      if (depth++ === 0) {
        const head = c.slice(from, i);
        declare(head, true, i);
      }
    } else if (ch === "}") {
      depth = Math.max(0, depth - 1);
      if (!depth) from = i + 1;
    } else if (ch === ";" && !depth) {
      declare(c.slice(from, i), false, i);
      from = i + 1;
    }
  }
  function declare(head: string, body: boolean, at: number) {
    const h = head.trim();
    if (
      !h ||
      /^(typedef|using|template\s*<[^>]*>\s*(class|struct)|static\b|friend)\b/.test(h) ||
      /^\s*static\b/.test(h)
    )
      return;
    const fn = body && /([A-Za-z_~][\w:~]*)\s*\((?:[^()]|\([^()]*\))*\)[^=;]*$/.exec(h);
    if (fn && !/^(struct|union|enum|class)\b[^(]*$/.test(h)) {
      const name = fn[1];
      if (name === "main") u.main = !conditional(t, at);
      else u.defines.add(name.includes("::") ? name.split("::")[0] : name);
      return;
    }
    if (/^extern\b/.test(h) && !h.includes("=")) return;
    if (/\(/.test(h.split("=")[0]) || /^(struct|union|enum|class)\s+\w+\s*$/.test(h)) return;
    const v = /([A-Za-z_]\w*)\s*(?:\[[^\]]*\]\s*)*(?:=[\s\S]*)?$/.exec(h.replace(/=[\s\S]*$/, ""));
    if (v && /\s/.test(h)) u.defines.add(v[1]);
  }
  u.main ||= bringsMain(raw);
  known.set(path, u);
  if (known.size > 4000) known.clear();
  return u;
}
// "#ifdef TEST … int main() … #endif": a file that can test itself is still a part of other programs.
function conditional(t: string, at: number) {
  const open: string[] = [];
  for (const m of t.slice(0, at).matchAll(/^[ \t]*#[ \t]*(if|ifdef|ifndef|else|elif|endif)\b[ \t]*(.*)$/gm))
    if (m[1] === "endif") open.pop();
    else if (/^if/.test(m[1])) open.push(m[1] + " " + m[2]);
  return open.some((o) => !/^ifndef |^if 1\b|__linux__|__unix__|__x86_64__/.test(o));
}

function around(dir: string, list: string[] = [], depth = 0): string[] {
  let d;
  try {
    d = readdirSync(dir, { withFileTypes: true });
  } catch {
    return list;
  }
  for (const e of d)
    if (list.length < 600) {
      if (e.isDirectory()) {
        if (depth < 4 && !skip.has(e.name) && !e.name.startsWith(".")) around(join(dir, e.name), list, depth + 1);
      } else if (source.test(e.name) || header.test(e.name)) list.push(join(dir, e.name));
    }
  return list;
}

export type Program = { files: string[]; headers: string[]; include: string[]; systems: Set<string>; cpp: boolean };
/** The program that `entry` starts. All paths are absolute; `root` is the workspace. */
export function program(entry: string, root: string): Program {
  // Sources kept in src/, headers in include/: look at the project around them.
  let top = dirname(entry);
  if (/^(src|source|app|test|tests|bin|examples?)$/.test(basename(top)) && top !== root) top = dirname(top);
  const all = around(top);
  const include = new Set<string>();
  const files = [entry];
  const reached = new Set<string>();
  const systems = new Set<string>();
  const calls = new Set<string>();
  const words = new Set<string>();
  const has = new Set<string>();
  const headers = all.filter((p) => header.test(p));
  const visit = (path: string) => {
    if (reached.has(path)) return;
    reached.add(path);
    const u = read(path);
    if (!u) return;
    for (const x of u.calls) calls.add(x);
    for (const x of u.words) words.add(x);
    u.systems.forEach((s) => systems.add(s));
    if (!header.test(path)) for (const d of u.defines) has.add(d);
    for (const i of u.includes) {
      let p = join(dirname(path), i);
      if (!statSync(p, { throwIfNoEntry: false })) {
        p = headers.find((h) => h.endsWith("/" + i)) || "";
        if (p) include.add(p.slice(0, -i.length - 1));
        // Whoever writes "curl/curl.h" means the library as well.
        else systems.add(i);
      }
      if (p.startsWith(root)) visit(p);
    }
  };
  visit(entry);
  const parts = () =>
    all
      .filter((p) => source.test(p) && !files.includes(p) && !reached.has(p))
      .flatMap((p) => {
        const u = read(p);
        return u && !u.main ? [u] : [];
      });
  const stem = (p: string) => basename(p, extname(p));
  const far = (p: string) => relative(dirname(entry), dirname(p)).split("/").length;
  for (let more = true; more;) {
    more = false;
    const here = parts();
    const take = (u: Unit) => {
      files.push(u.path);
      visit(u.path);
      more = true;
    };
    const beside = here.find(
      (u) =>
        [...reached].some(
          (h) =>
            header.test(h) &&
            stem(h) === stem(u.path) &&
            (dirname(h) === dirname(u.path) || here.filter((x) => stem(x.path) === stem(h)).length === 1),
        ) && [...u.defines].some((d) => words.has(d) && !has.has(d)),
    );
    if (beside) {
      take(beside);
      continue;
    }
    const need = here
      .filter(
        (u) =>
          [...u.defines].some((d) => calls.has(d) && !has.has(d)) ||
          (isCpp(u.path) && [...u.defines].some((d) => /^[A-Z]/.test(d) && words.has(d) && !has.has(d))),
      )
      .sort((a, b) => far(a.path) - far(b.path) || b.at - a.at)[0];
    if (need) take(need);
  }
  return {
    files,
    headers: [...reached].filter((p) => !files.includes(p)),
    include: [...include],
    systems,
    cpp: files.some(isCpp),
  };
}
/** The file with main() to run when `path` has none: a header, or one part of a program. `last` is preferred. */
export function starter(path: string, root: string, last = ""): string | null {
  if (hasMain(path)) return path;
  for (let d = dirname(path); d.startsWith(root); d = dirname(d)) {
    const users = around(d)
      .filter((p) => source.test(p) && hasMain(p))
      .filter((m) => {
        const g = program(m, root);
        return g.files.includes(path) || g.headers.includes(path);
      });
    if (users.length)
      return users.includes(last) ? last : users.sort((a, b) => statSync(b).mtimeMs - statSync(a).mtimeMs)[0];
  }
  return null;
}
export const hasMain = (path: string) => !!read(path)?.main;
/** Tests that leave main to their library: GoogleTest and Catch2 have one ready. */
export const bringsMain = (text: string) =>
  /^\s*#\s*include\s*[<"](gtest|gmock|catch2)\//m.test(text) &&
  /^\s*(TEST|TEST_F|TEST_P|TYPED_TEST|TEST_CASE|SCENARIO)\s*\(/m.test(text);
