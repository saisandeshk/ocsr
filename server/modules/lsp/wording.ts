// What the servers complain of, said once, where the mistake is, and in the words of whoever writes the program.

/** `said`: the message it came with. A server finds its fixes by it. */
type Said = {
  code?: any;
  message: string;
  range: { start: { line: number } };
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
/** "add `;` here: `;`" */
export const brief = (s: string) => s.replace(/(`[^`]+`)(.*): \1$/, "$1$2");
/**
 * What is wrong with the grammar comes from rust-analyzer at once, and after a save from the compiler again, which says it
 * better. Of a mistake in the brackets of `println!` it also tells the way through the macro: nobody wants to go there.
 */
export function rust<T extends Said>(list: T[]): T[] {
  const ours = /^Syntax Error: /;
  const said = new Set(list.filter((d) => /^expected\b/.test(d.message)).map((d) => d.range.start.line));
  return list
    .filter((d) => !ours.test(d.message) || !said.has(d.range.start.line))
    .map((d) => ({
      ...d,
      relatedInformation: d.relatedInformation
        ?.filter((n) => !/^(Actual error occurred|Error originated from macro call) here$/.test(n.message))
        .map((n) => ({ ...n, message: brief(n.message) })),
      ...(ours.test(d.message) && {
        said: d.message,
        message: d.message.replace(ours, "").replace(/\b[A-Z_]{2,}\b/g, (s) => signs[s] ?? s),
      }),
    }));
}

/** ShellCheck tells of one mistake three times when it cannot read on: what it began to read, where it gave up, and in which command. */
export const shell = <T extends Said>(list: T[]): T[] =>
  list
    .filter((d) => !/^(SC)?1009$/.test(String(d.code)))
    .map((d) => ({
      ...d,
      said: d.message,
      message: d.message.replace(/ Fix (to allow more checks|any mentioned problems and try again)\.$/, ""),
    }));

/** TypeScript's own server names the right spelling and offers no fix for it yet. */
export const spelled = (fixes: any[], _: string, asked: any) => [
  ...asked.context.diagnostics.flatMap((d: any) => {
    const right = /Did you mean (?:the \w+ member )?'([\w$.]+)'\?$/.exec(d.message)?.[1];
    const changes = { [asked.textDocument.uri]: [{ range: d.range, newText: right }] };
    return right
      ? [{ title: `Change to ${right}`, kind: "quickfix", isPreferred: true, diagnostics: [d], edit: { changes } }]
      : [];
  }),
  ...fixes,
];
