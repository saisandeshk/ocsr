// What each line of a Python program made when it ran last, written at its end: `h = self.emb(x)` made (32, 16, 32). It stays with
// its line while the file is written on, and goes when the line itself is changed.
import type * as M from "monaco-editor";
import type { Checked } from "../../../../shared/practice";
import type { RunState, Shape, Shapes } from "../../../../shared/types";
import { on } from "../../core/events.svelte";
import { prefs } from "../../core/prefs.svelte";
import { ide } from "../../ide/ide.svelte";
import "./shapes.css";

type Hint = Shape & { id?: string; shown?: boolean; run: string };
const GAP = "\u00a0\u00a0\u00a0";

/** One value: "(32, 16) int64". */
const value = ([, shape, type]: Shape["of"][number]) =>
  `${shape === "()" ? "one number" : shape}${type ? ` ${type}` : ""}`;
export function said(s: Shape): string {
  const values = s.of.map(value);
  const same = values.length > 1 && values.every((v) => v === values[0]);
  const names = s.of.map(([n]) => n);
  if (s.kind === "back") return `→ ${values[0]}`;
  if (s.kind === "given")
    return same ? `${names.join(", ")} ${values[0]}` : names.map((n, i) => `${n} ${values[i]}`).join(", ");
  // The names stand on the left of the line already, in the same order.
  if (same && values[0][0] === "(") return `each ${values[0]}`;
  return values.length === 1 || values.every((v) => /^\d+$/.test(v))
    ? values.join(", ")
    : names.map((n, i) => `${n} ${values[i]}`).join(", ");
}

/** The text at the end of a line, as the editor draws it. */
export const drawn = (s: Shape): M.editor.IModelDecorationOptions => ({
  showIfCollapsed: true,
  stickiness: 1,
  after: { content: GAP + said(s).slice(0, 110), inlineClassName: "shape-says", cursorStops: 3 as any },
});

class Hints {
  private files = new Map<string, Hint[]>();
  private run = "";

