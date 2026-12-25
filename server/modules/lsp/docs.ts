// The page that describes what is under the cursor: a manual page, cppreference, numpy's own documentation, MDN…
// The language server says what the name means; tables that the projects themselves publish say where it is described.
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { isBuiltin } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { inflateSync } from "node:zlib";
import type { DocsPage } from "../../../shared/lsp.ts";
import { cache } from "../../config.ts";
import { about, libraryOf, libraryWith } from "../../headers.ts";
import { here } from "../../packages.ts";
import type { Tools } from "../../tools.ts";
import { included } from "./headers.ts";
import type { Message } from "./session.ts";

type At = { line: number; character: number };
/** `ask` puts a question to the language server, `text` is the document, `dir` the workspace. */
export type Question = {
  server: string;
  path: string;
  at: At;
  text: string;
  dir: string;
  tools: Tools;
  ask: (method: string, params: any) => Promise<Message>;
};
const read = (f: string) => {
  try {
    return readFileSync(f, "utf8");
  } catch {
    return "";
  }
};
const page = (name: string, title: string, url: string): DocsPage => ({
  name,
  title,
  url,
  site: new URL(url).hostname.replace(/^(www|docs|en|doc)\./, ""),
});

/** The dotted name under the cursor, up to and including the word it is on. */
export function nameAt(text: string, at: At, joint = /[\w.]/) {
  const l = text.split("\n")[at.line] || "";
  let a = at.character;
  let b = at.character;
  if (!/\w/.test(l[a] || "") && /\w/.test(l[a - 1] || "")) a = --b;
  while (a > 0 && joint.test(l[a - 1])) a--;
  while (/\w/.test(l[b] || "")) b++;
  return l.slice(a, b).replace(/^\W+/, "");
}

/* ── C: the manual ───────────────────────────────────────────────────────── */

const manual = new Map<string, Promise<string>>();
/** The manual page this machine has for a name, as man7.org addresses it. Only pages that exist here are offered. */
function man(q: Pick<Question, "tools">, name: string, sections: string) {
  const key = sections + name;
  if (!/^[\w.+-]+$/.test(name)) return Promise.resolve("");
  if (!manual.has(key))
    manual.set(
      key,
      q.tools.run("man", ["-w", "-s", sections, "--", name], { ms: 4000 }).then(
        (out) => {
          const m = /\/man(\d)[^/]*\/[^/]+?\.(\d\w*)(?:\.\w+)?\s*$/.exec(out.split("\n")[0]);
          return m ? `man${m[1]}/${name}.${m[2].replace(/^(\d)posix$/, "$1p")}` : "";
        },
        () => "",
      ),
    );
  return manual.get(key)!;
}
export async function manPage(q: Pick<Question, "tools">, name: string, sections = "2,3") {
  const p = await man(q, name, sections);
  return p ? page(name, `${name}(${p.split(".").pop()})`, `https://man7.org/linux/man-pages/${p}.html`) : null;
}

