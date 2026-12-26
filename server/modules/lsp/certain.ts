// What a type checker says about Python, as far as it is certain. Where nobody wrote types down it has to guess them, and what a
// library without types gives is guessed wrong all the time: `W.data += -0.1 * W.grad` is no mistake, nor is `plt.axis([0, 9, 0, 6])`.
// Whoever writes types gets everything they are good for. Everyone else hears of what will go wrong, and of nothing else.

/** Rules about how a program is built, for people who design libraries. */
const never = /^report(IncompatibleMethodOverride|IncompatibleVariableOverride|PrivateImportUsage)$/;
/** Rules that depend on the types of values. */
const guesses =
  /^report(ArgumentType|AssignmentType|AttributeAccessIssue|CallIssue|FunctionMemberAccess|GeneralTypeIssues|IndexIssue|OperatorIssue|Optional\w+|ReturnType)$/;

const holds = String.raw`(?:str|bytes|Literal\[b?['"][^|]*\]|(?:list|dict|set|tuple)\[[^|]*\])`;
const plain = String.raw`(?:int|float|bool|${holds}|Literal\[[^|]*\])`;
const builtin = "abs|chr|divmod|enumerate|hex|iter|len|next|oct|ord|reversed|round|sorted|sum|zip";
/** True whatever the rest of the program does. */
const surely = [
  /^Expression cannot be (assignment target|deleted)/,
  /^"[^_"][^"]*" (is not a known attribute of module|is unknown import symbol)/,
  /^(Expected \d+ (more )?positional argument|Arguments? missing for parameter|No parameter named|Expected class but received)/,
  // A number may have been a tensor a line before: `loss = 0`, `loss += …`, `loss.backward()`.
  new RegExp(`^Cannot access attribute "[^"]+" for class "${holds}"`),
  new RegExp(`^Operator "[^"]+" not supported for types "${plain}" and "${plain}"`),
  new RegExp(`^"${plain}" is not iterable`),
  new RegExp(`^Object of type "${plain}" is not callable`),
  new RegExp(`^Argument of type "${plain}" cannot be assigned [^]*in function "(${builtin})"`),
  /^Expression with type "tuple\[[^|]*\]" cannot be assigned to target tuple/,
];

/** Kinds of things that Python itself brings along, of which it is known what they have and where they fit. */
const known = String.raw`(?:str|bytes|int|float|bool|(?:list|dict|set|frozenset|tuple|defaultdict|OrderedDict|Counter|deque|TextIOWrapper|BufferedReader|BufferedWriter)(?:\[.*\])?|Path|date|datetime|timedelta|Decimal|Fraction)`;
const lacks = new RegExp(`^Cannot access attribute "[^"]+" for class "${known}"(?!\\w)`);
const misfits = new RegExp(`^Argument of type "${known}" cannot be assigned [^]*in function "(\\w+)"`);
/** Modules of Python itself whose functions say what they take, and mean it. */
const library =
  "json|math|os|re|shutil|subprocess|random|time|itertools|functools|csv|pickle|struct|hashlib|statistics|heapq|bisect|textwrap|glob";
/** A name that gets its value in one place has the type that it got there. A parameter gets others from whoever calls. */
function once(name: string, text: string) {
  const bound = `(?<![\\w.])${name}\\b[^=\\n(]*=(?!=)|\\bas\\s+${name}\\b|\\bfor\\b[^\\n]*(?<![\\w.])${name}\\b[^\\n]*\\bin\\b`;
  return (
    text.match(new RegExp(bound, "g"))?.length === 1 &&
    !new RegExp(`\\b(def|lambda|global|nonlocal)\\b[^\\n]*\\b${name}\\b`).test(text)
  );
}

