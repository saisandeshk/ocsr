// "Show me around": a way through the code that lies in a workspace, from place to place, with a few words at each. Whoever thinks along
// (server/mind.ts) writes it stop by stop, so that the first can be looked at while the others are on their way. A place that is not
// in the code is not shown.
//   GET    /api/walks/:workspace               those that were made here, a line for each
//   POST   /api/walks/:workspace               { root, wish }: begins one, and answers before it has a stop; or the one there is
//   GET    /api/walks/:workspace/:id           as far as it is; `walk` tells the windows when there is more
//   GET    /api/walks/:workspace/:id/text      what is said in it with the code as it is now, `?stop=2` of one stop
//   POST   /api/walks/:workspace/:id/again     writes it once more
//   POST   /api/walks/:workspace/:id/:n        somebody was at this stop
//   DELETE /api/walks/:workspace/:id
import { randomUUID } from "node:crypto";
import { readFileSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { whereIs, whereNow, type Stop, type Walk, type WalkLine } from "../../../shared/walk.ts";
import type { App } from "../../app.ts";
import { Fail, inside } from "../../http.ts";
import type { Mind } from "../../mind.ts";
import { gather, listed, MUCH, outlines, piece, read as readText, type Text } from "./gather.ts";
import { PICKS, WALKS } from "./words.ts";

/** What stands in the database beside the address of a walk. */
type Body = Pick<Walk, "what" | "stops" | "tries" | "next" | "reads" | "of">;
const LONGEST = 80; // lines of one stop
const WHOLE = 700; // of a file of which nobody said what matters in it

const words = (x: unknown, most: number) => (typeof x === "string" && x.trim() ? x.trim().slice(0, most) : undefined);
const json = (line: string): any => {
  try {
    return JSON.parse(line.trim().replace(/,$/, ""));
  } catch {}
};
/** What stands in a list, on a tab and in a question is shown as it is, and there a backtick would be only that. */
const heading = (x: unknown) => words(typeof x === "string" ? x.replaceAll("`", "") : x, 120);
/** One line of what was written: a stop at a place that is there, or something about the whole. */
export function heard(line: string, files: Map<string, string[]>): Partial<Body> & { stop?: Stop } {
  const m = json(line);
  if (!m || typeof m !== "object") return {};
  const [what, tries, next] = [words(m.what, 1200), words(m.try, 500), heading(m.next)];
  if (what) return { what };
  if (tries) return { tries: [tries] };
  if (next) return { next: [next.replace(/[?.]$/, "")] };
  const [title, text, see] = [heading(m.title), words(m.text, 2500), words(m.see, 1000)];
  const path = words(m.file, 1000)?.replace(/^\.\//, "");
  const lines = path && files.get(path);
  if (!lines || !title || !text || !Number.isInteger(m.from)) return {};
  const to = Number.isInteger(m.to) ? Math.max(m.from, m.to) : m.from;
  const at = whereIs(lines, { from: m.from, to, see: see ?? lines[m.from - 1] ?? "" });
  if (!at) return {};
  at.to = Math.min(at.to, at.from + LONGEST);
  while (at.to > at.from && !lines[at.to - 1].trim()) at.to--;
  const [ask, answer] = [words(m.ask, 600), words(m.answer, 1200)];
  return {
    stop: { title, path, ...at, see: lines[at.from - 1].trim(), text, ...(ask && answer ? { ask, answer } : {}) },
  };
}
/** What is to be read of a large program: the pieces that were asked for, as far as there is room. `more` reads a file that was not
 *  looked at before: whoever knows the program knows it by its name. */
export async function chosen(answer: string, texts: Text[], more?: (name: string) => Promise<Text | null>) {
  const by = new Map(texts.map((t) => [t.name, t]));
  const out: { t: Text; from: number; to: number }[] = [];
  let left = MUCH;
  for (const l of answer.split("\n")) {
    const m = json(l);
    const name = String(m?.file ?? "").replace(/^\.\//, "");
    const t = name && left > 1000 ? (by.get(name) ?? (await more?.(name))) : null;
    if (!t || out.length > 20) continue;
    const from = Number.isInteger(m.from) ? Math.min(Math.max(1, m.from - 2), t.lines.length) : 1;
    let to = Number.isInteger(m.to) ? Math.min(t.lines.length, Math.max(from, m.to + 2)) : from + WHOLE - 1;
    to = Math.min(to, t.lines.length);
    let size = 0;
    for (let i = from; i <= to; i++) {
      size += t.lines[i - 1].length + 5;
      if (size > left) to = Math.max(from, i - 1);
    }
    left -= Math.min(size, left);
    out.push({ t, from, to });
  }
  return out;
}
const quote = (s: string) => s.replace(/["<>\n]/g, " ").slice(0, 300);

export default function (app: App) {
  const db = app.store.db;
  db.exec(
    "create table if not exists walks (id text primary key, workspace text not null, made integer not null, root text not null, wish text not null, body text not null, error text) without rowid; create index if not exists walks_there on walks (workspace, made)",
  );
  const mind = app.use<Mind>("mind");
  const spaces = app.use("workspaces");
  /** Those that are being written now. */
  const making = new Map<string, AbortController>();
  app.onClose(() => making.forEach((m) => m.abort()));

  const row = (workspace: string, id: string) => {
    const r = db.prepare("select * from walks where workspace=? and id=?").get(workspace, id) as any;
    if (!r) throw new Fail(404, "This walk is gone.");
    return r;
  };
  const read = ({ body, error, ...r }: any): Walk => ({
    ...r,
    ...(JSON.parse(body) as Body),
    making: making.has(r.id),
    ...(error ? { error } : {}),
  });
  /** `seen`: nothing is new but that somebody was at this stop. */
  const change = (w: { workspace: string; id: string }, f: (b: Body) => void, error?: string, seen?: number) => {
    const b = JSON.parse(row(w.workspace, w.id).body) as Body;
    f(b);
    db.prepare("update walks set body=?, error=? where id=?").run(JSON.stringify(b), error ?? null, w.id);
    app.emit("walk", { id: w.id, workspace: w.workspace, seen });
  };
  /** Where a walk is at home, and the one file it is about, if it is about one. */
  const place = (workspace: string, root: string) => {
    const at = inside(spaces.dir(workspace), root);
    const s = statSync(at, { throwIfNoEntry: false });
    if (!s) throw new Fail(404, `${root || "This folder"} is not here any more.`);
    return s.isDirectory()
      ? { dir: at, one: "", above: root ? root + "/" : "" }
      : { dir: dirname(at), one: root.split("/").at(-1)!, above: root.includes("/") ? dirname(root) + "/" : "" };
  };

  async function write(w: Walk, signal: AbortSignal) {
    const { dir, one, above } = place(w.workspace, w.root);
    const { all, texts, readme } = await gather(dir, one, w.wish);
    if (!texts.length) return "There is no code in there that one could be shown around in.";
    const wish = w.wish
      ? `What they want to understand: ${quote(w.wish)}\nGive them 3 to 8 stops.`
      : one
        ? "They want to understand this file: what it is for, and how it does that.\nGive them 4 to 9 stops."
        : "They want to see the whole of it: what it does, and how it does that.\nGive them 7 to 12 stops.";
    const name = `<program name="${quote(one || w.root.split("/").at(-1) || w.workspace)}">`;
    const about = readme && `<readme>\n${readme}\n</readme>`;
    // A small program is read as a whole. Of a large one first what is defined where.
    let some = texts.map((t) => ({ t, from: 1, to: t.lines.length }));
    if (texts.reduce((s, t) => s + t.size, 0) > MUCH) {
      const { answer, wrong } = await mind.think({
        system: PICKS,
        text: [name, about, listed(all), ...outlines(texts), wish.split("\n")[0]].filter(Boolean).join("\n\n"),
        signal,
      });
      if (wrong || signal.aborted) return wrong;
      const there = new Set(all);
      some = await chosen(answer, texts, async (name) => (there.has(name) ? readText(dir, name) : null));
      // Whoever did not say what to read is given what is most telling.
      if (!some.length) some = await chosen(texts.map((t) => JSON.stringify({ file: t.name })).join("\n"), texts);
    }
    const names = [...new Set(some.map((x) => x.t.name))];
    change(w, (b) => Object.assign(b, { reads: names, of: all.length }));
    const files = new Map(some.map((x) => [x.t.name, x.t.lines]));
    let rest = "";
    let got = 0;
    const take = (line: string) => {
      if (signal.aborted) return;
      const { stop, what, tries, next } = heard(line, files);
      if (stop && ++got <= 16) change(w, (b) => b.stops.push({ ...stop, path: above + stop.path }));
      else if (what || tries || next)
        change(w, (b) => {
          if (what) b.what ||= what;
          b.tries = [...b.tries, ...(tries ?? [])].slice(0, 3);
          b.next = [...b.next, ...(next ?? [])].slice(0, 3);
        });
    };
    const { wrong } = await mind.think(
      {
        system: WALKS,
        text: [name, about, listed(all, 250), ...some.map((x) => piece(x.t, x.from, x.to)), wish]
          .filter(Boolean)
          .join("\n\n"),
        signal,
      },
      {
        text(more) {
          const lines = (rest + more).split("\n");
          rest = lines.pop()!;
          lines.forEach(take);
        },
      },
    );
    take(rest);
    return wrong || (got ? "" : "No way through it came of this. Try again, or ask for one thing in it.");
  }
  function begin(w: Walk) {
    const stop = new AbortController();
    making.set(w.id, stop);
    void write(w, stop.signal)
      .catch((e) => e.message as string)
      .then((wrong) => {
        making.delete(w.id);
        if (!stop.signal.aborted) change(w, () => {}, wrong || undefined);
      })
      .catch(() => making.delete(w.id)); // it was thrown away meanwhile
  }

  app.route("GET", "/api/walks/:workspace", (c): WalkLine[] =>
    (db.prepare("select * from walks where workspace=? order by made desc limit 100").all(c.params.workspace) as any[])
      .map(read)
      .map(({ id, made, root, wish, making, stops }) => ({
        id,
        made,
        root,
        wish,
        making,
        total: stops.length,
        seen: stops.filter((s) => s.seen).length,
      })),
  );
  app.route("POST", "/api/walks/:workspace", async (c) => {
    const w = spaces.get(c.params.workspace);
    const { root = "", wish = "" } = await c.json<{ root?: string; wish?: string }>();
    if (typeof root !== "string" || typeof wish !== "string") throw new Fail(400, "Around what?");
    place(w.id, root);
    // One that was made before is gone on with, and somebody who has pressed twice wants one.
    const asked = wish.trim().slice(0, 500);
    const had = (
      db.prepare("select * from walks where workspace=? and root=? order by made desc").all(w.id, root) as any[]
    )
      .map(read)
      .find((x) => x.wish.toLowerCase() === asked.toLowerCase() && (x.making || x.stops.length));
    if (had) return had;
    mind.ready();
    const id = randomUUID().slice(0, 12);
    const body: Body = { what: "", stops: [], tries: [], next: [], reads: [], of: 0 };
    db.prepare("insert into walks values (?,?,?,?,?,?,?)").run(
      id,
      w.id,
      Date.now(),
      root,
      asked,
      JSON.stringify(body),
      null,
    );
    begin(read(row(w.id, id)));
    return read(row(w.id, id));
  });
  app.route("GET", "/api/walks/:workspace/:id", (c) => read(row(c.params.workspace, c.params.id)));
  app.route("GET", "/api/walks/:workspace/:id/text", (c) => {
    const w = read(row(c.params.workspace, c.params.id));
    const only = c.query("stop");
    const dir = spaces.dir(w.workspace);
    const stops = only ? w.stops.slice(Number(only), Number(only) + 1) : w.stops;
    const text = stops.map((s) => {
      let code = "";
      try {
        const lines = readFileSync(inside(dir, s.path), "utf8").split(/\r?\n/);
        const at = whereNow(lines, s);
        if (at) code = lines.slice(at.from - 1, at.to).join("\n");
      } catch {}
      return `## ${s.title} (${s.path})\n${s.text}${code ? `\n\`\`\`\n${code}\n\`\`\`` : ""}`;
    });
    return { text: [!only && w.what, ...text].filter(Boolean).join("\n\n").slice(0, 60_000) };
  });
  app.route("POST", "/api/walks/:workspace/:id/again", (c) => {
    const { workspace, id } = c.params;
    if (making.has(id)) throw new Fail(409, "It is being written.");
    mind.ready();
    change({ workspace, id }, (b) => Object.assign(b, { what: "", stops: [], tries: [], next: [], reads: [], of: 0 }));
    begin(read(row(workspace, id)));
    return read(row(workspace, id));
  });
  app.route("POST", "/api/walks/:workspace/:id/:n", (c) => {
    const n = Number(c.params.n);
    const b = JSON.parse(row(c.params.workspace, c.params.id).body) as Body;
    if (!b.stops[n]) throw new Fail(404, "There is no such stop.");
    const own = row(c.params.workspace, c.params.id).error ?? undefined;
    if (!b.stops[n].seen) change(c.params as any, (b) => void (b.stops[n].seen = true), own, n);
    return {};
  });
  app.route("DELETE", "/api/walks/:workspace/:id", (c) => {
    const { workspace, id } = c.params;
    making.get(id)?.abort();
    db.prepare("delete from walks where workspace=? and id=?").run(workspace, id);
    return {};
  });
}
