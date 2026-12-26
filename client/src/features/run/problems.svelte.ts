// One list of what is wrong, whoever found it, and moving through it.
import type { Problem } from "../../../../shared/types";
import { toast } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import { echo, runner } from "./run.svelte";

const rank = { error: 0, warning: 1, info: 2, hint: 3 };
export const listed = (a: Problem, b: Problem) =>
  a.path === b.path && a.line === b.line && a.column === b.column && a.message === b.message;
/** The first mistake of a build, in the words that the editor has for it: where a language server marks the same, it speaks there. */
export function first(list: Problem[] = []): Problem | undefined {
  const p = list.find((x) => x.severity === "error") ?? list[0];
  return p && (ide.problems.find((o) => !list.includes(o) && echo(o, p)) ?? p);
}
class Problems {
  /** Without what two sources say alike, the file in front first, then by place. */
  list = $derived.by(() => {
    const own = new Set(runner.problems);
    const others = ide.problems.filter((p) => !own.has(p));
    const front = ide.active;
    return ide.problems
      .filter((p) => p.severity !== "hint" && !(own.has(p) && others.some((o) => echo(o, p))))
      .sort(
        (a, b) =>
          Number(b.path === front) - Number(a.path === front) ||
          a.path.localeCompare(b.path) ||
          a.line - b.line ||
          rank[a.severity] - rank[b.severity] ||
          a.column - b.column,
      );
  });
  errors = $derived(this.list.filter((p) => p.severity === "error").length);
  warnings = $derived(this.list.filter((p) => p.severity === "warning").length);
  /** The one looked at last. */
  at = $state.raw<Problem | null>(null);
  /** Goes to the next one from the cursor on. Errors first: warnings wait until there are none. */
  async step(d: 1 | -1) {
    const all = this.errors ? this.list.filter((p) => p.severity === "error") : this.list;
    if (!all.length) return void toast("No problems");
    const { line, column } = ide.cursor;
    const here = ide.active;
    const now = this.at ? all.findIndex((p) => listed(p, this.at!)) : -1;
    const on = now >= 0 && all[now].path === here && all[now].line === line;
    let i = now;
    if (!on) {
      const after = all.findIndex((p) => p.path !== here || p.line > line || (p.line === line && p.column > column));
      i = d > 0 ? (after < 0 ? 0 : after) : (after < 0 ? all.length : after) - 1;
    } else i += d;
    const p = all[(i + all.length) % all.length];
    this.at = p;
    await ide.open(p.path, { line: p.line, column: p.column });
    setTimeout(() => ide.editor?.trigger("ocsr", "editor.action.showHover", { focus: "noAutoFocus" }), 60);
  }
}
export const problems = new Problems();