/** Libraries that have a page for each function. */
const functions: Record<string, (name: string) => string> = {
  "libcurl": (n) => (/^(curl_|CURL(OPT|INFO|MOPT)_)/.test(n) ? `https://curl.se/libcurl/c/${n}.html` : ""),
  "OpenSSL": (n) => (/^[A-Z\d]+(_|\d)/.test(n) ? `https://docs.openssl.org/master/man3/${n}/` : ""),
  "ncurses": (n) => (/^[a-z_]+$/.test(n) ? `https://man7.org/linux/man-pages/man3/${n}.3x.html` : ""),
  "SDL2": (n) => (/^SDL_/.test(n) ? `https://wiki.libsdl.org/SDL2/${n}` : ""),
  // One page is for all of a kind.
  "SQLite": (n) => (/^sqlite3_/.test(n) ? `https://www.sqlite.org/c3ref/${n.slice(8).replace(/(_v\d|16|64)$/, "").replace(/^(column|bind)_(?!count|name|decltype|parameter).*/, "$1_blob").replace(/^errmsg$/, "errcode")}.html` : ""),
  "nlohmann's JSON": (n) => (/^[a-z_]+$/.test(n) ? `https://json.nlohmann.me/api/basic_json/${n}/` : ""),
}; // prettier-ignore
/** The page of what a library declares in this file, by the folder that its headers are in. */
function libraryPage(file: string, name: string): DocsPage | null {
  const inside = /\/include\/(?:[\w-]+-linux-gnu\/)?(.+)$/.exec(file)?.[1] ?? "";
  // "glib-2.0/glib/glist.h", "eigen3/Eigen/src/Core/Matrix.h"
  const lib = libraryOf(inside) ?? libraryOf(inside.replace(/^[^/]+\//, ""));
  if (!lib) return null;
  const url = functions[lib.name]?.(name);
  return url ? page(name, `${name} in ${lib.name}`, url) : page(lib.name, lib.name, lib.url);
}

/* ── C++: cppreference ───────────────────────────────────────────────────── */

let index: Map<string, { page?: string; same?: string; members: Map<string, string>; bases: string[] }> | undefined;
function cppIndex() {
  if (index) return index;
  index = new Map();
  for (const l of read(join(import.meta.dirname, "cppreference.txt")).split("\n")) {
    if (!l || l[0] === "#") continue;
    const [name, where, ...rest] = l.split(" ");
    index.set(
      name.replace(/_\(<?(utility|algorithm)>?\)$/, ""),
      where === "="
        ? { same: rest[0], members: new Map(), bases: [] }
        : {
            page: where,
            members: new Map(
              rest
                .filter((r) => r[0] !== "<")
                .map((r) => {
                  const i = r.indexOf("=", 1);
                  const op = /^operator(?:[^\w=]*=+(?==))/.exec(r)?.[0];
                  return op
                    ? [op, r.slice(op.length + 1)]
                    : i > 0 && !/^operator[^\w]*=$/.test(r)
                      ? [r.slice(0, i), r.slice(i + 1)]
                      : [r, r];
                }),
            ),
            bases: rest.filter((r) => r[0] === "<").map((r) => r.slice(1)),
          },
    );
  }
  return index;
}
export function cppPage(qualified: string): DocsPage | null {
  const all = cppIndex();
  const clean = qualified.replace(/\b(__cxx11|__1|_V2|__8|__detail)::/g, "");
  const at = clean.lastIndexOf("::");
  const owner = clean.slice(0, at);
  const name = clean.slice(at + 2);
  const real = (n: string) => {
    let e = all.get(n);
    for (let i = 0; e?.same && i < 4; i++) e = all.get(e.same);
    return e;
  };
  const url = (p: string) => `https://en.cppreference.com/w/cpp/${encodeURI(p)}`;
  const member = (n: string, depth = 0): string | undefined => {
    const c = real(n);
    if (!c || depth > 5) return;
    const m = c.members.get(name);
    return m === "." ? c.page : m ? `${c.page}/${m}` : c.bases.map((b) => member(b, depth + 1)).find(Boolean);
  };
  const p = real(clean)?.page ?? member(owner) ?? real(owner)?.page;
  return p ? page(clean, clean.replace(/^std::(\w+)::\1$/, "std::$1"), url(p)) : null;
}

/* ── Python: the inventories every Sphinx site publishes ─────────────────── */

const sites: Record<string, string> = {
  python: "https://docs.python.org/3/",
  numpy: "https://numpy.org/doc/stable/",
  scipy: "https://docs.scipy.org/doc/scipy/",
  pandas: "https://pandas.pydata.org/docs/",
  matplotlib: "https://matplotlib.org/stable/",
  sklearn: "https://scikit-learn.org/stable/",
  torch: "https://docs.pytorch.org/docs/stable/",
  pytest: "https://docs.pytest.org/en/stable/",
  jax: "https://docs.jax.dev/en/latest/",
  sympy: "https://docs.sympy.org/latest/",
  networkx: "https://networkx.org/documentation/stable/",
  requests: "https://requests.readthedocs.io/en/latest/",
};
const inventories = new Map<string, Promise<Map<string, string>>>();
/** name → address, from the site's objects.inv. Kept for a month. */
function inventory(site: string) {
  if (!inventories.has(site))
    inventories.set(
      site,
      (async () => {
        const f = join(cache, "docs", site + ".inv");
        const fresh = existsSync(f) && Date.now() - statSync(f).mtimeMs < 30 * 864e5;
        if (!fresh)
          try {
            const r = await fetch(sites[site] + "objects.inv", { signal: AbortSignal.timeout(8000) });
            if (r.ok) {
              mkdirSync(dirname(f), { recursive: true });
              writeFileSync(f, Buffer.from(await r.arrayBuffer()));
            }
          } catch {
            /* an old copy will do */
          }
        if (!existsSync(f)) throw new Error(`${site}'s documentation list could not be fetched.`);
        const b = readFileSync(f);
        let at = 0;
        for (let i = 0; i < 4; i++) at = b.indexOf(10, at) + 1;
        const out = new Map<string, string>();
        for (const l of inflateSync(b.subarray(at)).toString("utf8").split("\n")) {
          const m = /^(\S+) py:\w+ -?\d+ (\S+) /.exec(l);
          if (m) out.set(m[1], sites[site] + m[2].replace(/\$$/, m[1]));
        }
        return out;
      })().catch((e) => {
        inventories.delete(site);
        throw e;
      }),
    );
  return inventories.get(site)!;
}
/** What a name stands for after the file's imports: np.linalg.norm → numpy.linalg.norm. */
export function imported(text: string, dotted: string) {
  const [head, ...rest] = dotted.split(".");
  let real: string | undefined;
  for (const m of text.matchAll(
    /^[ \t]*(?:import[ \t]+(.+)|from[ \t]+([\w.]+)[ \t]+import[ \t]+(?:\(([^)]*)\)|(.+)))/gm,
  ))
    for (const part of (m[1] || m[3] || m[4]).replace(/#.*/g, "").split(",")) {
      const [, name, as] = /^\s*([\w.]+)(?:\s+as\s+(\w+))?/.exec(part) || [];
      if (name && (as || (m[2] ? name : name.split(".")[0])) === head)
        real = m[2] ? `${m[2]}.${name}` : as ? name : head;
    }
  return real && [real, ...rest].join(".");
}
/** The dotted name of what is defined at a place in a library: its module, the class around it, and its own name. */
function definedAt(file: string, line: number, word: string) {
  const m =
    /(?:site-packages|dist-packages|typeshed-fallback\/stdlib|typeshed-fallback\/stubs\/[^/]+|lib\/python3\.\d+(?!\/(?:site|dist)-packages))\/(.+?)(?:\/__init__)?\.pyi?$/.exec(
      file,
    );
  if (!m) return [];
  const lines = read(file).split("\n");
  const own = /^\s*/.exec(lines[line] || "")![0].length;
  let owner = "";
  if (own)
    for (let i = line; i >= 0; i--) {
      const c = /^(\s*)class\s+(\w+)/.exec(lines[i]);
      if (c && c[1].length < own) {
        owner = c[2];
        break;
      }
    }
  const mod = m[1].replaceAll("/", ".").replace(/^(builtins|typing)$/, "");
  const open = mod
    .split(".")
    .filter((p) => !p.startsWith("_"))
    .join(".");
  const tail = [owner, word].filter(Boolean).join(".");
  const root = mod.split(".")[0];
  const names = [mod, open, root].map((x) => [x, tail].filter(Boolean).join("."));
  if (word === "__init__" && owner) names.unshift([open, owner].filter(Boolean).join("."));
  return [...new Set(names)];
}
async function pythonPage(q: Question) {
  const dotted = nameAt(q.text, q.at);
  const word = dotted.split(".").pop()!;
  if (!word) return null;
  const names: string[] = [];
  const written = imported(q.text, dotted);
  if (written) names.push(written);
  for (const method of ["textDocument/declaration", "textDocument/definition"])
    for (const l of [(await q.ask(method, { textDocument: { uri: "file://" + q.path }, position: q.at })).result]
      .flat()
      .filter(Boolean)) {
      const uri = l.targetUri || l.uri;
      const r = l.targetSelectionRange || l.range;
      if (!uri?.startsWith("file:")) continue;
      const f = fileURLToPath(uri);
      if (f.startsWith(q.dir + "/")) return null;
      names.push(...definedAt(f, r.start.line, word));
    }
  for (const n of new Set(names)) {
    const site = sites[n.split(".")[0]] ? n.split(".")[0] : "python";
    const url = (await inventory(site).catch(() => null))?.get(n);
    if (url) return page(n, n, url);
  }
  // The library may define a name in one module and describe it in another. The same last names, closest together, are the one.
  const n = names.at(-1);
  const site = n?.split(".")[0];
  if (!n || !site || !sites[site]) return null;
  const end = "." + n.split(".").slice(-1);
  const all = await inventory(site).catch(() => null);
  const near = [...(all?.keys() || [])]
    .filter((k) => k.endsWith(end))
    .map(
      (k) =>
        [
          k,
          k.split(".").filter((p) => names.some((x) => x.split(".").includes(p))).length - k.split(".").length / 10,
        ] as const,
    )
    .sort((a, b) => b[1] - a[1])[0];
  return near && near[1] >= 1.5 ? page(near[0], near[0], all!.get(near[0])!) : null;
}

/* ── JavaScript, Rust, Zig, Go and the shell ─────────────────────────────── */

const mdn = "https://developer.mozilla.org/docs/Web/JavaScript/Reference/";
const known: Record<string, string> = {
  CallableFunction: "Function",
  NewableFunction: "Function",
  ReadonlyArray: "Array",
  ReadonlyMap: "Map",
  ReadonlySet: "Set",
  PromiseLike: "Promise",
  TemplateStringsArray: "Array",
  RegExpExecArray: "RegExp",
  RegExpMatchArray: "RegExp",
};
/** What a file is asked for is kept for a month, and an old copy will do where there is no network. */
async function kept(name: string, url: string) {
  const f = join(cache, "docs", name);
  if (!existsSync(f) || Date.now() - statSync(f).mtimeMs > 30 * 864e5)
    try {
      const r = await fetch(url, { signal: AbortSignal.timeout(8000) });
      if (r.ok) {
        mkdirSync(dirname(f), { recursive: true });
        writeFileSync(f, Buffer.from(await r.arrayBuffer()));
      }
    } catch {
      /* an old copy will do */
    }
  return read(f);
}
/** A part of Node, and the place on its page where a name is described: headings there say how it is called. */
async function nodePage(part: string, word: string): Promise<DocsPage> {
  const url = `https://nodejs.org/api/${part}.html`;
  let at = "";
  const look = (x: any) => {
    if (at || !x || typeof x !== "object") return;
    if (x.name === word && typeof x.textRaw === "string") at = x.textRaw;
    else for (const v of Array.isArray(x) ? x : Object.values(x)) if (typeof v === "object") look(v);
  };
  if (word && word !== part)
    try {
      look(JSON.parse(await kept(`node-${part}.json`, `https://nodejs.org/api/${part}.json`)));
    } catch {
      /* the page itself, then */
    }
  const anchor = at.toLowerCase().replace(/[^\w\s-]/g, "").trim().replace(/\s+/g, "-"); // prettier-ignore
  return page(word || part, `${word || part} in Node`, url + (anchor && "#" + anchor));
}
/** Where a package describes its parts. `owner`: the class or the interface that a name belongs to. */
const parts: Record<string, (word: string, owner: string) => string> = {
  "lodash": (w) => `https://lodash.com/docs/#${w}`,
  "react": (w) => `https://react.dev/reference/react/${w}`,
  "react-dom": (w) => `https://react.dev/reference/react-dom/${/^(createRoot|hydrateRoot)$/.test(w) ? "client/" : ""}${w}`,
  "date-fns": (w) => `https://date-fns.org/docs/${w}`,
  "three": (w, owner) => `https://threejs.org/docs/#${owner || w}`,
  "express": () => "https://expressjs.com/en/5x/api/",
  "zod": () => "https://zod.dev/api",
}; // prettier-ignore
/** The page of a package: that of what is declared at a place in it, where there is one, else its own. */
function packagePage(name: string, path: string, word = "", declared?: { file: string; line: number }): DocsPage {
  const about = JSON.parse(read(join(here(name, path) ?? "", "package.json")) || "{}");
  const npm = `https://www.npmjs.com/package/${name}`;
  const home: string = /^https?:\/\/\S+$/.test(about.homepage ?? "") ? about.homepage : npm;
  if (declared && word) {
    const lines = read(declared.file).split("\n");
    const line = lines[declared.line] ?? "";
    let owner = "";
    if (/^\s/.test(line))
      for (let i = declared.line; i >= 0 && !owner; i--)
        owner = /^(?:export\s+)?(?:default\s+)?(?:declare\s+)?(?:abstract\s+)?(?:class|interface)\s+(\w+)/.exec(lines[i])?.[1] ?? ""; // prettier-ignore
    // What is said of a name stands right above it. Of the links in there, one to the package's own pages is meant for this.
    let i = declared.line - 1;
    if (/\*\/\s*$/.test(lines[i] ?? "")) while (i > 0 && !/\/\*\*/.test(lines[i])) i--;
    const said = lines.slice(Math.max(i, 0), declared.line).join("\n");
    const site = new URL(home).hostname.replace(/^www\./, "");
    const link = [...said.matchAll(/https?:\/\/[^\s|})\]]+/g)].map((m) => m[0]).find((u) => u.includes(site));
    if (link) return page(word, `${word} in ${name}`, link);
    // A name that the package gives out, or a member of something it gives out: not one of its own insides.
    const given = new RegExp(
      `^\\s*(export |declare |function |const |class |interface ).*\\b${word}\\b|^\\s+(${word}[(<:?]|constructor\\()`,
    );
    if (parts[name] && given.test(line)) return page(word, `${word} in ${name}`, parts[name](word, owner));
  }
  return page(name, name, home);
}
async function scriptPage(q: Question) {
  const l0 = q.text.split("\n")[q.at.line] ?? "";
  for (const m of l0.matchAll(/(?:\bfrom|\bimport|\brequire\(|\bimport\()\s*(["'])([^"'./][^"']*)\1/g)) {
    const end = m.index + m[0].length;
    if (q.at.character < end - m[2].length - 2 || q.at.character > end) continue;
    if (isBuiltin(m[2])) return nodePage(m[2].replace(/^node:/, "").split("/")[0], "");
    const name = /^(@[^/]+\/)?[^/]+/.exec(m[2])![0];
    return here(name, q.path) ? packagePage(name, q.path) : page(name, name, `https://www.npmjs.com/package/${name}`);
  }
  const [l] = [
    (await q.ask("textDocument/definition", { textDocument: { uri: "file://" + q.path }, position: q.at })).result,
  ]
    .flat()
    .filter(Boolean);
  if (!l) return null;
  const file = fileURLToPath(l.targetUri || l.uri);
  const line = (l.targetSelectionRange || l.range).start.line;
  const word = nameAt(q.text, q.at).split(".").pop()!;
  const node = /@types\/node\/(?:web-globals\/|compatibility\/|ts[\d.]+\/)*([\w-]+)[\w.-]*(?:\/.*)?\.d\.ts$/.exec(
    file,
  )?.[1];
  if (node) return nodePage(word === "process" ? word : node, word);
  const [, inside] = /.*\/node_modules\/((?:@[^/]+\/)?[^/]+)\//.exec(file) ?? [];
  // The types of a package may be kept apart from it: "@types/scope__name".
  const name = inside
    ?.replace(/^@types\/(?:(.+?)__)?/, (_, scope) => (scope ? `@${scope}/` : ""))
    .replace(/^express-serve-static-core$/, "express");
  if (name && !/\/lib\.[\w.]+\.d\.ts$/.test(file)) return packagePage(name, q.path, word, { file, line });
  if (!/\/lib\.[\w.]+\.d\.ts$/.test(file)) return null;
  const lines = read(file).split("\n");
  for (let i = line; i > line - 12 && i >= 0; i--) {
    const m = /\[MDN Reference\]\((.+?)\)/.exec(lines[i]);
    if (m) return page(word, `${word} on MDN`, m[1]);
    if (i < line && /^\s*(\}|[\w(].*;)\s*$/.test(lines[i])) break;
  }
  if (/lib\.(dom|webworker)/.test(file)) return null;
  let owner = "";
  for (let i = line; i >= 0; i--) {
    const m = /^\s*(?:declare\s+)?(?:interface|namespace)\s+(\w+)/.exec(lines[i]);
    if (m) {
      if (i !== line) owner = m[1];
      break;
    }
    if (i < line && /^\}/.test(lines[i])) break;
  }
  owner = known[owner] || owner.replace(/Constructor$/, "");
  const own = owner && owner !== word ? `${owner}/${word}` : known[word] || word.replace(/Constructor$/, "");
  return page(own.replace("/", "."), `${own.replace("/", ".")} on MDN`, `${mdn}Global_Objects/${own}`);
}
async function rustPage(q: Question) {
  const r = (await q.ask("experimental/externalDocs", { textDocument: { uri: "file://" + q.path }, position: q.at }))
    .result;
  const url = typeof r === "string" ? r : r?.web;
  if (!url) return null;
  const m = /\/([\w/]+?)\/(?:(?:\w+\.)?(\w+)(?:\.html)?)?(?:#\w+\.(\w+))?$/.exec(
    new URL(url).pathname.replace(/^\/(stable|nightly)/, "") + new URL(url).hash,
  );
  const name = m
    ? !m[2] || m[2] === "index"
      ? m[1].replaceAll("/", "::")
      : m[3]
        ? `${m[2]}::${m[3]}`
        : `${m[1].split("/")[0]}::${m[2]}`
    : nameAt(q.text, q.at);
  return page(name, name, url);
}
async function goPage(q: Question) {
  const path = /^\s*(?:import\s+)?(?:[\w.]+\s+)?"([\w./~-]+)"/.exec(q.text.split("\n")[q.at.line] ?? "");
  if (path && q.at.character >= path[0].length - path[1].length - 2 && q.at.character <= path[0].length)
    return page(path[1], path[1], `https://pkg.go.dev/${path[1]}`);
  const m = /\[`?([^\]`]+)`? on pkg\.go\.dev\]\((.+?)\)/.exec(
    (await q.ask("textDocument/hover", { textDocument: { uri: "file://" + q.path }, position: q.at })).result?.contents
      ?.value || "",
  );
  return m && page(m[1], m[1], m[2]);
}
async function zigPage(q: Question) {
  const { version } = await q.tools.ensure("zig");
  const site = `https://ziglang.org/documentation/${version}/`;
  const dotted = nameAt(q.text, q.at, /[\w.@]/);
  const l = q.text.split("\n")[q.at.line];
  const builtin = /@\w+$/.exec(l.slice(0, q.at.character) + (/^\w+/.exec(l.slice(q.at.character))?.[0] || ""))?.[0];
  if (builtin) return page(builtin, `${builtin} in Zig`, `${site}#${builtin.slice(1)}`);
  if (dotted.startsWith("std.")) return page(dotted, dotted, `${site}std/#${dotted}`);
  const [d] = [
    (await q.ask("textDocument/definition", { textDocument: { uri: "file://" + q.path }, position: q.at })).result,
  ]
    .flat()
    .filter(Boolean);
  const file = d && fileURLToPath(d.targetUri || d.uri);
  const m = file && /\/lib\/std\/(.+)\.zig$/.exec(file);
  if (!m) return null;
  const name = ["std", ...m[1].split("/")].join(".");
  return page(name, name, `${site}std/#${name}`);
}
const builtins = new Set(
  "alias bg bind break builtin caller cd command compgen complete continue declare dirs disown echo enable eval exec exit export fc fg getopts hash help history jobs kill let local logout mapfile popd printf pushd pwd read readarray readonly return set shift shopt source suspend test times trap type typeset ulimit umask unalias unset wait".split(
    " ",
  ),
);
async function shellPage(q: Question) {
  const word = nameAt(q.text, q.at, /[\w-]/);
  return builtins.has(word)
    ? page(word, `${word} in the Bash manual`, `https://www.gnu.org/software/bash/manual/bash.html#index-${word}`)
    : manPage(q, word, "1,8");
}

