// Python's grammar, and what people write in cells that is not Python: `!ls`, `%time f()`, `%%bash`, `np.dot?`.
import bash from "shiki/langs/bash.mjs";
import python from "shiki/langs/python.mjs";

const sign = { name: "keyword.control.directive" };
const inside = (scope: string) => ({ patterns: [{ include: scope }] });
/** From here to the next cell. */
const rest = (begin: string, scope?: string) => ({
  begin,
  beginCaptures: { 1: sign },
  end: "^(?=# ?%%)",
  patterns: scope ? [{ include: scope }] : [],
});
const cells = [
  { match: "^(%%(?:time|timeit|capture|prun)\\b)(.*)$", captures: { 1: sign } },
  rest("^(%%(?:bash|sh|script|!)).*$", "source.shell"),
  rest("^(%%(?:writefile|file)\\b).*\\.py\\s*$", "source.python"),
  rest("^(%%\\w+).*$"),
  { match: "^\\s*(!!?)(.*)$", captures: { 1: sign, 2: inside("source.shell") } },
  { match: "^\\s*(%(?:time|timeit|prun))\\b(.*)$", captures: { 1: sign, 2: inside("source.python") } },
  { match: "^\\s*(%[A-Za-z_][\\w.]*)(.*)$", captures: { 1: sign } },
  {
    match: "^(\\s*[\\w., ]+=\\s*)(!|%\\w+)(.*)$",
    captures: { 1: inside("source.python"), 2: sign, 3: inside("source.shell") },
  },
  { match: "^(\\s*\\w[\\w.]*)(\\?\\??)\\s*$", captures: { 1: inside("source.python"), 2: sign } },
  { match: "^\\s*(\\?\\??)(\\w[\\w.]*)\\s*$", captures: { 1: sign, 2: inside("source.python") } },
];
export default [...bash, ...python.map((l) => ({ ...l, patterns: [...cells, ...l.patterns] }))];
