// Remembering. Questions from lessons, exercises and self-tests come back just before they would be forgotten (FSRS).
// A question enters when it is graded in a lesson, or, a few a day, after its lesson has been read. Everything is in the desk's
// database: `cards` is where each question stands, `reviews` every answer ever given, with the state before it, for undo.
import { createHash, randomUUID } from "node:crypto";
import { createEmptyCard, fsrs, type Card as State, type FSRS } from "ts-fsrs";
import {
  span,
  type Asked,
  type Card,
  type Grade,
  type Knowledge,
  type Session,
  type Summary,
} from "../../../shared/review.ts";
import { days, morning } from "../../../shared/days.ts";
import { readable } from "../../../shared/tex.ts";
import type { App } from "../../app.ts";
import { Fail } from "../../http.ts";
import type { Content } from "../content/index.ts";
import { parse } from "../content/markdown.ts";
import { ready } from "../content/paint.ts";
import { fences } from "../content/lesson.ts";
import { parseInfo } from "../content/markdown.ts";
import { Show } from "../content/show.ts";
import type { Progress } from "../progress.ts";
import again from "./again.ts";

const DAY = 86_400_000;
const HARD = 5;
type Row = {
  id: string;
  ref: string;
  state: string;
  due: number;
  reps: number;
  lapses: number;
  added: number;
  suspended: number;
  front: string | null;
  back: string | null;
  /** For a question about something of the reader's own: what that was, and the way back. */ about: string | null;
};
const revive = (s: string): State => {
  const c = JSON.parse(s);
  return { ...c, due: new Date(c.due), ...(c.last_review ? { last_review: new Date(c.last_review) } : {}) };
};

export class Learn {
  private app: App;
  private engine: FSRS;
  private kept = 0;
  constructor(app: App) {
    this.app = app;
    app.store.db.exec(`
      create table if not exists cards (id text primary key, ref text not null, state text not null, due integer not null, reps integer not null, lapses integer not null, added integer not null, suspended integer not null default 0, front text, back text) without rowid;
      create index if not exists cards_due on cards (suspended, due); create index if not exists cards_ref on cards (ref);
      create table if not exists reviews (n integer primary key, card text not null, at integer not null, grade integer not null, ms integer, before text);
      create index if not exists reviews_at on reviews (at);`);
    if (!app.store.db.prepare("select 1 from pragma_table_info('cards') where name='about'").get())
      app.store.db.exec("alter table cards add column about text");
    this.engine = this.tuned();
    this.settle();
  }
  private get db() {
    return this.app.store.db;
  }
  private get lib() {
    return this.app.use<Content>("content");
  }
  private get progress() {
    return this.app.use<Progress>("progress");
  }
  private pref(name: string, usual: number) {
    const v = this.app.store.get<any>("prefs", "main")?.[name];
    return typeof v === "number" ? v : usual;
  }
  /** How sure you want to be, when a question comes back, that you still know it. Counted in days: what was missed is asked again at the
   *  end of the same session, but nothing interrupts you ten minutes after a lesson. */
  private tuned() {
    const r = Math.max(0.7, Math.min(0.97, this.pref("reviewRetention", 0.9)));
    if (this.engine && r === this.kept) return this.engine;
    this.kept = r;
    return (this.engine = fsrs({
      request_retention: r,
      enable_fuzz: false, // see next()
      enable_short_term: false,
      maximum_interval: 3650,
    }));
  }
  private row(id: string) {
    return this.db.prepare("select * from cards where id=?").get(id) as Row | undefined;
  }
  /** "computer-systems/linked-structures" of "computer-systems/linked-structures#q-1f". */
  private at = (id: string) => id.split("#")[0];
  private topics(ref: string): string[] {
    return ref.startsWith("atlas/") ? (this.unitTopics().get(ref.split("#")[0]) ?? []) : this.lib.topics(ref);
  }
  /** Which topics a unit of the roadmap's questions belongs to. */
  private units?: { of: unknown; map: Map<string, string[]> };
  private unitTopics() {
    const atlas = this.lib.atlas;
    if (this.units?.of === atlas) return this.units.map;
    const map = new Map<string, string[]>();
    for (const t of Object.keys(atlas.topics))
      for (const u of this.lib.units(t)) map.set("atlas/" + u.id, [...(map.get("atlas/" + u.id) ?? []), t]);
    this.units = { of: atlas, map };
    return map;
  }

