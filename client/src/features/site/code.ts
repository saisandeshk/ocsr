// A block of code from a page becomes a file: which language it is, what to call it, and the code without its prompts.
import type { CodeHints } from "../../../../shared/helper";
import { langOf } from "../../../../shared/syntax.ts";
import { titleOf } from "./address.ts";

const ends: Record<string, string> = {
  c: "c",
  cpp: "cpp",
  python: "py",
  rust: "rs",
  zig: "zig",
  go: "go",
  javascript: "js",
  typescript: "ts",
  tsx: "tsx",
  jsx: "jsx",
  java: "java",
  bash: "sh",
  sql: "sql",
  markdown: "md",
  asm: "s",
  json: "json",
  yaml: "yaml",
  toml: "toml",
  html: "html",
  css: "css",
  text: "txt",
};
const names: Record<string, string> = {
  "c++": "cpp",
  cc: "cpp",
  cxx: "cpp",
  h: "c",
  py: "python",
  python3: "python",
  pycon: "python",
  ipython3: "python",
  pytb: "python",
  rs: "rust",
  golang: "go",
  js: "javascript",
  node: "javascript",
  ts: "typescript",
  sh: "bash",
  shell: "bash",
  console: "bash",
  zsh: "bash",
  shellsession: "bash",
  terminal: "bash",
  "shell-session": "bash",
  psql: "sql",
  postgresql: "sql",
  pgsql: "sql",
  plpgsql: "sql",
  mysql: "sql",
  md: "markdown",
  nasm: "asm",
  gas: "asm",
  assembly: "asm",
  x86asm: "asm",
  armasm: "asm",
  yml: "yaml",
  plaintext: "text",
  plain: "text",
  txt: "text",
};
const known = (w: string) => {
  const n = names[w] || w;
  return n in ends ? n : "";
};

