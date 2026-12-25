// What clangd says, in the words of whoever writes the program: its complaints, and what it knows about a name.
import { plainly } from "../../cpp.ts";

/* ── Complaints ──────────────────────────────────────────────────────────── */

/** Clang misses a `;` at the word that comes next, often on another line. To the reader it is missing where the line before ends. */
export function unended(d: any, text: string) {
  const { line, character } = d.range.start;
  const all = text.split("\n");
  if (!/^Expected ';'/.test(d.message) || all[line]?.slice(0, character).trim()) return;
  const ends = (l: string) => l.replace(/\s*(\/\/[^"]*)?$/, "").length;
  const i = all.slice(0, line).findLastIndex(ends);
  if (i < 0) return;
  const end = { line: i, character: ends(all[i]) };
  return { start: end, end };
}
/** With types as one writes them. Of a type and what it stands for, both only where both say something. */
export const wording = (message: string) =>
  plainly(message)
    .replace(/ \(fix(es)? available\)$/, "")
    .replace(/'([^']+)' \(aka '([^']+)'\)/g, (all, name, real) =>
      // `value_type` is a name from inside a class, which nobody sees who only uses it.
      name === real || real.endsWith("::" + name) || /\b(\w+_type|_\w+)$/.test(name)
        ? `'${real}'`
        : all.length < 60
          ? all
          : `'${name.length < real.length ? name : real}'`,
    );
const library = (n: any) => /\/c(\+\+|%2B%2B)\//i.test(n?.location.uri);
/**
 * A template of the library that cannot be made is reported where it is used. What follows from that inside the library is
 * put on the #include, which is not to blame, and the way there fills a screen: both are left out. Of the functions that
 * did not fit, those of the library say why, each reason once; that `<<` knows forty other types is no news.
 */
export function complaint(d: any, all: any[], text: string) {
  const notes: any[] = d.relatedInformation ?? [];
  if (/^In included file: /.test(d.message) && library(notes[0]) && all.some((o) => /^In template: /.test(o.message)))
    return;
  const reasons = new Set<string>();
  const near = notes.find((n) => /^Did you mean '/.test(n.message))?.message.replace("D", "; d") ?? "";
  return {
    ...d,
    said: d.said ?? d.message,
    at: unended(d, text),
    message: wording(d.message).replace(
      /( with type .+)?; ISO C99 and later do not support implicit function declarations$/,
      near,
    ),
    relatedInformation: notes
      .map((n) => ({ ...n, message: wording(n.message) }))
      .filter((n) => {
        const far = library(n);
        if (/^(In instantiation|Candidate template ignored)/.test(n.message))
          return !far && n.location.range.start.line !== d.range.start.line;
        if (!far) return !near || !/^Did you mean '/.test(n.message);
        if (/^Explicit constructor is not/.test(n.message) || /\/pstl\//.test(n.location.uri)) return false;
        if (/^Candidate/.test(n.message) && /^Invalid operands/.test(d.message)) return false;
        const reason = n.message.replace(/^Candidate [^:]*|\bconst\b|[&\s]/g, "");
        return reasons.has(reason) ? false : reasons.add(reason);
      }),
    // An include you have not used yet is not worth a warning; it only fades.
    ...(d.code === "unused-includes" ? { severity: 4, tags: [1] } : {}),
  };
}

/* ── What a name is ──────────────────────────────────────────────────────── */

const name = (s: string) => "`" + s.replace(/\\(?=\W|_)/g, "") + "`";
/** Comments written for Doxygen, as people would write them. */
const plainDoc = (s: string) =>
  s
    .replace(/^\s*@(ingroup|headerfile|since|brief\s*$|[{}]).*\n?/gm, "")
    .replace(/@(brief|details|note|remarks?)\s+/g, "")
    .replace(/^\s*@t?param(?:\[\w+\])?\s+(\S+)\s*/gm, (_, p) => `\n- ${name(p)} `)
    .replace(/^\s*@returns?\s+/gm, "\nReturns ")
    .replace(/[@\\][cp]\s+(\S+)/g, (_, p) => name(p))
    .replace(/\\?<a [^>]*>([\s\S]*?)\\?<\/a>/g, "$1")
    .replace(/%(?=\w)/g, "")
    .replace(/^ {1,3}/gm, "")
    .trim();
/** Iterators of a map or a list are named after how the library builds them. */
const step = /^(?:std::)?(?:__detail::)?_(?:Rb_tree|List|Fwd_list|Node)_(const_)?iterator<(.+?)(?:, (?:true|false))*>$/;
const typed = (real: string) => {
  const [, still, of] = step.exec(real) ?? [];
  return of ? `An iterator to \`${still ? "const " : ""}${of}\`` : `Type \`${real}\``;
};
/** What the declaration does not say: the type of `auto`, and what stands behind a name for a type. */
function behind(v: string, code: string) {
  const auto = /\bauto\b/.test(code);
  const [, type, aka] = /^Type: `(.+?)(?: \(aka (.+)\))?`$/m.exec(v) ?? [];
  if (!type) {
    const back = auto && /^→ `(.+)`$/m.exec(v)?.[1];
    return back ? `Returns \`${plainly(back)}\`` : "";
  }
  const real = plainly(aka ?? type);
  return auto || (real !== plainly(type) && !/\b_/.test(real)) ? typed(real) : "";
}
/** clangd's hover, arranged like the synopsis of a manual page: what to include, the declaration, then the words. */
export function cHover(r: any) {
  const v: string = r?.contents?.value || "";
  const block = (code: string, ...more: string[]) => ({
    ...r,
    contents: { kind: "markdown", value: ["```cpp\n" + code + "\n```", ...more].filter(Boolean).join("\n\n") },
  });
  const code = /\n?```cpp\n([\s\S]*?)\n```\s*$/.exec(v);
  // The parts of a pair in `auto [k, v]` come without a declaration.
  const part = /^### variable `(\w+)`\s+---\s+Type: `(?:.+ \(aka (.+)\)|(.+))`\s*$/.exec(v);
  if (part) return block(`${plainly(part[2] ?? part[3])} ${part[1]}`);
  if (!code) return r;
  // On the word `auto` itself.
  const alias = /^.+?\s+\/\/ aka: ([\s\S]+)$/.exec(code[1])?.[1];
  if (alias && /^### .*`(auto|decltype)/.test(v)) {
    const real = plainly(alias.replace(/\n\s*\/\/ ?/g, " "));
    return step.test(real) ? { ...r, contents: { kind: "markdown", value: typed(real) } } : block(real);
  }
  const from = /^provided by `(.+)`$/m.exec(v)?.[1];
  const text = v
    .slice(0, code.index)
    .replace(/^### .*\n/, "")
    .replace(/^provided by .*\n/m, "")
    .replace(/^→ .*\n/m, "")
    .replace(/^Parameters:\n\n(?:- .*\n)+/m, "")
    .replace(/^---$/gm, "")
    .replace(/^Type: .*$/m, "");
  const facts = [...text.matchAll(/^(?:Value = .+|Size: .+|Offset: .+)$/gm)].map((m) => m[0].trim());
  return block(
    (from && !/^#define/.test(code[1]) ? `#include ${from}\n` : "") + plainly(code[1]),
    [behind(v, code[1]), ...facts].filter(Boolean).join(" · "),
    plainDoc(text.replace(/^(?:Value = |Size: |Offset: ).*$/gm, "")),
  );
}
