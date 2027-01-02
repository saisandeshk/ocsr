// What an IDE knows of packages in Go beyond the language server: that one is not here and how it comes, which there are to import,
// and which name was meant.
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { above, kept, popular } from "../../packages.ts";
import { absent } from "./absent.ts";
import { foreign } from "../../../shared/ordinary.ts";
import type { Around, Place } from "./servers.ts";
import type { Message } from "./session.ts";
import { change, closest } from "./slips.ts";

const read = (f: string) => {
  try {
    return readFileSync(f, "utf8");
  } catch {
    return "";
  }
};
/** What comes with Go itself: the folders of its source that have something in them for others. */
export function standard(root: string, at = ""): string[] {
  const dirs: string[] = [];
  let some = false;
  try {
    for (const e of readdirSync(join(root, "src", at), { withFileTypes: true }))
      if (e.isDirectory()) {
        if (!/^(internal|vendor|testdata|cmd|builtin)$|^[._]/.test(e.name)) dirs.push(join(at, e.name));
      } else if (at && /(?<!_test)\.go$/.test(e.name)) some = true;
  } catch {}
  return [...(some ? [at] : []), ...dirs.flatMap((d) => standard(root, d))];
}
const std = (p: Place): string[] => (p.memo.std ??= standard(p.memo.goroot));
/** Those that nobody needs who does not know them already. */
const rare = /^(debug|go|plugin|runtime|simd|syscall|unsafe|testing|text\/template\/parse|image\/color\/palette)(\/|$)/;

/** The modules that a file can import from: its project's, or those that the desk keeps for single files. */
function modules(path: string, top: string) {
  const own = above(path, top, "go.mod");
  const mod = read(join(own ?? kept("go"), "go.mod"));
  return {
    name: own ? (/^module\s+(\S+)/m.exec(mod)?.[1] ?? "") : "",
    // In a project the others are there for the sake of these.
    has: [...mod.matchAll(/^(?:require)?\s*([\w-]+\.[\w.-]+\/\S+)\s+v\S+(\s*\/\/ indirect)?/gm)]
      .filter((m) => !own || !m[2])
      .map((m) => m[1]),
  };
}

/** Said by the editor and by Run (run/problems.ts). */
export const nameless = "The name of a package is missing here.";
export const byPath = (path: string, module?: string) =>
  `Go takes a package by the name of its module, as in "${module || "example.com/hello"}/${/[^/.][^/]*$/.exec(path)?.[0] ?? "greet"}", and not by a path.`;

export function told(list: any[], text: string, path: string, p: Place) {
  const lacks: { name: string; range: any }[] = [];
  const rest = list.flatMap((d) => {
    // It says so of any file that is in no module, and knows it nevertheless. One that is for another system says that itself.
    if (/^No packages found for open file/.test(d.message) && !above(path, p.dir, "go.mod"))
      return /^\/\/go:build\b/m.test(text) ? [d] : [];
    // An import that is only begun: `import ""`. It is said twice, once with the whole path of the file.
    if (/^(\S+: )?invalid import path:?$/.test(d.message)) return [];
    if (/^invalid import path \(empty string\)/.test(d.message)) return [{ ...d, message: nameless }];
    const name = /^could not import (\S+) \(/.exec(d.message)?.[1];
    if (!name) return [d];
    const line = text.split("\n")[d.range.start.line] ?? "";
    const at = line.indexOf(name, d.range.start.character);
    const range = {
      start: { ...d.range.start, character: at },
      end: { line: d.range.start.line, character: at + name.length },
    };
    if (at < 0) return [d];
    const { name: own } = modules(path, p.dir);
    if (own && name.startsWith(own + "/"))
      return [{ ...d, range, message: `There is no package ${name.slice(own.length + 1)} in this module.` }];
    if (/^\.\.?(\/|$)/.test(name)) return [{ ...d, range, message: byPath(name, own) }];
    if (name.split("/")[0].includes(".")) {
      lacks.push({ name, range });
      return [];
    }
    const meant = closest(name, std(p)) || std(p).find((s) => s.endsWith("/" + name));
    return [
      {
        ...d,
        range,
        message: `Go has no package ${name}.${meant ? ` Did you mean ${meant}?` : ""}`,
        fixes: meant ? [change(range.start.line, at, at + name.length, meant, `Change to ${meant}`)] : [],
      },
    ];
  });
  return [...absent("go", lacks, path, p.dir, popular("go")), ...rest];
}

/** The change that imports a package, where the others are. */
export function bring(text: string, name: string) {
  const at = (i: number, newText: string) => {
    const before = text.slice(0, i).split("\n");
    const spot = { line: before.length - 1, character: before.at(-1)!.length };
    return { range: { start: spot, end: spot }, newText };
  };
  const block = /^import\s*\([^)]*?(?=\n?\))/m.exec(text);
  if (block) return at(block.index + block[0].length, `\n\t"${name}"`);
  const last = [...text.matchAll(/^import\s+(?:[\w.]+\s+)?"[^"\n]*"[^\n]*/gm)].at(-1);
  if (last) return at(last.index + last[0].length, `\nimport "${name}"`);
  const top = /^package\s+\w+[^\n]*/m.exec(text);
  return top ? at(top.index + top[0].length, `\n\nimport "${name}"`) : at(0, `import "${name}"\n`);
}
/** How a program calls a package: by its last part, without the version. */
const called = (name: string) => name.replace(/\/v\d+$/, "").split("/").at(-1)!.replace(/^go-|\.v\d+$/g, ""); // prettier-ignore

/** What a call has to be given, by its name alone: "code int" is no Go where a value stands, and the server then counts wrong which
 *  one it is at. Types stand in the box above the call. */
export const named = (snippet: string) => snippet.replace(/\$\{(\d+):(\w+) (?:[^\\}]|\\.)*\}/g, "${$1:$2}");

