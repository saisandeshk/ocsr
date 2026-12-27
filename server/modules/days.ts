// What was done on which day. Nearly all of it is kept somewhere already: when a lesson was read and an exercise solved, every answer in
// a review, every version of a file. Only what was open in front of the reader leaves no trace of its own, so that is noted here.
//   GET /api/days?from=&to=   the days in between, by default the last seven
import { days, morning, type Day, type Days, type Did, type Seen, type Wrote } from "../../shared/days.ts";
import { langName } from "../../shared/syntax.ts";
import type { Source, SourceKind, Workspace } from "../../shared/types.ts";
import type { App } from "../app.ts";
import type { Content } from "./content/index.ts";
import type { Courses } from "./courses/index.ts";
import type { Known } from "./content/library.ts";
import type { History } from "./history.ts";
import type { Hunts } from "./hunts/index.ts";
import type { Maker } from "./made/index.ts";
import type { Workspaces } from "./workspaces.ts";

/** Someone who looks at a page for less has only passed through. */
const GLANCE = 45_000;

export default function (app: App) {
  const db = app.store.db;
  const spaces = app.use<Workspaces>("workspaces");
  const history = app.use<History>("history");
  const lib = app.use<Content>("content");
  db.exec(
    "create table if not exists seen (day integer not null, space integer not null, source text not null, what text not null, first integer not null, last integer not null, primary key (day, space, source)) without rowid",
  );
  const note = db.prepare(
    "insert into seen values (?,?,?,?,?,?) on conflict do update set what=excluded.what, last=excluded.last",
  );
  // A workspace is known by when it was made, as in the history: that survives a new name and the trash.
  spaces.onShow = (w: Workspace) => {
    const s = w.sources.find((x) => x.id === w.active);
    // Questions are counted by their answers, a mistake when it is found, and an exercise once it is one.
    if (!s || ["topic", "route", "notes", "quiz", "making", "hunt"].includes(s.kind) || w.view === "code") return;
    const now = Date.now();
    const { icon: _, trail: __, id, ...what } = s;
    note.run(morning(now), Math.round(w.created), id, JSON.stringify(what), now, now);
  };

  /** What the library calls things. Asked anew when the library has changed. */
  type Named = Omit<Known, "kind"> & { kind: SourceKind; url?: string; path?: string };
  let names = { of: null as unknown, stamp: 0, by: new Map<string, Named>() };
  const named = (ref: string): Named | undefined => {
    if (ref.startsWith("made/")) {
      const m = app.use<Maker>("made").list().find((x) => x.ref === ref); // prettier-ignore
      return m && ({ ref, kind: "problem", title: m.title, under: m.about.of, topics: [] } as unknown as Named);
    }
    const mine = app.use<Courses>("courses");
    if (names.of !== lib.index || names.stamp !== mine.stamp) {
      names = { of: lib.index, stamp: mine.stamp, by: new Map(lib.known().map((k) => [k.ref, k])) };
      // What a route has besides: a stretch of a lesson, a page of the web.
      for (const s of lib.atlas.routes.flatMap((r) => r.stages.flatMap((g) => g.steps))) {
        const under = s.by ?? "";
        const topics = [s.topic];
        if (s.kind === "link")
          names.by.set(s.key, {
            ref: s.ref,
            kind: /^https:\/\/(www\.)?youtu/.test(s.url!) ? "video" : "site",
            title: s.title,
            under,
            topics,
            url: s.url,
          });
        else if (s.key !== s.ref) names.by.set(s.key, { ...names.by.get(s.ref)!, ref: s.ref });
      }
      // On a route of one's own a step and all that is linked in it are one thing.
      for (const r of mine.all().routes)
        for (const s of r.stages.flatMap((g) => g.steps)) {
          const kind = /^(video|recording)$/.test(s.links?.[0]?.kind ?? "") ? "video" : "site";
          const it: Named = { ref: s.key, kind, title: s.title, under: r.title, topics: [], url: s.url, path: r.path };
          for (const key of [s.key, ...s.links!.flatMap((l) => (l.url ? l.key : []))])
            if (!names.by.has(key)) names.by.set(key, it);
        }
    }
    return names.by.get(ref);
  };
  const line = (topic?: string) => (topic ? lib.atlas.topics[topic]?.paths[0] : undefined);

  function between(from: number, to: number): Days {
    const all = new Map<number, Day>();
    const day = (at: number) => {
      const m = morning(at);
      if (!all.has(m)) all.set(m, { at: m, did: [], seen: [], wrote: [], asked: 0, kept: 0 });
      return all.get(m)!;
    };
    const within = (at: number | null): at is number => at !== null && at >= from && at < to;

    const did = (ref: string, what: Did["what"], at: number) => {
      const k = named(ref);
      const t = lib.atlas.topics[ref];
      if (!k && !t) return; // a course that is not here any more
      const topic = k ? k.topics[0] : ref;
      if (day(at).did.some((x) => x.what === what && x.ref === (k?.ref ?? ref))) return; // a stretch, and then all of it
      day(at).did.push({
        what,
        ref: k?.ref ?? ref,
        ...(k?.url ? { url: k.url } : {}),
        at,
        topic,
        path: line(topic) ?? k?.path,
        ...(k
          ? { kind: k.kind, title: k.title, by: k.kind === "lesson" ? `Lesson ${k.no}` : k.under }
          : { kind: "topic", title: t!.title }),
      });
    };
    for (const r of db
      .prepare(
        "select ref, read, done, passed from progress where max(ifnull(read,0), ifnull(done,0), ifnull(passed,0)) >= ?",
      )
      .all(from) as { ref: string; read: number | null; done: number | null; passed: number | null }[]) {
      if (lib.atlas.topics[r.ref]) {
        if (within(r.done)) did(r.ref, "known", r.done);
        continue;
      }
      const hunt = r.ref.startsWith("hunt/") && app.use<Hunts>("hunts").named(r.ref.slice(5));
      if (hunt) {
        const [topic] = hunt.topics;
        if (within(r.passed))
          day(r.passed).did.push({
            what: "found",
            kind: "hunt",
            ref: hunt.id,
            title: hunt.title,
            by: langName[hunt.lang],
            at: r.passed,
            topic,
            path: line(topic),
          });
        continue;
      }
      // Proven by tests or said by the reader: the first of both. A lesson or a page is read and nothing more.
      const solved = Math.min(r.passed ?? Infinity, r.done ?? Infinity);
      const read = ["lesson", "site", "video"].includes(named(r.ref)?.kind ?? "");
      const at = read ? Math.min(r.read ?? Infinity, solved) : solved;
      if (within(at)) did(r.ref, read ? "read" : "solved", at);
    }
    for (const r of db
      .prepare("select ref, last from builds where times > 1 and last >= ? and last < ?")
      .all(from, to) as {
      ref: string;
      last: number;
    }[])
      did(r.ref, "again", r.last);

    for (const r of db.prepare("select at, grade from reviews where at >= ? and at < ?").all(from, to) as {
      at: number;
      grade: number;
    }[]) {
      const d = day(r.at);
      d.asked++;
      if (r.grade > 1) d.kept++;
    }

    const made = new Map(spaces.list().map((w) => [Math.round(w.created), w]));
    for (const r of db
      .prepare("select * from seen where day >= ? and day < ? and last - first >= ?")
      .all(from, to, GLANCE) as { day: number; space: number; source: string; what: string; last: number }[]) {
      const w = made.get(r.space);
      if (!w) continue; // it was deleted
      const { at: place, ...s } = JSON.parse(r.what) as Omit<Source, "id">;
      const topic = s.ref && named(s.ref)?.topics[0];
      const seen: Seen = {
        ...s,
        ...(place ? { place } : {}),
        workspace: w.id,
        source: r.source,
        open: w.sources.some((x) => x.id === r.source),
        path: line(topic || undefined) ?? w.path,
        at: r.last,
      };
      const d = day(r.day);
      // Finished on that day: it stands there already. The same page in two workspaces is one page.
      const same = (x: { ref?: string; url?: string }) => (s.ref ? x.ref === s.ref : !!s.url && x.url === s.url);
      if (d.did.some(same) || d.seen.some(same)) continue;
      d.seen.push(seen);
    }

    for (const r of history.touched(from, to)) {
      const w = made.get(r.space);
      if (!w) continue;
      const d = day(r.at);
      let e = d.wrote.find((x) => x.workspace === w.id);
      if (!e)
        d.wrote.push((e = { workspace: w.id, name: w.name, path: w.path, files: [], notes: false, at: 0 } as Wrote));
      e.at = Math.max(e.at, r.at);
      if (r.path === "notes.md") e.notes = true;
      else if (!e.files.includes(r.path)) e.files.push(r.path);
    }

    const list = [...all.values()].sort((a, b) => b.at - a.at);
    for (const d of list) {
      d.did.sort((a, b) => a.at - b.at);
      d.seen.sort((a, b) => a.at - b.at);
      d.wrote.sort((a, b) => a.at - b.at);
    }
    return { days: list, first: first() };
  }
  /** The first day of all. */
  const first = () => {
    const least = (q: string) => (db.prepare(q).get() as { at: number | null }).at ?? Infinity;
    const at = Math.min(
      least("select min(min(ifnull(read,9e15), ifnull(done,9e15), ifnull(passed,9e15))) as at from progress"),
      least("select min(at) as at from reviews"),
      least("select min(first) as at from seen"),
      history.first() ?? Infinity,
    );
    return at < 9e15 ? morning(at) : undefined;
  };

  app.route("GET", "/api/days", (c) => {
    const to = Number(c.query("to")) || days(morning(), 1);
    return between(Number(c.query("from")) || days(to, -7), to);
  });
}
