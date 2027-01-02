// The labs of the courses: where each one stands, beginning it, and having it judged by the course's own program.
import { blankLab, nameOf, testTab, type LabAction, type LabState } from "../../../../shared/labs";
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
import { openIt } from "../route/route.svelte";
import { openIn, openThing, type Thing } from "../topic/topic";
import type { Row } from "./says";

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
  /** When it was begun or gone on with last. */ begun = (ref: string) => progress.marks[ref]?.opened;
  state = (ref: string): LabState => this.states[ref] ?? blankLab;

  private turns = 0;
  private asked = new Set<string>();
  private taken = new Map<string, number>();
  /** What is asked for and what the desk tells on its own may cross on the way: `turn` is when this one was true, and an older one
   *  says nothing any more. */
  private take(ref: string, s: LabState, turn: number) {
    if (turn < (this.taken.get(ref) ?? 0)) return;
    this.taken.set(ref, turn);
    this.states = { ...this.states, [ref]: s };
  }
  told = (ref: string, s: LabState) => this.take(ref, s, ++this.turns);
  async look(ref: string) {
    const turn = ++this.turns;
    const s = await api.get<LabState>("/lab/state?ref=" + encodeURIComponent(ref)).catch(() => null);
    if (s) this.take(ref, s, turn);
  }
  private soon = new Map<string, ReturnType<typeof setTimeout>>();
  /** Files of a workspace have changed. What a lab counts in them is counted again, once nobody is writing for a moment. */
  changed(workspace: string, paths: string[]) {
    for (const [ref, { workspace: w, own, report }] of Object.entries(this.states)) {
      if (w !== workspace || !paths.some((p) => (own && p.startsWith(own.folder + "/")) || p === report?.file))
        continue;
      clearTimeout(this.soon.get(ref));
      this.soon.set(
        ref,
        setTimeout(() => void this.look(ref), 800),
      );
    }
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
      await this.look(ref);
      const course = roadmap.courses.find((c) => c.id === x.course);
      if (!this.state(ref).lacks || !course || desk.source?.ref === ref) return fail(e);
      // It cannot be begun without the Python of its course. Its page opens all the same, and has the way to one.
      await openIt(course, thingOf(x));
      if (desk.ws?.route === course.id && route.view !== "w") go("/w/" + desk.ws.id);
    } finally {
      this.starting = "";
    }
  }
  async judge(ref: string, action: LabAction) {
    if (this.asked.has(ref)) return; // pressed twice
    this.asked.add(ref);
    try {
      await ide.saveAll();
      const turn = ++this.turns;
      const { since } = await api.post<{ since: number }>("/lab/do", { ref, action });
      this.take(ref, { ...this.state(ref), running: { action, since } }, turn);
    } catch (e) {
      fail(e);
    } finally {
      this.asked.delete(ref);
    }
  }
  stop = (ref: string) => void api.post("/lab/stop", { ref }).catch(fail);
  /** To a file that counts besides the code: one's own tests, or one's own scores. The first of the tests is begun here. */
  async write(ref: string, { file, folder }: NonNullable<Row["at"]>) {
    try {
      if (file) return await ide.openIn(this.state(ref).workspace!, [file]);
      const first = `${folder}/test_mine.py`;
      const text = "# Each test fails on the original code and passes on yours.\n\n";
      await ide.write({ [first]: text }, { open: false });
      await ide.openIn(this.state(ref).workspace!, [first], { at: () => ({ line: 3 }) });
      await this.look(ref);
    } catch (e) {
      fail(e);
    }
  }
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
on("files", ({ workspace, paths }: { workspace: string; paths: string[] }) => labs.changed(workspace, paths));
// An end that fell into the time without a line is not told again.
on("reconnected", () => {
  for (const ref of Object.keys(labs.states)) void labs.look(ref);
});
on("lab", ({ ref, state }: { ref: string; state: LabState }) => {
  labs.told(ref, state);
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
