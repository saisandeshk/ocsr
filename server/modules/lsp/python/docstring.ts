// Documentation as it stands in Python programs, as Markdown: numpy's sections with a line under them, Google's with a colon behind them,
// Sphinx's fields, and the markup that all three share. Formulas are marked, and the window sets them.
import { DISPLAY, MATH } from "../../../../shared/lsp.ts";

const indentOf = (l: string) => /^ */.exec(l)![0].length;
function dedent(lines: string[]) {
  const least = Math.min(...lines.filter((l) => l.trim()).map(indentOf));
  return Number.isFinite(least) ? lines.map((l) => l.slice(least)) : lines;
}
function trimmed(lines: string[]) {
  let [from, to] = [0, lines.length];
  while (from < to && !lines[from].trim()) from++;
  while (to > from && !lines[to - 1].trim()) to--;
  return lines.slice(from, to);
}
const under = /^([-=~^"'*+#])\1{2,}\s*$/;
const fence = (lines: string[], lang = "python") => "```" + lang + "\n" + trimmed(dedent(lines)).join("\n") + "\n```";
/** Items of one list stand together, everything else apart. */
const items = /^(-|\d+\.) /;
const together = (all: string[]) =>
  all.reduce((s, b, n) => s + (n ? (items.test(b) && items.test(all[n - 1]) ? "\n" : "\n\n") : "") + b, "");
const further = (all: string[], by: string) => (all.length ? (items.test(all[0]) ? "\n" : "\n\n") + together(all).replace(/^(?=.)/gm, by) : ""); // prettier-ignore
const formula = (tex: string) => "`" + DISPLAY + tex.replace(/`/g, "'").replace(/\s+/g, " ").trim() + "`";

/* ── Within a line ───────────────────────────────────────────────────────── */

const last = (name: string) =>
  name
    .replace(/^!/, "")
    .replace(/^~(?:.*\.)?/, "")
    .replace(/^\.(?:[a-z_]\w*\.)*(?=[A-Za-z_])/, "");
/** Where the names of links lead that stand somewhere in the text: `.. _Adam: https://…`. */
let targets = new Map<string, string>();
/** Everything between backticks waits aside, so that what is done to the words leaves it alone. */
export function inline(text: string) {
  const kept: string[] = [];
  const keep = (s: string) => `\0${kept.push(s) - 1}\0`;
  const code = (s: string) => keep("`" + s.replace(/`/g, "'") + "`");
  return (
    text
      .replace(/:math:`((?:[^`\\]|\\.)*)`/g, (_, tex) => code(MATH + tex.replace(/\s+/g, " ").trim()))
      .replace(/:(?:[\w-]+:)*([\w+-]+):`([^`]+)`/g, (_, role: string, what: string) => {
        const titled = /^(.*?)\s*<[^>]+>$/s.exec(what);
        if (role === "doc" && !titled) return what.replace(/^.*\//, "").replace(/[-_]/g, " ");
        if (/^(ref|doc|term|numref|sup|sub|abbr)$/.test(role))
          return (titled?.[1] ?? what).replace(/^~|^sphx_glr_(auto_examples_)?/, "").replace(/\s*\([^)]*\)$/, "");
        return code(titled?.[1] ?? last(what.replace(/\s+/g, " ")));
      })
      .replace(/``(.+?)``/gs, (_, s) => code(s.replace(/\s+/g, " ")))
      .replace(/`([^`<]+?)\s*<(https?:[^>\s]+)>`_{0,2}/g, (_, s, url) => keep(`[${s.replace(/\s+/g, " ")}](${url})`))
      .replace(/`([^`]+)`(_{0,2})/g, (_, s: string, link) => {
        const name = s.replace(/\s+/g, " ");
        const url = link && targets.get(name.toLowerCase());
        return url ? keep(`[${name}](${url})`) : link ? name : code(last(name));
      })
      // A word that Sphinx puts something in the place of: |@given|, |st.lists|. |x| is how large x is.
      .replace(/\|(@\w[\w.]*|\w+\.[\w.]+)\|/g, (_, s) => code(s))
      // What may be left out, as matplotlib writes it: *[fmt]*.
      .replace(/(?<![\w*])\*(\[[\w, ]+\])\*(?![\w*])/g, (_, s) => code(s))
      // Stars that belong to a name: *args, **kwargs.
      .replace(/(?<![\w*\\])(\*{1,2})(?=[A-Za-z_]\w*(?![\w*]))(?![^*\n]*\S\1(?!\w))/g, (s) => s.replace(/\*/g, "\\*"))
      .replace(/</g, "&lt;")
      .replace(/\0(\d+)\0/g, (_, i) => kept[Number(i)])
      .replace(/\0(\d+)\0/g, (_, i) => kept[Number(i)])
  );
}
/** Two colons at the end announce code to Sphinx, and one says it to people. */
const joined = (lines: string[]) =>
  inline(lines.map((l) => l.trim()).join(" ")).replace(/\s*::$/, (s) => (s[0] === " " ? "" : ":"));

/* ── Sections ────────────────────────────────────────────────────────────── */

const called: Record<string, string> = {
  args: "Parameters",
  arguments: "Parameters",
  params: "Parameters",
  parameters: "Parameters",
  "other parameters": "Other parameters",
  "keyword args": "Keyword parameters",
  "keyword arguments": "Keyword parameters",
  return: "Returns",
  returns: "Returns",
  yield: "Yields",
  yields: "Yields",
  raises: "Raises",
  warns: "Warns",
  attributes: "Attributes",
  variables: "Attributes",
  methods: "Methods",
  "see also": "See also",
  example: "Example",
  examples: "Examples",
  note: "Note",
  notes: "Notes",
  warning: "Warning",
  warnings: "Warning",
  shape: "Shape",
  shapes: "Shape",
  inputs: "Inputs",
  input: "Input",
  outputs: "Outputs",
  output: "Output",
  references: "References",
};
/** Those that hold one thing after the other, each with its name first. */
const lists = /^(Parameters|Other parameters|Keyword parameters|Returns|Yields|Raises|Warns|Attributes|Methods|See also|Inputs?|Outputs?)$/; // prettier-ignore

/** `name (type): what it is`, `name : type` with what it is below, `name: what it is`. */
function entries(lines: string[], section: string) {
  const out: string[] = [];
  lines = trimmed(dedent(lines));
  for (let i = 0; i < lines.length;) {
    const head = lines[i++];
    if (!head.trim()) continue;
    const rest: string[] = [];
    while (i < lines.length && (!lines[i].trim() || indentOf(lines[i]))) rest.push(lines[i++]);
    const more = trimmed(dedent(rest));
    const names = String.raw`\\?\*{0,2}[\w.]+(?:\s*[,/]\s*\\?\*{0,2}[\w.]+|\s*,\s*\.\.\.)*`;
    const google = new RegExp(`^\`{0,2}(${names})\`{0,2}\\s*\\((.*)\\)\\s*:(?:\\s+(.*)|$)`).exec(head);
    const numpy = !google && new RegExp(`^\`{0,2}(${names})\`{0,2}\\s+:\\s*(.*)$`).exec(head);
    const bare = !google && !numpy && new RegExp(`^\`{0,2}(${names})\`{0,2}\\s*:\\s+(.*)$`).exec(head);
    const alone = !google && !numpy && !bare && more.length && new RegExp(`^(${names}|[\\w.]+\\[.*\\])$`).exec(head);
    const m = google || numpy || bare || alone;
    const said = (google ? google[3] : bare ? bare[2] : section === "See also" && numpy ? numpy[2] : "") || "";
    const type = google ? google[2] : numpy && section !== "See also" ? numpy[2] : "";
    if (!m) {
      // What is given back has a kind and no name: "list of `.Line2D`", and below it what that is.
      const own = /^(Returns|Yields)$/.test(section) && more.length && head.length < 70 && !/[.:]$/.test(head);
      out.push(own ? `- *${inline(head).replace(/[`*]/g, "")}*: ${joined(more)}` : "- " + joined([head, ...more]));
      continue;
    }
    // What belongs to its first sentence, and then whatever else there is, one step in.
    const end = more.findIndex((l, n) => !l.trim() || /^\s*(>>>|\.\. |[-*] |\d+\. )/.test(l) || /^[-=]{3,}$/.test(more[n + 1] ?? "")); // prettier-ignore
    const first = joined([said, ...(end < 0 ? more : more.slice(0, end))].filter((l) => l.trim()));
    const below = end < 0 ? [] : blocks(more.slice(end));
    const name = m[1].replace(/\\/g, "").replace(/\s*([,/])\s*/g, "$1 ");
    const kind = type
      .replace(/``?/g, "")
      .replace(/:\w+:/g, "")
      .replace(/~(?:\w+\.)*(?=\w)/g, "")
      .trim();
    out.push(
      `- \`${name}\`` +
        (kind ? ` *${inline(kind).replace(/[`*]/g, "")}*` : "") +
        (first ? `: ${first}` : "") +
        further(below, "  "),
    );
  }
  return out.join("\n");
}
function section(title: string, lines: string[]): string[] {
  const name = called[title.toLowerCase()] ?? title;
  const body = trimmed(dedent(lines));
  if (!body.length) return [];
  // "Examples::" says that what follows is code, and "Example::" with words in it says so too early.
  return [`#### ${inline(name)}`, ...(lists.test(name) ? [entries(body, name)] : blocks(body))];
}

/* ── The whole ───────────────────────────────────────────────────────────── */

const left = /^(versionadded|versionchanged|currentmodule|module|automodule|autosummary|autoclass|autofunction|plot|image|figure|index|toctree|only|testsetup|testcleanup|jupyter-execute|minigallery|raw)$/; // prettier-ignore
const loud = /^(note|warning|caution|important|tip|hint|attention|danger|seealso|admonition|deprecated)$/;

const pair = /^([A-Za-z_]\w*(?: or [\w, ]+)?):\s+(\S.*)$/;
const pairs = (some: string[]) => some.length === 4 && some.every((l) => pair.test(l.trim()) && indentOf(l) === indentOf(some[0])) && !some.some((l) => /[.:]$/.test(l)); // prettier-ignore
/** A simple table of Sphinx's as one of Markdown's: its columns begin where the signs above them do. */
function table(lines: string[]): string | undefined {
  const rule = /^\s*=+(\s+=+)+\s*$/;
  const at = lines.flatMap((l, n) => (rule.test(l) ? [n] : []));
  if (at[0] !== 0 || at.length < 2) return;
  const starts = [...lines[0].matchAll(/=+/g)].map((m) => m.index);
  const cells = (l: string) =>
    starts.map((s, n) => inline(l.slice(s, starts[n + 1]).trim()).replace(/\|/g, "\\|") || " ");
  const row = (all: string[]) => `| ${all.join(" | ")} |`;
  const heads = at.length > 2 ? lines.slice(1, at[1]) : [];
  const rows = lines.slice(at.length > 2 ? at[1] + 1 : 1, at.at(-1)).filter((l) => l.trim() && !/^[-\s]+$/.test(l));
  if (rows.length > 80) return;
  const head = heads.length ? cells(heads.at(-1)!) : starts.map(() => " ");
  const all: string[][] = [];
  for (const l of rows) {
    const c = cells(l);
    // A row whose first cell is empty goes on with the one above.
    if (c[0] === " " && all.length) c.forEach((x, n) => x !== " " && (all.at(-1)![n] += " " + x));
    else all.push(c);
  }
  return [row(head), row(starts.map(() => "---")), ...all.map(row)].join("\n");
}
function blocks(lines: string[]): string[] {
  const out: string[] = [];
  let words: string[] = [];
  const flush = () => {
    if (!words.length) return;
    const all = joined(words);
    words = [];
    if (all.trim() && all !== ":") out.push(all);
  };
  let i = 0;
  /** The lines that belong to what stands at `at`: further in, with the empty ones between them. */
  const block = (at: number) => {
    const from = i;
    while (i < lines.length && (!lines[i].trim() || indentOf(lines[i]) > at)) i++;
    return trimmed(lines.slice(from, i));
  };
  while (i < lines.length) {
    const l = lines[i];
    const t = l.trim();
    const at = indentOf(l);
    if (!t) {
      flush();
      i++;
      continue;
    }
    // A title with a line above and one below.
    if (!at && under.test(l) && lines[i + 1]?.trim() && lines[i + 2]?.trim() === t) {
      flush();
      out.push(`#### ${inline(lines[i + 1].trim())}`);
      i += 3;
      continue;
    }
    // A section with a line under its name reaches to the next one.
    if (!at && under.test(lines[i + 1] ?? "") && !under.test(l) && t.length < 60) {
      flush();
      const from = (i += 2);
      while (i < lines.length && !(under.test(lines[i + 1] ?? "") && lines[i].trim() && !indentOf(lines[i]) && !under.test(lines[i]))) i++; // prettier-ignore
      out.push(...section(t, lines.slice(from, i)));
      continue;
    }
    const directive = /^\.\.\s+(?:[\w-]+:)*([\w-]+)::\s*(.*)$/.exec(t);
    if (directive) {
      flush();
      i++;
      const [, what, said] = directive;
      const own = block(at).filter((x, n, all) => !(/^\s*:[\w-]+:/.test(x) && all.slice(0, n).every((y) => /^\s*:[\w-]+:/.test(y)))); // prettier-ignore
      if (what === "math") out.push(formula([said, ...own].join(" ")));
      else if (loud.test(what)) {
        const title = { seealso: "See also", deprecated: "Deprecated", admonition: said }[what] ?? what[0].toUpperCase() + what.slice(1); // prettier-ignore
        const inner = blocks(dedent([...(what === "admonition" || what === "deprecated" ? [] : [said]), ...own]));
        if (inner.length)
          out.push(`**${title}** ${inner[0].startsWith("```") ? "\n\n" : ""}${inner[0]}`, ...inner.slice(1));
      } else if (/^(code|code-block|sourcecode|testcode|doctest|ipython|parsed-literal)$/.test(what))
        out.push(fence(own, /^(|python\d?|py|pycon|default)$/.test(said) ? "python" : said)); // prettier-ignore
      else if (!left.test(what)) out.push(...blocks(dedent(own)));
      continue;
    }
    if (/^\.\.(\s|$)/.test(t)) {
      flush();
      i++;
      const cited = /^\.\.\s+\[([^\]]+)\]\s*(.*)$/.exec(t);
      const own = block(at);
      if (cited) out.push(`- [${cited[1]}] ${joined([cited[2], ...own])}`);
      continue;
    }
    if (t.startsWith(">>>")) {
      flush();
      const from = i;
      while (i < lines.length && lines[i].trim()) i++;
      out.push(fence(lines.slice(from, i)));
      continue;
    }
    const field = /^:(param|parameter|arg|argument|key|keyword|returns?|raises?|type|rtype|var|ivar|cvar)\b([^:]*):\s*(.*)$/.exec(t); // prettier-ignore
    if (field) {
      flush();
      i++;
      const own = block(at);
      const what = field[1];
      if (/^(type|rtype)$/.test(what)) continue;
      const title = /^return/.test(what) ? "Returns" : /^raise/.test(what) ? "Raises" : /var$/.test(what) ? "Attributes" : "Parameters"; // prettier-ignore
      if (!out.includes(`#### ${title}`)) out.push(`#### ${title}`);
      const name = field[2].trim().split(/\s+/).pop();
      out.push(`- ${name ? `\`${name.replace(/\\/g, "")}\`: ` : ""}${joined([field[3], ...own])}`);
      continue;
    }
    // Google's sections. Any word will do as long as something stands below it, further in.
    const next = lines.slice(i + 1).find((x) => x.trim());
    const named = /^([A-Z][A-Za-z /-]{2,28}):{1,2}$/.exec(t);
    if (named && next && indentOf(next) > at && (called[named[1].toLowerCase()] || !words.length)) {
      flush();
      i++;
      const own = block(at);
      const code =
        t.endsWith("::") &&
        !own.some((x) => /^\s*(>>>|\.\. )/.test(x)) &&
        (/[=()]/.test(own.join("")) || own.some((x) => /\S\s{2,}# /.test(x)));
      if (code) out.push(`#### ${called[named[1].toLowerCase()] ?? named[1]}`, fence(own));
      else out.push(...section(named[1], own));
      continue;
    }
    // A table. One whose columns are drawn with lines stands as it is, in letters of one width.
    if (/^=+(\s+=+)+$/.test(t) || /^\+[-=+]+\+$/.test(t)) {
      flush();
      const from = i;
      while (i < lines.length && lines[i].trim()) i++;
      out.push(table(lines.slice(from, i)) ?? fence(lines.slice(from, i), "text"));
      continue;
    }
    // One thing below the other with a word on each: what matplotlib says of all the properties of a line.
    if ((!words.length || /:$/.test(words.at(-1)!)) && pairs(lines.slice(i, i + 4))) {
      flush();
      const from = i;
      while (i < lines.length && (pair.test(lines[i].trim()) || (lines[i].trim() && indentOf(lines[i]) > at))) i++;
      const all: string[][] = [];
      for (const x of lines.slice(from, i)) indentOf(x) > at ? all.at(-1)!.push(x) : all.push([x]);
      out.push(all.map(([x, ...more]) => {
        const [, name, is] = pair.exec(x.trim())!;
        return `- \`${name}\`: ${joined([is, ...more])}`;
      }).join("\n")); // prettier-ignore
      continue;
    }
    const item = /^([-*•]|\(?\d+[.)]|#\.)\s+(.*)$/.exec(t);
    if (item && !/^\*\S.*\*$/.test(t)) {
      flush();
      i++;
      const own = block(at);
      const end = own.findIndex((x) => !x.trim() || /^\s*([-*•]|\d+[.)])\s|^\s*(>>>|\.\. )/.test(x));
      const below = end < 0 ? [] : blocks(dedent(own.slice(end)));
      const mark = /\d/.test(item[1]) ? item[1].replace(/\D/g, "") + "." : "-";
      out.push(
        `${mark} ${joined([item[2], ...(end < 0 ? own : own.slice(0, end))])}` +
          further(below, mark === "-" ? "  " : "   "),
      );
      continue;
    }
    // Further in than the words before it: code, when they announce it with two colons.
    if (at && !words.length) {
      const from = i;
      while (i < lines.length && (!lines[i].trim() || indentOf(lines[i]))) i++;
      const own = trimmed(lines.slice(from, i));
      const code = /:$/.test(out.at(-1) ?? "") && lines.slice(0, from).findLast((x) => x.trim())?.trimEnd().endsWith("::"); // prettier-ignore
      out.push(...(code ? [fence(own)] : blocks(dedent(own))));
      continue;
    }
    words.push(l);
    i++;
  }
  flush();
  return out;
}

/** The form of OpenCV, which is made for programs in C++: a point before every line, and words like @param. */
function fromDoxygen(doc: string) {
  // One text for each way to call it. Those that only point to another say so.
  const all = doc.split(/\n(?=\w+\(.*\)(?: -> .*)?\n\.)/);
  const lines = (all.find((x) => !/@overload|This is an overloaded member function/.test(x)) ?? all[0])
    .split("\n")
    .slice(1)
    .map((l) => l.replace(/^\.(?: {1,3}|$)/, ""));
  const out: string[] = [];
  let within = "";
  for (const l of lines) {
    const [, tag, rest = ""] = /^\s*@(\w+)(?:\{[^}]*\})?\s?(.*)$/.exec(l) ?? [];
    if (within === "code") {
      if (tag === "endcode") within = "";
      else out.push("    " + l);
      continue;
    }
    if (!l.trim() || tag) within = "";
    const name = /^(?:\[\w+\]\s*)?(\S+)\s*(.*)$/.exec(rest);
    if (tag === "code") (out.push("", ".. code-block:: cpp", ""), (within = "code"));
    else if (tag === "param" && name) (out.push(`:param ${name[1]}: ${name[2]}`), (within = "more"));
    else if (tag === "return" || tag === "returns") (out.push(`:returns: ${rest}`), (within = "more"));
    else if (tag === "note" || tag === "warning") (out.push("", `.. ${tag}:: ${rest}`), (within = "more"));
    else if (tag === "sa" || tag === "see") (out.push("", `.. seealso:: ${rest}`), (within = "more"));
    else if (tag === "brief") out.push(rest);
    else if (tag && !/^(ref|cite|f)$/.test(tag))
      continue; // a place, a picture, a piece of another file
    else out.push(within === "more" ? "    " + l.trim() : l);
  }
  return out
    .join("\n")
    .replace(/\\f\$([\s\S]+?)\\f\$/g, (_, tex) => `:math:\`${tex.replace(/\s+/g, " ")}\``)
    .replace(/\\f\[([\s\S]+?)\\f\]/g, (_, tex) => `:math:\`${tex.replace(/\s+/g, " ")}\``)
    .replace(/@ref \w+ "([^"]+)"/g, "$1")
    .replace(/@(?:ref|cite) (\w+)/g, "$1")
    .replace(/(?<![\w`&])#(\w+)/g, "``$1``");
}
/** `name`: what it is about. Many begin with how it is called, which stands above already. */
export function markdown(doc: string, name = "") {
  if (/^\.\s+@\w/m.test(doc)) doc = fromDoxygen(doc);
  let lines = doc.replace(/\r/g, "").replace(/\t/g, "    ").split("\n").map((l) => l.trimEnd()); // prettier-ignore
  lines = trimmed(lines);
  if (name && new RegExp(`^(?:[\\w.]+\\.)?${name}\\(`).test(lines[0]?.trim() ?? "")) {
    const end = lines.findIndex((l) => !l.trim());
    const head = lines.slice(0, end < 0 ? lines.length : end).join(" ");
    if (/\)\s*(->.*)?$/.test(head)) lines = end < 0 ? [] : lines.slice(end);
  }
  targets = new Map(
    [...doc.matchAll(/^\s*\.\. _`?((?:[^:`\\]|\\.)+)`?:\s+(https?:\S+)/gm)].map((m) => [m[1].replace(/\\(.)/g, "$1").toLowerCase(), m[2]]),
  ); // prettier-ignore
  return together(blocks(lines.slice(0, 1200))).trim();
}

/** The first words of a translated text, and what it says of each parameter. */
export function parts(md: string) {
  const params = new Map<string, string>();
  for (const [, body] of md.matchAll(
    /^#### (?:Parameters|Keyword parameters|Other parameters|Inputs?)\n\n([\s\S]*?)(?=\n\n(?:#### |[^\s-])|$(?![\s\S]))/gm,
  ))
    // prettier-ignore
    for (const item of body.split(/\n+(?=- )/)) {
      const m = /^- `([^`]+)`(?: \*(.*?)\*(?=:|\n|$))?(?:: )?([\s\S]*)$/.exec(item);
      for (const name of m?.[1].split(/[,/]\s*/) ?? [])
        params.set(name.replace(/^\*+/, ""), m![3].replace(/^ {2}/gm, "").trim() || `*${m![2]}*`);
    }
  const first = md.split("\n\n")[0];
  return { first: /^(####|```|- )/.test(first) ? "" : first, params };
}

/** What is a formula in text that was translated by somebody else, who took it for code. */
export const marked = (md: string) =>
  md
    .replace(/^```\w*\n((?:(?!```).*\n)+?)```$/gm, (all, inner) =>
      tex.test(inner) && !/^\s*(>>>|\.\.\.|\w+ ?=)/m.test(inner) ? formula(inner) : all,
    ) // prettier-ignore
    .replace(/(?<!`)`([^`\n]+)`(?!`)/g, (all, inner) =>
      tex.test(inner) && !/^["']|\\\\?[ntr]["']/.test(inner) ? "`" + MATH + inner.trim() + "`" : all,
    );
const tex = /\\(frac|text|sum|prod|int|exp|log|max|min|times|cdot|left|right|math\w+|begin|sqrt|in|leq?|geq?|alpha|beta|gamma|delta|epsilon|lambda|mu|sigma|theta|omega|eta|phi|partial|infty|hat|bar|tilde|ell|lfloor|dots|ldots|cdots|odot|star|ast)\b|[A-Za-z\d)}]_\{[^}]*\}|\^\{[^}]*\}/; // prettier-ignore
