// Questions about what is in front of the reader. They are answered by a program on this machine: the `claude` command
// with the plan it is signed in to, or any other that reads a question and writes an answer (`ask.command` in
// config.json). It is off until someone chooses one in the settings, and nothing is sent before a question is asked.
//   GET    /api/ask                          who could answer here
//   GET    /api/ask/:workspace               what was asked, oldest first
//   POST   /api/ask/:workspace   Question    the answer as it comes: one AskEvent to a line
//   DELETE /api/ask/:workspace?id=           forgets one, or all of them
import { randomUUID } from "node:crypto";
import type { Answerers, Asked, AskEvent, Part, Question } from "../../../shared/ask.ts";
import type { App } from "../../app.ts";
import { Fail } from "../../http.ts";
import type { Mind } from "../../mind.ts";
import { BESIDE, DRAWS, RULES } from "./words.ts";

const MOST = { part: 24_000, all: 90_000, earlier: 6 };

/** Everything the program is told, as one text. */
export function compose(q: Question, about: string, earlier: Asked[]) {
  const tag = (s: string) => s.replace(/["<>\n]/g, " ").slice(0, 200);
  let left = MOST.all;
  const parts = q.parts.map((p) => {
    const text = p.text.length > MOST.part ? p.text.slice(0, MOST.part) + "\n(cut here)" : p.text;
    const fits = text.slice(0, Math.max(0, left));
    left -= fits.length;
    return fits ? `<sees kind="${tag(p.kind)}" title="${tag(p.title)}">\n${fits}\n</sees>` : "";
  });
  const before = earlier
    .filter((a) => a.answer)
    .slice(-MOST.earlier)
    .map((a) => {
      const said = a.answer.replace(/<svg[\s\S]*?<\/svg>/g, "(a picture)").slice(0, 6000);
      return `<earlier>\nThey asked: ${a.question}\nYou answered: ${said}\n</earlier>`;
    });
  return [about && `They are working on: ${about}.`, ...parts, ...before, `Their question: ${q.question}`]
    .filter(Boolean)
    .join("\n\n");
}

export default function (app: App) {
  const db = app.store.db;
  db.exec(
    "create table if not exists asked (id text primary key, workspace text not null, thread text not null, at integer not null, question text not null, saw text not null, answer text not null, error text) without rowid; create index if not exists asked_there on asked (workspace, at)",
  );
  const mind = app.use<Mind>("mind");
  const read = (r: any): Asked => ({
    id: r.id,
    thread: r.thread,
    at: r.at,
    question: r.question,
    saw: JSON.parse(r.saw),
    answer: r.answer,
    ...(r.error ? { error: r.error } : {}),
  });
  const list = (workspace: string, most = 60) =>
    (db.prepare("select * from asked where workspace=? order by at desc limit ?").all(workspace, most) as any[])
      .map(read)
      .reverse();

  app.route("GET", "/api/ask", (): Answerers => mind.people);
  app.route("GET", "/api/ask/:workspace", (c) => list(c.params.workspace));
  app.route("DELETE", "/api/ask/:workspace", (c) => {
    const id = c.query("id");
    if (id) db.prepare("delete from asked where workspace=? and id=?").run(c.params.workspace, id);
    else db.prepare("delete from asked where workspace=?").run(c.params.workspace);
    return { ok: true };
  });
  app.route("POST", "/api/ask/:workspace", async (c) => {
    const w = app.use("workspaces").get(c.params.workspace);
    const q = await c.json<Question>();
    if (!q.question?.trim() || !Array.isArray(q.parts)) throw new Fail(400, "There is no question.");
    q.id = String(q.id || randomUUID());
    q.thread = String(q.thread || q.id);
    mind.ready(q);
    const topic = w.topic && app.use("content").atlas.topics[w.topic]?.title;
    const parts = q.parts.filter((p): p is Part => typeof p?.text === "string" && !!p.text.trim()).slice(0, 12);
    const text = compose(
      { ...q, question: q.question.slice(0, 8000), parts },
      [w.name, topic !== w.name && topic].filter(Boolean).join(", topic "),
      list(w.id).filter((a) => a.thread === q.thread && a.id !== q.id),
    );

    c.res.writeHead(200, { "Content-Type": "application/x-ndjson", "Cache-Control": "no-store" });
    const tell = (e: AskEvent) => c.res.writable && c.res.write(JSON.stringify(e) + "\n");
    const left = new AbortController();
    c.res.on("close", () => !c.res.writableFinished && left.abort());
    const { answer, wrong } = await mind.think(
      {
        using: q.using,
        // Whoever draws in haste draws badly.
        how: q.draw && q.how === "quick" ? "balanced" : q.how,
        system: q.draw ? DRAWS : q.beside ? BESIDE : RULES,
        text,
        signal: left.signal,
      },
      { text: (text) => tell({ text }), thinking: () => tell({ thinking: true }) },
    );
    // What is said in passing is not kept.
    if ((answer || wrong) && !q.beside)
      db.prepare("insert or replace into asked values (?,?,?,?,?,?,?,?)").run(
        q.id,
        w.id,
        q.thread,
        Date.now(),
        q.question,
        JSON.stringify(parts.map((x) => x.title)),
        answer,
        wrong || null,
      );
    tell(wrong ? { error: wrong } : { done: true });
    c.res.end();
  });
}
