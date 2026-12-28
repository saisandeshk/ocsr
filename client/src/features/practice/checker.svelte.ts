// Checking the file in front: what there is to check it with, the last result for each file, and what comes after passing.
import type { Checkable, Checked, Growth, Kept, OwnCase, Result } from "../../../../shared/practice";
import { langOf } from "../../../../shared/syntax";
import { traced } from "../../../../shared/trace/protocol";
import { api } from "../../core/api";
import { commands, run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { emit, on } from "../../core/events.svelte";
import { fail, toast } from "../../core/toast.svelte";
import { compareWith } from "../../ide/compare";
import { ide } from "../../ide/ide.svelte";
import { labs } from "../labs/labs.svelte";
import { runner } from "../run/run.svelte";

/** The editor keeps the ends of lines and the mark at the start of a file to itself. */
const plain = (text: string) => text.replace(/^\ufeff/, "").replace(/\r\n/g, "\n");

class Checker {
  /** What each file can be checked with. undefined: not asked yet. */
  known = $state<Record<string, Checkable | undefined>>({});
  results = $state.raw<Record<string, Checked>>({});
  /** The text that each result is about, and when it was checked if that was before this window. */
  private about = $state.raw<Record<string, { code?: string; at?: number }>>({});
  /** Files that were written on since their check. */
  private changed = $state.raw<ReadonlySet<string>>(new Set());
  busy = $state(false);
  failed = $state("");
  watch = $state(false);
  began = $state(0);
  private last = $state("");
  private stop: AbortController | null = null;
  /** How the time of what was checked grows, which comes after the check. `g` is null while it is measured. */
  private grown = $state.raw<Record<string, { of: Checked; g?: Growth | null }>>({});
  private measuring: AbortController | null = null;
  private timer = 0;
  /** The file Check means now: the one in front, or the one checked last while its tests are being read. */
  path = $derived.by(() => {
    const p = ide.active;
    if (!p || ide.tab?.virtual) return this.last;
    if (this.known[p] || this.own(p).length || !this.last) return p;
    return /(^|\/)(tests?|_load|conftest|cases_runtime|problem)\b/.test(p) &&
      p.startsWith(this.last.split("/").slice(0, -1).join("/"))
      ? this.last
      : p;
  });
  what = $derived(this.path ? this.known[this.path] : null);
  now = $derived(this.path ? this.results[this.path] : undefined);
  /** undefined: there is nothing to say about it. */
  growth = $derived.by((): Growth | null | undefined => {
    const x = this.grown[this.path];
    if (this.now?.grows) return this.now.grows !== true ? this.now.grows : x?.of === this.now ? x.g : undefined;
  });
  /** The code has changed since: what the tests said was about another text. */
  stale = $derived(!!this.now && this.changed.has(this.path));
  /** When it was checked, if that is not from just now. */
  at = $derived(this.now && this.about[this.path]?.at);
  has = $derived(!!this.path && (!!this.what || this.own(this.path).length > 0));

  /** Whether the time machine can follow a test of this file: it needs a program it can record, and tests that have a run of their own. */
  traced = $derived(!!commands["trace.record"] && !this.what?.langs && traced.has(langOf(this.path ?? "")));

  /** Whether there is a result for the text as it is now. */
  holds = (path: string) => !!this.results[path] && !this.changed.has(path);
  own(path: string): OwnCase[] {
    return desk.ws?.ide.cases?.[path] ?? [];
  }
  keep(list: OwnCase[], path = this.path) {
    if (desk.ws && path) desk.set({ ide: { ...desk.ws.ide, cases: { ...desk.ws.ide.cases, [path]: list } } });
  }
  private asking = new Map<string, Promise<void>>();
  /** Asks what there is to check a file with, once. Whoever waits for it waits for the answer that is on its way. */
  look(path: string) {
    if (desk.ws && !(path in this.known)) {
      const p: Promise<void> = this.ask(path, desk.ws.id).finally(() => {
        if (this.asking.get(path) === p) this.asking.delete(path);
      });
      this.asking.set(path, p);
    }
    return this.asking.get(path);
  }
  /** For whoever asks for a check while that is still on its way, as right after a problem was started. */
  async find(path: string) {
    this.busy = true;
    await this.look(path);
    this.busy = false;
  }
  private async ask(path: string, ws: string) {
    this.known[path] = undefined;
    try {
      const c = await api.get<Checkable>(`/check/${ws}?path=${encodeURIComponent(path)}`);
      if (desk.ws?.id !== ws) return;
      this.known[path] = c;
      if (c?.last && !this.results[path]) await this.recall(ws, path, c.last);
    } catch {
      // Nothing to check it with, or no answer. Asked again later, and not at once: this is asked whenever a file is in front.
      const { known } = this;
      setTimeout(() => delete known[path], 10_000);
    }
  }

  /** What a check said before the desk or the window was started again. */
  private async recall(ws: string, path: string, { at, code, result }: Kept) {
    const now = await ide.text(path);
    if (desk.ws?.id !== ws || this.results[path]) return;
    this.results = { ...this.results, [path]: result };
    this.about = { ...this.about, [path]: { code, at } };
    this.compare(path, now);
    emit("recalled", { path, result });
    if (result.grows === true && !this.changed.has(path)) void this.measure(ws, path, result);
    if (!runner.state && !this.changed.has(path) && result.problems?.length) runner.report(result.problems);
  }
  /** Whether a file still reads as it did when it was checked. Taken back, a change is none. */
  private compare(path: string, now = ide.model(path)?.getValue()) {
    const was = this.about[path]?.code;
    const other = was !== undefined && now !== undefined && plain(now) !== plain(was);
    if (other === this.changed.has(path)) return;
    const next = new Set(this.changed);
    if (other) next.add(path);
    else next.delete(path);
    this.changed = next;
  }

  private async measure(ws: string, path: string, of: Checked) {
    this.measuring?.abort();
    const { signal } = (this.measuring = new AbortController());
    const say = (g?: Growth | null) => (this.grown = { ...this.grown, [path]: { of, g } });
    say(null);
    say((await api.post<Growth | null>(`/growth/${ws}`, { path }, { signal }).catch(() => null)) ?? undefined);
  }
  /** Lets the time machine record a test: this one, or the first that fails now, or the first. */
  async trace(t?: Result) {
    const { path } = this;
    if (!path) return;
    if (!t) {
      await this.check(path, false);
      const all = this.results[path]?.results.filter((x) => x.id !== "end" && x.ok !== null) ?? [];
      t = all.find((x) => x.ok === false) ?? all[0];
    }
    if (!t) return ide.show("tests"); // it says why there is none
    const { id, name, call, got, want } = t;
    const error = t.ok ? undefined : (t.error ?? t.message);
    await run("trace.record", path, { id, name, call, got, want, error, input: t.given?.input });
  }
  async check(path = this.path, show = true) {
    if (!desk.ws || !path) return;
    // A lab that is judged by a score or a rubric has a program of its own for that.
    const lab = this.known[path]?.lab;
    if (lab && !lab.tests) {
      if (show && ide.panel !== "tests") ide.show("tests");
      return labs.judge(lab.ref, "test");
    }
    this.stop?.abort();
    this.measuring?.abort();
    const stop = (this.stop = new AbortController());
    this.last = path;
    this.busy = true;
    this.failed = "";
    this.began = performance.now();
    if (show && ide.panel !== "tests") ide.show("tests");
    await ide.saveAll();
    const code = ide.model(path)?.getValue();
    try {
      const was = this.results[path];
      const r = await api.post<Checked>(
        `/check/${desk.ws.id}`,
        { path, cases: $state.snapshot(this.own(path)) },
        { signal: stop.signal },
      );
      if (this.stop !== stop) return;
      this.results = { ...this.results, [path]: r };
      this.about = { ...this.about, [path]: { code } };
      this.compare(path);
      if (r.grows) void this.measure(desk.ws.id, path, r);
      emit("checked", { path, result: r });
      runner.report(r.problems ?? []);
      ide.unmark("check");
      const bad = r.results.find((x) => x.ok === false && x.own);
      if (bad?.own)
        ide.mark("check", bad.own.path, [
          { line: bad.own.line, whole: true, class: "crash" },
          {
            line: bad.own.line,
            // What is only too slow is not wrong.
            after: [
              bad.error ?? (/^(Stopped after|The answer is right)/.test(bad.message ?? "") ? "" : "Wrong here"),
              bad.message?.split("\n")[0].slice(0, 120),
            ]
              .filter(Boolean)
              .join(": "),
            afterClass: "crash-says",
          },
        ]);
      if (r.again)
        toast(`Built again. ${r.title ?? "It"} comes back in ${r.again.in}`, {
          kind: "ok",
          action: { label: "Then and now", run: async () => (await import("../review/again")).compareAgain(path) },
        });
      // With the tests in front, that they all pass is said there.
      else if (r.ref && r.total && r.passed === r.total && was?.passed !== was?.total && ide.panel !== "tests")
        toast(`${r.title ?? "It"} is done`, { kind: "ok" });
    } catch (e: any) {
      if (e?.name !== "AbortError" && this.stop === stop) this.failed = e.message;
    } finally {
      if (this.stop === stop) {
        this.busy = false;
        this.stop = null;
      }
    }
  }
  cancel() {
    this.stop?.abort();
    this.stop = null;
    this.busy = false;
  }
  /** The finished solution beside yours, once you ask for it. */
  async solution(ref = this.what?.ref, path = this.path) {
    if (!ref || !path) return;
    try {
      const { files } = await api.get<{ files: { path: string; text: string }[] }>(`/doc/${ref}/solution`);
      const f = files.find((x) => x.path === path.split("/").pop()) ?? files[0];
      if (!f) return void toast("There is no reference solution for this.");
      // Yours may be in another language than the one that ours was written in. Then there is nothing to hold side by side.
      if (langOf(f.path) !== langOf(path))
        return void (await ide.openVirtual("solution:" + ref, {
          title: `The reference, ${f.path}`,
          text: f.text,
          readonly: true,
          beside: true,
        }));
      compareWith("solution:" + ref, "The reference and yours", {
        path,
        left: { label: "The reference", text: f.text },
        line: 1,
      });
    } catch (e) {
      fail(e);
    }
  }
  /** What the program printed just now becomes what it should print. */
  async fromRun() {
    if (!desk.ws || !this.path) return;
    try {
      const { path, text } = await api.get<{ path: string; text: string }>(`/run/${desk.ws.id}/output`);
      const k = desk.ws.ide.run?.[path];
      if (path !== this.path) return void toast(`Run ${this.path.split("/").pop()} first.`);
      this.keep([
        ...this.own(path),
        {
          stdout: text.replace(/\x1b\[[\d;?]*[a-zA-Z]/g, "").replace(/\r/g, ""),
          ...(k?.args ? { args: k.args } : {}),
          ...(k?.box && k.stdin ? { stdin: k.stdin } : {}),
        },
      ]);
    } catch (e) {
      fail(e);
    }
  }
  async install(modules: string[]) {
    this.busy = true;
    try {
      await api.post("/python/add", { modules, workspace: desk.ws!.id, path: this.path });
      this.busy = false;
      await this.check();
    } catch (e) {
      this.busy = false;
      fail(e);
    }
  }
  listen() {
    // Whoever was on the front page only and comes back finds what was said.
    let ws = "";
    on("desk", ({ id }: { id: string }) => {
      this.known = {};
      if (id === ws) return;
      ws = id;
      this.results = {};
      this.about = {};
      this.changed = new Set();
      this.last = "";
      this.failed = "";
    });
    on("files", () => {
      for (const p of Object.keys(this.known)) if (!this.known[p]) delete this.known[p];
      const p = ide.active;
      if (p && !ide.tab?.virtual) void this.look(p);
    });
    on("saved", ({ path }) => {
      if (
        !this.watch ||
        !this.path ||
        path.split("/").slice(0, -1).join("/") !== this.path.split("/").slice(0, -1).join("/")
      )
        return;
      clearTimeout(this.timer);
      this.timer = window.setTimeout(() => void this.check(), 150);
    });
    ide.onChange((path) => {
      if (!this.results[path]) return;
      ide.unmark("check");
      this.compare(path);
    });
    $effect.root(() => {
      $effect(() => {
        const p = ide.active;
        if (p && desk.ws && !ide.tab?.virtual) void this.look(p);
      });
    });
  }
}
export const checker = new Checker();