  /** Puts a question in. Already there: nothing happens. */
  add(id: string, ref = this.at(id), o: { due?: number; front?: string; back?: string; about?: object } = {}) {
    const now = Date.now();
    this.db
      .prepare(
        "insert or ignore into cards (id, ref, state, due, reps, lapses, added, front, back, about) values (?,?,?,?,0,0,?,?,?,?)",
      )
      .run(
        id,
        ref,
        JSON.stringify(createEmptyCard(new Date(o.due ?? now))),
        o.due ?? now,
        now,
        o.front ?? null,
        o.back ?? null,
        o.about ? JSON.stringify(o.about) : null,
      );
  }
  /** A lesson has been read, or a problem solved: its questions join from tomorrow. */
  async read(ref: string) {
    const d = await this.lib.doc(ref).catch(() => null);
    if (!d?.questions.length) return;
    const from = morning() + DAY;
    this.db.exec("begin");
    try {
      d.questions.forEach((q, i) => this.add(q.id, ref, { due: from + i }));
      this.db.exec("commit");
    } catch (e) {
      this.db.exec("rollback");
      throw e;
    }
    this.app.emit("reviews", this.summary());
  }

  /** What was answered on this question on the day of `now`, the first answer first. */
  private answers(id: string, now = Date.now()) {
    return this.db
      .prepare("select n, at, grade, before from reviews where card=? and at>=? and at<=? order by n")
      .all(id, morning(now), now) as { n: number; at: number; grade: Grade; before: string }[];
  }
  private next(id: string, state: string, at: Date, grade: Grade): State {
    const s = revive(state);
    const { card } = this.engine.next(s, at, grade as any);
    // A little earlier or later, so that the questions of one lesson do not all come on one day. How much is told by the question
    // itself: one button always says the same, and a better answer never comes back sooner than a worse one.
    const days = card.scheduled_days;
    if (days < 3) return card;
    const room =
      1 + 0.15 * (Math.min(days, 7) - 2.5) + 0.1 * Math.max(0, Math.min(days, 20) - 7) + 0.05 * Math.max(0, days - 20);
    const dice = createHash("sha256").update(`${id} ${s.reps}`).digest().readUInt32BE() / 2 ** 31 - 1;
    const most = Math.min(3650, Math.max(2, Math.round(days + dice * room)));
    return { ...card, scheduled_days: most, due: new Date(card.due.getTime() + (most - days) * DAY) };
  }
  /** Until 29 December 2026 each press of a button under an answer was a review of its own, one on top of the other. Of those of one day
   *  the last one counts, as it does since then. */
  private settle() {
    const many = this.db.prepare("select card, max(at) as at from reviews group by card having count(*) > 1").all() as {
      card: string;
      at: number;
    }[];
    for (const { card, at } of many) {
      const all = this.answers(card, at);
      if (all.length < 2 || !this.row(card)) continue;
      const last = all.at(-1)!;
      const s = this.next(card, all[0].before, new Date(last.at), last.grade);
      this.db.exec("begin");
      try {
        this.db.prepare("delete from reviews where card=? and n>=? and n<?").run(card, all[0].n, last.n);
        this.db.prepare("update reviews set before=? where n=?").run(all[0].before, last.n);
        this.db
          .prepare("update cards set state=?, due=?, reps=?, lapses=? where id=?")
          .run(JSON.stringify(s), s.due.getTime(), s.reps, s.lapses, card);
        this.db.exec("commit");
      } catch (e) {
        this.db.exec("rollback");
        throw e;
      }
    }
  }
  /** What was answered on it today, and when it comes back. */
  given(id: string): { grade?: Grade; in?: string } {
    const last = this.answers(id).at(-1);
    const r = this.row(id);
    return last && r ? { grade: last.grade, in: span(r.due - last.at) } : {};
  }

