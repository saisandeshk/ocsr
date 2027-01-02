// Asking about what is in front of you. Off until someone who answers is chosen in the settings; nothing leaves the desk
// before a question is sent, and then exactly what the row "It sees" names.
import { tick } from "svelte";
import type { Answerers, Asked, AskEvent, How, Part, Question } from "../../../../shared/ask";
import { api } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { prefs, setPref } from "../../core/prefs.svelte";
import { sights } from "../../core/sights.svelte";
import { fail } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import { DRAW } from "./drawing";

/** `lost`: it never reached the one who answers. */
export type Turn = Asked & { live?: boolean; thinking?: boolean; lost?: boolean };
/** What another part can ask for: a passage to talk about, and perhaps the question itself. */
export type Wanted = { part?: Part; question?: string };
export const HOW: { value: How; label: string }[] = [
  { value: "quick", label: "Quick" },
  { value: "balanced", label: "Balanced" },
  { value: "thorough", label: "Thorough" },
];
const id = () => crypto.randomUUID().slice(0, 12);

/** The answer to a question, as it comes. */
export async function* answers(
  ws: string,
  q: Omit<Question, "id" | "thread"> & Partial<Question>,
  signal: AbortSignal,
): AsyncGenerator<AskEvent> {
  const r = await fetch("/api/ask/" + ws, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ id: id(), thread: id(), ...q } satisfies Question),
    signal,
  });
  if (!r.ok || !r.body) throw new Error((await r.json().catch(() => null))?.error ?? "Your machine is not answering.");
  const reader = r.body.pipeThrough(new TextDecoderStream()).getReader();
  for (let rest = ""; ;) {
    const { value, done } = await reader.read();
    if (done) return;
    const lines = (rest + value).split("\n");
    rest = lines.pop()!;
    for (const l of lines) yield JSON.parse(l) as AskEvent;
  }
}

class Asking {
  who = $state.raw<Answerers | null>(null);
  /** Why it is not known who is here: the machine did not answer. */
  unheard = $state("");
  /** Everyone who could answer here, and what they are called. */
  people = $derived<{ value: string; label: string }[]>([
    ...(this.who?.found ?? []).map((n) => ({ value: n, label: n })),
    ...(this.who?.own ? [{ value: "own", label: this.who.own }] : []),
  ]);
  /** Those who said that their plan is used up, with when it goes on. */
  spent = $state<Record<string, string>>({});
  using = $derived<string>(prefs.ask?.using ?? "");
  how = $derived<How>(prefs.ask?.how ?? "balanced");
  /** On the screen. The notes lie over it while they are open in the same place. */
  open = $derived(
    !!this.using &&
      desk.ws?.sizes.ask === 1 &&
      desk.ws.view !== "code" &&
      !(desk.ws.sizes.notes === 1 && desk.source?.kind !== "notes"),
  );
  turns = $state<Turn[]>([]);
  /** What was asked before in this workspace is here. */
  ready = $state(false);
  /** Words that were selected for this question. */
  passage = $state.raw<Part | null>(null);
  /** Sights the reader took away. They stay away until they are put back. */
  away = $state<string[]>([]);
  draft = $state("");
  busy = $state(false);
  thread = $state(id());
  field = $state<HTMLTextAreaElement>();
  /** The cursor belongs in the field as soon as there is one: the first time, the drawer has yet to arrive. */
  wanted = false;
  private stopping: AbortController | null = null;
  /** Sent while the last one was still being answered: it goes off after that, as long as it stands in the field as it was. */
  private next = "";
  private of = "";
  private back: HTMLElement | null = null;

  sees = $derived.by(() =>
    [...sights.values()]
      .map((s) => ({ s, title: s.title() }))
      .filter((x): x is { s: (typeof x)["s"]; title: string } => !!x.title)
      .sort((a, b) => a.s.order - b.s.order),
  );

