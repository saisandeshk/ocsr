// Some books are written in a Markdown of their own. What only their own site understands is said here in words, and their
// references become links.
import { notebookAt, slug } from "../../../../shared/notebooks.ts";

export type Dialect = (text: string) => string;

/** "Vaswani.Shazeer.Parmar.ea.2017" → "Vaswani et al., 2017" */
function cited(key: string) {
  const [who, ...rest] = key.trim().split(".");
  const year = /^\d{4}/.test(rest.at(-1) ?? "") ? rest.pop()! : "";
  if (!year) return key.trim().replace(/([a-z])([A-Z])/g, "$1 $2");
  const more = rest.length > 1 || rest.includes("ea") ? " et al." : rest.length ? ` and ${rest[0]}` : "";
  return `${who}${more}, ${year}`;
}
/** "Dive into Deep Learning". `labels`: which notebook has which, with the title a section has. */
export function d2l(ref: string, labels: Record<string, Record<string, string>>): Dialect {
  const [, base, here] = /^(.*\/blob\/[^/]+\/)(.*)\.ipynb$/.exec(ref) ?? ["", "", ""];
  const where = new Map(
    Object.entries(labels).flatMap(([path, all]) => Object.entries(all).map(([k, t]) => [k, { path, t }])),
  );
  const link = (key: string) => {
    const at = where.get(key);
    const [, kind, name] = /^(fig|img|tab|table|subsec|sec|chap)_(.*)$/.exec(key) ?? ["", "", key];
    const said =
      at?.t ||
      (kind === "fig" || kind === "img"
        ? "the figure"
        : kind.startsWith("tab")
          ? "the table"
          : name.replace(/[-_]+/g, " "));
    if (!at || (at.path === here && !at.t)) return said;
    const to = at.path === here ? "" : `https://${base.replace(/^web\//, "")}${at.path}.ipynb`;
    return `[${said}](${to}${at.t ? "#" + slug(at.t) : ""})`;
  };
  return (text) =>
    text
      .replace(/^[ \t]*:(?:label|eqlabel|width|height):`[^`]*`[ \t]*$/gm, "")
      .replace(/[ \t]*:(?:label|eqlabel|width|height):`[^`]*`/g, "")
      .replace(/^:(?:begin|end)_tab:.*$/gm, "")
      .replace(/:(cite|citet|citep):`([^`]+)`/g, (_, kind, keys: string) => {
        const all = keys.split(",").map(cited);
        return kind === "citet"
          ? all.map((c) => c.replace(/, (\d+\w*)$/, " ($1)")).join(" and ")
          : `(${all.join("; ")})`;
      })
      .replace(/:eqref:`[^`]*`/g, "the equation above")
      .replace(/:(?:num)?ref:`([^`]+)`/g, (_, key: string) => link(key))
      // What the slides show stands between [** and **], or (** and **). In the book it is text like any other.
      .replace(/[[(](?:\*\*|~~)|(?:\*\*|~~)[\])]/g, "");
}
/** The chapters of fast.ai's book point to each other, and to its index. */
const fastbook: Dialect = (text) =>
  text
    .replace(/^\[\[[\w-]+\]\]\s*$/gm, "")
    .replace(/<<(\w+)>>/g, (_, k: string) => `“${k.replace(/^chapter_/, "").replaceAll("_", " ")}”`);

/** How the texts of a notebook are to be read, by where it is from: its address on the web, or its ref. */
export async function dialectOf(from: string): Promise<Dialect | undefined> {
  const at = notebookAt(from.replace(/^web\//, "https://"));
  if (/^d2l-ai\//.test(at?.by ?? "")) return d2l(at!.ref, (await import("./d2l.json")).default as any);
  if (/^fastai\/fastbook$/.test(at?.by ?? "")) return fastbook;
}
