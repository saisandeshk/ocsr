// Where one is in a Python text: in a string, in a call, or at a place where a name is made that nobody has yet.

export type Spot = { line: number; character: number };
/** Where a place is in the text, counted from its beginning. */
const offset = (text: string, at: Spot) => {
  let from = 0;
  for (let n = 0; n < at.line; n++) from = text.indexOf("\n", from) + 1;
  return from + at.character;
};
/** What is open at a place: a string or a comment, and brackets. In the braces of an f-string there is code. */
function within(text: string, end: number): { quoted: boolean; open: number[] } {
  let quote = "";
  let f = false;
  let deep = 0;
  let brace = 0;
  const open: number[] = [];
  for (let i = 0; i < end; i++) {
    const c = text[i];
    if (quote) {
      if (c === "\\") i++;
      else if (f && c === "{" && text[i + 1] === "{") i++;
      else if (f && c === "{") deep++ || (brace = i);
      else if (deep && c === "}") deep--;
      else if (!deep && text.startsWith(quote, i)) {
        i += quote.length - 1;
        quote = "";
      } else if (c === "\n" && quote.length === 1) quote = ""; // it was not closed, and its line has ended
    } else if (c === "#") {
      const n = text.indexOf("\n", i);
      if (n < 0 || n >= end) return { quoted: true, open };
      i = n;
    } else if (c === '"' || c === "'") {
      quote = text.startsWith(c.repeat(3), i) ? c.repeat(3) : c;
      f = /f/i.test(/[a-z]*$/i.exec(text.slice(Math.max(0, i - 2), i))![0]);
      deep = 0;
      i += quote.length - 1;
    } else if ("([{".includes(c)) open.push(i);
    else if (")]}".includes(c)) open.pop();
  }
  return { quoted: !!quote && !deep, open: quote ? [brace] : open };
}
/** Whether a place lies in a string or a comment. */
export const quoted = (text: string, at: Spot) => within(text, offset(text, at)).quoted;
/** Where the name stands whose brackets are open at a place: of `f(a, g(b), |` that is f. */
export function called(text: string, at: Spot): Spot | undefined {
  const lines = text.split("\n");
  let deep = 0;
  for (let n = at.line; n >= Math.max(0, at.line - 60); n--) {
    const l = n === at.line ? lines[n].slice(0, at.character) : lines[n];
    for (let i = l.length - 1; i >= 0; i--) {
      const c = l[i];
      if (c === '"' || c === "'") {
        const from = l.lastIndexOf(c, i - 1);
        if (from >= 0) i = from;
      } else if (")]}".includes(c)) deep++;
      else if ("([{".includes(c)) {
        if (deep) deep--;
        else if (c === "(") {
          const name = /[A-Za-z_]\w*\s*$/.exec(l.slice(0, i));
          return name ? { line: n, character: name.index } : undefined;
        }
      }
    }
  }
}
/** The word that is being typed, and what stands before it. */
export function typing(text: string, at: Spot) {
  const before = (text.split("\n")[at.line] ?? "").slice(0, at.character);
  const word = /[A-Za-z_]\w*$/.exec(before)?.[0] ?? "";
  const rest = before.slice(0, before.length - word.length);
  const member = /((?:[A-Za-z_]\w*\.)+)$/.exec(rest)?.[1].slice(0, -1);
  return { word, rest, member, dotted: rest.trimEnd().endsWith(".") };
}

/** What stands in a text without what is in brackets there, and of that what comes after the last comma. */
const last = (said: string) => {
  said = said.replace(/"[^"]*"|'[^']*'/g, "");
  for (let was = ""; was !== said;) [was, said] = [said, said.replace(/\([^()]*\)|\[[^[\]]*\]|\{[^{}]*\}/g, "")];
  return said.slice(said.lastIndexOf(",") + 1);
};
/**
 * Whether a name that is written here is one that nobody has yet. "new": it can be nothing else, as behind `def`, `for` and `as`, or
 * among the parameters. "start": a statement begins here, and whether the name gets a value is seen only when it stands there.
 * "argument": one begins here, and it may be the name of a parameter.
 */
type Made = "new" | "start" | "argument" | undefined;
export function making(text: string, at: Spot): Made {
  const end = offset(text, at);
  return made(text, end - /\w*$/.exec(text.slice(Math.max(0, end - 200), end))![0].length);
}
function made(text: string, from: number): Made {
  const { open } = within(text, from);
  const bracket = open.at(-1);
  const since = bracket === undefined ? text.lastIndexOf("\n", from - 1) + 1 : bracket + 1;
  const said = text.slice(since, from);
  const lambda = /\blambda\b([^:]*)$/.exec(said);
  if (lambda) return last(lambda[1]).includes("=") ? undefined : "new";
  if (/\bfor\b(?:(?!\bin\b)[^:])*$/.test(said)) return "new";
  if (/\b(def|class|as|async)\s+$|\b(global|nonlocal|del)\s[\w\s,]*$|^\s*case\b[^:]*$/.test(said)) return "new";
  if (text[bracket!] === "{") return;
  if (bracket !== undefined) {
    const before = text.slice(Math.max(0, bracket - 300), bracket);
    if (text[bracket] === "(" && /\bdef\s+\w+\s*(\[[^\]]*\])?\s*$/.test(before))
      return /[:=]/.test(last(said)) ? undefined : "new";
    // `for (a, b` and `[a, b` go on with what stands before the bracket, `[a for a in b` does not.
    if (!/[\w)\]]\s*$/.test(before) || /\b(for|in)\s*$/.test(before)) {
      const outside = made(text, bracket);
      return outside === "start" && !/^\s*(?:\*?\w+\s*,\s*)*\*?$/.test(said) ? undefined : outside;
    }
    return text[bracket] === "(" && !last(said).trim() ? "argument" : undefined;
  }
  return /^\s*(?:(?:if|elif|else|for|while|with|try|except|finally|def|class)\b.*:\s+)?(?:\*?[\w.]+(?:\[[^\]]*\])?\s*,\s*)*\*?$/.test(said) ? "start" : undefined; // prettier-ignore
}
