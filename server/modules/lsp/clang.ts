// What clangd says, in the words of whoever writes the program: its complaints, and what it knows about a name.
import { plainly } from "../../cpp.ts";
import { libraryWith, proper } from "../../headers.ts";
import { homeOf } from "./classics.ts";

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
    at: d.at ?? unended(d, text),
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

const name = (s: string) => "`" + s.replace(/\\(?=\W|_)/g, "").replace(/^_{1,2}(?=[A-Za-z])/, "") + "`";
/** Notes from one author of a library to another. */
const internal =
  /^\s*(?:\\?\* (?:CONSTRUCTOR|DESTRUCTOR|METHOD|KEYWORDS):.*|(?:Example|Output): [@\\]+\w+ \S+|[@\\]+(?:ingroup|(?:verb)?include|headerfile|since|relates|sa|see|internal|(?:end)?rst|brief\s*$|[{}]).*|\\?\[[a-z\d.]+\\?\].*|\\?_GLIBCXX_RESOLVE.*|DR \d+\..*)\n?/gm;
/** Comments written for Doxygen or for the authors of a library, as people would write them. `code`: what they are about. */
export function plainDoc(s: string, code = "") {
  // GNU writes the names of what a function takes in capitals.
  const takes = new Map([...code.matchAll(/(\w+)\s*(?=[,)=[])/g)].map((m) => [m[1].replace(/^_+/, "").toUpperCase(), m[1].replace(/^_+/, "")])); // prettier-ignore
  const said = s
    .replace(internal, "")
    // SQLite's comments, with marks for its own tests.
    .replace(/^\\?\*{1,2}(?: |$)/gm, "")
    .replace(/^CAPI3REF: (.*\S)\s*$/m, "$1.")
    .replace(/(^|\s)\^\(?(?=\w)/gm, "$1")
    .replace(/\\{2}(?=[a-z]+\b)/g, "@")
    .replace(/@b\s+(\S+)/g, "**$1**")
    .replace(/@warning\s+/g, "Careful: ")
    .replace(/^\s*@code\S*\s*$/gm, "```cpp")
    .replace(/^\s*@endcode\s*$/gm, "```")
    .replace(
      /This function is a (?:possible )?cancellation point and\s+therefore\s+not\s+marked\s+with\s+(?:\\?_)*THROW\./g,
      "",
    ) // prettier-ignore
    .replace(/@(brief|details|note|remarks?)\s+/g, "")
    .replace(/^\s*@t?param(?:\[[\w,]+\])?\s+(\S+)\s*/gm, (_, p) => `\n- ${name(p)} `)
    .replace(/^\s*@returns?\s+Nothing\.?\s*$/gim, "")
    .replace(/^\s*@returns?\s+([A-Z](?=[a-z]*[ /]))?/gm, (_, a = "") => `\nReturns ${a.toLowerCase()}`)
    .replace(/^\s*@throws?\s+(\S+)\s+(If )?/gm, (_, e, i) => `\nThrows ${name(e)} ${i ? "if " : ""}`)
    .replace(/[@\\][acpe]\s+(\S+?)(?=[.,;:]?(?:\s|$))/g, (_, p) => name(p))
    .replace(/\\?<a [^>]*>([\s\S]*?)\\?<\/a>/g, "$1")
    .replace(/(?:\\`){2}(.+?)(?:\\`){2}/g, (_, x) => name(x))
    .replace(/%(?=\w)/g, "")
    .replace(/(?<![\w\\])(?:\\?_){1,2}(?=[A-Za-z])/g, "")
    .replace(/^(?:\\?\*)+(\w[\w ]*)(?:\\?\*)+::?\s*$/gm, "$1:")
    .replace(/(\\\*)?\b([A-Z][A-Z\d]*(?:[-_][A-Z]+)*)\b/g, (all, star, word) => {
      const own = /^[AI]$/.test(word) ? undefined : takes.get(word.replaceAll("-", "_"));
      return own ? `\`${star ? "*" : ""}${own}\`` : all;
    })
    .replace(/^ {1,3}/gm, "")
    .replace(/\s*\n\s*\n(?=- )/g, "\n")
    .replace(/^(?!- )(.*\S)\s*\n(?=- )/gm, "$1\n\n")
    .trim();
  // Comments are broken into lines, and stay so in some helps. A full line goes on in the next, and so does a sentence.
  const whole = said
    .split(/(^```[^]*?^```$)/m)
    .map((x, i) =>
      i % 2
        ? x
        : x.replace(/(?<=^(?![ |]).{45,}\S)[ \t]*\n(?=[^\s|#*`-]|`(?!`)|\*\*)|(?<=[\w,])[ \t]*\n(?=[a-z])/gm, " "),
    )
    .join("");
  // The rest is on the library's own page.
  const end = whole.length > 1600 ? whole.lastIndexOf("\n\n", 1400) : -1;
  return end > 0 ? whole.slice(0, end) + "\n\n…" : whole;
}
/** Types that a container names after what is in it: `value_type` in a vector<int>. */
function within(code: string) {
  const args = /^\/\/ In (?:std::)?(vector|deque|list|forward_list|array|set|multiset|unordered_set|map|multimap|unordered_map|queue|stack|priority_queue|optional)<(.+)>$/m.exec(code); // prettier-ignore
  if (!args) return code;
  const parts = [""];
  let depth = 0;
  for (const x of args[2]) {
    if (x === "," && !depth) parts.push("");
    else parts[parts.length - 1] += x;
    depth += x === "<" ? 1 : x === ">" ? -1 : 0;
  }
  const [first, second] = parts.map((x) => x.trim());
  const pair = /map$/.test(args[1]);
  const value = pair ? `std::pair<const ${first}, ${second}>` : first;
  const [head, ...rest] = code.split("\n").reverse();
  const real = (l: string) =>
    l
      .replace(/\bconst_reference\b/g, `const ${value} &`)
      .replace(/\breference\b/g, `${value} &`)
      .replace(/\bvalue_type\b/g, value)
      .replace(/\bkey_type\b/g, first)
      .replace(/\bmapped_type\b/g, second ?? "mapped_type")
      .replace(/\bsize_type\b/g, "size_t")
      .replace(/& (?=\w+[,)])/g, "&")
      .replace(/const const /g, "const ");
  return [...rest.reverse().map((l) => (/^\/\/|^#/.test(l) ? l : real(l))), real(head)].join("\n");
}
/** Types of the C library by the names under which one writes them, and of functions that are given to functions, how they look. */
export const natural = (s: string) =>
  s
    .replace(/\b__(?:gnuc|builtin)_va_list\b/g, "va_list")
    .replace(/\bstruct __va_list_tag \*(\w?)/g, (_, more) => (more ? "va_list " + more : "va_list"))
    .replace(/\bstruct __jmp_buf_tag (?:\*(?!\w)|(\w+)\[1\])/g, (_, name) => (name ? "jmp_buf " + name : "jmp_buf"))
    .replace(
      /\b_Complex (float|(?:long )?double)\b|\b(float|(?:long )?double) _Complex\b/g,
      (_, a, b) => `${a ?? b} complex`,
    )
    .replace(/\b__FILE\b/g, "FILE")
    .replace(/\b__compar_fn_t (?:__)?(\w+)/g, "int (*$1)(const void *, const void *)")
    .replace(/\b__compar_d_fn_t (?:__)?(\w+)/g, "int (*$1)(const void *, const void *, void *)")
    .replace(/\b__sighandler_t (?:__)?(\w+)/g, "void (*$1)(int)");
/** The declaration of something of a library, as one would write it oneself: without what only compilers and authors read. */
export function declared(code: string, own: string) {
  if (/^#define/m.test(code)) {
    // What it stands for, when that can be read at a glance.
    const [first, ...rest] = code
      .replace(/\n\n\/\/ Expands to\n([\s\S]*)$/, (x, to) =>
        x.split("\n").length > 6 || code.startsWith(`#define ${own} ${to}\n`) ? "" : x,
      )
      .split("\n");
    return rest.length > 6 ? first.replace(/\s*\\$/, "") : [first, ...rest].join("\n");
  }
  let s = natural(within(code))
    .replace(/\bsize_type\b/g, "size_t")
    .replace(/^(public|protected|private): */gm, "")
    .replace(/\b(?:extern|inline|constexpr|__extension__|__inline|(?:__)?restrict(?:__)?) */g, "")
    .replace(/\s*\b_(?:Nonnull|Nullable|Null_unspecified)\b */g, "")
    .replace(/\[\[\w+\]\] */g, "")
    .replace(/^\s*template <>\s*/gm, "")
    .replace(/__detail::__unique_ptr_t</g, "std::unique_ptr<")
    // What a call was given stands in the call.
    .replace(/ ?<< ?[^()]*>>\s*(?=\()/g, "")
    .replace(/, <[^<>]*>>(?=\()/g, ">")
    .replace(/^(\s*(?:class|struct) .+?) : (?:public|protected|private)? ?(?:std::)?_\w[\s\S]*?(?=\n?\{|$)/m, "$1")
    .replace(/\s*\{\s*\}\s*$/, "");
  if (!/\btypedef\b/.test(s)) s = s.replace(/\b_{1,2}[A-Za-z]\w*/g, (x) => (x === own || /^_*[A-Z\d_]+$/.test(x) ? x : x.replace(/^_+/, ""))); // prettier-ignore
  s = s.replace(/([*&]) +(?=\w)/g, "$1");
  // On one line, where it fits on one.
  const lines = s.split("\n");
  const at = lines.findIndex((l) => l && !/^(#|\/\/)/.test(l));
  const one = lines
    .slice(at)
    .map((l) => l.trim())
    .join(" ")
    .replace(/\( /g, "(");
  return at >= 0 && one.length <= 90 && !/[{;]/.test(one)
    ? [...lines.slice(0, at), one].join("\n")
    : aligned(lines, at);
}
/** What goes on in the next line stands below what it belongs to, also when the line before has become shorter. */
function aligned(lines: string[], at: number) {
  const open = (lines[at] ?? "").indexOf("(") + 1;
  if (!open || open === lines[at].length) return lines.join("\n");
  return lines.map((l, i) => (i > at ? " ".repeat(open) + l.trim() : l)).join("\n");
}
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
  const own = /^### .*?`(?:.*::)?(\w+)`/.exec(v)?.[1] ?? "";
  const known = libraryWith(own);
  const said = /^provided by `(.+)`$/m.exec(v)?.[1] ?? (known && `<${known}>`);
  const home = said && /^<(sys\/)?\w+\.h>$/.test(said) && homeOf(own, /^struct\b/m.test(code[1]));
  const from = home ? `<${home}>` : said;
  const text = v
    .slice(0, code.index)
    .replace(/^### .*\n/, "")
    .replace(/^provided by .*\n/m, "")
    .replace(/^→ .*\n/m, "")
    .replace(/^Parameters:\n\n(?:- .*\n)+/m, "")
    .replace(/^---$/gm, "")
    .replace(/^Type: .*$/m, "");
  // The value of a constant may be all that stands in its definition.
  const facts = [...text.matchAll(/^(?:Value = .+|Size: .+|Offset: .+)$/gm)]
    .map((m) => m[0].trim())
    .filter((f) => !code[1].startsWith(`#define ${own} ${/^Value = `(.+)`$/.exec(f)?.[1]}\n`));
  // A program's own code stands as it was written.
  const shown = plainly(code[1]);
  return block(
    (from ? `#include ${from.replace(/<(.+)>/, (_, h) => `<${proper(h)}>`)}\n` : "") +
      (from?.startsWith("<") ? declared(shown, own) : shown),
    [behind(v, code[1]), ...facts].filter(Boolean).join(" · "),
    plainDoc(text.replace(/^(?:Value = |Size: |Offset: ).*$/gm, ""), from ? code[1] : ""),
  );
}
