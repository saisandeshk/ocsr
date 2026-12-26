// "Give me an exercise": for the chapter, the section or the page one has just been through, or another one like the last.
import type { Made, MadeLang, Making, Wish } from "../../../../shared/made";
import type { About } from "../../../../shared/quiz";
import type { Source } from "../../../../shared/types";
import { tongueOf } from "../../../../shared/tongue";
import { api } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { emit, on } from "../../core/events.svelte";
import type { Scope } from "../../core/sights.svelte";
import { toast } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import { asking } from "../ask/ask.svelte";
import { fetchDoc, thing } from "../lesson/docs";
import { aboutOf } from "../quiz/quiz.svelte";

class Makings {
  /** Those that are being made now, as far as they are. */
  now = $state<Record<string, Making>>({});
  /** All that were made, the newest first. */
  all = $state.raw<Made[]>([]);

  listen() {
    on("made", (m: Making) => {
      this.now[m.id] = m;
      if (m.step === "ready") void this.load();
    });
  }
  async load() {
    this.all = await api.get<Made[]>("/made").catch(() => []);
  }
  /** The language of what it is made from. Exercises come in Python and in C. */
  private lang(text: string): MadeLang {
    const l = ide.suits || tongueOf(desk.source?.title ?? "") || tongueOf(text);
    return ["c", "cpp", "asm"].includes(l) ? "c" : "python";
  }
  async start(s: Scope, wish?: Wish) {
    const from = desk.source;
    if (!from || !desk.ws || !(await asking.helped())) return;
    emit("hush");
    const text = await s.text();
    if (!text || text.trim().length < 200)
      return void toast("There is too little text here to make an exercise of. Choose a longer stretch.");
    await this.begin({ about: aboutOf(s, from), text, lang: this.lang(text), wish });
  }
  /** From what somebody has been asked about already. */
  async after(quiz: string, about: About) {
    if (!desk.ws || !(await asking.helped())) return;
    await this.begin({ about, quiz, lang: this.lang(`${about.title} ${about.of}`) });
  }
  /** Another one from the same material. */
  async like(ref: string, about: About, lang: MadeLang, level: Wish["level"]) {
    if (!desk.ws || !(await asking.helped())) return;
    await this.begin({ about, lang, wish: { like: ref, level } });
  }
  private async begin(o: { about: About; text?: string; quiz?: string; lang: MadeLang; wish?: Wish }) {
    const m = await api.post<Making>("/made", o);
    this.now[m.id] ??= m;
    desk.add({ kind: "making", ref: m.id, title: o.about.title, by: o.about.of });
  }
  /** One that did not work out is tried once more, in the same tab. */
  async again(tab: Source) {
    const m = await api.post<Making>(`/made/making/${tab.ref}/again`);
    this.now[m.id] ??= m;
    const n: Source = { ...tab, id: crypto.randomUUID().slice(0, 8), ref: m.id };
    desk.set({
      sources: desk.sources.map((s) => (s.id === tab.id ? n : s)),
      ...(desk.ws?.active === tab.id ? { active: n.id } : {}),
    });
  }
  async open(m: Pick<Made, "ref">) {
    desk.add(thing(await fetchDoc(m.ref)));
  }
}
export const makings = new Makings();
