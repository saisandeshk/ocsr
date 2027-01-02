// The labs of the courses: where each one stands, beginning it, and having it judged by the course's own program.
import { blankLab, nameOf, testTab, type Attempt, type LabAction, type LabState } from "../../../../shared/labs";
import { made } from "../../../../shared/progress";
import type { Doc, LabInfo, Source, Workspace } from "../../../../shared/types";
import { api } from "../../core/api";
import { progress, roadmap } from "../../core/atlas.svelte";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { go, route } from "../../core/router.svelte";
import { fail, toast } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import { place } from "../lesson/begin";
import { openIn, openThing, type Thing } from "../topic/topic";

const all = $derived((roadmap.atlas?.courses ?? []).flatMap((c) => c.labs));
const byRef = $derived(new Map(all.map((x) => [x.ref, x])));
export const thingOf = (x: Pick<LabInfo, "ref" | "title" | "id">): Thing => ({
  kind: "lab",
  ref: x.ref,
  title: x.title,
  by: nameOf(x.id),
});

class Labs {
  states = $state.raw<Record<string, LabState>>({});
  /** The one that is being begun. */ starting = $state("");
  all = $derived(all);
  of = (ref = "") => byRef.get(ref);
  forLesson = (ref: string) => all.filter((x) => x.lesson === ref);
  forPart = (course: string, no: number) => all.filter((x) => x.course === course && x.part === no);
  passed = (ref: string) => made(progress.marks[ref]);
  begun = (ref: string) => !!progress.marks[ref]?.opened;
  state = (ref: string): LabState => this.states[ref] ?? blankLab;