/** The head of the function that begins in this line, without what stands in brackets of its own. */
function head(all: string[], line: number) {
  let depth = 0;
  let out = "";
  for (const l of all.slice(line, line + 40)) {
    for (const c of l.replace(/#.*/, "")) {
      if ("([{".includes(c)) depth++;
      if (depth < 2) out += c;
      if (")]}".includes(c)) depth--;
      if (c === ":" && !depth) return out;
    }
  }
  return out;
}
const typed = (all: string[], line: number) => /->|[(,]\s*\**\w+\s*:/.test(head(all, line));
/** Whether a line stands in a function that says of which types it is, or in any if `every`. */
function within(all: string[], line: number, every = false) {
  let depth = /^\s*/.exec(all[line] ?? "")![0].length;
  if (/^\s*(async\s+)?def\b/.test(all[line] ?? "") && typed(all, line)) return true;
  for (let i = line - 1; i >= 0 && depth; i--) {
    const l = all[i];
    const own = l.length - l.trimStart().length;
    if (!l.trim() || own >= depth) continue;
    if (/^\s*(async\s+)?def\b/.test(l) && (every || typed(all, i))) return true;
    depth = own;
  }
  return false;
}

/** A class of this file that nothing outside it adds to: what it has can be read there. */
function own(name: string, text: string, seen = new Set<string>()): boolean {
  const m = new RegExp(`^[ \\t]*class\\s+${name}\\b\\s*(?:\\(([^)]*)\\))?\\s*:`, "m").exec(text);
  if (!m || seen.has(name)) return false;
  seen.add(name);
  const bases = (m[1] ?? "").split(",").map((b) => b.trim());
  return bases.every((b) => !b || b === "object" || (/^\w+$/.test(b) && own(b, text, seen)));
}

type Said = {
  code?: unknown;
  message: string;
  range: { start: { line: number; character: number }; end: { line: number; character: number } };
};
export function certain<T extends Said>(list: T[], text: string): T[] {
  const all = text.split("\n");
  const open = /\b(__getattr\w*__|setattr|__dict__|__slots__)\b/.test(text);
  return list.filter((d) => {
    const rule = String(d.code);
    if (never.test(rule)) return false;
    // A loop at the top of a script or a cell is taken to run at least once: otherwise nothing after it would make sense.
    if (/is possibly unbound$/.test(d.message.split("\n")[0])) return within(all, d.range.start.line, true);
    if (!guesses.test(rule)) return true;
    const line = d.range.start.line;
    const code = all[line] ?? "";
    const before = /(?:^|[^\w.\])}])(\w+)\.$/.exec(code.slice(0, d.range.start.character))?.[1];
    if (before && lacks.test(d.message) && once(before, text)) return true;
    const taken = misfits.exec(d.message)?.[1];
    const given = code.slice(d.range.start.character, d.range.end.character);
    if (
      taken &&
      new RegExp(`(?<![\\w.])(${library})\\.${taken}\\(`).test(code) &&
      /^\w+$/.test(given) &&
      once(given, text)
    )
      return true;
    // It could not find out itself.
    if (/\bUnknown\b/.test(d.message)) return false;
    // `import matplotlib.pyplot` brings the module `matplotlib.colors` with it.
    const module = /is not a known attribute of module "([\w.]+)"/.exec(d.message)?.[1];
    if (module && all[d.range.end.line]?.[d.range.end.character] === ".")
      return !new RegExp(`^\\s*(import|from)\\s+${module.replaceAll(".", "\\.")}\\.`, "m").test(text);
    if (surely.some((r) => r.test(d.message))) return true;
    const of = /^Cannot access attribute "[^"]+" for class "(?:type\[)?(\w+)\*?\]?"/.exec(d.message)?.[1];
    if (of && !open && own(of, text)) return true;
    if (/^\s*[\w.]+\s*:\s*[^=]+=/.test(all[line] ?? "") || within(all, line)) return true;
    // A call of a function that says what it takes.
    const called = /in function "(\w+)"/.exec(d.message)?.[1];
    return !!called && all.some((l, i) => new RegExp(`^\\s*(async\\s+)?def\\s+${called}\\b`).test(l) && typed(all, i));
  });
}

/** Whether a type written behind a name helps to read the line: one that is known, and short enough to be taken in. */
export function telling(hint: { kind?: number; label: string | { value: string }[] }) {
  if (hint.kind !== 1) return true;
  const label = typeof hint.label === "string" ? hint.label : hint.label.map((p) => p.value).join("");
  return label.length < 34 && !/\b(Any|Unknown|Incomplete|_\w+)\b/.test(label);
}
