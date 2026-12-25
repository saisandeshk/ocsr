// What a program cost the last time it was counted, and the time before: read from the server, drawn beside the code of every
// editor that shows one of its files.
import type { Cost, Fn } from "../../../../shared/cost";
import { NEAR, TIME, WORK, WRONG } from "../../../../shared/cost";
import { langOf } from "../../../../shared/syntax";
import { api } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { prefs, setPref } from "../../core/prefs.svelte";
import { fail } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import { runner } from "../run/run.svelte";
import { Gutter, type Row } from "./gutter";
import { change, of, say, shown, type Metric } from "./say";

const counts = new Set(["c", "cpp", "asm", "rust", "zig", "python"]);
class Costs {
  now = $state.raw<Cost | null>(null);
  /** The time before, of the same program, or the one that was pinned to compare with. */
  before = $state.raw<Cost | null>(null);
  pinned = $state(false);
  /** The files as they were when they were counted. */
  private texts = new Map<string, string[]>();
  private olds = new Map<string, string[]>();
  private gutters = new Map<object, { g: Gutter; path: string }>();
  /** The cursor's line, in which file. */
  at = $state.raw<{ path: string; line: number } | null>(null);
  metric = $derived.by<Metric>(() => {
    const chosen = (prefs.cost as { metric?: Metric } | undefined)?.metric ?? "work";
    if (this.now?.kind === "times") return chosen === "times" ? "times" : "time";
    return chosen === "time" || chosen === "times" ? "work" : chosen;
  });
  cache = $derived<"real" | "book">((prefs.cost as { cache?: "book" } | undefined)?.cache ?? "real");
  counting = $derived(runner.busy && runner.state?.message === "Counting");

  can = (path: string | null | undefined): path is string => !!path && counts.has(langOf(path));
  set(change: { metric?: Metric; cache?: "real" | "book" }) {
    setPref("cost", { ...(prefs.cost as object), ...change });
  }
  async count(path = this.can(runner.path) ? runner.path : this.now?.path) {
    if (!this.can(path)) return;
    await runner.run(path, { count: this.cache });
  }
  /** Keeps this result to compare the next ones with, or lets go of it. */
  pin() {
    this.pinned = !this.pinned;
    if (this.pinned) {
      this.before = this.now;
      this.olds = new Map(this.texts);
    } else this.before = null;
    this.draw();
  }
  private async load(id: string) {
    const ws = desk.ws?.id;
    try {
      const c = await api.get<Cost>("/cost/" + id);
      if (desk.ws?.id !== ws) return;
      if (!this.pinned) {
        const same = this.now?.path === c.path && this.now.kind === c.kind;
        this.before = same ? this.now : null;
        this.olds = same ? this.texts : new Map();
      }
      this.texts = new Map();
      await Promise.all(Object.keys(c.files).map(async (p) => this.texts.set(p, (await ide.text(p)).split("\n"))));
      this.now = c;
      this.draw();
      if (ide.panel === "output") ide.show("cost");
    } catch (e) {
      fail(e);
    }
  }
  clear() {
    this.now = this.before = null;
    this.pinned = false;
    this.texts.clear();
    this.draw();
  }

  /* ── Beside the code ───────────────────────────────────────────────────── */

  /** What a line of now cost the time before: the line that reads the same, the nearest one if there are several. */
  private old(path: string, line: number): number | undefined {
    const c = this.before;
    const was = this.olds.get(path);
    const text = this.texts.get(path)?.[line - 1]?.trim();
    if (!c || !was || !text) return undefined;
    let best: number | undefined;
    let far = Infinity;
    for (const [n, s] of c.files[path] ?? [])
      if (was[n - 1]?.trim() === text && Math.abs(n - line) < far) {
        far = Math.abs(n - line);
        best = of(s, this.metric);
      }
    return best;
  }
  rows(path: string): Row[] {
    const c = this.now;
    if (!c?.files[path]) return [];
    const m = this.metric;
    const whole = of(c.total, m) || 1;
    const top = Math.max(1, ...Object.values(c.files).flatMap((f) => f.map(([, s]) => of(s, m))));
    return c.files[path].flatMap(([line, s]) => {
      const n = of(s, m);
      // A thousandth of the whole is not worth a look, unless the file is small and that is all there is.
      if (!n || (n * 2000 < whole && n < 20)) return [];
      return [{ line, text: shown(n, m), share: n / whole, length: n / top, change: change(n, this.old(path, line)) }];
    });
  }
  say = (path: string, line: number) => (this.now ? say(this.now, path, line, this.texts.get(path) ?? []) : []);
  draw() {
    for (const [, x] of this.gutters) x.g.show(this.rows(x.path), this.texts.get(x.path) ?? []);
  }
  /** Goes to a function of the reader's own. */
  go(f: Fn, focus = true) {
    if (f.path && f.line) void ide.open(f.path, { line: f.line, focus });
  }

  listen() {
    ide.onEditor((_, e) => {
      const path = () => {
        const m = e.getModel();
        return (m && ide.pathOf(m.uri)) || "";
      };
      const g = new Gutter(e, {
        high: () => e.getOption(ide.monaco!.editor.EditorOption.lineHeight),
        about: (line) => this.say(path(), line),
        pick: (line) => {
          e.setPosition({ lineNumber: line, column: 1 });
          e.focus();
          ide.show("cost");
        },
      });
      const x = { g, path: path() };
      this.gutters.set(e, x);
      const look = () => {
        x.path = path();
        g.show(this.rows(x.path), this.texts.get(x.path) ?? []);
      };
      e.onDidChangeModel(look);
      e.onDidChangeCursorPosition((c) => (this.at = { path: x.path, line: c.position.lineNumber }));
      e.onDidDispose(() => this.gutters.delete(e));
      look();
    });
    on("desk", () => this.clear());
    $effect.root(() => {
      $effect(() => {
        const id = runner.state?.phase === "done" ? runner.state.cost : undefined;
        if (id && id !== this.now?.id) void this.load(id);
      });
      $effect(() => {
        void [this.metric, this.before];
        this.draw();
      });
    });
  }
  /** The metrics there are for this kind of count. */
  metrics = $derived.by(() =>
    this.now?.kind === "times"
      ? ([
          { value: "time", label: "Time" },
          { value: "times", label: "Times" },
        ] as const)
      : ([
          { value: "work", label: "Instructions" },
          { value: "near", label: "Cache misses" },
          { value: "wrong", label: "Wrong guesses" },
        ] as const),
  );
}
export const costs = new Costs();
export const columns: Partial<Record<Metric, number>> = { work: WORK, near: NEAR, wrong: WRONG, time: TIME };
