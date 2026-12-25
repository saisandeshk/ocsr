// A package that a file names and that is not here: said the same way in every language, as Run says it, with the way to get it.
import { pathToFileURL } from "node:url";
import { byHand, offered, type Kind } from "../../packages.ts";
import { change, closest, type Fix, type Range } from "./slips.ts";

const list = (names: string[]) => new Intl.ListFormat("en-GB").format(names);
/** `lacks`: what the file names, and where. `near`: names that may have been meant instead. */
export function absent(
  kind: Kind,
  lacks: { name: string; range: Range }[],
  path: string,
  top: string,
  near: string[] = [],
) {
  const all = [...new Set(lacks.map((l) => l.name))].filter((n) => offered(kind, n, path, top));
  const install = (names: string[]): Fix => ({
    title: `Install ${list(names)}`,
    edits: [],
    command: { command: "ocsr.install", arguments: [pathToFileURL(path).href, names] },
    unsure: names.length > 1,
  });
  return lacks.map(({ name, range }) => {
    const comes = all.includes(name);
    // Go fetches from anywhere, so that any name may be one.
    const meant = comes && kind !== "go" ? "" : closest(name, near);
    const { start, end } = range;
    const fixes: Fix[] = [];
    if (meant) fixes.push(change(start.line, start.character, end.character, meant, `Change to ${meant}`));
    if (comes) fixes.push(install([name]));
    if (comes && all.length > 1) fixes.push(install(all));
    if (!comes && kind === "node")
      fixes.push({
        title: `Write the command that installs ${name}`,
        edits: [],
        command: { command: "ocsr.write", arguments: [byHand(name, path, top)] },
        unsure: true,
      });
    return {
      range,
      severity: 1,
      message: meant
        ? `${name} is not installed here. Did you mean ${meant}?`
        : comes
          ? `${name} is not installed here.`
          : `${name} is not installed here, and the desk knows no package of that name.`,
      fixes,
    };
  });
}
