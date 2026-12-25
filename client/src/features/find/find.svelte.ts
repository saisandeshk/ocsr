// The search through all files: what is asked, what was found, and which row is current. It outlives the panel, so
// F4 goes on through the results while the panel is closed.
import { flushSync } from "svelte";
import type { Findings, FoundLine, Query } from "../../../../shared/types";
import { api } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { fail, toast } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";

/** A file heading, or one line with matches in it. */
export type Row = { path: string; count: number; line?: undefined } | { path: string; line: FoundLine };
export const keyOf = (r: Row) => (r.line ? `${r.path}:${r.line.line}` : r.path);

class Find {
  text = $state("");
  to = $state("");
  files = $state("");
  case = $state(false);
  word = $state(false);
  regex = $state(false);
  replacing = $state(false);
  out = $state.raw<Findings | null>(null);
  wrong = $state("");
  busy = $state(false);
  /** Files folded away, and what a replacement leaves alone ("path" or "path:line"). */
  shut = $state.raw(new Set<string>());
  left = $state.raw(new Set<string>());
  at = $state("");
  /** Counts up when the panel should take the focus. */
  asked = $state(0);
  rows = $derived.by(() => {
    const out: Row[] = [];
    for (const f of this.out?.files ?? []) {
      if (this.left.has(f.path)) continue;
      const lines = f.lines.filter((l) => !this.left.has(`${f.path}:${l.line}`));
      if (!lines.length) continue;
      out.push({ path: f.path, count: lines.reduce((n, l) => n + l.spans.length, 0) });
      if (!this.shut.has(f.path)) for (const line of lines) out.push({ path: f.path, line });
    }
    return out;
  });
  count = $derived(this.rows.reduce((n, r) => n + (r.line ? 0 : (r as { count: number }).count), 0));
  places = $derived(this.rows.reduce((n, r) => n + (r.line ? 0 : 1), 0));
  private timer = 0;
  private stop = new AbortController();
  private last = "";

  open(text?: string, replacing = this.replacing) {
    const s = ide.selection();
    if (text !== undefined) this.text = text;
    else if (s?.text && !s.text.includes("\n"))
      this.text = this.regex ? s.text.replace(/[\\^$.*+?()[\]{}|]/g, "\\$&") : s.text;
    this.replacing = replacing;
    ide.show("find");
    this.asked++;
    this.soon(0);
    // Drawn now, not a moment later: the next key belongs to the box.
    flushSync();
  }
  /** What the server is asked. In the box for files, a ! leaves something out. */
  private query(): Query {
    const parts = this.files
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    return {
      text: this.text,
      case: this.case,
      word: this.word,
      regex: this.regex,
      include: parts.filter((p) => !p.startsWith("!")).join(","),
      exclude: parts
        .filter((p) => p.startsWith("!"))
        .map((p) => p.slice(1))
        .join(","),
      ...(this.replacing ? { to: this.to } : {}),
    };
  }
  soon(ms = 160) {
    clearTimeout(this.timer);
    this.timer = window.setTimeout(() => void this.go(), ms);
  }
  async go() {
    this.stop.abort();
    const stop = (this.stop = new AbortController());
    if (!this.text || !desk.ws) {
      this.out = null;
      this.wrong = "";
      this.busy = false;
      return;
    }
    const q = this.query();
    const asked = JSON.stringify({ ...q, to: undefined });
    if (asked !== this.last) {
      this.last = asked;
      this.left = new Set();
      this.shut = new Set();
    }
    this.busy = true;
    // The search reads the disk, so what was just typed has to be there first.
    try {
      await ide.saveAll();
      if (stop.signal.aborted) return;
      const out = await api.post<Findings>(`/workspaces/${desk.ws.id}/find`, q, { signal: stop.signal });
      if (stop.signal.aborted) return;
      this.out = out;
      this.wrong = "";
      if (!this.rows.some((r) => keyOf(r) === this.at)) this.at = "";
    } catch (e: any) {
      if (stop.signal.aborted) return;
      this.wrong = e.message;
    } finally {
      if (this.stop === stop) this.busy = false;
    }
  }
  show(r: Row, focus: boolean, beside = false) {
    this.at = keyOf(r);
    if (!r.line) {
      this.fold(r.path);
      return;
    }
    const s = r.line.spans[0];
    void ide.open(r.path, {
      line: r.line.line,
      column: (s?.start ?? 0) + 1,
      endLine: r.line.line,
      endColumn: (s?.end ?? 0) + 1,
      preview: !focus,
      focus,
      beside,
    });
  }
  fold(path: string) {
    const s = new Set(this.shut);
    if (!s.delete(path)) s.add(path);
    this.shut = s;
  }
  step(by: number) {
    const l = this.rows.filter((r) => r.line);
    const i = l.findIndex((r) => keyOf(r) === this.at);
    const r = l[i < 0 ? (by > 0 ? 0 : l.length - 1) : (i + by + l.length) % l.length];
    if (r) this.show(r, true);
  }
  leave(r: Row) {
    this.left = new Set(this.left).add(keyOf(r));
  }
  /** Replaces everything still listed, or only one line or file. */
  async replace(only?: Row) {
    const q = { ...this.query(), to: this.to };
    const id = desk.ws!.id;
    const others = !only
      ? []
      : (this.out?.files ?? []).flatMap((f) =>
          f.path !== only.path
            ? [f.path]
            : only.line
              ? f.lines.filter((l) => l.line !== only.line!.line).map((l) => `${f.path}:${l.line}`)
              : [],
        );
    await ide.saveAll();
    const r = await api.post(`/workspaces/${id}/replace`, { ...q, skip: [...this.left, ...others] });
    await this.go();
    if (!r.count) return;
    toast(
      `Replaced ${r.count.toLocaleString("en")} in ${r.files.length === 1 ? r.files[0].split("/").pop() : r.files.length + " files"}`,
      {
        ms: 12_000,
        action: {
          label: "Undo",
          run: async () => {
            try {
              const u = await api.post(`/workspaces/${id}/replace/undo`, { undo: r.undo });
              if (u.kept.length) toast(`${u.kept.join(", ")} changed since and was left as it is.`, { kind: "bad" });
              await this.go();
            } catch (e) {
              fail(e);
            }
          },
        },
      },
    );
  }
}
export const find = new Find();
on("desk", () => {
  find.out = null;
  find.left = new Set();
  find.at = "";
});
on("files", (e) => {
  if (e.workspace === desk.ws?.id && find.text && ide.panel === "find") find.soon(500);
});
