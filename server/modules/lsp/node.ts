// What an IDE knows of packages in JavaScript and TypeScript beyond the language server: that one is missing and how it comes,
// names that are not imported yet with the line that brings them, and what a package is. The server does the types.
import { readFileSync, statSync } from "node:fs";
import { builtinModules, isBuiltin } from "node:module";
import { dirname, extname, join } from "node:path";
import { pathToFileURL } from "node:url";
import { foreign } from "../../../shared/ordinary.ts";
import { above, here, imports, listed, missing, popular } from "../../packages.ts";
import { absent } from "./absent.ts";
import type { Around, Place } from "./servers.ts";
import type { Message, Session } from "./session.ts";
import * as slips from "./slips.ts";

type Spot = { line: number; character: number };
const script = (path: string) => /\.[cm]?jsx?$/.test(path);
const link = (path: string) => pathToFileURL(path).href;
const read = (f: string) => {
  try {
    return readFileSync(f, "utf8");
  } catch {
    return "";
  }
};
const spot = (text: string, at: number): Spot => {
  const before = text.slice(0, at).split("\n");
  return { line: before.length - 1, character: before.at(-1)!.length };
};
/** A file by itself, which is no part of anything that imports, shares its names with the pages and scripts around it. */
const alone = (text: string) => /^\s*(import|export)\b|\brequire\(|\bmodule\.exports\b/m.test(text);

let asides = 0;
/** Asks about a text that is no file, as if it stood beside one. The server has it only for as long as that takes. */
async function aside<T>(s: Session, beside: string, ext: string, text: string, ask: (uri: string) => Promise<T>) {
  const uri = link(join(dirname(beside), `.ocsr-aside-${++asides}${ext}`));
  const languageId = /x$/.test(ext) ? (/^\.j/.test(ext) ? "javascriptreact" : "typescriptreact") : /js$/.test(ext) ? "javascript" : "typescript"; // prettier-ignore
  s.say("textDocument/didOpen", { textDocument: { uri, languageId, version: 1, text } });
  try {
    return await ask(uri);
  } finally {
    s.say("textDocument/didClose", { textDocument: { uri } });
  }
}

/* ── What is wrong ───────────────────────────────────────────────────────── */

/** "Cannot find name 'x'", with and without a guess at what is meant, and with advice that is no use here. */
const nameless = new Set([2304, 2552, 2580, 2582, 2591, 2592, 2593]);
const unknown = (d: any) =>
  nameless.has(Number(d.code)) ? /^Cannot find name '([\w$]+)'/.exec(d.message)?.[1] : undefined;
const runners = /^(jest|vitest|mocha|jasmine|@playwright\/test|cypress)$/;
/** Whether a project has a program for its tests, which brings names like `describe` by itself. */
const tested = (path: string, p: Place) => listed(path, p.dir).some((n) => runners.test(n));
/**
 * In JavaScript the server is silent about a name that nobody has made, and the program stops there when it runs. It does tell
 * when it is asked to check the types as well: then of all that it says only this is taken.
 */
async function nowhere(s: Session, p: Place, path: string, text: string): Promise<any[]> {
  if (text.length > 400_000 || (!alone(text) && p.files().some((f) => f.endsWith(".html")))) return [];
  const checked = `// @ts-check\n${text.replace(/^#!/, "//")}${alone(text) ? "" : "\nexport {};"}`;
  const r = await aside(s, path, extname(path), checked, (uri) =>
    s.ask("textDocument/diagnostic", { textDocument: { uri } }),
  );
  const lines = text.split("\n");
  const tests = !tested(path, p);
  const given = new Set(/\/\*\s*globals?\s+([^*]+)\*\//.exec(text)?.[1].match(/[\w$]+/g));
  const told = new Set<string>();
  return (r.result?.items ?? []).flatMap((d: any) => {
    const name = unknown(d);
    if (!name || given.has(name) || ([2582, 2593].includes(d.code) && !tests)) return [];
    const up = (at: Spot) => ({ ...at, line: at.line - 1 });
    const range = { start: up(d.range.start), end: up(d.range.end) };
    const { line, character } = range.start;
    if (/\btypeof\s+$/.test(lines[line]?.slice(0, character) ?? "")) return [];
    const own = name.replaceAll("$", "\\$");
    if (new RegExp(`\\b(window|globalThis|global|self)\\.${own}\\s*=[^=]`).test(text)) return [];
    // Without `let` it still runs, in a file that imports nothing, and that is how the name is made.
    const made = new RegExp(`^(\\s*(?:for\\s*\\(\\s*)?)${own}\\s*(=[^=]|of\\b|in\\b)`).exec(lines[line] ?? "");
    if (made || told.has(name)) {
      if (told.has(name)) return [];
      told.add(name);
      const fix = slips.change(line, character, character, "let ", `Add let`);
      return [{ ...d, range, severity: 2, message: `${name} gets a value, and no line declares it.`, fixes: [fix] }];
    }
    return [{ ...d, range }];
  });
}
export async function problems({ session, place, path, text }: Omit<Around, "params" | "ask">) {
  const [r, more] = await Promise.all([
    session.ask("textDocument/diagnostic", { textDocument: { uri: link(path) } }),
    script(path) ? nowhere(session, place, path, text) : [],
  ]);
  return r.result?.items && [...r.result.items, ...more];
}

/** Modules that Node does not have. The server knows that only in TypeScript. */
const slip = (text: string) =>
  [...text.matchAll(/^(?!\s*(?:\/\/|\*)).*?\b(?:from|import|require\()\s*(["'])(node:[\w/]+)\1/gm)].flatMap((m) => {
    if (isBuiltin(m[2])) return [];
    const to = m.index + m[0].length - 1;
    const [start, end] = [spot(text, to - m[2].length), spot(text, to)];
    const meant = slips.closest(
      m[2],
      builtins.map((n) => "node:" + n),
    );
    return {
      range: { start, end },
      severity: 1,
      message: `Node has no module ${m[2]}.${meant ? ` Did you mean ${meant}?` : ""}`,
      fixes: meant ? [slips.change(start.line, start.character, end.character, meant, `Change to ${meant}`)] : [],
    };
  });
/** What the server says, and which packages are not here: of those it knows only in some files, and in words about types. */
export function told(list: any[], text: string, path: string, p: Place) {
  const lacks = missing(text, path, p.dir).map(({ name, at, end }) => ({
    name,
    range: { start: spot(text, at), end: spot(text, end) },
  }));
  const near = [...popular("node"), ...listed(path, p.dir)];
  const rest = slips.typescript(list).flatMap((d) => {
    const { line, character } = d.range.start;
    if (lacks.some((l) => l.range.start.line === line && Math.abs(l.range.start.character - character) < 2)) return [];
    const name = /^(?:Cannot find module|Could not find a declaration file for module) '([^']+)'/.exec(d.message)?.[1];
    // The types of Node are the desk's own business. They may not have been fetched yet.
    if (
      (name && (isBuiltin(name) || /^node:/.test(name))) ||
      (/ type definitions for node\?/.test(d.message) && !above(path, p.dir, "tsconfig.json"))
    )
      return [];
    if (name && d.code === 7016) {
      const types = "@types/" + name.replace(/^@/, "").replace("/", "__");
      const [fix] = absent("node", [{ name: types, range: d.range }], path, p.dir)[0].fixes;
      return [
        {
          ...d,
          message: `${name} comes without types, so nothing is known of what it has. ${types} may have them.`,
          fixes: [fix],
        },
      ];
    }
    if (unknown(d)) return [{ ...d, message: d.message.replace(/ Do you need to [^]*$/, "") }];
    // In JavaScript it only hints at a name that is one letter from the right one.
    return [d.code === 2568 ? { ...d, severity: 2 } : d];
  });
  return [...absent("node", lacks, path, p.dir, near), ...slip(text), ...rest];
}

/** npm and its like write one of these last. What they have fetched stands beside it. */
export const along = (paths: string[]) => [
  ...new Set(
    paths
      .filter((p) => /\/(package(-lock)?\.json|yarn\.lock|pnpm-lock\.yaml|bun\.lock)$/.test(p))
      .map((p) => join(dirname(p), "node_modules")),
  ),
];

/* ── Names that can be imported ──────────────────────────────────────────── */

/** What Node brings, without what is in there for old programs only, or for almost none. Some have no name without "node:". */
const builtins = builtinModules
  .filter(
    (n) =>
      !/^(node:)?(_|(constants|domain|punycode|sys|wasi|inspector|trace_events|quic|vfs|ffi|sea|zlib\/|stream\/iter|test\/)\b|.*\/(posix|win32|consumers|web|types)$)/.test(
        n,
      ),
  ) // prettier-ignore
  .map((n) => n.replace(/^node:/, ""));
/** By which name a whole package goes in nearly every program, and how it is imported. */
const usual: Record<string, [from: string, how: string]> = {
  _: ["lodash", "_"],
  React: ["react", "React"],
  THREE: ["three", "* as THREE"],
  d3: ["d3", "* as d3"],
  $: ["jquery", "$"],
  z: ["zod", "{ z }"],
  jwt: ["jsonwebtoken", "jwt"],
  Koa: ["koa", "Koa"],
  Fastify: ["fastify", "Fastify"],
  Papa: ["papaparse", "Papa"],
  createRoot: ["react-dom/client", "{ createRoot }"],
  ...Object.fromEntries(
    "axios bcrypt chalk cors dayjs debug dotenv express gsap helmet inquirer moment mongoose morgan multer nodemailer ora p5 sharp".split(" ").map((n) => [n, [n, n]]), // prettier-ignore
  ),
  ...Object.fromEntries(
    "useState useEffect useRef useMemo useCallback useContext useReducer".split(" ").map((n) => [n, ["react", `{ ${n} }`]]), // prettier-ignore
  ),
  ...Object.fromEntries("describe it test".split(" ").map((n) => [n, ["node:test", `{ ${n} }`]])),
  ...Object.fromEntries(
    "fs path os http https url util crypto zlib net readline events assert".split(" ").map((n) => [n, ["node:" + n, n]]), // prettier-ignore
  ),
};
/** "node:fs" as fs, "date-fns" as dateFns. */
const bare = (n: string) => /^[a-z][\w-]*$/.exec(n.replace(/^node:/, ""))?.[0].replace(/-(\w)/g, (_, c) => c.toUpperCase()) ?? ""; // prettier-ignore
type Offer = { name: string; from: string; how: string; kind: number };
/** Packages that build a program rather than being used in one. */
const tools = /^@types\/|eslint|prettier|babel|webpack|rollup|^(typescript|vite|parcel|nodemon|concurrently|sass|tailwindcss|postcss|autoprefixer|ts-node|tsx)$/; // prettier-ignore
/** Everything that can be imported by name beside a file: from the packages of its project, and from Node. The server itself is asked
 *  what there is, so what is offered is what it will find. */
async function offers(s: Session, p: Place, path: string): Promise<Offer[]> {
  const from = [
    ...listed(path, p.dir).filter((n) => !tools.test(n) && here(n, path)),
    ...builtins.map((n) => "node:" + n),
  ].slice(0, 90);
  const root = above(path, p.dir, "package.json") ?? p.dir;
  const ext = script(path) ? ".mjs" : ".ts";
  const stamp = statSync(join(root, "node_modules"), { throwIfNoEntry: false })?.mtimeMs ?? 0;
  const all: Map<string, Offer[]> = (p.memo.exports ??= new Map());
  const key = (n: string) => (n.startsWith("node:") ? ext + n : [ext, n, root, stamp].join("\n"));
  const ask = from.filter((n) => !all.has(key(n)));
  // Until the server has read the types of Node it finds nothing anywhere. That is not kept, and it is asked again.
  const read = [...all.keys()].some((k) => k.startsWith(ext + "node:"));
  if (ask.length)
    await aside(s, path, ext, ask.map((n) => `import {  } from "${n}";\n`).join(""), (uri) =>
      Promise.all(
        ask.map(async (n, line) => {
          const r = await s.ask("textDocument/completion", {
            textDocument: { uri },
            position: { line, character: 9 },
            context: { triggerKind: 1 },
          });
          // The word `type` can stand there whatever the module is.
          const items: any[] = (r.result?.items ?? r.result ?? []).filter((i: any) => i.kind !== 14);
          if (items.length || read)
            all.set(
              key(n),
              items
                .filter((i) => /^[A-Za-z$][\w$]*$/.test(i.label) && !hidden.test(i.label))
                .map((i) => ({ name: i.label, from: n, how: `{ ${i.label} }`, kind: i.kind }))
                // What a package is as a whole goes by the name of the package.
                .map((o) => (o.name === "default" ? { ...o, name: bare(n), how: bare(n) } : o))
                .filter((o) => o.name),
            );
        }),
      ),
    );
  const whole = Object.entries(usual)
    .filter(([, [n]]) => (isBuiltin(n) ? n !== "node:test" || !tested(path, p) : here(n.split("/")[0], path)))
    .map(([name, [n, how]]) => ({ name, from: n, how, kind: 9 }));
  return [
    ...whole,
    ...from.flatMap((n) =>
      (all.get(key(n)) ?? []).filter((o) => !whole.some((w) => w.name === o.name && w.from === n)),
    ),
  ];
}
/** Those with a name, the likeliest first: where nearly everyone has it from, what the file uses already, what its project has,
 *  then Node. */
async function named(s: Session, p: Place, path: string, text: string, name: string) {
  const all = (await offers(s, p, path)).filter((o) => o.name === name);
  const [from, how] = usual[name] ?? [];
  if (from && !all.some((o) => o.from === from) && !(from === "node:test" && tested(path, p)))
    all.push({ name, from, how: how!, kind: 9 });
  const uses = (o: Offer) =>
    o.from === from ? 0 : text.includes(`"${o.from}"`) || text.includes(`'${o.from}'`) ? 1 : 2;
  // The same name from a package and from a part of it is the same thing.
  const seen = new Set<string>();
  return all
    .sort((a, b) => uses(a) - uses(b))
    .filter((o) => {
      const root = o.from.replace(/\/promises$/, " promises").split("/")[0] + (o.how === name ? "" : "{");
      return !seen.has(root) && seen.add(root);
    });
}

/** The change that imports a name, in the way the file does it already. */
export function bring(text: string, path: string, from: string, how: string) {
  const old = /\brequire\(/.test(text) && !/^\s*import\b[^(]*["']/m.test(text);
  const cjs = path.endsWith(".cjs") || (old && !path.endsWith(".mjs"));
  const q = (text.match(/\b(?:from|require\(|import)\s*'/g)?.length ?? 0) > (text.match(/\b(?:from|require\(|import)\s*"/g)?.length ?? 0) ? "'" : '"'; // prettier-ignore
  const at = (i: number, newText: string) => ({ range: { start: spot(text, i), end: spot(text, i) }, newText });
  const same = from.replace(/^node:/, "").replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const [, name] = /^\{ (.+) \}$/.exec(how) ?? [];
  if (name) {
    const open = cjs
      ? new RegExp(`\\{([^{}]*)\\}\\s*=\\s*require\\(\\s*["'](?:node:)?${same}["']`)
      : new RegExp(
          `^\\s*import\\s+(?!type\\b)(?:[\\w$]+\\s*,\\s*)?\\{([^{}]*)\\}\\s*from\\s*["'](?:node:)?${same}["']`,
          "m",
        );
    const m = open.exec(text);
    if (m) {
      const inside = m[1].trimEnd();
      const end = m.index + m[0].indexOf("{") + 1 + inside.length;
      return at(end, !inside.trim() ? ` ${name}` : inside.endsWith(",") ? ` ${name}` : `, ${name}`);
    }
    const one =
      !cjs && new RegExp(`^(\\s*import\\s+(?!type\\b)[\\w$]+)\\s+from\\s*["'](?:node:)?${same}["']`, "m").exec(text);
    if (one) return at(one.index + one[1].length, `, { ${name} }`);
  }
  const lines = [...text.matchAll(cjs ? /^[^\n]*\brequire\([^\n]*(\n|$)/gm : /^[ \t]*import\b[^;"'(]*["'][^"'\n]+["'][^\n]*(\n|$)/gm)]; // prettier-ignore
  const last = lines.at(-1);
  const end = last && !/;\s*$/.test(last[0]) ? "" : ";";
  const what = cjs
    ? `const ${how.replace(/^\* as /, "")} = require(${q}${from}${q})`
    : `import ${how} from ${q}${from}${q}`;
  // Below what a file has to begin with.
  const top = last ? last.index + last[0].length : /^(#!.*\n|\s*(["'])use \w+\2;?[^\n]*\n)*/.exec(text)![0].length;
  const gap = last || !text.slice(top).trim() || text[top] === "\n" ? "" : "\n";
  return at(top, `${last && !last[1] ? "\n" : ""}${what}${end}\n${gap}`);
}

/* ── The answers ─────────────────────────────────────────────────────────── */

/** Names that a package keeps to itself, though the language has no way to hide them. */
const hidden = /^([_~]|\$.|(unstable|experimental|UNSAFE|INTERNAL)_)/;
/** What one cannot write after a dot, and gets with brackets. */
const bracket = (i: any) => i.label === "Symbol" || /[^\w$]/.test(i.label.replace(/\?$/, ""));
const every = new Set("apply arguments bind call caller length name prototype toString".split(" "));
/** What is the package's own first; then types, which cannot be called; then what every function has, and what is not for others. */
function inOrder(items: any[]) {
  const has = (n: string) => items.some((i) => i.label === n);
  const callable = has("apply") && has("call") && has("prototype") && items.some((i) => !every.has(i.label));
  const last = (i: any) =>
    hidden.test(i.label) || bracket(i) ? 3 : callable && every.has(i.label) ? 2 : i.kind === 8 ? 1 : 0;
  return items.map((i) => (last(i) ? { ...i, sortText: `~${last(i)}${i.sortText ?? ""}` } : i));
}
/** The name between the quotes of an import, where the cursor is in it. */
function quoted(text: string, at: Spot) {
  const line = text.split("\n")[at.line] ?? "";
  for (const m of line.matchAll(/(?:\bfrom|\bimport|\brequire\(|\bimport\()\s*(["'])([^"']*)(\1|$)/g)) {
    const end = m.index + m[0].length - m[3].length;
    const start = end - m[2].length;
    if (start <= at.character && at.character <= end) return { name: m[2], start, end };
  }
}
const parts: Record<string, string> = {
  "assert": "checks that something is so, for tests",
  "async_hooks": "follows what belongs together across callbacks",
  "buffer": "raw bytes",
  "child_process": "starts other programs",
  "cluster": "one server on all cores",
  "crypto": "hashes, random numbers and encryption",
  "dgram": "UDP packets",
  "dns": "addresses of names on the internet",
  "events": "things that happen, and who listens for them",
  "fs": "files and folders",
  "http": "web servers and requests",
  "http2": "web servers and requests with HTTP/2",
  "https": "web servers and requests, encrypted",
  "module": "how Node finds what a program imports",
  "net": "TCP connections",
  "os": "the machine it runs on",
  "path": "takes paths of files apart and puts them together",
  "perf_hooks": "measures how long things take",
  "process": "this program itself: arguments, environment, exit",
  "querystring": "the part of an address behind the question mark",
  "readline": "reads line by line, also what is typed",
  "sqlite": "a database in one file",
  "stream": "data that comes piece by piece",
  "test": "runs tests",
  "timers": "later, and again and again",
  "tls": "encrypted connections",
  "tty": "the terminal",
  "url": "addresses of pages, and their parts",
  "util": "small helpers: promisify, inspect, parseArgs",
  "v8": "the engine that runs JavaScript",
  "vm": "runs code inside a program",
  "worker_threads": "several threads",
  "zlib": "makes data smaller, with gzip and others",
}; // prettier-ignore
/** What a package is, in its own words. The page that describes it stands below every hover already (docs.ts). */
function introduce(name: string, path: string) {
  if (isBuiltin(name)) {
    const what = parts[name.replace(/^node:/, "").split("/")[0]];
    return `**${name}** is a part of Node${what ? `: ${what}` : ""}.`;
  }
  const [root = ""] = imports(`import "${name}"`).map((i) => i.name);
  if (!root) return;
  const at = here(root, path);
  if (!at) return ""; // The server would say: module "lodash".
  const of = JSON.parse(read(join(at, "package.json")) || "{}");
  return [
    `**${root}**${of.version ? ` ${of.version}` : ""}`,
    typeof of.description === "string" ? of.description.replace(/\s+/g, " ").slice(0, 300) : "",
    /^https?:\/\/\S+$/.test(of.homepage ?? "") ? `[${root} on npm](https://www.npmjs.com/package/${root})` : "",
  ]
    .filter(Boolean)
    .join("\n\n");
}
/** Links to a place in a file of ours lead nowhere in a window. */
const plain = (v: string) => v.replace(/\[`?([^\]`]+)`?\]\(file:[^)]*\)/g, "`$1`");

export const around: Record<string, (x: Around) => Promise<Message>> = {
  // The editor asks a moment after a "(" and says that it was typed, also when more has been typed since. To that the server is
  // silent, and whoever types fast would never see what a call takes.
  async "textDocument/signatureHelp"({ text, params, ask }) {
    const { position: at, context: c } = params;
    if (c?.triggerCharacter && text.split("\n")[at.line]?.[at.character - 1] !== c.triggerCharacter)
      params.context = { triggerKind: 1, isRetrigger: false };
    return ask();
  },

  async "textDocument/completion"({ session, place, path, text, params, ask }) {
    const { position } = params;
    const line = text.split("\n")[position.line] ?? "";
    const before = line.slice(0, position.character);
    const r = await ask();
    let items: any[] = r.result?.items ?? r.result ?? [];
    const answer = (list: any[], more = {}) => ({
      result: { ...(Array.isArray(r.result) ? {} : r.result), isIncomplete: false, ...more, items: list },
    });
    const spec = quoted(text, position);
    if (spec) {
      if (/^[./]/.test(spec.name)) return r;
      const old = new Set(items.map((i) => i.label));
      const at = (character: number) => ({ line: position.line, character });
      const range = { start: at(spec.start), end: at(spec.end) };
      const add = (label: string, sortText: string, description?: string) =>
        old.has(label) ? [] : [{ label, kind: 9, sortText, labelDetails: { description }, filterText: label, textEdit: { range, newText: label } }]; // prettier-ignore
      const node = /^(node:|$)/.test(spec.name);
      const known = (n: string) => n.replace(/^node:/, "") in parts;
      // The types may be of a newer Node than the one that is here, and know parts of it that this one does not.
      const own = (n: string) => n.startsWith("node:") || isBuiltin(n.split("/")[0]);
      return answer([
        ...items
          .filter((i) => !own(i.label) || builtins.includes(i.label.replace(/^node:/, "")))
          .map((i) => ({ ...i, sortText: !own(i.label) ? "1" : known(i.label) ? "2" : "3" })),
        ...builtins.flatMap((n) => add(node || !isBuiltin(n) ? "node:" + n : n, known(n) ? "2" : "3", "Node")),
        ...(spec.name.startsWith("node:")
          ? []
          : popular("node").flatMap((n) => (here(n, path) ? [] : add(n, "4", "not installed yet")))),
      ]);
    }
    const word = /[\w$]*$/.exec(before)![0];
    const rest = before.slice(0, before.length - word.length);
    if (/\.\s*$/.test(rest) || /^\s*(import|export)\b[^"']*\{[^}]*$/.test(rest)) return answer(inOrder(items));
    // Where the server has nothing to say, in a string, a comment or a new name, there is nothing to import either.
    if (!word || !items.length) return r;
    // In JavaScript it offers every word of the file, and so the very letters that are being written. Nothing else would ever be first.
    if (text.match(new RegExp(`(?<![\\w$])${word.replaceAll("$", "\\$")}(?![\\w$])`, "g"))?.length === 1)
      items = items.filter((i) => i.kind !== 1 || i.label !== word);
    const has = new Set(items.map((i) => `${i.label} ${i.labelDetails?.description ?? ""}`));
    const own = new Set(items.filter((i) => !i.labelDetails?.description).map((i) => i.label));
    const all = await Promise.race([
      offers(session, place, path),
      new Promise<Offer[]>((done) => setTimeout(done, 400, []).unref()),
    ]);
    const first = word[0].toLowerCase();
    const more = all
      .filter((o) => o.name[0].toLowerCase() === first && !own.has(o.name) && !has.has(`${o.name} ${o.from}`))
      .map((o) => ({
        label: o.name,
        kind: o.kind,
        labelDetails: { description: o.from },
        sortText: o.from.startsWith("node:") ? "17" : "16",
        additionalTextEdits: [bring(text, path, o.from, o.how)],
        data: { ocsr: o, path },
      }));
    // Of a name that a package and its parts all export, the shortest way is the one meant.
    const short = new Map<string, string>();
    const root = (i: any) => `${i.label} ${i.labelDetails.description.split("/")[0]}`;
    const imported = items.filter((i) => i.labelDetails?.description && !hidden.test(i.label));
    for (const i of imported) {
      const old = short.get(root(i));
      if (!old || i.labelDetails.description.length < old.length) short.set(root(i), i.labelDetails.description);
    }
    const once = new Set<string>();
    const list = [
      ...items.filter((i) => !i.labelDetails?.description),
      ...[
        ...imported.filter(
          (i) => short.get(root(i)) === i.labelDetails.description && !once.has(root(i)) && once.add(root(i)),
        ),
        ...more,
      ].map((i) => ({ ...i, whose: foreign(i.label) })),
    ];
    // Modules as a whole are known at once, the names in them only from the server: without any the next letter asks again.
    return answer(list, { isIncomplete: !all.some((o) => o.kind !== 9) });
  },

  async "completionItem/resolve"({ session, params, ask }) {
    const { ocsr: o, path } = params.data ?? {};
    if (!o) {
      const r = await ask();
      if (r.result?.documentation?.value) r.result.documentation.value = plain(r.result.documentation.value);
      return r;
    }
    const line = `import ${o.how} from "${o.from}";\n`;
    const r = await aside(session, path, script(path) ? ".mjs" : ".ts", line, (uri) =>
      session.ask("textDocument/hover", {
        textDocument: { uri },
        position: { line: 0, character: line.indexOf(o.name) + 1 },
      }),
    );
    const value = plain(r.result?.contents?.value ?? "")
      .replace(/^\(alias\) /gm, "")
      .replace(/\nimport \S+$/m, "");
    return {
      result: { ...params, detail: `import ${o.how} from "${o.from}"`, documentation: { kind: "markdown", value } },
    };
  },

  async "textDocument/codeAction"({ session, place, path, text, params, ask }) {
    const r = await ask();
    const lacks = new Map<string, any>();
    for (const d of params.context.diagnostics) {
      const name = unknown(d);
      if (name && !lacks.has(name)) lacks.set(name, d);
    }
    const found = await Promise.all(
      [...lacks].map(async ([name, d]) =>
        (await named(session, place, path, text, name)).slice(0, 4).map((o, i) => ({
          title: `Import ${name} from "${o.from}"`,
          kind: "quickfix",
          isPreferred: !i && !d.fixes?.length,
          diagnostics: [d],
          edit: { changes: { [params.textDocument.uri]: [bring(text, path, o.from, o.how)] } },
        })),
      ),
    );
    // The server knows some of them too, once for each part of a package. What a file of the project has comes first.
    const from = (a: any) => /^(?:Add|Update) import from "([^"]+)"/.exec(a.title)?.[1];
    const own = (r.result ?? []).filter((a: any) => !found.flat().length || !from(a) || from(a)!.startsWith("."));
    const [near, rest] = [own.filter(from), own.filter((a: any) => !from(a))];
    const more = found.flat().map((a) => (near.length ? { ...a, isPreferred: false } : a));
    return { result: [...near, ...more, ...rest] };
  },

  async "textDocument/hover"({ path, text, params, ask }) {
    const spec = quoted(text, params.position);
    const value = spec && introduce(spec.name, path);
    if (value !== undefined) return { result: value ? { contents: { kind: "markdown", value } } : null };
    const r = await ask();
    if (r.result?.contents?.value) r.result.contents.value = plain(r.result.contents.value);
    return r;
  },
};
