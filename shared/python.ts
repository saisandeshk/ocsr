// What both sides must read the same way in a Python program.
/** What a program imports, first names only. */
export const imports = (text: string) => [
  ...new Set(
    [...text.matchAll(/^[ \t]*(?:from[ \t]+(\w+)[\w.]*[ \t]+import\b|import[ \t]+([\w., \t]+))/gm)]
      .flatMap((m) => (m[1] ? [m[1]] : m[2].split(",").map((s) => s.trim().split(/[\s.]/)[0])))
      .filter(Boolean),
  ),
];
/** A function at the outermost level of a file: what has to be given to it, `key=` for what goes by its name only, and whether it
 *  gives anything back. */
export type Defined = { name: string; needs: string[]; gives: boolean };
/** The functions of a file that does nothing but define them: whoever runs it sees nothing. None as soon as it does anything else. */
export function onlyDefines(text: string): Defined[] {
  // What is in strings and comments is no code.
  const bare = text.replace(
    /("""|''')[\s\S]*?\1|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|#[^\n]*/g,
    (s) => (s[0] === "#" ? "" : '""') + "\n".repeat(s.split("\n").length - 1),
  );
  const out: Defined[] = [];
  const kept: string[] = [];
  let deep = 0;
  let at = 0;
  for (const line of bare.split("\n")) {
    const begins = !deep && /^\S/.test(line);
    for (const c of line) deep += "([{".includes(c) ? 1 : ")]}".includes(c) ? -1 : 0;
    const from = at;
    at += line.length + 1;
    if (!begins || /^(@|""|(?:import|from|class|async\s+def)\b)/.test(line)) continue;
    const name = /^def\s+(\w+)\s*\(/.exec(line);
    if (name) {
      const body = /^[^\n]*(?:\n(?:[ \t)\]}][^\n]*)?)*/.exec(bare.slice(from))![0];
      out.push({ name: name[1], needs: needs(body.slice(name[0].length)), gives: /^\s+return[ \t]+\S/m.test(body) });
    } else if (/^[A-Za-z_]\w*\s*(?::[^=]*)?=(?!=)/.test(line)) kept.push(line);
    else return [];
  }
  const used = (f: Defined) => kept.some((l) => new RegExp(`\\b${f.name}\\b`).test(l));
  return out.some(used) ? [] : out;
}
/** What must be given to a function, from what stands behind its opening bracket. */
function needs(text: string) {
  const all = [""];
  let deep = 0;
  for (const c of text) {
    if (!deep && c === ")") break;
    deep += "([{".includes(c) ? 1 : ")]}".includes(c) ? -1 : 0;
    if (!deep && c === ",") all.push("");
    else all[all.length - 1] += c;
  }
  let named = false;
  return all.flatMap((p) => {
    p = p.trim();
    if (p[0] === "*") named ||= !p.startsWith("**");
    const name = /^\w+/.exec(p)?.[0];
    return !name || p.includes("=") ? [] : [named ? name + "=" : name];
  });
}
/** A Python on this machine, as the reader sees it. */
export type Known = {
  python: string;
  /** "ml", "the desk's own", or the title of the course that it belongs to. */ name: string;
  course?: boolean;
  version: string;
  /** What a program imports and this one does not have. */ missing?: string[];
};
/** Which Python runs a file. `chosen`: the reader has said so, for the whole workspace. */
export type Which = Known & { chosen?: boolean; all?: Known[] };
