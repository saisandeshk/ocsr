// Highlights and questions in lessons, exercises and problems. A mark is kept by its words and what stands around them;
// the reader finds it again in the text (client/src/features/lesson/marks.svelte.ts).
import type { App } from "../app.ts";
import { Fail } from "../http.ts";
type Mark = {
  id: string;
  kind: "mark" | "question";
  text: string;
  before: string;
  after: string;
  a: string;
  note?: string;
  made: number;
};

export default function (app: App) {
  const db = app.store.db;
  db.exec(
    "create table if not exists marks (ref text not null, id text not null, mark text not null, primary key (ref, id)) without rowid",
  );
  const of = (ref: string) =>
    (db.prepare("select mark from marks where ref=?").all(ref) as { mark: string }[])
      .map((r) => JSON.parse(r.mark) as Mark)
      .sort((a, b) => a.made - b.made);
  const text = (v: unknown, most: number) => (typeof v === "string" ? v.slice(0, most) : "");
  /** Everything marked anywhere, newest first: { ref, marks }. */
  app.offer("marks", {
    of,
    all: () =>
      (db.prepare("select ref, mark from marks").all() as { ref: string; mark: string }[])
        .map((r) => ({ ref: r.ref, ...(JSON.parse(r.mark) as Mark) }))
        .sort((a, b) => b.made - a.made),
  });
  app.route("GET", "/api/marks/*ref", (c) => ({ marks: of(c.params.ref) }));
  app.route("PUT", "/api/marks/*ref", async (c) => {
    const m = await c.json();
    const mark: Mark = {
      id: text(m.id, 40),
      kind: m.kind === "question" ? "question" : "mark",
      text: text(m.text, 8000),
      before: text(m.before, 80),
      after: text(m.after, 80),
      a: text(m.a, 200),
      ...(m.note ? { note: text(m.note, 8000) } : {}),
      made: Number(m.made) || Date.now(),
    };
    if (!mark.id || !mark.text) throw new Fail(400, "There is nothing to mark.");
    db.prepare("insert or replace into marks values (?,?,?)").run(c.params.ref, mark.id, JSON.stringify(mark));
    return mark;
  });
  app.route("DELETE", "/api/marks/*ref", (c) => {
    db.prepare("delete from marks where ref=? and id=?").run(c.params.ref, c.query("id"));
    return { ok: true };
  });
}
