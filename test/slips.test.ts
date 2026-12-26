// Slips of the pen: what each server says of them, what the desk makes of it, and the program after its fix.
import assert from "node:assert/strict";
import { test } from "node:test";
import { fromRustc } from "../server/modules/lsp/rustc.ts";
import { applied, moved } from "../server/modules/lsp/session.ts";
import { c, closest, go, python, shell, typescript, unwritten, zig } from "../server/modules/lsp/slips.ts";
import { rust } from "../server/modules/lsp/wording.ts";

const at = (line: number, from: number, to: number, message: string, code?: string, severity = 1) => ({
  message,
  code,
  severity,
  range: { start: { line, character: from }, end: { line, character: to } },
});
type Said = ReturnType<typeof at> & { fixes?: { title: string; edits: { range: any; newText: string }[] }[]; at?: any };
/** The text after the first fix of the first complaint that has one. */
const after = (list: Said[], text: string) => {
  const edits = list.find((d) => d.fixes)?.fixes![0].edits;
  return edits && applied(text, edits.map((e) => ({ range: e.range, text: e.newText }))); // prettier-ignore
};
const said = (list: Said[]) => list.map((d) => [d.range.start.line + 1, d.message]);
const parted = "Statements must be separated by newlines or semicolons";

test("C: a file that is made without permissions, which no compiler mentions", () => {
  const right = (line: string) => after(c([], line, "a.c") as Said[], line);
  assert.equal(right("  int f = open(name, O_WRONLY | O_CREAT);"), "  int f = open(name, O_WRONLY | O_CREAT, 0644);");
  assert.equal(right('open(join("a, b", x), O_CREAT)'), 'open(join("a, b", x), O_CREAT, 0644)');
  assert.equal(right("openat(dir, name, O_CREAT | O_RDWR)"), "openat(dir, name, O_CREAT | O_RDWR, 0644)");
  for (const line of [
    "open(name, O_RDONLY)",
    "open(name, O_WRONLY | O_CREAT, mode)",
    "db.open(name, O_CREAT)",
    "// open(name, O_CREAT)",
    "my_open(name, O_CREAT)",
    "open(name, O_CREAT", // still being written
  ])
    assert.deepEqual(c([], line, "a.c"), [], line);
});
test("Python: a habit from another language becomes Python", () => {
  const colon = 'Expected ":"';
  const slips: [Said[], string, string][] = [
    [[at(0, 5, 6, colon)], "if x = 3:", "if x == 3:"],
    [[at(0, 9, 9, colon)], "if x == 3  # three", "if x == 3:  # three"],
    [[at(0, 5, 7, colon)], "else if x:", "elif x:"],
    [[at(0, 8, 9, colon)], "while x {", "while x:"],
    [[at(0, 6, 7, "Expected expression")], "if a && b:", "if a and b:"],
    [[at(0, 3, 4, "Expected expression")], "if !a:", "if not a:"],
    [[at(0, 7, 7, "Expected expression")], "    i++", "    i += 1"],
    [
      [at(0, 9, 10, "Expected ')'"), at(0, 14, 15, parted)],
      "for (int i = 0; i < len(a); i++) {",
      "for i in range(len(a)):",
    ],
    [[at(0, 6, 9, parted)], 'print "a"', 'print("a")'],
    [[at(0, 9, 10, '"(" was not closed'), at(0, 10, 11, parted)], "f = max(a b)", "f = max(a, b)"],
  ];
  for (const [list, text, right] of slips) {
    const got = python(list, text);
    assert.equal(got.length, 1, `${text}: once`);
    assert.equal(after(got, text) ?? text, right);
  }
});
test("Python: a name that is spelled wrong, one from another language, and one whose import is missing", () => {
  const no = (text: string, name: string) => {
    const lines = text.split("\n");
    const line = lines.findLastIndex((l) => l.includes(name));
    const from = lines[line].indexOf(name);
    return python(
      [at(line, from, from + name.length, `"${name}" is not defined`, "reportUndefinedVariable", 2)],
      text,
    ) as Said[];
  };
  const fixed = (text: string, name: string) => after(no(text, name), text);
  assert.equal(fixed("pritn(1)", "pritn"), "print(1)");
  assert.equal(fixed("total = 1\nprint(totla)", "totla"), "total = 1\nprint(total)");
  assert.equal(fixed("x = true", "true"), "x = True");
  assert.equal(fixed("import os\nx = np.ones(3)", "np"), "import os\nimport numpy as np\nx = np.ones(3)");
  assert.equal(fixed("print(whatever)", "whatever"), undefined, "nothing is like it");
  assert.equal(closest("x", ["y", "z"]), "", "one letter says nothing");
  assert.equal(closest("lenght", ["len", "length"]), "length");
});
test("Python: after a mistake nothing is said that only follows from it, and other mistakes are", () => {
  const text = "def f(:\n    return 1\n\nx = (1, 2\ny = 3\nz = 'it's'\nlen(x) = 3";
  const got = python(
    [
      at(0, 6, 7, "Expected parameter name"),
      at(0, 7, 7, "Expected expression"),
      at(1, 0, 4, "Unexpected indentation"),
      at(3, 4, 5, '"(" was not closed'),
      at(5, 8, 9, parted),
      at(5, 9, 10, "String literal is unterminated"),
      at(6, 0, 6, "Expression cannot be assignment target", "reportGeneralTypeIssues", 2),
    ],
    text,
  );
  assert.deepEqual(said(got), [
    [1, "Expected parameter name"],
    [4, '"(" was not closed'],
    [6, "String literal is unterminated"],
    [7, 'Only a name, or a place in something, can be given a value. To compare, write "==".'],
  ]);
  assert.equal(got[3].severity, 1, "Python refuses the whole program");
});
test("C and C++: a missing #include is said once for all it would bring, and swapped letters are seen", () => {
  const text = "#include <iostream>\nint main() {\n  std::vector<int> v;\n  v.push_back(1);\n  std::vector<int> w;\n}";
  const none = "No template named 'vector' in namespace 'std'";
  const v = "Use of undeclared identifier 'v'";
  const got = c([at(2, 7, 13, none), at(2, 19, 20, v), at(3, 2, 3, v), at(4, 7, 13, none)], text, "a.cpp");
  assert.deepEqual(said(got), [[3, "std::vector needs #include <vector>"]]);
  assert.equal(after(got, text), text.replace("\n", "\n#include <vector>\n"));

  // With `using namespace std` a call may mean the library's. A method, or a counter without a declaration, does not.
  const uses = "#include <iostream>\nusing namespace std;\nint main() {\n  reverse(a, b);\n  v.find(1);\n  count++;\n}";
  const messages = c(
    [
      at(3, 2, 9, "Use of undeclared identifier 'reverse'"),
      at(4, 4, 8, "No member named 'find' in 'V'"),
      at(5, 2, 7, "Use of undeclared identifier 'count'"),
    ],
    uses,
    "a.cpp",
  );
  assert.deepEqual(said(messages), [
    [4, "std::reverse needs #include <algorithm>"],
    [5, "No member named 'find' in 'V'"],
    [6, "Use of undeclared identifier 'count'"],
  ]);
  const swap = "struct n { int next; };\nint f(struct n a) {\n  retrun a.nxet;\n}";
  const both = c(
    [at(2, 2, 8, "Use of undeclared identifier 'retrun'"), at(2, 11, 15, "No member named 'nxet' in 'struct n'")],
    swap,
    "a.c",
  ) as Said[];
  assert.deepEqual(both.map((d) => d.fixes?.[0].edits[0].newText), ["return", "next"]); // prettier-ignore
  assert.deepEqual(said(c([at(0, 0, 1, "Use of undeclared identifier 'j'")], "j = 1; i = 2;", "a.c")), [
    [1, "'j' is new here, and needs its type: 'int j'"], // and not "did you mean 'i'?"
  ]);
});
test("C: the slips everybody makes once are said as what was meant, and the fix makes a program", () => {
  const early = "; ISO C99 and later do not support implicit function declarations (fix available)";
  type Case = [body: string, said: [line: number, from: number, to: number, message: string][], meant: string, right: string | null]; // prettier-ignore
  const cases: Case[] = [
    ["if (n = 3)", [[0, 4, 9, "Using the result of an assignment as a condition without parentheses (fixes available)"]], "'=' gives 'n' a new value. To compare, write '=='.", "if (n == 3)"],
    ["while (n =! 0)", [[0, 7, 13, "Using the result of an assignment as a condition without parentheses (fixes available)"]], "'=!' gives 'n' a new value. To compare, write '!='.", "while (n != 0)"],
    ['scanf("%d", n);', [[0, 12, 13, "Format specifies type 'int *' but the argument has type 'int'"], [0, 12, 13, "Variable 'n' is uninitialized when used here (fix available)"]], "'scanf' has to know where to put it: '&n'", 'scanf("%d", &n);'],
    ["char *s = 'hello';", [[0, 10, 17, "Multi-character character constant"], [0, 10, 17, "Character constant too long for its type"], [0, 6, 7, "Incompatible integer to pointer conversion initializing 'char *' with an expression of type 'int'"]], "Single quotes hold one character. A text stands in double quotes.", 'char *s = "hello";'],
    ['if (s == "a")', [[0, 6, 8, "Result of comparison against a string literal is unspecified (use an explicit string comparison function instead)"]], "This compares where the two texts lie, not what they say. 'strcmp' compares texts: 0 means equal.", '#include <string.h>\n\nif (strcmp(s, "a") == 0)'],
    ["for (i = 0; i < 3; i++)\n    f(i);", [[0, 5, 6, "Use of undeclared identifier 'i'"], [0, 12, 13, "Use of undeclared identifier 'i'"], [1, 6, 7, "Use of undeclared identifier 'i'"]], "'i' is new here, and needs its type: 'int i'", "for (int i = 0; i < 3; i++)\n    f(i);"],
    ["mean = 0.5;", [[0, 0, 4, "Use of undeclared identifier 'mean'"]], "'mean' is new here, and needs its type: 'double mean'", "double mean = 0.5;"],
    ["for (int i = 0; i < 3; i++);", [[0, 27, 28, "For loop has empty body"]], "The 'for' ends at this ';'. What stands below runs once, after it.", "for (int i = 0; i < 3; i++)"],
    ["if (n == 2);", [[0, 11, 12, "If statement has empty body"]], "The 'if' ends at this ';'. What stands below runs in any case.", "if (n == 2)"],
    ["a = {1, 2, 3};", [[0, 4, 5, "Expected expression"]], "Values in braces can only be given where the variable is declared", null],
    ["return a[3];", [[0, 7, 8, "Array index 3 is past the end of the array (that has type 'int[3]')"]], "'a' has 3 elements, counted from 0: the last one is 'a[2]'", null],
    ['s = "abc";', [[0, 2, 3, "Array type 'char[4]' is not assignable"]], "A text is copied into an array, not assigned: 'strcpy(s, \"abc\")'", '#include <string.h>\n\nstrcpy(s, "abc");'],
    ["double x = 1 / 2;", [[0, 11, 12, "Result of integer division used in a floating point context; possible loss of precision"]], "Between whole numbers, '1 / 2' is 0. Write '1.0 / 2'.", "double x = 1.0 / 2;"],
    ["elif (n == 2)\n    n--;", [[0, 0, 4, "Call to undeclared function 'elif'" + early], [1, 4, 5, "Expected ';' after expression (fix available)"]], "In C it is 'else if'", "else if (n == 2)\n    n--;"],
    ["bool b = true;\nf(b);", [[0, 0, 4, "Use of undeclared identifier 'bool'"], [1, 2, 3, "Use of undeclared identifier 'b'"]], "'bool' needs '#include <stdbool.h>'", "#include <stdbool.h>\n\nbool b = true;\nf(b);"],
    ["int *p = malloc(4);", [[0, 9, 15, "Call to undeclared library function 'malloc' with type 'void *(__size_t)' (aka 'void *(unsigned long)')" + early]], "'malloc' needs '#include <stdlib.h>'", "#include <stdlib.h>\n\nint *p = malloc(4);"],
    ["if (3 <= x <= 5)", [[0, 11, 13, "Chained comparison 'X <= Y <= Z' does not behave the same as a mathematical expression"], [0, 11, 13, "Result of comparison of constant 5 with boolean expression is always true"]], "'3 <= x' is 0 or 1, and that is compared with '5'. Write '3 <= x && x <= 5'.", "if (3 <= x && x <= 5)"],
    ["case 1:\n    f();\ncase 2:", [[2, 0, 4, "Unannotated fall-through between switch labels (fixes available)"]], "There is no 'break' above this, so it runs after the case before it as well", "case 1:\n    f();\n    break;\ncase 2:"],
    ['puts("hello);', [[0, 5, 13, "Missing terminating '\"' character"], [0, 5, 13, "Expected expression"]], "This text has no closing '\"'.", 'puts("hello");'],
    ["return &x;", [[0, 8, 9, "Address of stack memory associated with local variable 'x' returned"]], "'x' is gone when the function has returned, and its address leads nowhere", null],
  ]; // prettier-ignore
  for (const [body, all, meant, right] of cases) {
    const got = c(all.map(([line, from, to, message]) => at(line, from, to, message)), body, "a.c") as Said[]; // prettier-ignore
    assert.deepEqual(got.map((d) => d.message), [meant], body); // prettier-ignore
    assert.equal(after(got, body) ?? null, right, body);
  }
  // What may well be meant is left alone: a value that is taken and looked at, a case that says that it goes on.
  const taken = "Using the result of an assignment as a condition without parentheses";
  assert.equal(c([at(0, 4, 17, taken)], "if (p = malloc(4))", "a.c")[0].message, taken);
  const goes = "case 1:\n    f();\n    /* fall through */\ncase 2:";
  assert.deepEqual(c([at(3, 0, 4, "Unannotated fall-through between switch labels")], goes, "a.c"), []);
  // Of the two, the graver stays: a program that cannot be built is no warning.
  const quote = [at(0, 5, 13, "Missing terminating '\"' character", undefined, 2), at(0, 5, 13, "Expected expression")];
  assert.equal((c(quote, 'puts("hello);', "a.c") as Said[])[0].severity, 1);
});
test("Shell: what is missing is put where it belongs, and one mistake is told once", () => {
  const stop = "Unexpected keyword/token. Fix any mentioned problems and try again.";
  const gave = (what: string) => `Couldn't parse this ${what}. Fix to allow more checks.`;
  const slips: [Said[], string, string][] = [
    [[at(0, 2, 3, "Remove spaces around = to assign.", "SC2283"), at(1, 6, 8, "x is referenced but not assigned.", "SC2154", 2)], "x = 3\necho $x", "x=3\necho $x"],
    [[at(0, 12, 16, "Use semicolon or linefeed before 'then'.", "SC1010", 2)], "if [ a = b ] then\nfi", "if [ a = b ]; then\nfi"],
    [[at(0, 0, 2, "Did you forget the 'then' for this 'if'?", "SC1049"), at(0, 0, 2, gave("if expression"), "SC1073"), at(2, 0, 2, "Expected 'then'.", "SC1050"), at(2, 2, 2, stop, "SC1072")], "if true\n  echo a\nfi", "if true; then\n  echo a\nfi"],
    [[at(0, 0, 3, gave("for loop"), "SC1073"), at(1, 2, 6, "Expected 'do'.", "SC1058"), at(1, 2, 2, stop, "SC1072")], "for f in *\n  echo a\ndone", "for f in *; do\n  echo a\ndone"],
    [[at(0, 3, 4, "You need a space after the [ and before the ].", "SC1035")], 'if [$a == "a"]; then', 'if [ $a == "a" ]; then'],
  ]; // prettier-ignore
  for (const [list, text, right] of slips) {
    const got = shell(list, text) as Said[];
    assert.equal(got.length, 1, `${text}: once`);
    assert.equal(got[0].severity, 1, `${text}: the shell reads none of it`);
    assert.equal(after(got, text), right);
  }
  const string = [
    at(1, 5, 5, gave("double quoted string"), "SC1073"),
    at(2, 0, 0, "Expected end of double quoted string. Fix any mentioned problems and try again.", "SC1072"),
  ];
  assert.deepEqual(said(shell(string, '#!/bin/bash\necho "a\n')), [[2, "This double quoted string has no end."]]);
});
test("Go, TypeScript and Zig: the fix that the message names", () => {
  const ends = 'package main\nfunc main() {\n\tfmt.println("a")\n\tif x = 3 {\n\t}\n\twhile x {\n\t}\n}';
  const got = go(
    [
      at(2, 5, 12, "undefined: fmt.println (but have Println)"),
      at(3, 4, 9, "cannot use x = 3 as value, found assignment"),
      at(5, 7, 8, "expected ';', found x"),
    ],
    ends,
  ) as Said[];
  const texts = got.map((d) => after([d], ends)!.split("\n")[d.range.start.line]);
  assert.deepEqual(texts, ['\tfmt.Println("a")', "\tif x == 3 {", "\tfor x {"]);
  const spelled = typescript([
    at(0, 0, 6, "Cannot find name 'retrun'."),
    at(0, 0, 6, "Unknown keyword or identifier. Did you mean 'return'?"),
  ]);
  assert.deepEqual([spelled.length, after(spelled, "retrun x")], [1, "return x"]);
  assert.equal(after(zig([at(0, 9, 9, "expected ';' after statement")]), "var y = 3"), "var y = 3;");
  assert.equal(
    after(rust([at(0, 9, 10, "Syntax Error: expected SEMICOLON")]) as Said[], "let x = 5\nf()"),
    "let x = 5;\nf()",
  );
});
test("Rust: what rustc says, where the program is, with its own ways out", () => {
  const span = (line: number, from: number, to: number, more = {}) => ({
    file_name: "/w/a.rs",
    line_start: line,
    column_start: from,
    line_end: line,
    column_end: to,
    is_primary: false,
    label: null,
    suggested_replacement: null,
    suggestion_applicability: null,
    expansion: null,
    ...more,
  });
  const text = ["fn main() {", '    let é = "𝒳"; let b = a;', '    println!("{}", a);', "    let v = vec![1;", "}"];
  const lines = (path: string) => (path === "/w/a.rs" ? text : undefined);
  const inside = { file_name: "/rustc/library/std/src/macros.rs", is_primary: true };
  const got = fromRustc(
    {
      message: "borrow of moved value: `a`",
      code: { code: "E0382" },
      level: "error",
      spans: [
        span(143, 28, 57, { ...inside, label: "value borrowed here after move", expansion: { span: span(3, 5, 22) } }),
        span(2, 26, 27, { label: "value moved here" }),
      ],
      children: [
        { message: "this error originates in the macro `println`", code: null, level: "note", spans: [], children: [] },
        {
          message: "consider cloning the value",
          code: null,
          level: "help",
          spans: [
            span(2, 27, 27, { suggested_replacement: ".clone()", suggestion_applicability: "MachineApplicable" }),
          ],
          children: [],
        },
      ],
    },
    lines,
  )!;
  assert.deepEqual(
    [got.message, got.range.start],
    ["borrow of moved value: `a`\nvalue borrowed here after move", { line: 2, character: 4 }],
  );
  // 𝒳 is one letter to rustc and two to an editor.
  assert.deepEqual(
    got.relatedInformation.map((n) => [n.message, n.location.range.start.character]),
    [
      ["value moved here", 26],
      ["consider cloning the value: `.clone()`", 27],
    ],
  );
  assert.equal(after([got as any], text.join("\n"))!.split("\n")[1], '    let é = "𝒳"; let b = a.clone();');
  const open = {
    message: "mismatched closing delimiter: `}`",
    code: null,
    level: "error",
    spans: [
      span(5, 1, 2, { is_primary: true, label: "mismatched closing delimiter" }),
      span(4, 17, 18, { is_primary: true, label: "unclosed delimiter" }),
    ],
    children: [],
  };
  const bracket = fromRustc(open, lines)!;
  assert.deepEqual([bracket.message, bracket.range.start.line], ["`[` is never closed", 3]);
  assert.equal(fromRustc({ ...open, spans: [] }, lines), undefined, "aborting due to 1 previous error");
});
test("what the compiler found stays while one types elsewhere, and goes with the line it is about", () => {
  const d = { ...at(4, 2, 5, "moved"), fixes: [{ title: "", edits: [{ range: at(5, 0, 1, "").range, newText: "" }] }] };
  const edit = (a: [number, number], b: [number, number], text: string) => {
    const range = { start: { line: a[0], character: a[1] }, end: { line: b[0], character: b[1] } };
    const r = moved(d, [{ range, text }]);
    return r && [r.range.start.line, r.fixes[0].edits[0].range.start.line];
  };
  assert.deepEqual(edit([1, 3], [1, 3], "\n\n"), [6, 7]);
  assert.deepEqual(edit([2, 0], [4, 0], ""), [2, 3], "the lines above it are deleted");
  assert.deepEqual(edit([4, 0], [4, 0], "a line\n"), [5, 6], "one comes before it");
  assert.deepEqual(edit([8, 0], [9, 2], "x"), [4, 5]);
  assert.equal(edit([4, 6], [4, 7], "x"), undefined);
  assert.equal(edit([5, 6], [5, 7], "x"), undefined, "its fix would write into the wrong place");
  assert.equal(moved(d, [{ text: "all" }]), undefined);
});
test("a function that nobody has written yet is not wrong because it returns nothing", () => {
  const text = [
    "def slope(f, x: float) -> float:",
    '    """The slope of f',
    '    at x."""',
    "    pass",
    "",
    "def two(",
    "    a: int,",
    ") -> int:  # to do",
    "    # here",
    "    ...",
    "class A:",
    "    def three(self) -> int:",
    '        "Three."',
    "        raise NotImplementedError()",
    "    def four(self) -> int:",
    "        x = 4",
    "        pass",
    "def five() -> int:",
    "    print(5)",
  ].join("\n");
  assert.deepEqual(
    [0, 7, 11, 14, 17].map((l) => unwritten(text, l)),
    [true, true, true, false, false],
  );
});