  /** Takes back what was answered on it today. The question is where it was before, or gone if it came in with that answer. */
  withdraw(id: string) {
    const all = this.answers(id);
    const r = this.row(id);
    if (!all.length || !r) return;
    const s = revive(all[0].before);
    this.db.prepare("delete from reviews where card=? and n>=?").run(id, all[0].n);
    if (!s.reps && r.front === null && r.added >= morning()) this.db.prepare("delete from cards where id=?").run(id);
    else
      this.db
        .prepare("update cards set state=?, due=?, reps=?, lapses=? where id=?")
        .run(all[0].before, s.due.getTime(), s.reps, s.lapses, id);
    this.mark(r.ref);
  }
  /** How many questions fall due on each of the coming days, today first. What is late counts for today. */
  ahead(n = 14): number[] {
    const out = Array.from({ length: n }, () => 0);
    const first = morning();
    const ends = out.map((_, i) => days(first, i + 1));
    for (const { due } of this.db
      .prepare("select due from cards where suspended=0 and reps>0 and due<?")
      .all(ends.at(-1)!) as { due: number }[])
      out[ends.findIndex((e) => due < e)]++;
    return out;
  }

  /** One question has one answer a day: another one on the same day takes the place of the first, as if that had never been given. */
  grade(id: string, grade: Grade, ms?: number): { due: number; in: string } {
    this.tuned();
    let r = this.row(id);
    if (!r) {
      this.add(id);
      r = this.row(id)!;
    }
    const now = new Date();
    const before = this.answers(id, now.getTime())[0]?.before ?? r.state;
    const card = this.next(id, before, now, grade);
    this.db.prepare("delete from reviews where card=? and at>=?").run(id, morning(now.getTime()));
    this.db
      .prepare("insert into reviews (card, at, grade, ms, before) values (?,?,?,?,?)")
      .run(id, now.getTime(), grade, ms ?? null, before);
    this.db
      .prepare("update cards set state=?, due=?, reps=?, lapses=?, suspended=0 where id=?")
      .run(JSON.stringify(card), card.due.getTime(), card.reps, card.lapses, id);
    this.mark(r.ref);
    return { due: card.due.getTime(), in: span(card.due.getTime() - now.getTime()) };
  }
  /** Takes the last answer back. Returns the question it was given to. */
  undo(): string | null {
    const last = this.db.prepare("select * from reviews order by n desc limit 1").get() as any;
    if (!last || Date.now() - last.at > DAY) return null;
    const ref = this.row(last.card)?.ref ?? this.at(last.card);
    const s = revive(last.before);
    // A question that came in with this very answer goes out with it.
    this.db.prepare("delete from reviews where n=?").run(last.n);
    if (
      this.db.prepare("delete from cards where id=? and added>=? and front is null").run(last.card, last.at - 1000)
        .changes
    ) {
      this.mark(ref);
      return last.card;
    }
    this.db
      .prepare("update cards set state=?, due=?, reps=?, lapses=? where id=?")
      .run(last.before, s.due.getTime(), s.reps, s.lapses, last.card);
    this.mark(ref);
    return last.card;
  }
  /** A topic fades when its reviews are late, so its lessons know when their first one is due. */
  private mark(ref: string) {
    // What a quiz asked, or one's own card, belongs to no lesson. It counts all the same.
    if (ref && !ref.startsWith("atlas/")) {
      const d = (
        this.db.prepare("select min(due) as d from cards where ref=? and suspended=0 and reps>0").get(ref) as any
      )?.d;
      this.progress.mark(ref, { due: d ?? null });
    }
    this.app.emit("reviews", this.summary());
  }

