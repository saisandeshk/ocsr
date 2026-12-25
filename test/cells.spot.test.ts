// What the text of a cell says about the place where somebody writes: what stands before it, and what the session is to be
// asked. The | is the cursor.
import { deepStrictEqual as same, ok } from "node:assert";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { cell, line as ofLine } from "../client/src/features/cells/magics.ts";
import { asideAt, callAt, namedAt, spotAt, takesFile } from "../shared/know.ts";
import { patience } from "./lib/desk.ts";

/** Lines, and the place of the | in them. */
function place(...cell: string[]): [string[], number, number] {
  const line = cell.findIndex((l) => l.includes("|"));
  const column = cell[line].indexOf("|") + 1;
  return [cell.map((l, i) => (i === line ? l.replace("|", "") : l)), line + 1, column];
}
const spot = (...cell: string[]) => {
  const s = spotAt(...place(...cell));
  if (!s) return null;
  const { mine, made, ...rest } = s;
  return { ...rest, ...(mine.length ? { mine } : {}), ...(Object.keys(made).length ? { made } : {}) };
};
const text = (typed: string, more: object, quote = '"') => ({ at: "text", typed, quote, ...more });
const call = (of: string, at: number | string, more = {}) => ({ calls: [{ of, at, ...more }] });

test("behind a point stands the expression before it", () => {
  same(spot("df.|"), { at: "attr", typed: "", of: "df" });
  same(spot("print(df.he|)"), { at: "attr", typed: "he", of: "df" });
  same(spot("x = a.b[0]['k'].c(1, 'x)').|"), { at: "attr", typed: "", of: "a.b[0]['k'].c(1, 'x)')" });
  same(spot("(df", "  .head()", "  .|)"), { at: "attr", typed: "", of: "df\n  .head()" });
  same(spot("-model.fc|"), { at: "attr", typed: "fc", of: "model" });
  same(spot("f'{df.|}'"), { at: "attr", typed: "", of: "df" });
  same(spot('f"{{no}} {x:>{w.|}}"'), { at: "attr", typed: "", of: "w" });
  same(spot("%time df.|"), { at: "attr", typed: "", of: "df" });
  same(spot("%%time", "df.|"), { at: "attr", typed: "", of: "df" });
  for (const none of ["(a + b).|", "[1, 2].|", "1.|", "# df.|", "'df.|", "!ls df.|", "return.|"])
    ok(spot(none)?.at !== "attr", none);
  same(spot("%%bash", "echo $df.|"), null);
});
test("between quotes: a key, a column, an argument, or nothing", () => {
  same(spot('df["|"]'), text("", { of: "df", place: 0 }));
  same(spot('df["ag|"]'), text("ag", { of: "df", place: 0 }));
  same(spot("d['a']['|"), text("", { of: "d['a']", place: 0 }, "'"));
  same(spot('df.loc[:, "|"]'), text("", { of: "df.loc", place: 1 }));
  same(spot('df.loc[f(1, 2), ["a", "|"]]'), text("", { of: "df.loc", place: 1 }));
  same(spot('df[["a", "|'), text("", { of: "df", place: 0 }));
  same(spot('df.groupby("|"'), text("", call("df.groupby", 0)));
  same(spot('df.sort_values(by=["|"'), text("", call("df.sort_values", "by")));
  same(spot('df.rename(columns={"|"'), text("", { ...call("df.rename", "columns"), braces: true }));
  same(spot('sns.lineplot(data=df, x="|"'), text("", call("sns.lineplot", "x", { data: "df", named: true })));
  same(spot('px.scatter(df[df.a > 1], x="|"'), text("", call("px.scatter", "x", { data: "df[df.a > 1]" })));
  same(
    spot('print(open("da|"))'),
    text("da", {
      calls: [
        { of: "open", at: 0 },
        { of: "print", at: 0 },
      ],
    }),
  );
  // What is compared or put together is no key and no argument.
  for (const none of ['df[df["sex"] == "|"', 'x = "|', 'f(a + "|', '{"a": "|', 'df.rename(columns={"a": "|'])
    same(spot(none), text("", {}), none);
});
test("between brackets, and at a name that stands alone", () => {
  same(spot("df[|]"), { at: "key", typed: "", of: "df", place: 0 });
  same(spot("df[ag|]"), { at: "key", typed: "ag", of: "df", place: 0 });
  same(spot("df.loc[3, |]"), { at: "key", typed: "", of: "df.loc", place: 1 });
  same(spot("los|"), { at: "name", typed: "los" });
  same(spot("fit(x, los|"), { at: "name", typed: "los", ...call("fit", 1, { data: "x" }) });
  same(spot("fit(|"), { at: "name", typed: "", ...call("fit", 0) });
  for (const none of [
    "|",
    "x = |",
    "def f(a|",
    "def f|",
    "import nu|",
    "from x import y|",
    "12|",
    "x = [|",
    "class A(|",
  ])
    same(spot(none), null, none);
});
test("names that are not those of the session", () => {
  same(spot("def f(self, a, b=2, *c, **d):", "    e = 1", "    a.|")?.mine, ["self", "a", "b", "c", "d", "e"]);
  same(spot("def f(a):", "    for b in a:", "        a.x", "        b.|")?.mine, ["a", "b"]);
  same(spot("class A:", "    n = 1", "    n.|")?.mine, ["n"]);
  same(spot("class A:", "    n = 1", "    def f(self):", "        n.|")?.mine, ["self"]);
  same(spot("[r.| for r, s in rows]")?.mine, ["r", "s"]);
  same(spot("df.apply(lambda r: r.|")?.mine, ["r"]);
  same(spot("def f(a):", "    pass", "a.|")?.mine, undefined);
});
test("names that were made anew above, by a line that may not have run", () => {
  same(spot("df = pd.read_csv('b.csv')", "df.|")?.made, { df: "df = pd.read_csv('b.csv')" });
  same(spot("df = one(", "    1)", "df = two(", "    2)", "df.|")?.made, { df: "df = two(\n    2)" });
  same(spot("import numpy as np, os.path", "np.|")?.made, { np: "import numpy as np, os.path" });
  same(spot("for i, (a, b) in xs:", "    a.|")?.made, { a: "for i, (a, b) in xs:" });
  same(spot("with open(p) as f:", "    f.|")?.made, { f: "with open(p) as f:" });
  same(spot("a = b = 1", "x: int = 2", "x[a].|")?.made, { a: "a = b = 1", x: "x: int = 2" });
  same(spot("df['a'] = 1", "df.a = 2", "f(df=3)", "if df == 1:", "    pass", "df.|")?.made, undefined);
  same(spot("def g():", "    df = 1", "df.|")?.made, undefined);
  same(spot("df = df.|")?.made, undefined);
});
test("what the pointer rests on", () => {
  const at = (...cell: string[]) => {
    const n = namedAt(...place(...cell));
    return n && [n.of ?? n.calls?.[0].of, n.key, n.from, n.to];
  };
  same(at("print(d|f)"), ["df", undefined, 7, 9]);
  same(at("df.lo|c[3].x"), ["df.loc", undefined, 4, 7]);
  same(at("df.loc[3].|x"), ["df.loc[3].x", undefined, 11, 12]);
  same(at('df["heig|ht m"].x'), ["df", "height m", 5, 13]);
  same(at('df.groupby("a|")'), ["df.groupby", "a", 13, 14]);
  same(at("import numpy as n|p"), ["np", undefined, 17, 19]);
  const none = ["f(si|ze=3)", "def f|(a):", "def f(a|):", "from o|s import path", "# d|f", "x = 'd|f'", "re|turn", "|", "a | b"]; // prettier-ignore
  for (const n of none) same(at(n), null, n);
});
test("the call one writes the arguments of", () => {
  const at = (...cell: string[]) => {
    const c = callAt(...place(...cell));
    return c && [c.of, c.arg];
  };
  same(at("f(|"), ["f", 0]);
  same(at("f(1, g(2, 3), |"), ["f", 2]);
  same(at("f(1, [2, 3|"), ["f", 1]);
  same(at("net.fit(x, lr=|"), ["net.fit", "lr"]);
  same(at("f(1, ", "  'a, b|"), ["f", 1]);
  for (const none of ["f(1)|", "(1, |", "def f(|", "class A(|", "x[|", "# f(|"]) same(at(none), null, none);
});
test("magics, their options, and the words of a command", () => {
  const at = (...cell: string[]) => {
    const a = asideAt(...place(...cell));
    return a && [a.at, a.name, a.typed];
  };
  same(at("%|"), ["magic", "", "%"]);
  same(at("", "%%ti|"), ["magic", "", "%%ti"]);
  same(at("%timeit -|"), ["option", "timeit", "-"]);
  same(at("%cd da|"), ["word", "cd", "da"]);
  same(at('%cd "my da|'), ["word", "cd", "my da"]);
  same(at("!head -3 data/tr|"), ["word", "!", "data/tr"]);
  same(at("files = !ls da|"), ["word", "!", "da"]);
  same(at("%%writefile -a no|", "text"), ["word", "writefile", "no"]);
  for (const none of ["x = 5 %|", "%time df.|", "%timeit f(x|", "df.|"]) same(at(none), null, none);
  same(at("x = 1", "%%ti|"), null);
});
test("a call that takes the name of a file", () => {
  const takes = (cell: string) => takesFile(spotAt(...place(cell))?.calls?.[0]);
  for (const yes of ['open("|', 'pd.read_csv("da|', 'np.load("|', 'Path("|', 'plt.savefig(fname="|', 'df.to_csv("|'])
    ok(takes(yes), yes);
  for (const no of ['print("|', 'open("a", "|', 'pd.read_csv("a", sep="|', 'df.groupby("|']) ok(!takes(no), no);
});
test("each magic of the list is one that the session has", () => {
  const source = readFileSync(new URL("../native/cells/ocsr_cells/magics.py", import.meta.url), "utf8");
  const quiet = /^QUIET = .*$/m.exec(source)![0];
  for (const [kind, all] of Object.entries({ line: ofLine, cell }))
    for (const name of Object.keys(all))
      ok(new RegExp(`${kind}_${name}\\b|magic == "${name}"`).test(source) || quiet.includes(`"${name}"`), name);
});
test("odd text is read without an end or an error, and a long one at once", () => {
  const odd = ['f"{', 'f"{{', '"""', "((((", "))))", "\\", 'f"{x!r:{', "[", "lambda", "for", "import", "from x import (", "async", "é.", "🙂.", "x = = .", '"\\']; // prettier-ignore
  for (const a of odd)
    for (const b of odd)
      for (const f of [spotAt, namedAt, callAt]) {
        f([a + b, a, b], 3, b.length + 1);
        f([a + b + "."], 1, a.length + 2);
      }
  const long = Array.from({ length: 5000 }, (_, i) => `x${i} = f(x${i - 1}, "a", [1, 2])`);
  // The best of a few: another program may have had the processor.
  const times = [1, 2, 3, 4, 5].map(() => {
    const began = performance.now();
    spotAt([...long, "x1."], 5001, 4);
    return performance.now() - began;
  });
  ok(Math.min(...times) < 200 * patience, `${times}`);
});
