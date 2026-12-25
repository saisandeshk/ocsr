// Some books are written in a Markdown of their own. What only their own site understands is said here in words, and their
// references become links.
import { notebookAt, slug } from "../../../../shared/notebooks.ts";

export type Dialect = (text: string) => string;

/** "Vaswani.Shazeer.Parmar.ea.2017" → "Vaswani et al., 2017", "ho2020denoising" → "Ho, 2020" */
function cited(key: string) {
  const scholar = /^([a-z]+?)(\d{4})[a-z]*$/i.exec(key.trim());
  if (scholar) return `${scholar[1][0].toUpperCase()}${scholar[1].slice(1)}, ${scholar[2]}`;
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
/** Changes what is said in a text, and neither its programs nor its formulas. */
const words = (text: string, change: Dialect) =>
  text
    .split(/(^[ \t]*```[^]*?^[ \t]*```|`[^`\n]*`|\$\$[^]*?\$\$|\$[^$\n]*\$)/m)
    .map((t, i) => (i % 2 ? t : change(t)))
    .join("");
/** The second edition of "Dive into Deep Learning" is written with Quarto: only its citations are left to be said. */
export const quarto: Dialect = (text) =>
  words(text, (t) =>
    t
      // Two hyphens are a dash there, as in TeX.
      .replace(/(\w)--(?=\w)/g, "$1–")
      .replace(/\[(?:\\.|[^\][\\])*\]\{\.content-(?:visible|hidden)[^}]*\}/g, "")
      .replace(/\[([^\][\n]*@[\w.:-]+[^\][]*)\]/g, (all, inside: string) =>
        inside.split(";").every((p) => /(^|\s)-?@\w/.test(p))
          ? `(${inside
              .split(";")
              .map((p) => p.replace(/-?@([\w.:-]*\w)/, (_, key) => cited(key)).trim())
              .join("; ")})`
          : all,
      )
      .replace(
        /(^|[\s(])@([A-Za-z][\w.:-]*\d{4}\w*)/g,
        (_, before, key) => before + cited(key).replace(/, (\d+\w*)$/, " ($1)"),
      ),
  );
/** The chapters of fast.ai's book point to each other, and to its index. */
const fastbook: Dialect = (text) =>
  text
    .replace(/^\[\[[\w-]+\]\]\s*$/gm, "")
    .replace(/<<(\w+)>>/g, (_, k: string) => `“${k.replace(/^chapter_/, "").replaceAll("_", " ")}”`);

/** How the texts of a notebook are to be read, by where it is from: its address on the web, or its ref. */
export async function dialectOf(from: string): Promise<Dialect | undefined> {
  const at = notebookAt(from.replace(/^web\//, "https://"));
  if (/^d2l-ai\//.test(at?.by ?? "")) return d2l(at!.ref, (await import("./d2l.json")).default as any);
  if (at?.by === "smolix/d2l-neu") return quarto;
  if (at?.by === "fastai/fastbook") return fastbook;
}