  private limits() {
    return { most: this.pref("reviewMost", 40), fresh: this.pref("reviewFresh", 10) };
  }
  private today() {
    const r = this.db
      .prepare(
        "select count(*) as n, count(distinct case when json_extract(before, '$.reps') = 0 then card end) as fresh from reviews where at >= ?",
      )
      .get(morning()) as any;
    return { done: r.n as number, fresh: r.fresh as number };
  }
  summary(): Summary {
    const now = Date.now();
    const { most, fresh } = this.limits();
    const t = this.today();
    const due = (
      this.db.prepare("select count(*) as n from cards where suspended=0 and reps>0 and due<=?").get(now) as any
    ).n;
    const waiting = (
      this.db.prepare("select count(*) as n from cards where suspended=0 and reps=0 and due<=?").get(now) as any
    ).n;
    const next = (this.db.prepare("select min(due) as d from cards where suspended=0 and due>?").get(now) as any).d;
    const total = (this.db.prepare("select count(*) as n from cards where suspended=0").get() as any).n;
    return {
      due: Math.min(due, Math.max(0, most - t.done)),
      fresh: Math.min(waiting, Math.max(0, fresh - t.fresh)),
      done: t.done,
      total,
      ...(due || waiting ? {} : next ? { next } : {}),
    };
  }
  private topicsOf(r: Row) {
    return this.topics(r.ref.startsWith("atlas/") ? r.ref : this.at(r.ref));
  }
  private card(r: Row): Card {
    const own = r.front !== null;
    const topic = this.topicsOf(r)[0];
    return {
      id: r.id,
      ref: r.ref,
      own,
      topic,
      path: topic ? this.lib.atlas.topics[topic]?.paths[0] : undefined,
      fresh: r.reps === 0,
      leech: r.lapses > HARD,
    };
  }
  /** What to ask now. After a break, what is most likely still known comes first, and the rest waits its turn instead of piling up. */
  session(o: { topic?: string; more?: boolean } = {}): Session {
    const now = Date.now();
    const { most, fresh } = this.limits();
    const t = this.today();
    this.tuned();
    const mine = (r: Row) => !o.topic || this.topicsOf(r).includes(o.topic);
    const all = (
      this.db.prepare("select * from cards where suspended=0 and reps>0 and due<=? order by due").all(now) as Row[]
    ).filter(mine);
    const sure = new Map(all.map((r) => [r.id, this.strength(r, now)]));
    const room = o.more ? most : Math.max(0, most - t.done);
    const due = all.sort((a, b) => sure.get(b.id)! - sure.get(a.id)!).slice(0, room);
    const first = (
      this.db
        .prepare("select * from cards where suspended=0 and reps=0 and due<=? order by added, due limit 400")
        .all(now) as Row[]
    )
      .filter(mine)
      .slice(0, o.more ? fresh : Math.max(0, Math.min(fresh - t.fresh, room - due.length + 3)));
    // Mixed: neighbours come from different places, and new ones stand between those you have met.
    const mix = (l: Row[]) => {
      const by = new Map<string, Row[]>();
      for (const r of l) by.set(r.ref, [...(by.get(r.ref) ?? []), r]);
      const out: Row[] = [];
      const piles = [...by.values()];
      while (piles.some((p) => p.length))
        for (const p of piles) {
          const r = p.shift();
          if (r) out.push(r);
        }
      return out;
    };
    const old = mix(due);
    const fr = mix(first);
    const step = fr.length ? Math.max(1, Math.floor((old.length + fr.length) / fr.length)) : 0;
    const cards: Row[] = [];
    let k = 0;
    for (let i = 0; old.length || fr.length; i++) {
      const n = step && (i % step === step - 1 || !old.length) && fr.length ? fr.shift() : (old.shift() ?? fr.shift());
      if (n) cards.push(n);
      if (++k > 5000) break;
    }
    return { cards: cards.map((r) => this.card(r)), later: Math.max(0, all.length - due.length), done: t.done };
  }
  private strength(r: Row, now = Date.now()) {
    const s = revive(r.state);
    if (!s.last_review) return 0;
    const x = (this.engine as any).retrievability?.(s, new Date(now));
    return typeof x === "number"
      ? x
      : (1 + (19 / 81) * ((now - s.last_review.getTime()) / DAY / Math.max(0.01, s.stability))) ** -0.5;
  }

  /** Three questions about a lesson that has just been read, today and not only from tomorrow: those that were not asked yet, or
   *  else those that are remembered least. */
  async about(ref: string): Promise<Session> {
    const d = await this.lib.doc(ref);
    const now = Date.now();
    for (const q of d.questions) this.add(q.id, ref, { due: morning() + DAY });
    const rows = d.questions.map((q) => this.row(q.id)).filter((r): r is Row => !!r && !r.suspended);
    const fresh = rows.filter((r) => !r.reps);
    const known = rows.filter((r) => r.reps).sort((a, b) => this.strength(a, now) - this.strength(b, now));
    // Spread over the lesson, for its first questions are about its first pages.
    const spread = fresh.filter((_, i) => i % Math.max(1, Math.ceil(fresh.length / 3)) === 0);
    return { cards: [...spread, ...known].slice(0, 3).map((r) => this.card(r)), later: 0, done: this.today().done };
  }

