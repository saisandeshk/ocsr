// A route while it is put together: everything that was found, with a tick at what is wanted, and what the reader has made of it.
import type { BookCourse } from "../../../../shared/chapters";
import {
  kindOf,
  kinds,
  summary,
  tokenOf,
  type Course,
  type CourseLink,
  type CourseStep,
  type LinkKind,
  type What,
} from "../../../../shared/course";
import type { Route, RouteDraft, RouteLink } from "../../../../shared/types";
import { addressOf, clipOf } from "../../../../shared/web";
import { api } from "../../core/api";
import { address } from "../../core/link";
import { siteOf } from "./course.svelte";

export type Link = Omit<RouteLink, "key"> & { on: boolean };
export type Step = {
  id: number;
  key?: string;
  /** As the page calls it. */ as?: string;
  title: string;
  no?: string;
  what?: What;
  links: Link[];
  on: boolean;
};
/** `apart`: only offered. What is not taken of it was not left out on purpose. */
export type Stage = { id: number; as?: string; title: string; steps: Step[]; apart?: true };
/** What a playlist has for a route, with a tick at what is wanted. */
export type Tapes = {
  list: string;
  title: string;
  term?: string;
  note?: string;
  pairs: { key: string; links: CourseLink[]; said: string; on: boolean }[];
  rest: (CourseStep & { on: boolean })[];
};
let next = 1;

/** A step of which nothing is wanted any more is not wanted either. */
export const isOn = (s: Step) => s.on && (!s.links.length || s.links.some((l) => l.on));

export class Draft {
  title = $state("");
  path = $state<string>();
  url?: string;
  /** Where its recordings come from, when the course was held, and what could not be had of it. */
  lists?: string[];
  term?: string;
  note = "";
  /** Which state of a route it was made from, and how that was written. */
  changed?: number;
  private was = "";
  stages = $state<Stage[]>([]);
  /** Kinds that were left out when it was made: nothing of them is here, and they can be asked for again. */
  private without = $state<LinkKind[]>([]);
  steps = $derived(this.stages.flatMap((g) => g.steps));
  wanted = $derived(this.steps.filter(isOn).length);
  /** The kinds of links in it, how many there are, and whether they are wanted. */
  kinds = $derived.by(() => {
    const links = Map.groupBy(
      this.stages.flatMap((g) => g.steps.flatMap((s) => (g.apart && !s.on ? [] : s.links))),
      (l) => l.kind,
    );
    return kinds.flatMap((kind) => {
      const all = links.get(kind);
      if (!all) return this.without.includes(kind) ? [{ kind, n: 0, on: false }] : [];
      return [{ kind, n: all.length, on: all.some((l) => l.on) }];
    });
  });
  says = $derived.by(() => {
    const n = this.stages.filter((g) => !g.apart || g.steps.some(isOn)).length;
    return summary(this.stages.map((g) => ({ steps: g.steps.filter(isOn) }))) + (n > 1 ? `, in ${n} stages` : "");
  });

  static of(c: Course | BookCourse, path?: string) {
    const d = new Draft();
    d.title = c.title;
    d.url = c.url || undefined;
    d.path = path;
    const stage = (
      g: { title: string; steps: (Omit<Step, "id" | "on" | "links"> & { links: Omit<Link, "on">[] })[] },
      on: boolean,
    ): Stage => ({
      id: next++,
      as: g.title,
      title: g.title,
      steps: g.steps.map((s) => ({
        ...s,
        id: next++,
        as: s.title,
        on,
        links: s.links.map((l) => ({ ...l, on: true })),
      })),
    });
    d.stages = c.stages.map((g) => stage(g, true));
    if ("more" in c && c.more) d.stages.push({ ...stage(c.more, false), apart: true });
    if ("lists" in c) d.lists = c.lists;
    if ("term" in c) d.term = c.term;
    if ("note" in c) d.note = c.note ?? "";
    return d;
  }
  static from(r: Route) {
    const d = new Draft();
    d.title = r.title;
    d.url = r.own!.url;
    d.path = r.path;
    d.without = [...r.own!.without];
    d.stages = r.stages.map((g) => ({
      id: next++,
      title: g.title,
      steps: g.steps.map(({ key, title, no, what, links = [] }) => ({
        id: next++,
        key,
        title,
        no,
        what,
        on: true,
        links: links.map(({ key: _, ...l }) => ({ ...l, on: true })),
      })),
    }));
    if (!d.stages.length) d.stage("To do");
    d.changed = r.own!.changed;
    d.was = JSON.stringify(d.out());
    return d;
  }
  /** Whether the reader has changed anything in it. */
  get touched() {
    return JSON.stringify(this.out()) !== this.was;
  }

  /** A whole kind of links, everywhere. */
  turn(kind: LinkKind) {
    const on = !this.kinds.find((k) => k.kind === kind)?.on;
    for (const s of this.steps) for (const l of s.links) if (l.kind === kind) l.on = on;
    this.without = this.without.filter((k) => k !== kind);
  }
  tick(steps: Step[], on: boolean) {
    for (const s of steps) {
      s.on = on;
      // It had gone because all of its links had: it is wanted now, and so are they.
      if (on && s.links.length && !s.links.some((l) => l.on)) for (const l of s.links) l.on = true;
    }
  }