  /** A run of a program begins: what it says replaces what the last one said, line by line. */
  private begin(id: string) {
    this.run = id;
  }
  private hear(more: Shapes) {
    for (const [path, list] of Object.entries(more)) {
      const old = this.files.get(path) ?? [];
      const model = ide.model(path);
      const next = new Map(old.map((h) => [`${h.text}\n${h.line}\n${h.kind}`, h]));
      const taken = new Set<Hint>();
      for (const s of list) {
        const line = model ? this.find(model, s) : s.line;
        const there = old.find((h) => h.kind === s.kind && h.line === (line || s.line) && !taken.has(h));
        const hint: Hint = { ...s, line: line || s.line, id: there?.id, run: this.run };
        if (there) {
          next.delete(`${there.text}\n${there.line}\n${there.kind}`);
          taken.add(there);
        }
        next.set(`${hint.text}\n${hint.line}\n${hint.kind}`, hint);
      }
      this.files.set(path, [...next.values()]);
      if (model) this.draw(path, model);
    }
  }
  /** What the program did not come to this time is not known any more. */
  private end(id: string, main: string) {
    if (id !== this.run) return;
    for (const [path, list] of this.files) {
      const model = ide.model(path);
      const gone = list.filter((h) => h.run !== id);
      if (!gone.length || (path !== main && gone.length === list.length)) continue;
      if (model)
        model.deltaDecorations(
          gone.flatMap((h) => h.id ?? []),
          [],
        );
      this.files.set(
        path,
        list.filter((h) => h.run === id),
      );
    }
  }
  /** Where the line stands by now: the file may have been written on since the program began. */
  private find(model: M.editor.ITextModel, s: Shape): number {
    const has = (n: number) => n >= 1 && n <= model.getLineCount() && model.getLineContent(n).trim() === s.text;
    for (let d = 0; d < 300; d++) {
      if (has(s.line + d)) return s.line + d;
      if (has(s.line - d)) return s.line - d;
    }
    return 0;
  }
  draw(path: string, model: M.editor.ITextModel) {
    const list = this.files.get(path);
    if (!list) return;
    for (const h of list)
      h.shown = !!prefs.shapes && h.line <= model.getLineCount() && model.getLineContent(h.line).trim() === h.text;
    const ids = model.deltaDecorations(
      list.flatMap((h) => h.id ?? []),
      list.map((h) => {
        const line = Math.min(h.line, model.getLineCount());
        // The whole line, not its end: a line break that is typed there would take a mark at the end along.
        const range = {
          startLineNumber: line,
          startColumn: 1,
          endLineNumber: line,
          endColumn: model.getLineMaxColumn(line),
        };
        return {
          range,
          options: h.shown ? drawn(h) : { stickiness: 1 },
        };
      }),
    );
    list.forEach((h, i) => (h.id = ids[i]));
  }
  /** Somebody writes. A line that reads otherwise now may make something else. */
  private changed(path: string) {
    const model = ide.model(path);
    const list = this.files.get(path);
    if (!model || !list?.length) return;
    let turned = false;
    for (const h of list) {
      const at = h.id && model.getDecorationRange(h.id);
      if (at) h.line = at.startLineNumber;
      turned ||=
        h.shown !== (!!prefs.shapes && model.getLineContent(Math.min(h.line, model.getLineCount())).trim() === h.text);
    }
    if (turned) this.draw(path, model);
  }
  redraw() {
    for (const path of this.files.keys()) {
      const model = ide.model(path);
      if (model) this.draw(path, model);
    }
  }
  /** The same in words, for whoever answers a question about the code. */
  told(path: string, from: number, to: number) {
    return (this.files.get(path) ?? [])
      .filter((h) => h.shown && h.line >= from && h.line <= to)
      .sort((a, b) => a.line - b.line)
      .map((h) => `  ${h.line}: ${said(h)}`)
      .join("\n");
  }
  /** What a name held the last time: as the nearest line above says that made it, or the next one below. */
  private about(path: string, name: string, line: number): string {
    const all = (this.files.get(path) ?? []).filter((h) => h.shown && h.of.some((o) => o[0] === name));
    const above = all.filter((h) => h.line <= line).sort((a, b) => b.line - a.line)[0];
    const near = above ?? all.sort((a, b) => a.line - b.line)[0];
    return near ? value(near.of.find((o) => o[0] === name)!) : "";
  }
  listen() {
    on("running", (s: RunState) => this.begin(s.id));
    on("shapes", (more: Shapes) => this.hear(more));
    on("ran", (s: RunState) => this.end(s.id, s.path));
    let checks = 0;
    const check = ({ path, result }: { path: string; result: Checked }) => {
      if (!result.shapes) return;
      this.begin(`check ${++checks}`);
      this.hear(result.shapes);
      this.end(this.run, path);
    };
    on("checked", check);
    // A check from before says nothing about a program that has run since.
    on("recalled", (e) => !this.files.has(e.path) && check(e));
    // Whoever was on the front page only and comes back finds the same files open, with what stands in them.
    let ws = "";
    on("desk", ({ id }: { id: string }) => {
      if (id !== ws) this.files.clear();
      ws = id;
    });
    ide.onChange((path) => this.changed(path));
    let ready = false;
    on("ide", () => {
      if (ready || !ide.monaco) return;
      ready = true;
      ide.monaco.languages.registerHoverProvider("python", {
        provideHover: (model, at) => {
          const path = ide.pathOf(model.uri);
          const word = path && this.files.has(path) ? model.getWordAtPosition(at) : null;
          if (!word) return null;
          // `self.head` is another name than `head`.
          const before = /(?:[A-Za-z_]\w*\.)*$/.exec(
            model.getLineContent(at.lineNumber).slice(0, word.startColumn - 1),
          )![0];
          const held = this.about(path!, before + word.word, at.lineNumber);
          return held ? { contents: [{ value: `\`${held}\` when it ran last` }] } : null;
        },
      });
      // A file that is opened after the run.
      ide.monaco.editor.onDidCreateModel((model) => {
        const path = ide.pathOf(model.uri);
        const list = path && this.files.get(path);
        if (!list) return;
        for (const h of list) h.id = undefined;
        queueMicrotask(() => {
          for (const h of list) h.line = this.find(model, h) || h.line;
          this.draw(path, model);
        });
      });
    });
    $effect.root(() => {
      $effect(() => {
        prefs.shapes;
        this.redraw();
      });
    });
  }
}
export const hints = new Hints();
