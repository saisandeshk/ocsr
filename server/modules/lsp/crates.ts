// What an IDE knows of packages in Rust beyond the language server: which projects a folder has, that a crate is missing and how it
// comes, and which there are. A single file that uses crates has a project too, which the desk keeps for it (packages.ts).
import { readFileSync } from "node:fs";
import { basename, dirname, join } from "node:path";
import { foreign } from "../../../shared/ordinary.ts";
import { above, fetched, lacking, lent, offered, popular, unlisted } from "../../packages.ts";
import { ran } from "../../ran.ts";
import { absent } from "./absent.ts";
import type { Around, Place } from "./servers.ts";
import type { Message } from "./session.ts";
import { apart, closest } from "./slips.ts";

const read = (f: string) => {
  try {
    return readFileSync(f, "utf8");
  } catch {
    return "";
  }
};
/** The files that are programs or libraries of their own: every .rs that no other file includes with `mod`. */
export function rustRoots(files: string[], text = read) {
  const rs = files.filter((f) => f.endsWith(".rs"));
  const parts = new Set<string>();
  for (const f of rs) {
    const at = /^(main|lib|mod)\.rs$/.test(basename(f)) ? dirname(f) : f.slice(0, -3);
    for (const m of text(f).matchAll(/^\s*(?:pub(?:\([^)]*\))?\s+)?mod\s+(\w+)\s*;/gm))
      for (const c of [
        join(at, m[1] + ".rs"),
        join(at, m[1], "mod.rs"),
        join(dirname(f), m[1] + ".rs"),
        join(dirname(f), m[1], "mod.rs"),
      ])
        if (c !== f) parts.add(c);
  }
  return rs.filter((f) => !parts.has(f));
}
/** The program that a file belongs to: itself when it is one, otherwise the nearest that could include it. */
export const programOf = (file: string, roots: string[]) =>
  roots.includes(file)
    ? file
    : (roots.filter((r) => file.startsWith(dirname(r) + "/")).sort((a, b) => b.length - a.length)[0] ?? file);

/** More would each be read, and their packages checked, though nobody looks at them. */
const MANY = 8;
/** What rust-analyzer is to read: the projects of a workspace, and its loose files, each a program of its own. */
export function projects(p: Place) {
  const files = p.files();
  const tomls = files.filter((f) => basename(f) === "Cargo.toml").map(dirname);
  const tops = tomls.filter((d) => !tomls.some((o) => d.startsWith(o + "/")));
  const open = p.open().filter((f) => f.endsWith(".rs") && f.startsWith(p.dir + "/"));
  const near = open.flatMap((f) => above(f, p.dir, "Cargo.toml") ?? []);
  const cargo = [...new Set([...(tops.length > MANY ? [] : tops), ...near])].map((d) => join(d, "Cargo.toml"));
  const roots = rustRoots(files.filter((f) => !tops.some((d) => f.startsWith(d + "/"))));
  const given = new Map<string, string>();
  for (const f of new Set(open.filter((f) => !above(f, p.dir, "Cargo.toml")).map((f) => programOf(f, roots)))) {
    const at = lent(f);
    if (at) given.set(f, at);
  }
  const loose = roots.filter((r) => !given.has(r));
  return {
    cargo: cargo.length > 0,
    linkedProjects: [
      ...cargo,
      ...given.values(),
      ...(loose.length
        ? [
            {
              sysroot: p.memo.sysroot,
              sysroot_src: p.memo.source,
              crates: loose.map((root_module) => ({
                root_module,
                edition: p.memo.edition,
                deps: [],
                is_workspace_member: true,
                cfg: ["debug_assertions"],
              })),
            },
          ]
        : []),
    ],
  };
}