  private at(id: number) {
    for (const g of this.stages) {
      const i = g.steps.findIndex((s) => s.id === id);
      if (i >= 0) return { g, i };
    }
  }
  /** Puts a step before or behind another one, or at the beginning of a stage. */
  put(id: number, to: { step: number; after: boolean } | { stage: number }) {
    const from = this.at(id);
    if (!from) return;
    const goal = "stage" in to ? { g: this.stages.find((g) => g.id === to.stage), i: 0 } : this.at(to.step);
    if (!goal?.g || ("step" in to && to.step === id)) return;
    const s = from.g.steps[from.i];
    let i = goal.i + ("after" in to && to.after ? 1 : 0);
    if (goal.g === from.g) {
      if (from.i < i) i--;
      if (from.i === i) return;
    }
    from.g.steps.splice(from.i, 1);
    goal.g.steps.splice(i, 0, s);
  }
  /** One place up or down, over the border of a stage as well. */
  move(id: number, by: 1 | -1) {
    const at = this.at(id);
    if (!at) return;
    const { g, i } = at;
    const s = g.steps[i];
    if (g.steps[i + by]) return this.put(id, { step: g.steps[i + by].id, after: by > 0 });
    const to = this.stages[this.stages.indexOf(g) + by];
    if (!to) return;
    g.steps.splice(i, 1);
    to.steps.splice(by > 0 ? 0 : to.steps.length, 0, s);
  }
  shift(g: Stage, by: 1 | -1) {
    const i = this.stages.indexOf(g);
    if (!this.stages[i + by]) return;
    this.stages.splice(i, 1);
    this.stages.splice(i + by, 0, g);
  }
  stage(title = "") {
    const g: Stage = { id: next++, title, steps: [] };
    this.stages.push(g);
    return g;
  }
  /** A link, or the name of something to do. What the page or the video is called comes a moment later. */
  add(g: Stage, text: string) {
    const url = address(text)?.href;
    const title = url ? siteOf(url) : text;
    g.steps.push({ id: next++, title, on: true, links: url ? [link(url)] : [] });
    const s = g.steps.at(-1)!;
    if (url) void called(url).then((t) => t && s.title === title && (s.title = t));
  }
  attach(s: Step, text: string) {
    const url = address(text)?.href;
    if (!url || s.links.some((l) => l.url && addressOf(l.url) === addressOf(url))) return;
    s.links.push(link(url));
    const l = s.links.at(-1)!;
    void called(url).then((t) => t && !l.title && (l.title = t));
  }

  /** What was found in a playlist: a recording goes to its lecture, and what is taken of the others is a stage at the end. */
  record({ list, term, pairs, rest }: Tapes) {
    this.lists = [list];
    this.term = term;
    for (const { key, links, on } of pairs)
      this.steps.find((s) => s.key === key)?.links.unshift(...links.map((l) => ({ ...l, on })));
    const more = rest.filter((s) => s.on);
    if (!more.length) return;
    const g = this.stages.find((g) => g.title === "More recordings") ?? this.stage("More recordings");
    g.steps.push(...more.map((s) => ({ ...s, id: next++, links: s.links.map((l) => ({ ...l, on: true })) })));
  }

  /** As it is sent: what is wanted, and what was left out on purpose. */
  out(): RouteDraft {
    const without = this.kinds.filter((k) => !k.on).map((k) => k.kind);
    const gone = this.stages
      .flatMap((g) => (g.apart ? [] : g.steps))
      .flatMap((s) =>
        s.on
          ? s.links.filter((l) => !l.on && !without.includes(l.kind)).map((l) => l.url)
          : s.links.length
            ? s.links.map((l) => l.url)
            : [tokenOf(s.as ?? s.title)],
      );
    return {
      title: this.title,
      url: this.url,
      path: this.path,
      without,
      lists: this.lists,
      term: this.term,
      left: gone.flatMap((x) => (x ? (x.startsWith("~") ? x : addressOf(x)) : [])),
      stages: this.stages
        .filter((g) => !g.steps.length || g.steps.some(isOn))
        .map((g) => ({
          title: g.title,
          as: g.as,
          steps: g.steps.filter(isOn).map(({ key, as, title, no, what, links }) => ({
            key,
            as,
            title,
            no,
            what,
            links: links.filter((l) => l.on).map(({ on: _, ...l }) => l),
          })),
        })),
    };
  }
}
const link = (url: string): Link => ({ kind: kindOf(url) ?? "page", title: "", url, on: true });
/** What is at an address, by its own title. */
async function called(url: string): Promise<string> {
  const at = encodeURIComponent(url);
  const got = clipOf(url)
    ? api.get<{ title: string } | null>("/web/video?url=" + at)
    : api.get<{ title: string } | null>("/web/look?url=" + at);
  return (await got.catch(() => null))?.title.replace(/\s+/g, " ").trim() ?? "";
}