export async function lookUp(q: Question): Promise<DocsPage | null> {
  if (q.server === "clangd") {
    const header = included(q.text.split("\n")[q.at.line] ?? "");
    if (header && q.at.character >= header.from - 1 && q.at.character <= header.to + 1) {
      const url = about(header.name)?.url;
      return url && !(header.own && existsSync(join(dirname(q.path), header.name)))
        ? page(header.name, header.name, url)
        : null;
    }
    const [s] =
      (await q.ask("textDocument/symbolInfo", { textDocument: { uri: "file://" + q.path }, position: q.at })).result ||
      [];
    const word = nameAt(q.text, q.at, /\w/);
    const home = s?.declarationRange?.uri && fileURLToPath(s.declarationRange.uri);
    // Of a macro the server does not say where it is from.
    const macro = !home && libraryWith(word);
    if (home?.startsWith(q.dir + "/") || (s && !home && !macro)) return null;
    const theirs = home ? libraryPage(home, s.name) : macro && libraryPage("/include/" + macro, word);
    if (theirs) return theirs;
    // Unknown to the compiler, often because its header is missing: then the manual is just what is needed.
    return (
      (s?.containerName ? cppPage(s.containerName + s.name) : null) ??
      (s?.containerName && !/^std::$/.test(s.containerName) ? null : manPage(q, s?.name || word)) ??
      null
    );
  }
  return (
    (
      {
        basedpyright: pythonPage,
        typescript: scriptPage,
        "rust-analyzer": rustPage,
        gopls: goPage,
        zls: zigPage,
        "bash-language-server": shellPage,
      } as Record<string, (q: Question) => Promise<DocsPage | null>>
    )[q.server]?.(q) ?? null
  );
}
