// A module that is not here, said in the editor as Run says it: whether the desk can get it, or which one was meant.
import { dirname, relative } from "node:path";
import { pathToFileURL } from "node:url";
import type { Place } from "../servers.ts";
import { change, closest, type Fix } from "../slips.ts";
import { modules } from "./index.ts";
import type { Names } from "./names.ts";

const list = (names: string[]) => new Intl.ListFormat("en-GB").format(names);
/** Whether a line stands under `try:`, where a program says itself what to do without a module. */
function tried(lines: string[], n: number) {
  let deep = /^\s*/.exec(lines[n] ?? "")![0].length;
  for (let i = n - 1; i >= 0 && deep; i--) {
    const l = lines[i];
    const at = /^\s*/.exec(l)![0].length;
    if (!l.trim() || at >= deep) continue;
    if (/^\s*try\s*:/.test(l)) return true;
    deep = at;
  }
  return false;
}
/** The types of some packages are kept apart from them, and may be older: what the package itself has is there. And some make their
 *  names only when they are loaded, as pyarrow.compute does. `runs` is asked for those, and until it answers nothing is said. */
function there(d: any, lines: string[], names: Names, runs: (module: string, name: string) => boolean) {
  const has = (module: string, name: string) =>
    !!names.kind(module, name) || (names.has(module) && !names.shadowed(module) && runs(module, name));
  const [, name, module] = /^"(\w+)" is not a known attribute of module "([\w.]+)"/.exec(d.message) ?? [];
  if (name) return has(module, name);
  const [, one] = /^"(\w+)" is unknown import symbol/.exec(d.message) ?? [];
  if (!one) return false;
  const from = lines.slice(0, d.range.start.line + 1).findLast((l) => /^\s*from\s+[\w.]+\s+import\b/.test(l));
  return has(/from\s+([\w.]+)/.exec(from ?? "")?.[1] ?? "", one);
}
/** Mistakes only to those who write types: a text where one of three words is wanted, what scipy makes of its results, and what pandas
 *  has in a cell, which may be anything. */
const strict =
  /^Argument of type "(?:str|int|bool)" cannot be assigned to parameter "\w+" of type "(?:Literal\[[^\]]*\]|None)(?: \| (?:Literal\[[^\]]*\]|None))*"|^Cannot access attribute "\w+" for class "_Bunch"|\bScalarOrNA\b|^Argument of type "(?:\w+ \| )+Series\[Any\]"/;
export function absent(all: any[], text: string, path: string, place: Place) {
  const { names, library } = modules(place.memo.python || "python3");
  const runs = (module: string, name: string) => library.holds(module, name, place.again) ?? true;
  all = all.filter((d) => !strict.test(d.message));
  const lines = text.split("\n");
  const lost = (d: any): string | undefined =>
    d.code === "reportMissingImports" ? /^Import "([\w.]+)" could not be resolved/.exec(d.message)?.[1] : undefined;
  const root = (name: string) => name.split(".")[0];
  const comes = [...new Set(all.map((d) => root(lost(d) ?? "")))].filter((n) => n && !names.has(n) && place.offers(n));
  const install = (some: string[]): Fix => ({
    title: `Install ${list(some)}`,
    edits: [],
    command: { command: "ocsr.install", arguments: [pathToFileURL(path).href, some] },
    unsure: some.length > 1,
  });
  // What there is has to be read once. Until then it cannot be said what is missing: all of this comes again when it has been.
  if (!names.known) return all.filter((d) => !lost(d));
  return all.flatMap((d) => {
    const name = lost(d);
    if (!name) return there(d, lines, names, runs) ? [] : [d];
    const { start, end } = d.range;
    const say = (message: string, ...fixes: Fix[]) => ({
      ...d,
      said: d.message,
      message,
      severity: tried(lines, start.line) ? 2 : 1,
      fixes,
    });
    if (name.startsWith(".")) {
      const [, dots, what] = /^(\.+)(.*)$/.exec(name)!;
      const folder = dots.length > 1 ? `in ${"../".repeat(dots.length - 1)}` : "beside this file";
      return say(what ? `There is no ${what.replaceAll(".", "/")}.py ${folder}.` : `This file is in no package.`);
    }
    const top = root(name);
    if (names.has(top)) {
      const [above, last] = [name.slice(0, name.lastIndexOf(".")), name.slice(name.lastIndexOf(".") + 1)];
      const meant = closest(last, names.parts(above));
      return meant
        ? say(`${above} has no module ${last}. Did you mean ${meant}?`, change(start.line, end.character - last.length, end.character, meant, `Change to ${meant}`))
        : say(`${above} has no module ${last}.`);
    } // prettier-ignore
    const own = place.files().find((f) => f.endsWith(`/${top}.py`) || f.endsWith(`/${top}/__init__.py`));
    if (own) {
      const folder = relative(place.dir, dirname(own.replace(/\/__init__\.py$/, "")));
      return say(
        `${top} is in ${folder || "the workspace's own folder"}, and from this file Python does not look there.`,
      );
    }
    if (comes.includes(top)) return say(`${top} is not installed here.`, install([top]), ...(comes.length > 1 ? [install(comes)] : [])); // prettier-ignore
    const meant = closest(top, names.roots());
    if (meant) return say(`${top} is not installed here. Did you mean ${meant}?`, change(start.line, start.character, start.character + top.length, meant, `Change to ${meant}`)); // prettier-ignore
    return say(`${top} is not installed here, and the desk knows no package of that name.`, {
      title: `Write the command that installs ${top}`,
      edits: [],
      command: { command: "ocsr.write", arguments: [place.byHand(top, path)] },
      unsure: true,
    });
  });
}