  async ask(id: string): Promise<Asked> {
    this.tuned();
    const r =
      this.row(id) ??
      ({
        id,
        ref: this.at(id),
        state: JSON.stringify(createEmptyCard()),
        reps: 0,
        lapses: 0,
        front: null,
      } as unknown as Row);
    const now = new Date();
    const before = this.answers(id, now.getTime())[0]?.before ?? r.state;
    const next = ([1, 2, 3, 4] as Grade[]).map((g) =>
      span(this.next(id, before, now, g).due.getTime() - now.getTime()),
    ) as Asked["next"];
    if (r.front !== null) {
      const at = this.at(r.ref);
      const d = at ? await this.lib.doc(at).catch(() => null) : null;
      const about = r.about ? JSON.parse(r.about) : undefined;
      return {
        ...this.card(r),
        q: await this.html(r.front),
        a: await this.html(r.back ?? ""),
        title:
          d?.title ?? (about ? (about.title === about.of ? about.of : `${about.of}: ${about.title}`) : "Your own card"),
        ...(about ? { about } : {}),
        course: d?.courseTitle,
        no: d?.no,
        anchor: r.ref.split("#")[1],
        next,
      };
    }
    const q = await this.lib.question(id);
    const atlas = id.startsWith("atlas/");
    const d = atlas ? null : await this.lib.doc(this.at(id));
    return {
      ...this.card(r),
      q: q.q,
      a: q.a,
      title: q.title,
      course: d?.courseTitle,
      no: d?.no,
      anchor: atlas ? undefined : id.split("#")[1],
      next,
    };
  }
  private async html(text: string) {
    const nodes = parse(text);
    await ready(fences(nodes).map((f) => parseInfo(f.info).lang));
    return new Show({
      link: (href) => (/^https?:/.test(href) ? { kind: "web", url: href } : { kind: "dead", why: "" }),
    }).blocks(nodes);
  }

  /** What is known of a topic, told by its questions. */
  knowledge(topic: string): Knowledge {
    const refs = new Set(
      this.lib
        .known()
        .filter((k) => k.topics.includes(topic))
        .map((k) => k.ref),
    );
    const units = new Set(this.lib.units(topic).map((u) => "atlas/" + u.id));
    const now = Date.now();
    let asked = 0;
    let remembered = 0;
    let due = 0;
    let sum = 0;
    for (const r of this.db.prepare("select * from cards where suspended=0 and reps>0").all() as Row[]) {
      if (!refs.has(this.at(r.ref)) && !units.has(r.ref)) continue;
      const p = this.strength(r, now);
      asked++;
      sum += p;
      if (p >= 0.8) remembered++;
      if (r.due <= now) due++;
    }
    return { asked, remembered, due, strength: asked ? sum / asked : 0 };
  }
  /** A short test of a topic: questions from different corners of it, the ones that reach furthest first. */
  async check(topic: string, n = 6): Promise<Card[]> {
    const t = this.lib.atlas.topics[topic];
    if (!t) throw new Fail(404, "No such topic.");
    const spread = <T>(l: T[], k: number) =>
      l.length <= k ? l : Array.from({ length: k }, (_, i) => l[Math.floor(((i + 0.5) * l.length) / k)]);
    const units = this.lib.units(topic).filter((u) => u.questions.length);
    const one = spread(units, Math.min(4, units.length)).map((u) => u.questions[u.questions.length >> 1].id);
    const parts = t.parts.map((p) => p.lessons.at(-1)!).filter(Boolean);
    const more: string[] = [];
    for (const l of spread(t.parts.length > 2 ? parts : t.parts.flatMap((p) => p.lessons), n - one.length)) {
      const d = await this.lib.doc(l.ref).catch(() => null);
      if (d?.questions.length) more.push(d.questions[d.questions.length >> 1].id);
    }
    return [...one, ...more]
      .slice(0, n)
      .map((id) => ({ id, ref: this.at(id), own: false, topic, path: t.paths[0], fresh: true, leech: false }));
  }
  make(front: string, back: string, ref: string) {
    const id = "own/" + randomUUID().slice(0, 10);
    this.add(id, ref, { front, back });
    this.app.emit("reviews", this.summary());
    return id;
  }
  change(id: string, o: { front?: string; back?: string; suspended?: boolean }) {
    const r = this.row(id);
    if (!r) throw new Fail(404, "This card no longer exists.");
    if (o.suspended !== undefined)
      this.db.prepare("update cards set suspended=? where id=?").run(o.suspended ? 1 : 0, id);
    if (r.front !== null && (o.front !== undefined || o.back !== undefined))
      this.db.prepare("update cards set front=?, back=? where id=?").run(o.front ?? r.front, o.back ?? r.back, id);
    this.mark(r.ref);
  }
  drop(id: string) {
    const r = this.row(id);
    if (!r) return;
    this.db.prepare("delete from cards where id=?").run(id);
    this.mark(r.ref);
  }
  /** Every card with its text, as a file that Anki reads: formulas in its own notation, the lesson as a tag. */
  async export(): Promise<string> {
    const cell = (h: string) =>
      `"${h
        .replace(
          /<(span|div) class="math(-block)?"[^>]*data-tex="([^"]*)"[^>]*>/g,
          (_, t, b, tex) => `<${t}>${b ? "\\[" : "\\("}${tex}${b ? "\\]" : "\\)"}\x01`,
        )
        .replace(/\x01[\s\S]*?(?=<\/(?:span|div)>(?:[^<]|<(?!\/(?:span|div)>|span|svg|math)))/g, "")
        .replace(/ (?:data-ref|data-ours|href)="[^"]*"/g, "")
        .replace(/\s+/g, " ")
        .replaceAll('"', '""')}"`;
    const out = ["#separator:Tab", "#html:true", "#columns:Front\tBack\tTags", "#tags column:3"];
    for (const r of this.db.prepare("select * from cards order by added").all() as Row[]) {
      const a = await this.ask(r.id).catch(() => null);
      if (a)
        out.push(
          [
            cell(a.q),
            cell(a.a),
            cell(
              [a.course, a.title]
                .filter(Boolean)
                .map((s) => readable(s!).replace(/\s+/g, "-"))
                .join(" "),
            ),
          ].join("\t"),
        );
    }
    return out.join("\n") + "\n";
  }
}