  choose(change: { using?: string; how?: How; beside?: boolean }) {
    setPref("ask", { using: this.using, how: this.how, beside: !!prefs.ask?.beside, ...change });
  }
  name = (value: string) => this.people.find((p) => p.value === value)?.label ?? value;
  /** Somebody has said that their plan is used up. */
  tired(using: string, said: string) {
    this.spent[using] = /resets? [^·(,.]+/i.exec(said)?.[0].trim() ?? "at its limit";
  }
  async look() {
    try {
      this.who = await api.get<Answerers>("/ask");
      this.unheard = "";
    } catch (e) {
      this.unheard = (e as Error).message;
    }
  }
  /** Reads what was asked in this workspace before. */
  async load() {
    const ws = desk.ws?.id;
    if (!ws || this.of === ws) return;
    this.stop();
    this.of = ws;
    this.ready = false;
    this.turns = [];
    this.passage = null;
    this.thread = id();
    const list = await api.get<Asked[]>("/ask/" + ws).catch(() => []);
    if (this.of !== ws) return;
    this.turns = [...list, ...this.turns];
    this.ready = true;
    // Someone who comes back within the hour goes on where they were.
    const last = list.at(-1);
    if (last && Date.now() - last.at < 3600e3) this.thread = last.thread;
  }
  /** Whether there is somebody to help. The first time it asks who that should be. */
  async helped(): Promise<boolean> {
    return !!this.using || (await import("./Who.svelte")).choose();
  }
  async show(w: Wanted = {}) {
    if (!desk.ws || !(await this.helped())) return;
    const from = document.activeElement as HTMLElement | null;
    if (from && from !== document.body && !from.closest(".ask")) this.back = from;
    if (desk.ws.sizes.notes) desk.resize("notes", 0);
    if (!desk.ws.sizes.ask) desk.resize("ask", 1);
    if (desk.ws.view === "code") desk.setView("both");
    await this.load(); // which lets go of what another workspace had selected
    if (w.part) this.passage = w.part;
    if (w.question) return void this.send(w.question);
    this.wanted = true;
    await tick();
    this.enter();
  }
  enter() {
    if (!this.wanted || !this.field) return;
    this.wanted = false;
    this.field.focus();
  }
  /** A picture needs more room than words. It is given back with the next question or another page, unless the reader has moved the edge. */
  private lent: { was: number; now: number } | null = null;
  room(draw: boolean) {
    const at = desk.size("drawer", 0.62);
    if (draw && prefs.drawerSide !== "right" && at > 0.36) {
      this.lent = { was: at, now: 0.3 };
      desk.resize("drawer", 0.3);
    } else if (!draw && this.lent) {
      if (at === this.lent.now) desk.resize("drawer", this.lent.was);
      this.lent = null;
    }
  }
  hide() {
    this.room(false);
    this.wanted = false;
    if (desk.ws) desk.resize("ask", 0);
    const to = this.back;
    this.back = null;
    if (to?.checkVisibility()) to.focus({ preventScroll: true });
    else if (ide.editor && ide.active) ide.editor.focus();
  }
  toggle(w: Wanted = {}) {
    if (this.open && !w.part && document.activeElement === this.field) this.hide();
    else void this.show(w).catch(fail);
  }
  /** What goes along with a question: the passage, and every sight that was not taken away. */
  private async parts(): Promise<Part[]> {
    const found = await Promise.all(
      this.sees
        .filter(({ s }) => !this.away.includes(s.id))
        .map(async ({ s, title }) => {
          const text = await Promise.resolve(s.get()).catch(() => null);
          return text ? { kind: s.kind, title, text } : null;
        }),
    );
    return [this.passage, ...found].filter((p): p is Part => !!p);
  }
  async send(question = this.draft) {
    question = question.trim();
    const ws = desk.ws?.id;
    if (!question || !ws) return;
    if (this.busy) return void (question === this.draft.trim() && (this.next = question));
    this.busy = true;
    this.draft = "";
    this.room(DRAW.test(question));
    const stop = (this.stopping = new AbortController());
    const parts = await this.parts();
    this.passage = null;
    this.turns.push({
      id: id(),
      thread: this.thread,
      at: Date.now(),
      question,
      saw: parts.map((p) => p.title),
      answer: "",
      live: true,
    });
    const turn = this.turns.at(-1)!;
    const { using, how } = this;
    turn.lost = true;
    try {
      const q = { id: turn.id, thread: turn.thread, question, parts, using, how };
      for await (const e of answers(ws, { ...q, ...(DRAW.test(question) ? { draw: true } : {}) }, stop.signal)) {
        turn.lost = false;
        if ("text" in e) {
          turn.answer += e.text;
          turn.thinking = false;
          delete this.spent[using];
        } else if ("thinking" in e) turn.thinking = true;
        else if ("error" in e) {
          turn.error = e.error;
          if (/limit/i.test(e.error)) this.tired(using, e.error);
        }
      }
    } catch (e: any) {
      if (e.name !== "AbortError") turn.error = e.message;
      else if (!turn.answer) this.turns = this.turns.filter((t) => t.id !== turn.id);
    } finally {
      turn.live = turn.thinking = false;
      if (this.stopping === stop) {
        this.stopping = null;
        this.busy = false;
        const next = this.next && this.next === this.draft.trim() && !turn.error;
        this.next = "";
        if (next) void this.send();
      }
    }
  }
  stop() {
    this.next = "";
    this.stopping?.abort();
  }
  /** The same question again, after it could not be answered, perhaps to someone else. */
  again(t: Turn, using = this.using) {
    if (using !== this.using) this.choose({ using });
    this.turns = this.turns.filter((x) => x.id !== t.id);
    void api.del(`/ask/${desk.ws!.id}?id=${t.id}`).catch(() => {});
    void this.send(t.question);
  }
  /** Starts anew: what was said before stays to be read, but is not taken into account any more. */
  fresh() {
    this.thread = id();
    this.passage = null;
    this.away = [];
    this.field?.focus();
  }
  forget(t: Turn) {
    this.turns = this.turns.filter((x) => x.id !== t.id);
    void api.del(`/ask/${desk.ws!.id}?id=${t.id}`).catch(fail);
  }
}
export const asking = new Asking();
