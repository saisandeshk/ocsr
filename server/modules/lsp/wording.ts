// What the servers complain of, said once, where the mistake is, and in the words of whoever writes the program.
import { change } from "./slips.ts";

/** `said`: the message it came with. A server finds its fixes by it. */
type Said = {
  code?: any;
  severity?: number;
  message: string;
  range: { start: { line: number; character: number } };
  relatedInformation?: { message: string }[];
  said?: string;
};

/**
 * basedpyright tells below a complaint how it came to it, and mostly that is the same once more, for every part of a type.
 * What stays is what the first line does not say.
 */
export function python(message: string) {
  const [first, ...rest] = message.split("\n");
  const names = (l: string) => [...l.matchAll(/"([^"]+)"/g)].map((m) => m[1]);
  const told = new Set<string>();
  return [
    first,
    ...rest.filter((l) => {
      const [a, b] = names(l);
      if (/ is unknown$/.test(l)) return !names(first).includes(a);
      if (!/ is not assignable to /.test(l)) return true;
      const pair = a + "\n" + b;
      return a !== names(first)[0] && !told.has(pair) && told.add(pair);
    }),
  ].join("\n");
}

const signs: Record<string, string> = {
  SEMICOLON: ";",
  COMMA: ",",
  COLON: ":",
  EQ: "=",
  FAT_ARROW: "=>",
  THIN_ARROW: "->",
  L_PAREN: "(",
  R_PAREN: ")",
  L_CURLY: "{",
  R_CURLY: "}",
  L_BRACK: "[",
  R_BRACK: "]",
  L_ANGLE: "<",
  R_ANGLE: ">",
  PIPE: "|",
};
/** A sign that is missing can be put there. */
function added({ message, range: { start } }: Said) {
  const sign = / expected (?:`([;,])`|(SEMICOLON|COMMA))$/.exec(message);
  const text = sign && (sign[1] ?? signs[sign[2]]);
  return text ? [change(start.line, start.character, start.character, text, `Add ${text}`)] : undefined;
}
/** Without what it would write there, when that is said already or comes in pieces: "add `;` here: `;`". */
export const brief = (s: string) => s.replace(/(`[^`]+`)(.*): \1$/, "$1$2").replace(/: `[^`]*`(, `[^`]*`)+$/, "");
/** Labels that repeat the message, or are true of any mistake. */
export const idle =
  /^(not found in this scope|use of undeclared type .+|unexpected token|expected one of \d+ possible tokens|closing delimiter possibly meant for this)$/;
/** How rustc itself works, and where to read more. */
export const aside =
  / on by default$|^(this (error|warning) originates in|for more information|the full (name|type)|consider using `--verbose)/;

/** A way out as it stands under the light bulb: "Import std::collections::HashMap". */
export const wayOut = (s: string) =>
  brief(s)
    .replace(/^consider importing [^`]*: `use ([^;`]+);\s*`$/i, "import $1")
    .replace(/^(?:there is an? .*|an? .* exists.*)`(\w+)`(?: with a similar name)?$/i, "change to $1")
    .replace(/^remove the whole `use` item$/i, "remove this import")
    .replaceAll("`", "");
/**
 * What is wrong with the grammar comes from rust-analyzer at once, and after a save from the compiler again, which says it
 * better. Of a mistake in the brackets of `println!` it also tells the way through the macro: nobody wants to go there.
 */
export function rust<T extends Said>(list: T[]): T[] {
  const ours = /^Syntax Error: /;
  const said = new Set(list.filter((d) => /^expected\b/.test(d.message)).map((d) => d.range.start.line));
  const met = new Set<string>();
  return list
    .filter((d) => {
      // What the compiler proposes comes once more by itself, as if it were wrong as well.
      if (d.severity === 4 && d.relatedInformation?.some((n) => n.message === "original diagnostic")) return false;
      if (!ours.test(d.message)) return true;
      // Where it has lost its place it expects one thing after the other.
      const { line, character } = d.range.start;
      const again = met.has(line + ":" + character);
      met.add(line + ":" + character);
      return !again && !said.has(line);
    })
    .map((d) => ({
      ...d,
      relatedInformation: d.relatedInformation
        ?.filter(
          (n) => n.message.trim() && !/^(Actual error occurred|Error originated from macro call) here$/.test(n.message),
        )
        .map((n) => ({ ...n, message: brief(n.message) })),
      // "the following other types implement trait `Add<Rhs>`", and nine of them.
      message: d.message
        .replace(/\nthe following (other )?types implement [^]*/, "")
        .split("\n")
        .filter((l, i) => !i || !(idle.test(l) || aside.test(l)))
        .join("\n"),
      said: d.message,
      ...(ours.test(d.message) && {
        message: d.message.replace(ours, "").replace(/\b[A-Z_]{2,}\b/g, (s) => signs[s] ?? s),
        fixes: added(d),
      }),
    }));
}