export default function (app: App) {
  const learn = new Learn(app);
  app.offer("learn", learn);
  again(app, morning);
  const seen = new Set<string>();
  app.on("progress", (e) => {
    for (const [ref, m] of Object.entries<any>(e.marks ?? {})) {
      const at = Math.max(m?.read ?? 0, m?.passed ?? 0);
      if (Date.now() - at > 60_000 || seen.has(ref + at)) continue;
      seen.add(ref + at);
      void learn.read(ref).catch((x) => app.log("Reviews:", x.message));
    }
  });
  app.route("GET", "/api/review", () => learn.summary());
  app.route("GET", "/api/review/session", (c) =>
    c.query("of")
      ? learn.about(c.query("of")!)
      : learn.session({ topic: c.query("topic") || undefined, more: !!c.query("more") }),
  );
  app.route("GET", "/api/review/check/:topic", async (c) => ({
    cards: await learn.check(c.params.topic),
    later: 0,
    done: 0,
  }));
  app.route("GET", "/api/review/ask", (c) => learn.ask(c.query("id")));
  app.route("GET", "/api/review/given", (c) => learn.given(c.query("id")));
  app.route("DELETE", "/api/review/given", (c) => {
    learn.withdraw(c.query("id"));
    return { ok: true };
  });
  app.route("GET", "/api/review/ahead", () => learn.ahead());
  app.route("POST", "/api/review/grade", async (c) => {
    const { id, grade, ms } = await c.json();
    if (typeof id !== "string" || id.length > 300 || ![1, 2, 3, 4].includes(grade))
      throw new Fail(400, "Say which question, and how it went.");
    return learn.grade(id, grade, Number(ms) || undefined);
  });
  app.route("POST", "/api/review/undo", () => ({ id: learn.undo() }));
  app.route("POST", "/api/review/cards", async (c) => {
    const { front, back, ref, id } = await c.json();
    if (id) {
      learn.add(String(id));
      return { id };
    }
    if (!String(front ?? "").trim()) throw new Fail(400, "A card needs a question.");
    return { id: learn.make(String(front).slice(0, 20_000), String(back ?? "").slice(0, 20_000), String(ref ?? "")) };
  });
  app.route("PATCH", "/api/review/cards", async (c) => {
    const { id, ...o } = await c.json();
    learn.change(String(id), o);
    return { ok: true };
  });
  app.route("DELETE", "/api/review/cards", (c) => {
    learn.drop(c.query("id"));
    return { ok: true };
  });
  app.route("GET", "/api/review/knowledge/:topic", (c) => learn.knowledge(c.params.topic));
  app.route("GET", "/api/review/export", async (c) => {
    const text = await learn.export();
    c.res
      .writeHead(200, {
        "Content-Type": "text/tab-separated-values; charset=utf-8",
        "Content-Disposition": 'attachment; filename="ocsr-cards.txt"',
      })
      .end(text);
  });
}