/** The language a page names in its markup: "language-py", "highlight-source-c++", "brush: java", or a bare "rust". */
function named(classes: string) {
  const c = classes.toLowerCase();
  for (const m of c.matchAll(
    /(?:language|lang|brush|highlight-source|highlight|sourcecode|src)[-:\s]+([a-z0-9+#-]+)/g,
  )) {
    const l = known(m[1]);
    if (l && l !== "text") return l;
  }
  for (const w of c.split(/[^a-z0-9+#-]+/))
    if (w.length > 1) {
      const l = known(w);
      if (l && l !== "text") return l;
    }
  return "";
}
const signs: [string, RegExp][] = [
  ["bash", /^#!.*\b(ba|z)?sh\b|^\s*\$ \S/m],
  [
    "python",
    /^#!.*python|^(>>>|In \[\d+\]:) |^\s*(def \w+\(.*\).*:|class \w+.*:|from [\w.]+ import |import \w+( as \w+)?$|if __name__ ==|elif .*:|print\(.*\)$)/m,
  ],
  [
    "cpp",
    /#include <(iostream|vector|string|map|memory|algorithm|unordered_map|utility|functional|thread|mutex|atomic|cstd\w+)>|\bstd::|\btemplate\s*<|\bcout\s*<</,
  ],
  [
    "c",
    /^\s*#\s*(include|define|ifdef|ifndef|pragma)\b|\b(int|void|char|size_t|struct \w+)\s*\*?\s*\w+\([^;{]*\)\s*\{|\bprintf\(|\bmalloc\(/m,
  ],
  ["rust", /\bfn \w+(<.*>)?\(|\blet mut \b|\bimpl(<.*>)? \w+|\bprintln!\(|\buse (std|crate)::/],
  ["zig", /@import\("std"\)|\bpub fn \w+\(.*\) !?\w+ \{|\bcomptime\b/],
  ["go", /^package \w+$|\bfunc (\(\w+ \*?\w+\) )?\w+\(.*\).*\{|\bfmt\.Print| := /m],
  ["java", /\bpublic (static )?(final )?(class|interface|void|enum)\b|\bSystem\.out\.print|^import java\./m],
  [
    "sql",
    /^\s*(select\b[\s\S]+\bfrom|insert into|create (table|index|view|or replace)|update \w+ set|delete from|alter table|with \w+ as \(|explain\b)/im,
  ],
  ["typescript", /\b(interface|type) \w+ (=|\{)|: (string|number|boolean)\b(\[\])?[,;)=]/],
  ["javascript", /\b(const|let|var) \w+ = |\bfunction\s*\w*\(|=> \{|\bconsole\.log\(|\brequire\(["']/],
  [
    "asm",
    /^\s*\.(globl|text|section|data)\b|^\s*(mov[lqbw]?|push[q]?|lea[q]?|xor[lq]?|call|ret|jmp|addi?|sw|lw)\s+[%$\w(-]/m,
  ],
  ["html", /^\s*<(!doctype|html|div|head|body)\b/i],
  ["json", /^\s*[{[]\s*("[^"]+"\s*:|\{|\[|"|\d)[\s\S]*[}\]]\s*$/],
  ["bash", /^\s*(sudo|apt(-get)?|pip3?|npm|npx|cd|ls|curl|git|docker|cargo|make|gcc|echo|export|mkdir) \S/m],
];
export function guessLang(text: string, h: CodeHints) {
  const file = fileIn(text, h);
  const byName = file ? langOf(file) : "";
  const l = byName && byName !== "text" ? byName : named(h.names);
  if (l === "c" && signs[2][1].test(text)) return "cpp";
  if (l) return l === "typescript" && /<\/?[A-Z]\w*[\s/>]/.test(text) && /return \(?\s*</.test(text) ? "tsx" : l;
  return signs.find(([, r]) => r.test(text))?.[0] ?? "text";
}
/** A file name written by the page itself: beside the code, in its first comment, or in the address of a file on GitHub. */
function fileIn(text: string, h: CodeHints) {
  const m =
    /(?:^|[\s/`"'(])([\w][\w.-]*\.(?:c|h|cc|cpp|hpp|cxx|py|rs|zig|go|m?js|jsx|tsx?|java|sh|sql|md|asm|s|json|ya?ml|toml|html|css))(?=$|[\s`"'):,])/i.exec(
      h.near,
    ) ||
    /(?:^|\s)([\w][\w.-]*\.(?:c|h|cc|cpp|hpp|py|rs|zig|go|js|jsx|tsx?|java|sh|sql|json|ya?ml|toml))(?=$|\s)/i.exec(
      h.names,
    ) ||
    /^(?:\s*(?:\/\*+|<!--)?\s*\n)?\s*(?:\/\*+|\*+|\/\/+|#+|--|;+|<!--)\s*([\w][\w.-]*\.(?:c|h|cc|cpp|hpp|py|rs|zig|go|m?js|jsx|tsx?|java|sh|sql|asm|s|html|css))(?=\s*(?:$|[\n:*]|--?|[–—]))/i.exec(
      text,
    );
  if (m) return m[1];
  const u = new URL(h.url);
  return /\/(blob|raw|src)\//.test(u.pathname) || /^raw\./.test(u.hostname)
    ? decodeURIComponent(u.pathname.split("/").pop()!)
    : "";
}
/** Takes off prompts. A session at a prompt keeps only what was typed, not what was answered. */
function plain(text: string, lang: string) {
  const lines = text.split("\n");
  // Python's own prompt, and the one of IPython that pandas and matplotlib show.
  if (/^(>>>|In \[\d+\]:) /m.test(text)) {
    const prompt = /^(>>>|\.\.\.|In \[\d+\]:|\s+\.\.\.:)( |$)/;
    return (
      lines
        .filter((l) => prompt.test(l))
        .map((l) => l.replace(prompt, ""))
        .join("\n") + "\n"
    );
  }
  if (lang === "bash" && lines.some((l) => /^\s*[$%] \S/.test(l))) {
    const out: string[] = [];
    let on = false;
    for (const l of lines) {
      const m = /^\s*[$%] (.*)$/.exec(l);
      if (m) out.push(m[1]);
      else if (on) out.push(l);
      on = m ? /\\$/.test(l) : on && /\\$/.test(l);
    }
    return out.join("\n") + "\n";
  }
  return text;
}
/** `taken` are the files that exist already; a new one never replaces them. */
export function toFile(text: string, h: CodeHints, taken: Set<string>) {
  const lang = guessLang(text, h);
  const code = plain(text.replace(/\r\n?/g, "\n"), lang);
  const own =
    fileIn(text, h) ||
    (lang === "java" ? /\bpublic (?:final |abstract )?(?:class|interface|enum|record) (\w+)/.exec(code)?.[1] : "");
  const stem =
    titleOf(h.url)
      .toLowerCase()
      .normalize("NFKD")
      .replace(/\.\w+$/, "")
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "")
      .split("-")
      .slice(0, 4)
      .join("-") || "from-page";
  const base = own ? (own.includes(".") ? own : `${own}.${ends[lang]}`) : `${stem}.${ends[lang] || "txt"}`;
  let name = base;
  for (let n = 2; taken.has(name); n++) name = base.replace(/(\.[^.]+)$/, `-${n}$1`);
  return { name, lang, text: code };
}