/** Packages whose names stand for nothing else in a program, ordinary as some of the words are. */
const common = new Set("fmt strings strconv errors sort time math os io bytes bufio sync slices maps json http rand".split(" ")); // prettier-ignore

export const around: Record<string, (x: Around) => Promise<Message>> = {
  // The server gives up on this list when there is much to look through, which is always.
  async "textDocument/completion"({ place: p, path, text, params, ask }) {
    const { line, character } = params.position;
    const lines = text.split("\n");
    const all = lines[line] ?? "";
    const before = [...lines.slice(0, line), all.slice(0, character)].join("\n");
    const said = /(?:^|\n)import\s+(?:[\w.]+\s+)?"([^"\n]*)$|(?:^|\n)import\s*\((?:[^)"]|"[^"\n]*")*"([^"\n]*)$/.exec(
      before,
    );
    if (!said) {
      const r = await ask();
      const member = /\.\w*$/.test(all.slice(0, character));
      // A statement may begin with a name that is made there: `count := 0`.
      const begins = /^\s*\w*$/.test(all.slice(0, character));
      for (const i of r.result?.items ?? []) {
        if (i.textEdit) i.textEdit.newText = named(i.textEdit.newText);
        if (i.additionalTextEdits && !member) i.whose = foreign(i.label, begins ? undefined : common);
      }
      return r;
    }
    const start = character - (said[1] ?? said[2]).length;
    const range = {
      start: { line, character: start },
      end: { line, character: character + /^[^"]*/.exec(all.slice(character))![0].length },
    };
    const { has } = modules(path, p.dir);
    const inside = (n: string) => has.some((h) => n === h || n.startsWith(h + "/"));
    const some = popular("go");
    const names = new Map<string, [order: string, note: string]>();
    for (const n of has) names.set(n, ["1", ""]);
    for (const n of some.filter(inside)) names.set(n, ["1", ""]);
    for (const n of std(p)) names.set(n, [rare.test(n) ? "3" : "2", "Go"]);
    for (const n of some) if (!names.has(n)) names.set(n, ["4", "not installed yet"]);
    const items = [...names].map(([label, [sortText, description]]) => ({
      label,
      kind: 9,
      sortText,
      labelDetails: { description },
      filterText: label,
      textEdit: { range, newText: label },
    }));
    return { result: { isIncomplete: false, items } };
  },

  async "textDocument/codeAction"({ session, text, params, ask }) {
    const uri = params.textDocument.uri;
    const own: any[] = [];
    for (const d of params.context.diagnostics) {
      const name = /^undefined: (\w+)$/.exec(d.message)?.[1];
      const from = name && popular("go").find((n) => called(n) === name);
      if (from)
        own.push({
          title: `Import "${from}"`,
          kind: "quickfix",
          diagnostics: [d],
          edit: { changes: { [uri]: [bring(text, from)] } },
        });
      // A member that is spelled wrong: the server knows what there is.
      const member = /^undefined: \w+\.(\w+)$|has no field or method (\w+)\b/.exec(d.message);
      const wrong = member && !/\(but/.test(d.message) && (member[1] ?? member[2]);
      const { line, character } = d.range.start;
      const at = wrong ? (text.split("\n")[line]?.indexOf(wrong, character) ?? -1) : -1;
      if (!wrong || at < 0) continue;
      const r = await session.ask("textDocument/completion", {
        textDocument: { uri },
        position: { line, character: at },
        context: { triggerKind: 1 },
      });
      const right = closest(
        wrong,
        (r.result?.items ?? []).map((i: any) => i.label),
      );
      if (right)
        own.push({
          title: `Change to ${right}`,
          kind: "quickfix",
          isPreferred: true,
          diagnostics: [d],
          edit: { changes: { [uri]: change(line, at, at + wrong.length, right, "").edits } },
        });
    }
    const r = await ask();
    // Pages it would open in a browser on this machine, where nobody sits.
    const theirs = (r.result ?? []).filter((a: any) => !/^(Browse|Go get package) /.test(a.title));
    return {
      result: [...own, ...theirs.map((a: any) => ({ ...a, title: a.title.replace(/^Add import: +(?=")/, "Import ") }))],
    };
  },

  // The page that describes it stands below every hover already (docs.ts).
  async "textDocument/hover"({ ask }) {
    const r = await ask();
    const c = r.result?.contents;
    if (c?.value) c.value = c.value.replace(/(\n+---)?\n+\[[^\]\n]+ on pkg\.go\.dev\]\([^)\n]*\)\s*$/, "");
    return r;
  },
};
