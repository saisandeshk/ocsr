// A review session: the questions of today, one after another, each fetched before it is needed.
import { SvelteSet } from "svelte/reactivity";
import type { Asked, Card, Grade, Rebuild, Session, Summary } from "../../../../shared/review";
import { api } from "../../core/api";
import { on } from "../../core/events.svelte";
import { sure } from "../../core/sure";
import { fail, toast } from "../../core/toast.svelte";

export const solvedOn = (at: number) => new Date(at).toLocaleDateString("en-GB", { day: "numeric", month: "long" });

class Review {
  summary = $state.raw<Summary | null>(null);
  /** Something solved before that could be built once more. */
  build = $state.raw<Rebuild | null>(null);
  load() {
    void this.look();
    return api.get<Summary>("/review").then(
      (s) => void (this.summary = s),
      () => {},
    );
  }
  look() {
    return api.get<{ build: Rebuild | null }>("/again").then(
      (r) => void (this.build = r.build),
      () => {},
    );
  }
  /** Not today, or never again for this one. */
  put(what: "later" | "never") {
    const b = this.build;
    this.build = null;
    if (b) void api.post<{ build: Rebuild | null }>("/again", { ref: b.ref, do: what }).catch(fail);
  }
  get waiting() {
    return (this.summary?.due ?? 0) + (this.summary?.fresh ?? 0);
  }
  listen() {
    on("reviews", (s) => (this.summary = s));
    on("reconnected", () => void this.load());
    on("again", () => void this.look());
    on("graded", ({ id, grade, told }) => {
      void sure("post", "/review/grade", { id, grade }).then((r) => told?.(r), fail);
    });
    requestIdleCallback(() => void this.load(), { timeout: 4000 });
    setInterval(() => !document.hidden && void this.load(), 5 * 60_000);
  }
}
export const review = new Review();

type Done = { card: Asked; grade: Grade };
let left: Sitting | null = null;
/** The sitting you left in the middle today, to look something up; otherwise a new one. */
export function sitting(o: { check: string; topic: string; of: string }) {
  if (
    !left?.now ||
    left.day !== new Date().toDateString() ||
    left.check !== o.check ||
    left.topic !== o.topic ||
    left.of !== o.of
  )
    left = new Sitting(o);
  return left;
}
class Sitting {
  cards = $state.raw<Card[]>([]);
  at = $state(0);
  later = $state(0);
  open = $state(false);
  ready = $state(false);
  failed = $state("");
  now = $state.raw<Asked | null>(null);
  done = $state.raw<Done[]>([]);
  said = $state("");
  /** The answer you wrote to this one. */
  words = $state("");
  /** The last answer was written, not only thought: the next question takes the cursor. */
  writes = false;
  /** Trying what is known of a topic, without putting anything on the calendar. */
  check: string;
  topic: string;
  /** Three questions about one lesson, just after it was read. */
  of: string;
  day = new Date().toDateString();
  private texts = new Map<string, Promise<Asked>>();
  private since = 0;
  private turn = 0;
  /** Missed in this session and not known since. */
  again = new SvelteSet<string>();
  second = $derived(!!this.now && this.done.some((d) => d.card.id === this.now!.id));
  constructor(o: { check: string; topic: string; of: string }) {
    this.check = o.check;
    this.topic = o.topic;
    this.of = o.of;
  }
  async begin(more = false) {
    this.ready = false;
    this.failed = "";
    this.at = 0;
    this.done = [];
    this.open = false;
    this.now = null;
    try {
      const s = await api.get<Session>(
        this.check
          ? `/review/check/${this.check}`
          : this.of && !more
            ? `/review/session?of=${encodeURIComponent(this.of)}`
            : `/review/session?topic=${this.topic}${more ? "&more=1" : ""}`,
      );
      this.cards = s.cards;
      this.later = s.later;
      this.ready = true;
      await this.show();
    } catch (e: any) {
      this.failed = e.message;
    }
  }
  private text(id: string) {
    let p = this.texts.get(id);
    if (!p) {
      p = api.get<Asked>("/review/ask?id=" + encodeURIComponent(id));
      this.texts.set(id, p);
      p.catch(() => this.texts.delete(id));
    }
    return p;
  }
  private async show(): Promise<void> {
    const n = ++this.turn;
    const c = this.cards[this.at];
    this.open = false;
    this.words = "";
    if (!c) {
      this.now = null;
      return;
    }
    try {
      const a = await this.text(c.id);
      if (n !== this.turn) return;
      this.now = a;
      this.since = performance.now();
      // Enough of them that a line which is gone for a while does not end the session.
      for (const x of this.cards.slice(this.at + 1, this.at + 10)) void this.text(x.id).catch(() => {});
    } catch (e: any) {
      // A question whose lesson has changed is gone; the session goes on without it.
      if (n !== this.turn) return;
      if (e.status === 404) {
        this.cards = this.cards.filter((x) => x !== c);
        return this.show();
      }
      this.failed = e.message;
      if (e.status) return;
      const off = on("reconnected", () => {
        off();
        if (n !== this.turn) return;
        this.failed = "";
        void this.show();
      });
    }
  }
  turnOver() {
    if (!this.now) return;
    this.writes = !!this.words.trim();
    this.open = true;
  }
  async grade(g: Grade) {
    const c = this.now;
    if (!c || !this.open) return;
    const ms = Math.round(performance.now() - this.since);
    this.done = [...this.done, { card: c, grade: g }];
    this.said = "";
    // What was missed comes once more before the end, without counting: the calendar has the first answer.
    const again = this.again.has(c.id);
    if (g === 1 && !this.check) {
      this.again.add(c.id);
      this.cards = [...this.cards, { ...c }];
    } else if (again) this.again.delete(c.id);
    if (!this.check && !again) {
      void sure<{ due: number; in: string }>("post", "/review/grade", { id: c.id, grade: g, ms }).then(
        // Only while it is still the last one: after a break they all come at once.
        (r) => this.done.at(-1)?.card === c && (this.said = g === 1 ? "comes once more today" : "is back in " + r.in),
        fail,
      );
    }
    this.at++;
    await this.show();
  }
  async undo() {
    const last = this.done.at(-1);
    if (!last) return;
    const counted = this.done.filter((d) => d.card.id === last.card.id).length === 1;
    if (!this.check && counted) {
      const { id } = await sure<{ id: string | null }>("post", "/review/undo");
      if (!id) return;
    }
    this.done = this.done.slice(0, -1);
    if (last.grade === 1 && counted) this.again.delete(last.card.id);
    else if (!counted) this.again.add(last.card.id);
    const i = this.cards.findIndex((c, k) => k < this.at && c.id === last.card.id);
    if (this.cards.at(-1)?.id === last.card.id && this.cards.length - 1 !== i) this.cards = this.cards.slice(0, -1);
    this.at = i < 0 ? Math.max(0, this.at - 1) : i;
    await this.show();
    this.open = true;
  }
  /** Never again, unless it is taken back at once. */
  async later_() {
    const c = this.now;
    if (!c || this.check) return;
    const rest = (suspended: boolean) => sure("patch", "/review/cards", { id: c.id, suspended });
    rest(true).catch(fail);
    this.cards = this.cards.filter((x, k) => k < this.at || x.id !== c.id);
    toast("It will not be asked again", {
      action: {
        label: "Undo",
        run: () => {
          rest(false).catch(fail);
          this.cards = this.cards.toSpliced(this.at, 0, c);
          void this.show();
        },
      },
    });
    await this.show();
  }
}