  async look(ref: string) {
    const s = await api.get<LabState>("/lab/state?ref=" + encodeURIComponent(ref)).catch(() => null);
    if (s) this.states = { ...this.states, [ref]: s };
  }
  /** Its page, beside what is open here. One that was begun, or without a workspace around, is opened where it is worked on. Every way
   *  to a lab leads through here, or through `start`. */
  async open(ref: string, at?: Source["at"]) {
    await roadmap.load();
    const x = this.of(ref);
    if (!x) return fail(new Error("This lab is not among the courses here."));
    if (!desk.ws || this.begun(ref)) return this.start(ref, { at });
    openThing({ ...thingOf(x), at });
    if (route.view !== "w") go("/w/" + desk.ws.id);
  }
  /** Goes to the workspace in which the labs of its course are worked on, with its page on one side and on the other what is written in
   *  it: where one begins, or what was written in last. `again`: with its handout as it was. */
  async start(ref: string, o: { again?: boolean; at?: Source["at"] } = {}) {
    await roadmap.load();
    const x = this.of(ref);
    if (!x || this.starting) return;
    this.starting = ref;
    try {
      const r = await api.post<{ workspace: string; open: string[]; forge: string | null }>("/lab/start", {
        ref,
        again: o.again,
      });
      const page = { ...thingOf(x), at: o.at };
      // Whoever is at one of its files stays there.
      const files = () =>
        ide.openIn(r.workspace, r.open, { at: place, unless: o.again ? undefined : (p) => r.open.includes(p) });
      if (desk.ws?.id === r.workspace) {
        // Its lessons were read here before. With the first lab it has become the place for those, and runs with their Python.
        if (!desk.ws.labs) {
          const w = await api.get<Workspace>("/workspaces/" + r.workspace);
          desk.set({ labs: w.labs, python: w.python });
        }
        openThing(page);
        if (route.view !== "w") go("/w/" + r.workspace);
        await files();
      } else {
        await files();
        await openIn(r.workspace, page);
      }
      if (r.forge)
        toast(`src/forge is the course's own, as it stands before Part ${x.part}. You had not written on yours yet.`);
      await this.look(ref);
    } catch (e) {
      fail(e);
    } finally {
      this.starting = "";
    }
  }
  async judge(ref: string, action: LabAction) {
    await ide.saveAll();
    try {
      const { since } = await api.post<{ since: number }>("/lab/do", { ref, action });
      const { said: _, ...s } = this.state(ref);
      this.states = { ...this.states, [ref]: { ...s, running: { action, since } } };
    } catch (e) {
      fail(e);
    }
  }
  stop = (ref: string) => void api.post("/lab/stop", { ref }).catch(fail);
  /** The solution, with the page that says why it is the way it is in front. */
  async solution(ref: string) {
    try {
      const { files } = await api.post<{ files: string[] }>("/lab/unlock", { ref });
      const why = files.find((f) => /WHY\.md$/.test(f));
      const code = files.find((f) => /\.(py|c|h|s|S)$/.test(f) && !/\/tests?\//.test(f));
      for (const f of [code, why]) if (f) await ide.open(f);
      await this.look(ref);
    } catch (e) {
      fail(e);
    }
  }
  /** The hidden tests that fail, by name, where somebody has asked for them since the last attempt. */
  hidden = $state.raw<Record<string, string[]>>({});
  asking = $state("");
  async reveal(ref: string) {
    this.asking = ref;
    try {
      const { names } = await api.post<{ names: string[] }>("/lab/reveal", { ref });
      if (names.length) this.hidden = { ...this.hidden, [ref]: names };
      else toast("Every hidden test passes now. Submit it again.", { kind: "ok" });
      await this.look(ref);
    } catch (e) {
      fail(e);
    } finally {
      this.asking = "";
    }
  }
  /** The open tests, to read: all of them, or one at a line. */
  async tests(ref: string, one?: { file: string; line: number }) {
    try {
      const { files } = await api.get<{ files: { path: string; text: string }[] }>(
        "/lab/tests?ref=" + encodeURIComponent(ref),
      );
      const [first] = files;
      if (!first) return void toast("This lab is judged by a score, and has no tests to read.");
      for (const f of files.filter((f) => (one ? f.path === one.file : /^test_/.test(f.path))).toReversed())
        await ide.openVirtual(testTab(ref, f.path), {
          title: f.path,
          text: f.text,
          readonly: true,
          beside: false,
        });
      if (one) await ide.open(testTab(ref, one.file), { line: one.line });
    } catch (e) {
      fail(e);
    }
  }
  async forge(ref: string) {
    try {
      const { stage } = await api.post<{ stage: string | null }>("/lab/forge", { ref });
      toast(
        stage
          ? `src/forge is now the course's own of lesson ${stage.replace(/^0/, "").replace(".0", ".")}. Yours is in git.`
          : "It is the course's own already.",
      );
    } catch (e) {
      fail(e);
    }
  }
}
export const labs = new Labs();
on("lab", ({ ref, state }: { ref: string; state: LabState }) => {
  labs.states = { ...labs.states, [ref]: state };
  if (state.running) {
    // What was seen belongs to the code of that time.
    const { [ref]: _, ...rest } = labs.hidden;
    labs.hidden = rest;
    return;
  }
  const x = labs.of(ref);
  const [last] = state.attempts;
  if (
    x &&
    last?.status === "pass" &&
    last.action === state.decides &&
    !document.querySelector(`[data-lab-page="${CSS.escape(ref)}"]`)
  )
    toast(`${thingOf(x).by} is passed`, { kind: "ok" });
});

/* ── What it says of itself ── */

const NAMES: Record<string, string> = {
  fit_seconds: "Training",
  predict_seconds: "Prediction",
  cpu_seconds: "Processor time",
  wall_seconds: "Time",
  peak_rss_mb: "Memory",
  artifact_mb: "What it saves",
  parameters: "Parameters",
  latency_ms: "Latency",
};
const amount = (k: string, v: number) =>
  /seconds$/.test(k)
    ? `${v < 10 ? v.toFixed(1) : Math.round(v).toLocaleString("en")} s`
    : /_mb$/.test(k)
      ? v < 1000
        ? `${v < 10 ? v.toFixed(1) : Math.round(v)} MB`
        : `${(v / 1000).toFixed(1)} GB`
      : /_ms$/.test(k)
        ? `${v.toPrecision(3)} ms`
        : v.toLocaleString("en");
export const figure = (v: number) => String(Number(v.toPrecision(4)));

export type Row = { name: string; value: string; of?: string; ok?: boolean };
const last = (s: LabState, ...actions: string[]): Attempt | undefined =>
  s.attempts.find((a) => actions.includes(a.action) && a.status !== "error");
/** Where a lab stands, line by line: what it is judged by, how far that is, and what has to be reached. */
export function rowsOf(d: Pick<Doc, "lab">, s: LabState, open?: { passed: number; total: number }): Row[] {
  const out: Row[] = [];
  const tried = last(s, "submit", "test");
  const given = last(s, "submit");
  const share = (c?: { passed: number; failed: number; errored: number }) =>
    c && { passed: c.passed, total: c.passed + c.failed + c.errored };
  if (d.lab?.kind === "build" || d.lab?.kind === "fix") {
    const now = open ?? share(tried?.counts.visible);
    out.push({
      name: "Open tests",
      value: now ? String(now.passed) : "",
      of: now && `of ${now.total}`,
      ok: now && now.passed === now.total,
    });
    const hidden = share(given?.counts.heldback);
    out.push({
      name: "Hidden tests",
      value: hidden ? String(hidden.passed) : "",
      of: hidden && `of ${hidden.total}`,
      ok: hidden && hidden.passed === hidden.total,
    });
    const own = given?.counts.original;
    if (own) out.push({ name: "Bugs your tests catch", value: String(own.failed + own.errored) });
  }
  const t = s.target;
  if (t) {
    const goal = t.threshold === null ? undefined : `needs at ${t.higher ? "least" : "most"} ${figure(t.threshold)}`;
    const good = (v: number) => t.threshold === null || (t.higher ? v >= t.threshold : v <= t.threshold);
    if (typeof tried?.visible === "number")
      out.push({ name: "Score on open data", value: figure(tried.visible), of: goal, ok: good(tried.visible) });
    else out.push({ name: "Score on open data", value: "", of: goal });
    const end = last(s, "final");
    out.push({
      name: "Score on hidden data",
      value: typeof end?.heldback === "number" ? figure(end.heldback) : "",
      of: goal,
      ok: typeof end?.heldback === "number" ? good(end.heldback) : undefined,
    });
  }
  const spent = given ?? tried;
  for (const [k, most] of Object.entries(s.budgets)) {
    const used = spent?.budgets[k];
    out.push({
      name: NAMES[k] ?? k.replaceAll("_", " "),
      value: used === undefined ? "" : amount(k, used),
      of: `at most ${amount(k, most)}`,
      ok: used === undefined ? undefined : used <= most,
    });
  }
  if (s.finals) out.push({ name: "Final scores", value: String(s.used), of: `of ${s.finals} used` });
  return out;
}
/** What the last thing that was done with it has shown, in a sentence or two. */
export function verdict(s: LabState): { ok: boolean; text: string } | null {
  const [a] = s.attempts;
  const trouble = /^error: (.*)$/m.exec(s.said ?? "")?.[1];
  if (!a) return trouble ? { ok: false, text: trouble } : null;
  if (a.status === "error") return { ok: false, text: trouble ?? "It could not be judged." };
  const { visible: v, heldback: h } = a.counts;
  const failing = (v?.failed ?? 0) + (v?.errored ?? 0);
  const hidden = (h?.failed ?? 0) + (h?.errored ?? 0);
  if (a.status === "budget")
    return { ok: false, text: "It works, and costs more than it may. What it cost stands below." };
  if (a.status === "pass") {
    if (a.action === "final") return { ok: true, text: "Passed. The hidden data agrees with you." };
    if (a.action === "grade")
      return { ok: true, text: "Complete. Every check passes, and every point of the rubric has its score." };
    if (a.action === "submit" && h)
      return {
        ok: true,
        text: `Passed: all ${(v?.passed ?? 0).toLocaleString("en")} open and all ${h.passed.toLocaleString("en")} hidden tests.`,
      };
    if (a.action === "submit")
      return {
        ok: true,
        text:
          s.decides === "final"
            ? "It keeps to its budgets and is saved. A final score on the hidden data decides."
            : "Passed.",
      };
    return { ok: true, text: "All of the open part passes. Submit it to have the hidden part looked at." };
  }
  if (failing)
    return {
      ok: false,
      text: `${failing.toLocaleString("en")} of ${(failing + v!.passed).toLocaleString("en")} open tests fail. Once they pass, the hidden ones are worth a try.`,
    };
  if (hidden)
    return {
      ok: false,
      text: `All open tests pass, and ${hidden.toLocaleString("en")} of ${(hidden + h!.passed).toLocaleString("en")} hidden ones do not. They ask the same of harder input, and the page says what they look at.`,
    };
  if (a.action === "final") return { ok: false, text: "The score on the hidden data is not good enough yet." };
  return { ok: false, text: trouble ?? "Not yet." };
}