/** The crate that was probably meant. In a short name one letter may be wrong: it could be a module of one's own. */
function meant(name: string) {
  const near = closest(name, popular("rust"));
  return name.length > 7 || apart(name, near) < 2 ? near : "";
}
/** Of a crate that is not here, compiler and server speak at every place it is used. Once is enough, with the way to get it. */
export function told(list: any[], text: string, path: string, p: Place) {
  const lines = text.split("\n");
  const met = new Set<string>();
  const lacks: { name: string; range: any }[] = [];
  const numbers = new Set(list.map((d) => d.code?.value ?? d.code));
  const rest = list.flatMap((d) => {
    // Before the first run nothing of a project is started, its macros neither (ran.ts). That is no fault of the program.
    if (/^proc-macro expansion is disabled/.test(d.message)) return [];
    // Beside a method that is spelled wrong the compiler takes the trait that has the right one for idle.
    if (d.code === "unused_imports" && numbers.has("E0599")) return [];
    const [name] = lacking("rust", d.said ?? d.message);
    if (!name) return [d];
    if (met.has(name)) return [];
    met.add(name);
    const { line, character } = d.range.start;
    const at = lines[line]?.indexOf(name, character) ?? -1;
    const range = at < 0 ? d.range : { start: { line, character: at }, end: { line, character: at + name.length } };
    if (!offered("rust", name, path, p.dir) && !meant(name))
      return [{ ...d, range, message: `There is no module called ${name} here, nor a crate that the desk knows.` }];
    lacks.push({ name, range });
    return [];
  });
  return [...absent("rust", lacks, path, p.dir, [...met].map(meant)), ...rest];
}
/** Which crates a file of a project lacks, by its text. Cargo would say it, and is not asked before the first run (ran.ts). */
export function unasked(path: string, p: Place) {
  if (ran(p.dir)) return [];
  const text = read(path);
  const lacks = unlisted(text, path, p.dir).map(({ name, from }) => {
    const line = text.slice(0, from).split("\n").length - 1;
    const character = from - (text.lastIndexOf("\n", from - 1) + 1);
    return { name, range: { start: { line, character }, end: { line, character: character + name.length } } };
  });
  return absent("rust", lacks, path, p.dir).map((d) => ({ ...d, path }));
}

/** Of the standard library, what one means by these names. */
const common = new Set("HashMap HashSet BTreeMap BTreeSet VecDeque BinaryHeap Rc Arc RefCell Cell Mutex RwLock Cow Ordering File Path PathBuf Duration Instant TcpListener TcpStream AtomicUsize AtomicBool BufRead BufReader BufWriter FromStr PhantomData fmt fs io env mem thread".split(" ")); // prettier-ignore
/** Whether a name is made here that nobody has yet: behind `let` and its like, and before the colon of a parameter. */
const making = (before: string) =>
  (/\b(let|mut|for|fn|const|static|struct|enum|trait|type|mod)\s+\(?[\w\s,()&]*$/.test(before) && !/\bin\b|\bimpl\b/.test(before)) || // prettier-ignore
  (/\bfn\s+\w+\s*(<[^(]*>)?\([^)]*$/.test(before) && !/:[^,]*$/.test(before));

export const around: Record<string, (x: Around) => Promise<Message>> = {
  // `use ra`: the crates that a program could have, beside those it has.
  async "textDocument/completion"({ place, path, text, params, ask }) {
    const r = await ask();
    const { line, character } = params.position;
    const before = (text.split("\n")[line] ?? "").slice(0, character);
    const word = /^\s*(?:pub(?:\([^)]*\))?\s+)?(?:use|extern\s+crate)\s+(\w*)$/.exec(before)?.[1];
    const items: any[] = r.result?.items ?? r.result ?? [];
    if (word === undefined) {
      const brings = (i: any) => /\(use /.test(i.labelDetails?.detail ?? "");
      const made = making(before);
      const all = items
        .filter((i) => !(made && brings(i)))
        .map((i) => (brings(i) ? { ...i, whose: foreign(i.label.replace(/\W.*$/, ""), common) } : i));
      return { ...r, result: Array.isArray(r.result) ? all : r.result && { ...r.result, items: all } };
    }
    const old = new Set(items.map((i) => i.label.replace(/::$/, "")));
    const ready = above(path, place.dir, "Cargo.toml") ? [] : fetched();
    const more = popular("rust")
      .filter((n) => !old.has(n))
      .map((label) => ({
        label,
        kind: 9,
        labelDetails: { description: ready.includes(label) ? "" : "not installed yet" },
        sortText: ready.includes(label) ? "~1" : "~2",
      }));
    return { result: { isIncomplete: false, items: [...items, ...more] } };
  },
};
