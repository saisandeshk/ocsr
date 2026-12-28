// Running code: the Run button, the output, the problems, and the assembly beside the code.
import { CircleAlert, SquareTerminal } from "@lucide/svelte";
import { langOf } from "../../../../shared/syntax";
import { command, run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { registerPanel, registerSlot } from "../../core/registry";
import { ide } from "../../ide/ide.svelte";
import "./marks.css";
import { problems } from "./problems.svelte";
import { onTables, runner, ways } from "./run.svelte";
import "./tasks";

const asm = () => import("./Asm.svelte");
const shows = new Set(["c", "cpp", "rust", "zig"]);
const source = () => {
  const p = ide.active;
  return p && !ide.tab?.virtual && shows.has(langOf(p)) ? p : null;
};
registerPanel({
  id: "output",
  title: "Output",
  icon: SquareTerminal,
  order: 10,
  load: () => import("./Output.svelte"),
});
registerPanel({
  id: "problems",
  title: "Problems",
  icon: CircleAlert,
  order: 40,
  load: () => import("./Problems.svelte"),
  badge: () => problems.errors + problems.warnings || null,
});
registerSlot({ place: "run", id: "run", order: 10, load: () => import("./RunButton.svelte") });
registerSlot({
  place: "status",
  id: "problems",
  order: 10,
  load: () => import("./Count.svelte"),
  when: () => problems.list.length > 0,
});

const here = () => !!desk.ws;
/** A file that only holds tests does nothing when it runs, so running it means running them. */
const tests = () => {
  const p = ide.active ?? "";
  if (p.endsWith("_test.go")) return true;
  const text = /\.zig$|(^|\/)(test_[^/]*|[^/]*_test)\.py$/.test(p) && ide.model(p)?.getValue();
  if (!text) return false;
  return p.endsWith(".zig")
    ? /^test\b/m.test(text) && !/\bpub\s+fn\s+main\b/.test(text)
    : /^\s*(async )?def test|^class Test/m.test(text) && !text.includes("__main__");
};
const sql = () => !!runner.path && langOf(runner.path) === "sql";
/** Of a query that goes to the workspace's own database, and not to the tables of a problem. */
const database = () => sql() && !onTables(runner.path!);
command(
  {
    id: "run.go",
    title: "Run this file",
    group: "Run",
    keys: "Mod+Enter",
    when: () => here() && !ways.has(ide.lang),
    run: () => (tests() ? run("check") : runner.run()),
  },
  {
    id: "run.stop",
    title: "Stop the program",
    group: "Run",
    keys: "Shift+F5",
    when: () => here() && runner.busy,
    run: () => runner.stop(),
  },
  {
    id: "run.check",
    title: "Run and check the memory",
    also: "leak sanitizer valgrind",
    group: "Run",
    when: () => here() && !!runner.path && ["c", "cpp"].includes(langOf(runner.path)),
    run: () => {
      runner.option({ sanitize: "address" });
      return runner.run();
    },
  },
  {
    id: "run.box",
    title: "Give the input in a box, or type it",
    group: "Run",
    when: () => here() && !!runner.path && !sql(),
    run: () => {
      runner.keep({ box: !runner.kept().box });
      ide.show("output");
    },
  },
  {
    id: "run.asm",
    title: "Show the assembly",
    also: "disassembly",
    group: "Run",
    keys: "Alt+A",
    when: () => here() && (!!source() || ide.isOpen("asm")),
    run: () => {
      if (ide.isOpen("asm") && !source()) return ide.close("asm");
      const path = source()!;
      ide.openView("asm", { title: "Assembly", beside: true, focus: false, load: asm, props: { path } });
    },
  },
  {
    id: "run.bookshop",
    title: "Load the Bookshop into this workspace's database",
    group: "Run",
    when: () => here() && database(),
    run: () => runner.database("bookshop"),
  },
  {
    id: "run.empty",
    title: "Empty this workspace's database",
    group: "Run",
    when: () => here() && database(),
    run: () => runner.database("empty"),
  },
  {
    id: "run.task",
    title: "Run a command of this project",
    also: "task build make cargo npm test target script",
    group: "Run",
    keys: "Mod+Shift+B",
    when: here,
    run: () => run("palette.open", "", "tasks"),
  },
  {
    id: "run.output",
    title: "Output",
    also: "console panel",
    group: "Run",
    when: here,
    run: () => ide.toggle("output"),
  },
  {
    id: "problems.show",
    title: "Problems",
    also: "errors warnings diagnostics panel",
    group: "Run",
    keys: "Mod+Shift+M",
    when: here,
    run: () => ide.toggle("problems"),
  },
  {
    id: "problems.next",
    title: "Next problem",
    also: "error warning",
    group: "Run",
    keys: "F8",
    when: here,
    run: () => problems.step(1),
  },
  {
    id: "problems.previous",
    title: "Previous problem",
    also: "error warning",
    group: "Run",
    keys: "Shift+F8",
    when: here,
    run: () => problems.step(-1),
  },
);
runner.listen();

let ready = false;
on("ide", () => {
  if (ready || !ide.monaco) return;
  ready = true;
  void import("./editor").then((m) => m.teach(ide.monaco!));
});
