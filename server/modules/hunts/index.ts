// Find the mistake: programs that are right but for one place. all.ts knows which there are; this chooses among them, puts one into
// a workspace, helps where that is asked for, and says at the end what it was. Checking them is the business of modules/practice.
//   GET  /api/hunts/today            the one of today
//   GET  /api/hunts/topic/:id        how many belong to a station, and the next of them
//   GET  /api/hunts/of/*ref          the next one made out of this exercise
//   GET  /api/hunts/find?q=          by their titles
//   GET  /api/hunt/*id?in=           its page, as it looks from this workspace
//   POST /api/hunt/begin|help|show/*id   { workspace }
import { createHash } from "node:crypto";
import { copyFileSync, existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { basename, dirname, join } from "node:path";
import { morning } from "../../../shared/days.ts";
import {
  around,
  bare,
  briefly,
  differing,
  follow,
  markOf,
  type Hunt,
  type HuntEnd,
  type HuntHelp,
  type HuntPage,
  type HuntToday,
  type HuntTopic,
  type Piece,
} from "../../../shared/hunts.ts";
import { made, standing, type Marks } from "../../../shared/progress.ts";
import { langName, langOf } from "../../../shared/syntax.ts";
import type { Doc, Lang } from "../../../shared/types.ts";
import type { App } from "../../app.ts";
import { Fail, inside } from "../../http.ts";
import type { Content } from "../content/index.ts";
import { dataOf } from "../content/library.ts";
import { paint, ready } from "../content/paint.ts";
import type { History } from "../history.ts";
import type { Progress } from "../progress.ts";
import type { Workspaces } from "../workspaces.ts";
import { allOf, type HuntAt } from "./all.ts";

export type Hunts = {
  /** The one that a file in a workspace belongs to. */
  at(path: string): HuntAt | undefined;
  named(id: string): HuntAt | undefined;
  /** All its tests pass now. */
  passed(id: string, workspace: string): void;
};
/** What is kept of one: how the reader mended it. */
type Kept = { yours?: Piece[]; more?: number; large?: boolean };

/** One that was shown comes back after three weeks: by then one has to look for it again. */
const BACK = 21 * 86_400_000;
/** Where someone begins who has not been anywhere yet. */
const GENTLE = "python-programming";
/** So many lines of a change are shown. */
const SHOWN = 24;
const linesOf = (s: string) => s.split("\n");
const dice = (s: string) => createHash("sha256").update(s).digest().readUInt32BE() / 2 ** 32;
const sizeOf = (p: Piece[]) => p.reduce((n, x) => n + Math.max(x.was.length, x.now.length), 0);
/** The same but for blanks and line breaks. */
const alike = (a: string, b: string) => a.replace(/\s+/g, "") === b.replace(/\s+/g, "");
/** What a program differs in, without comments and lines that were only set in another way. */
function changes(a: string, b: string, lang: Lang) {
  const [x, y] = [a, b].map((t) => linesOf(bare(t, lang)));
  let by = 0;
  return differing(linesOf(a), linesOf(b)).filter((p) => {
    const from = p.at - 1;
    const to = from + by;
    by += p.now.length - p.was.length;
    return !alike(x.slice(from, from + p.was.length).join(""), y.slice(to, to + p.now.length).join(""));
  });
}

export default function (app: App) {
  const lib = app.use<Content>("content");
  const progress = app.use<Progress>("progress");
  const spaces = app.use<Workspaces>("workspaces");
  const history = app.use<History>("history");

  /** Read when somebody asks for the first time, and again when the material has changed. */
  let known = { stamp: "", all: [] as HuntAt[], byId: new Map<string, HuntAt>(), byFolder: new Map<string, HuntAt>() };
  const every = () => {
    if (known.stamp !== lib.stamp) {
      const all = allOf(lib);
      known = {
        stamp: lib.stamp,
        all,
        byId: new Map(all.map((h) => [h.id, h])),
        byFolder: new Map(all.map((h) => [h.folder, h])),
      };
    }
    return known;
  };
  const get = (id: string) => {
    const h = every().byId.get(id);
    if (!h) throw new Fail(404, "This program is no longer offered. What it was made of has changed.");
    return h;
  };
  const stateOf = (id: string, marks: Marks, now = Date.now()): Hunt["state"] => {
    const m = marks[markOf(id)];
    if (m?.passed) return "found";
    if (m?.read) return (m.due ?? 0) > now ? "shown" : "new";
    return m?.opened ? "begun" : "new";
  };
  const card = (h: HuntAt, marks: Marks): Hunt => ({
    id: h.id,
    ref: h.ref,
    title: h.title,
    lang: h.lang,
    level: h.level,
    topic: h.topics[0],
    state: stateOf(h.id, marks),
    spoils: !made(marks[h.ref]),
  });

  /* ── Choosing ────────────────────────────────────────────────────────── */
  const open = (h: HuntAt, marks: Marks) => ["new", "begun"].includes(stateOf(h.id, marks));
  /** Those that can be offered. Whoever has searched a program knows it: its other mistakes come when there is nothing else. */
  function offered(marks: Marks, not?: HuntAt): HuntAt[] {
    const all = every().all;
    const over = new Set(all.filter((h) => marks[markOf(h.id)] && !open(h, marks)).map((h) => h.ref));
    if (not) over.add(not.ref);
    const list = all.filter((h) => h.id !== not?.id && open(h, marks));
    const fresh = list.filter((h) => !over.has(h.ref));
    return fresh.length ? fresh : list;
  }
  /** Languages in which the reader has worked on a file of their own. */
  const written = () =>
    new Set(history.touched(0, Date.now()).flatMap((r) => (r.path.startsWith("hunts/") ? [] : [langOf(r.path)])));
  /** One that suits the reader: `seed` decides among those that do, so that a day has one and not another at every look. */
  function choose(seed: string, not?: HuntAt): HuntAt | undefined {
    const marks = progress.all();
    const list = offered(marks, not);
    const state = new Map(Object.values(lib.atlas.topics).map((t) => [t.id, standing(t, marks).state]));
    const of = (h: HuntAt, ...s: string[]) => h.topics.some((t) => s.includes(state.get(t)!));
    // Whoever is about to solve something should not see how it is done.
    const soon = (h: HuntAt) => !made(marks[h.ref]) && (!!marks[h.ref]?.opened || of(h, "underway"));
    const found = Object.keys(marks).filter((r) => r.startsWith("hunt/") && marks[r].passed).length;
    const level = 1 + Math.floor(found / 4);
    const free = list.filter((h) => !soon(h));
    const fit = free.filter((h) => h.level <= level);
    const langs = written();
    const groups = [
      // What was shown some weeks ago, and what they have solved themselves.
      free.filter((h) => marks[markOf(h.id)]?.read || made(marks[h.ref])),
      // Stations they have been at.
      fit.filter((h) => of(h, "known", "fading")),
      // The languages they write, where not much has to be known besides: at the station of the language, or an early one.
      fit.filter(
        (h) =>
          langs.has(h.lang) &&
          h.topics.some((t) => t === `${h.lang}-programming` || lib.atlas.topics[t]?.level === "intro"),
      ),
    ].filter((g) => g.length);
    // The nearer to what they know, the more often; but not the same every day.
    const near = groups[Math.floor(dice("which " + seed) ** 1.7 * groups.length)];
    const last = [
      free.filter((h) => h.lang === "python" && h.level === 1 && h.topics.includes(GENTLE)),
      free.filter((h) => h.lang === "python" && h.level === 1),
      free,
      list,
    ].find((g) => g.length);
    return (near ?? last ?? []).reduce<{ h?: HuntAt; at: number }>(
      (a, h) => {
        const at = dice(seed + h.id);
        return at > a.at ? { h, at } : a;
      },
      { at: -1 },
    ).h;
  }
  function today(): HuntToday {
    const day = morning();
    const had = app.store.get<{ day: number; id: string; blind?: boolean }>("hunts", "today");
    let h = had?.day === day ? every().byId.get(had.id) : undefined;
    // On the first day it was chosen before they had written a line. What they write since then says which language is theirs.
    const langs = !h || had!.blind ? written() : null;
    if (h && langs?.size && !langs.has(h.lang) && stateOf(h.id, progress.all()) === "new") h = undefined;
    if (!h) {
      h = choose(String(day));
      if (!h) return null;
      app.store.put("hunts", "today", { day, id: h.id, blind: !langs?.size });
    }
    const hunt = card(h, progress.all());
    return { hunt, ...(["found", "shown"].includes(hunt.state) ? { says: briefly(h.says) } : {}) };
  }
  /** What to go on with after this one: another of its station, or else the one of today, or any that suits. */
  function after(h: HuntAt): HuntAt | undefined {
    const marks = progress.all();
    const solved = (x: HuntAt) => made(marks[x.ref]);
    const beside = offered(marks, h).filter((x) => x.topics[0] === h.topics[0]);
    const day = today()?.hunt;
    return (
      beside.find((x) => solved(x)) ??
      (day && day.id !== h.id && ["new", "begun"].includes(day.state) ? every().byId.get(day.id) : undefined) ??
      choose("after " + h.id, h)
    );
  }

  /* ── In a workspace ──────────────────────────────────────────────────── */
  const pathOf = (h: HuntAt) => `${h.folder}/${h.file}`;
  const here = (h: HuntAt, workspace: string) => {
    const f = inside(spaces.dir(workspace), pathOf(h));
    return statSync(f, { throwIfNoEntry: false })?.isFile() ? f : undefined;
  };
  /** The reader's text, or the program as it was when it is not there or no text any more. */
  const now = (h: HuntAt, workspace: string) => {
    const f = here(h, workspace);
    return f && statSync(f).size < 1 << 20 ? readFileSync(f, "utf8") : h.texts().wrong;
  };
  async function begin(h: HuntAt, workspace: string) {
    const mark = progress.of(markOf(h.id));
    const again = !!mark?.read && !mark.passed && stateOf(h.id, { [markOf(h.id)]: mark }) === "new";
    const path = pathOf(h);
    if (!here(h, workspace) || again) {
      const files: Record<string, string> = { [h.file]: h.texts().wrong };
      const doc = await lib.theirs(h.ref);
      for (const f of doc.files ?? []) if (f.role === "tests") files[f.path] = f.text;
      const to = inside(spaces.dir(workspace), h.folder);
      if (again) history.keep(workspace, path, { why: "Begun again" });
      for (const [f, text] of Object.entries(files)) {
        mkdirSync(dirname(join(to, f)), { recursive: true });
        writeFileSync(join(to, f), text);
      }
      const at = lib.index.own?.refs[h.ref];
      const data = at && dataOf(at);
      for (const f of [...h.beside, ...(data?.files.map((x) => join(data.dir, x)) ?? [])])
        copyFileSync(f, join(to, basename(f)));
    }
    if (again) app.store.drop("hunt", h.id);
    if (!mark?.opened || again)
      progress.mark(markOf(h.id), { opened: true, ...(again ? { read: false, due: null } : {}) });
    return { path };
  }
  function help(h: HuntAt, workspace: string): HuntHelp {
    const { wrong, right } = h.texts();
    const text = linesOf(wrong);
    const mine = differing(text, linesOf(now(h, workspace)));
    const mistake = differing(text, linesOf(right));
    const { name, functions } = around(text, mistake[0].at, h.lang);
    const lines = mistake.map((p) => {
      // Two lines around it: it still has to be found among them. Where something is missing, the two that it is missing between.
      const missing = !p.was.length;
      const from = follow(mine, Math.max(1, missing ? p.at - 1 : p.at - 1));
      const to = follow(mine, Math.min(text.length, missing ? p.at : p.at + p.was.length));
      const touched = missing
        ? mine.some((x) => x.at >= p.at - 1 && x.at <= p.at + 1)
        : p.was.every((_, i) => follow(mine, p.at + i).changed);
      return { from: from.line, to: Math.max(from.line, to.line), touched, ...(missing ? { missing } : {}) };
    });
    return {
      ...(functions > 1 && name ? { inside: name } : {}),
      lines: lines.map(({ touched: _, ...l }) => l),
      ...(lines.every((l) => l.touched) ? { touched: true } : {}),
    };
  }
  async function end(h: HuntAt, marks: Marks): Promise<HuntEnd> {
    const { wrong, right } = h.texts();
    await ready([h.lang]);
    const [w, r] = [linesOf(paint(wrong, h.lang)), linesOf(paint(right, h.lang))];
    const color = (l: string) => paint(l, h.lang);
    // The colors are those of the whole program: a line by itself may look like something else.
    let by = 0;
    const mistake = differing(linesOf(wrong), linesOf(right)).map((p) => {
      const from = p.at - 1 + by;
      by += p.now.length - p.was.length;
      return {
        at: p.at,
        was: p.was.map((_, i) => w[p.at - 1 + i]),
        now: p.now.map((_, i) => r[from + i]),
        ...(p.at > 1 && linesOf(wrong)[p.at - 2].trim() ? { above: w[p.at - 2] } : {}),
      };
    });
    const kept = app.store.get<Kept>("hunt", h.id);
    const m = marks[markOf(h.id)];
    return {
      says: h.says,
      mistake,
      ...(kept?.yours
        ? { ...kept, yours: kept.yours.map((p) => ({ ...p, was: p.was.map(color), now: p.now.map(color) })) }
        : {}),
      ...(m?.passed ? {} : { due: m?.due }),
    };
  }
  /** The parts of an exercise's page that say what the program should do. What gives hints or explains stays there. */
  const parts = (d: Doc, ...ids: string[]) =>
    d.html
      .split(/(?=<section class="sec" data-sec=")/)
      .filter((s) => ids.includes(/^<section class="sec" data-sec="([\w-]+)"/.exec(s)?.[1] ?? ""))
      .map((s) => s.replace(/<h2 id="(?:task|expect)">.*?<\/h2>\n?/, "").replace(/<p class="platform">.*?<\/p>\n?/, ""))
      .join("");
  function told(d: Doc): Pick<HuntPage, "text" | "more"> {
    const expects = parts(d, "expect");
    const more = expects ? [{ title: "What its tests ask for", html: expects }] : [];
    // TrenTorch begins with a long way to the problem, and says what to build after it.
    const all = parts(d, "task", "behavior").split(/(?=<h3 id=")/);
    const of = (id: string) => all.findIndex((x) => x.startsWith(`<h3 id="${id}"`));
    const [way, build] = [of("the-problem-from-first-principles"), Math.max(of("from-theory-to-code"), of("the-task"))];
    if (way < 0 || build < way) return { text: all.join(""), more };
    const under = (s: string) => s.replace(/^<h3 .*?<\/h3>\n?/, "");
    more.push({ title: "The problem, from first principles", html: under(all[way]) });
    return { text: all.flatMap((x, i) => (i === way ? [] : i === build ? under(x) : x)).join(""), more };
  }
  async function page(h: HuntAt, workspace?: string): Promise<HuntPage> {
    const marks = progress.all();
    const c = card(h, marks);
    const d = await lib.theirs(h.ref);
    const over = c.state === "found" || c.state === "shown";
    const other = spaces.list().find((s) => s.id !== workspace && here(h, s.id));
    const next = over ? after(h) : undefined;
    const explained = d.toc.find((t) => t.id === "theory" || t.id === "concepts");
    return {
      ...c,
      ...told(d),
      lines: linesOf(h.texts().wrong).filter((l) => l.trim()).length,
      ...(workspace && here(h, workspace)
        ? { path: pathOf(h) }
        : other
          ? { other: { workspace: other.id, name: other.name } }
          : {}),
      ...(over
        ? {
            end: await end(h, marks),
            next: next && card(next, marks),
            read: explained && { ref: `${h.ref}#${explained.id}`, title: d.title },
          }
        : {}),
    };
  }

  app.offer("hunts", {
    at: (path) => {
      const [top, folder, file] = path.split("/");
      return top === "hunts" && file ? every().byFolder.get(`${top}/${folder}`) : undefined;
    },
    named: (id) => every().byId.get(id),
    passed(id, workspace) {
      const h = get(id);
      const state = stateOf(id, progress.all());
      if (state === "found" || state === "shown") return;
      const { wrong, right } = h.texts();
      const text = now(h, workspace);
      const mine = changes(wrong, text, h.lang);
      const kept: Kept = {};
      if (!alike(bare(text, h.lang), bare(right, h.lang)) && mine.length) {
        let left = SHOWN;
        const cut = (l: string[]) => l.splice(0, Math.max(0, left)).map((x) => x.slice(0, 200));
        const size = sizeOf(mine);
        kept.yours = mine.flatMap((p) => {
          if (left <= 0) return [];
          const piece = { at: p.at, was: cut([...p.was]), now: cut([...p.now]) };
          left -= Math.max(piece.was.length, piece.now.length);
          return [piece];
        });
        kept.more = Math.max(0, size - sizeOf(kept.yours)) || undefined;
        kept.large = size >= sizeOf(differing(linesOf(wrong), linesOf(right))) + 5 || undefined;
      }
      app.store.put("hunt", id, kept);
      progress.mark(markOf(id), { passed: true, read: false, due: null });
    },
  } satisfies Hunts);

  app.route("GET", "/api/hunts/today", today);
  app.route("GET", "/api/hunts/topic/:id", (c): HuntTopic => {
    const marks = progress.all();
    const all = every().all.filter((h) => h.topics.includes(c.params.id));
    const left = all.filter((h) => open(h, marks));
    // First what has been begun, then what is solved, then the short ones.
    const rank = (h: HuntAt) =>
      (stateOf(h.id, marks) === "begun" ? 0 : 10) + (made(marks[h.ref]) ? 0 : marks[h.ref]?.opened ? 6 : 4) + h.level;
    const next = left.reduce<HuntAt | undefined>((a, h) => (!a || rank(h) < rank(a) ? h : a), undefined);
    return {
      all: all.length,
      found: all.filter((h) => stateOf(h.id, marks) === "found").length,
      ...(next ? { next: card(next, marks) } : {}),
    };
  });
  app.route("GET", "/api/hunts/of/*ref", (c) => {
    const marks = progress.all();
    const h = every().all.find((h) => h.ref === c.params.ref && open(h, marks));
    return h ? card(h, marks) : null;
  });
  app.route("GET", "/api/hunts/find", (c) => {
    const words = c.query("q").toLowerCase().split(/\s+/).filter(Boolean).slice(0, 8);
    const marks = progress.all();
    if (!words.length) return [];
    return every()
      .all.flatMap((h) => {
        const title = `${h.title} ${langName[h.lang]}`.toLowerCase();
        const about =
          `${title} ${h.ref} ${h.topics.map((t) => lib.atlas.topics[t]?.title ?? "").join(" ")}`.toLowerCase();
        return words.every((w) => about.includes(w))
          ? [{ h, score: words.filter((w) => title.includes(w)).length * 10 + (open(h, marks) ? 4 : 0) - h.level }]
          : [];
      })
      .sort((a, b) => b.score - a.score)
      .filter((x, i, all) => all.findIndex((y) => y.h.ref === x.h.ref) === i)
      .slice(0, 6)
      .map((x) => card(x.h, marks));
  });

  const workspaceOf = async (c: { json: <T>() => Promise<T> }) => {
    const { workspace } = await c.json<{ workspace?: unknown }>();
    if (typeof workspace !== "string") throw new Fail(400, "Say in which workspace.");
    spaces.dir(workspace);
    return workspace;
  };
  app.route("GET", "/api/hunt/*id", (c) => page(get(c.params.id), c.query("in") || undefined));
  app.route("POST", "/api/hunt/begin/*id", async (c) => begin(get(c.params.id), await workspaceOf(c)));
  app.route("POST", "/api/hunt/help/*id", async (c) => help(get(c.params.id), await workspaceOf(c)));
  app.route("POST", "/api/hunt/show/*id", (c) => {
    const h = get(c.params.id);
    // Showing it when it is found already takes nothing back.
    if (stateOf(h.id, progress.all()) !== "found")
      progress.mark(markOf(h.id), { opened: true, read: true, due: Date.now() + BACK });
    return page(h);
  });
}
