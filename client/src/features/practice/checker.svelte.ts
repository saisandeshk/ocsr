// Checking the file in front: what there is to check it with, the last result for each file, and what comes after passing. A lab is
// checked as a whole, whichever of its files is in front, and goes by the name of its folder here, as if that were a file.
import { placeOf } from "../../../../shared/labs";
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
const isLab = (path: string) => /^labs\/[A-Z0-9]{2,4}$/.test(path);
type Of = {
  code?: string;
  at?: number;
  /** A lab: the last attempt that there was then, if that was known. */ tried?: number;
  /** A lab: the folder that is judged, the texts of its files that were open then, and which of its files are others by now. */
  under?: string;
  texts?: Map<string, string>;
  other?: Set<string>;
};

class Checker {
  /** What each file can be checked with. undefined: not asked yet. */
  known = $state<Record<string, Checkable | undefined>>({});
  results = $state.raw<Record<string, Checked>>({});
  /** The text that each result is about, and when it was checked if that was before this window. */
  private about = $state.raw<Record<string, Of>>({});
  /** Files that were written on since their check. */
  private changed = $state.raw<ReadonlySet<string>>(new Set());
  /** What is being checked just now. */
  checking = $state("");
  private trouble = $state.raw<{ path: string; says: string } | null>(null);
  watch = $state(false);
  began = $state(0);
  private last = $state("");
  private stop: AbortController | null = null;
  /** How the time of what was checked grows, which comes after the check. `g` is null while it is measured. */
  private grown = $state.raw<Record<string, { of: Checked; g?: Growth | null }>>({});
  private measuring: AbortController | null = null;
  private timer = 0;
  /** The lab whose page is open here, once it was begun. */
  private page = $derived.by(() => {
    const x = desk.source?.kind === "lab" ? labs.of(desk.source.ref) : undefined;
    return x && x.course === desk.ws?.labs && labs.begun(x.ref) ? placeOf(x.id) : "";
  });
  /** What Check and its keys mean by themselves: the file in front, or the lab it belongs to. Where there is nothing to check that with,
   *  the lab whose page is open, or what was checked last, while its tests are being read. */
  meant = $derived.by(() => {
    const p = ide.active;
    const { page, last } = this;
    if (!p) return page || last;
    if (ide.tab?.virtual) {
      const [, course, id] = /^lab-tests:lab\/([^/]+)\/([^:]+):/.exec(p) ?? [];
      if (id && course === desk.ws?.labs) return placeOf(id);
      return last && !isLab(last) ? last : page || last;
    }
    const c = this.known[p];
    // The library that grows belongs to every lab that is written in it.
    if (c?.lab) return this.known[page]?.lab?.under === c.lab.under ? page : placeOf(c.lab.ref);
    if (c || this.own(p).length) return p;
    const [, near] = (c === undefined && /^(labs\/[A-Z0-9]{2,4})\/(?!.*\btest_)/.exec(p)) || [];
    if (near || page || !last) return near || page || p;
    return /(^|\/)(tests?|_load|conftest|cases_runtime|problem)\b/.test(p) &&
      p.startsWith(last.split("/").slice(0, -1).join("/"))
      ? last
      : p;
  });
  /** Something else that was asked for, as with the button on the page of a lab. It counts while the same file and page are in front. */
  private named = $state.raw<{ path: string; file: string | null; page?: string } | null>(null);
  /** What the panel is about. */
  path = $derived(
    this.named && this.named.file === ide.active && this.named.page === desk.source?.id ? this.named.path : this.meant,
  );
  busy = $derived(!!this.checking && this.checking === this.path);
  failed = $derived(this.trouble?.path === this.path ? this.trouble!.says : "");
  /** Whether there is something to check with the keys. */
  can = $derived(!!this.known[this.meant] || this.own(this.meant).length > 0);
  /** The file that stands for it: of a lab the one in front, if it is one of its own, or else the one to begin with. */
  file = $derived.by(() => {
    const lab = this.what?.lab;
    const p = ide.active;
    if (!lab) return this.path;
    return p && !ide.tab?.virtual && this.within(lab.under, this.path, p) ? p : (lab.file ?? "");
  });
  /** The lab that is handed in from here: that of the file in front, or the one whose page is open. */
  lab = $derived.by(() => {
    const [, id] = /^labs\/([A-Z0-9]{2,4})\//.exec(ide.active ?? "") ?? [];
    const own = labs.of(`lab/${desk.ws?.labs}/${id}`)?.ref ?? this.known[this.meant]?.lab?.ref;
    return own ?? (desk.source?.kind === "lab" ? desk.source.ref : undefined);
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
  /** What the open tests of a lab said when it was handed in, if that was about newer code than the check. */
  handed = $derived.by(() => {
    const ref = this.stale && this.what?.lab?.ref;
    const a = ref ? labs.state(ref).attempts.find((x) => x.action === "submit" && x.counts.visible) : undefined;
    const { at, tried } = this.about[this.path] ?? {};
    return a && (at ? Date.parse(a.started) > at : tried !== undefined && a.id > tried) ? a.counts.visible : undefined;
  });
  has = $derived(!!this.path && (!!this.what || this.own(this.path).length > 0));

  /** Whether the time machine can follow a test of this file: it needs a program it can record, and tests that have a run of their own. */
  traced = $derived(!!commands["trace.record"] && !this.what?.langs && traced.has(langOf(this.file ?? "")));

  /** Whether the file in front is one of this lab: where it lies, where it is written, or one of its open tests. */
  fronts(path: string) {
    const p = ide.active;
    if (!p) return false;
    if (ide.tab?.virtual) return p.startsWith("lab-tests:") && placeOf(p.split(":")[1]) === path;
    return this.within(this.known[path]?.lab?.under ?? path, path, p);
  }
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
  async find() {
    const { meant } = this;
    this.checking = meant;
    await Promise.all([ide.active && !ide.tab?.virtual && this.look(ide.active), meant && this.look(meant)]);
    if (this.checking === meant && !this.stop) this.checking = "";
  }
  private async ask(path: string, ws: string) {
    this.known[path] = undefined;
    try {
      const c = await api.get<Checkable>(`/check/${ws}?path=${encodeURIComponent(path)}`);
      if (desk.ws?.id !== ws) return;
      this.known[path] = c;
      const as = c?.lab ? placeOf(c.lab.ref) : path;
      if (as !== path) this.known[as] = c;
      if (c?.last && !this.results[as]) await this.recall(ws, as, c.last, c.lab?.under);
    } catch {
      // Nothing to check it with, or no answer. Asked again later, and not at once: this is asked whenever a file is in front.
      const { known } = this;
      setTimeout(() => delete known[path], 10_000);
    }
  }

  /** What a check said before the desk or the window was started again. */
  private async recall(ws: string, path: string, { at, code, result, old }: Kept, under?: string) {
    const now = under ? undefined : await ide.text(path);
    if (desk.ws?.id !== ws || this.results[path]) return;
    this.results = { ...this.results, [path]: result };
    this.about = { ...this.about, [path]: under ? { at, ...this.lies(under, path) } : { code, at } };
    if (under) this.mark(path, !!old);
    else this.compare(path, path, now);
    emit("recalled", { path, result });
    if (result.grows === true && !this.changed.has(path)) void this.measure(ws, path, result);
    if (!runner.state && !this.changed.has(path) && result.problems?.length) runner.report(result.problems);
  }
  /** Whether a file is part of a lab: the folder that is judged, or its own where that is the library. */
  private within = (under: string, path: string, file: string) =>
    file.startsWith(under + "/") || file.startsWith(path + "/");
  /** How a lab lies here now. */
  private lies(under: string, path: string): Of {
    const open = [...ide.docs.all].filter(([f]) => this.within(under, path, f));
    return { under, texts: new Map(open.map(([f, d]) => [f, d.model.getValue()])), other: new Set() };
  }
  /** Whether what was checked still reads as it did. Taken back, a change is none. */
  private compare(path: string, file = path, now = ide.model(file)?.getValue()) {
    const { code, under, texts, other } = this.about[path] ?? {};
    const was = under ? texts!.get(file) : code;
    const differs = was !== undefined && now !== undefined ? plain(now) !== plain(was) : !!under;
    if (under) other![differs ? "add" : "delete"](file);
    // What was others already when the window opened cannot be seen to come back.
    this.mark(path, under ? !!other!.size || (this.changed.has(path) && !texts!.size) : differs);
  }
  private mark(path: string, other: boolean) {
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
    await run("trace.record", this.watched(t), { id, name, call, got, want, error, input: t.given?.input });
  }
  /** The file in which a test is watched. */
  watched = (t: Result) => (this.what?.lab && (t.own ?? t.from)?.path) || this.file;
  /** The open tests of a lab, from its page, whatever is in front. */
  async ofLab(ref: string) {
    const path = placeOf(ref);
    this.checking = path;
    await this.look(path);
    await this.check(path);
  }
  async check(path = this.path, show = true) {
    if (!desk.ws || !path) return;
    this.named = path === this.meant ? null : { path, file: ide.active, page: desk.source?.id };
    // A lab that is judged by a score or a rubric has a program of its own for that.
    const lab = this.known[path]?.lab;
    if (lab && !lab.tests) {
      this.checking = "";
      if (show && ide.panel !== "tests") ide.show("tests");
      return labs.judge(lab.ref, "test");
    }
    this.stop?.abort();
    this.measuring?.abort();
    const stop = (this.stop = new AbortController());
    this.last = path;
    this.checking = path;
    this.trouble = null;
    this.began = performance.now();
    if (show && ide.panel !== "tests") ide.show("tests");
    await ide.saveAll();
    const of: Of = lab
      ? { ...this.lies(lab.under, path), tried: labs.states[lab.ref] && (labs.state(lab.ref).attempts[0]?.id ?? 0) }
      : { code: ide.model(path)?.getValue() };
    try {
      const was = this.results[path];
      const r = await api.post<Checked>(
        `/check/${desk.ws.id}`,
        { path, cases: $state.snapshot(this.own(path)) },
        { signal: stop.signal },
      );
      if (this.stop !== stop) return;
      this.results = { ...this.results, [path]: r };
      this.about = { ...this.about, [path]: of };
      this.mark(path, false);
      for (const f of of.texts?.keys() ?? [path]) this.compare(path, f);
      if (r.grows) void this.measure(desk.ws.id, path, r);
      emit("checked", { path, result: r, file: lab ? this.file : path });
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
        toast(lab ? `All open tests of ${r.title} pass` : `${r.title ?? "It"} is done`, { kind: "ok" });
    } catch (e: any) {
      if (e?.name !== "AbortError" && this.stop === stop) this.trouble = { path, says: e.message };
    } finally {
      if (this.stop === stop) {
        this.checking = "";
        this.stop = null;
      }
    }
  }
  cancel() {
    this.stop?.abort();
    this.stop = null;
    this.checking = "";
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
    this.checking = this.path;
    try {
      await api.post("/python/add", { modules, workspace: desk.ws!.id, path: this.path });
      await this.check();
    } catch (e) {
      this.checking = "";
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
      this.trouble = this.named = null;
    });
    on("files", (e: { workspace: string; paths: string[] }) => {
      for (const p of Object.keys(this.known)) if (!this.known[p]) delete this.known[p];
      const p = ide.active;
      if (p && !ide.tab?.virtual) void this.look(p);
      // Another program has written on a lab. What is open here says so itself, and what a program writes is no code.
      if (e.workspace === ws)
        for (const f of e.paths) if (/\.(py|c|cu|h|s|S|sh|sql)$/.test(f) && !ide.model(f)) this.touched(f);
    });
    on("saved", ({ path }) => {
      const lab = this.what?.lab;
      const folder = (p: string) => p.split("/").slice(0, -1).join("/");
      if (!this.watch || !this.path) return;
      if (lab ? !lab.tests || !this.within(lab.under, this.path, path) : folder(path) !== folder(this.path)) return;
      clearTimeout(this.timer);
      this.timer = window.setTimeout(() => void this.check(), 150);
    });
    ide.onChange((path) => this.touched(path));
    $effect.root(() => {
      $effect(() => {
        const p = ide.active;
        if (p && desk.ws && !ide.tab?.virtual) void this.look(p);
        for (const x of [this.page, this.meant]) if (isLab(x)) void this.look(x);
      });
    });
  }
  /** A file is not what it was: what was said about it, or about the lab that it is a part of, was about another text. */
  private touched(file: string) {
    for (const path of Object.keys(this.results)) {
      const { under } = this.about[path] ?? {};
      if (under ? !this.within(under, path, file) : path !== file) continue;
      ide.unmark("check");
      this.compare(path, file);
    }
  }
}
export const checker = new Checker();
