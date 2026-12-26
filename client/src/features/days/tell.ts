// How a day is told, and how each thing in it is opened again.
import { FileText, Footprints, GalleryVerticalEnd, Globe, PenLine, Play } from "@lucide/svelte";
import type { Component } from "svelte";
import type { Day, Did, Seen, Wrote } from "../../../../shared/days";
import type { State } from "../../../../shared/progress";
import { api } from "../../core/api";
import { roadmap } from "../../core/atlas.svelte";
import { openLink } from "../../core/desk.svelte";
import { go } from "../../core/router.svelte";
import { place } from "../home/words";
import { openHunt } from "../hunt/hunts.svelte";
import { openDoc } from "../search/open";
import { openTopic } from "../topic/topic";

const many = (n: number, one: string, more = one + "s") => `${n} ${n === 1 ? one : more}`;
const list = (all: string[]) => (all.length < 2 ? all.join("") : `${all.slice(0, -1).join(", ")} and ${all.at(-1)}`);
const host = (url?: string) => (url && URL.canParse(url) ? new URL(url).hostname.replace(/^www\./, "") : "");

/** "Read 5 lessons, solved 3 exercises and answered 24 questions." Empty when there is nothing to tell. */
export function sum(days: Day[]): string {
  const did = days.flatMap((d) => d.did);
  const solved = did.filter((x) => x.what === "solved" || x.what === "again").length;
  const read = did.filter((x) => x.what === "read");
  /** Each once. On a route, videos and pages are finished as lessons are, perhaps the day after they were opened. */
  const seen = (...kinds: string[]) =>
    new Set([...days.flatMap((d) => d.seen), ...read].filter((s) => kinds.includes(s.kind)).map((s) => s.url ?? s.ref))
      .size;
  const files = new Set(days.flatMap((d) => d.wrote.flatMap((w) => w.files.map((f) => w.workspace + "/" + f)))).size;
  const parts = [
    [read.filter((x) => x.kind === "lesson").length, (n: number) => `read ${many(n, "lesson")}`],
    [solved, (n: number) => `solved ${many(n, "exercise")}`],
    [did.filter((x) => x.what === "found").length, (n: number) => `found ${many(n, "mistake")}`],
    [days.reduce((n, d) => n + d.asked, 0), (n: number) => `answered ${many(n, "question")}`],
    [seen("video"), (n: number) => `watched ${many(n, "video")}`],
    [seen("pdf"), (n: number) => `read in ${many(n, "book or paper", "books and papers")}`],
    [seen("site", "notebook"), (n: number) => `studied ${many(n, "page")}`],
    [seen("walk"), (n: number) => `walked through ${many(n, "program")}`],
    [files, (n: number) => `wrote in ${many(n, "file")}`],
  ] as const;
  const s = list(parts.filter(([n]) => n).map(([n, say]) => say(n)));
  return s && s[0].toUpperCase() + s.slice(1) + ".";
}

/** What a day looks like as a stop: full when something was finished, begun when something was worked on. */
export const stateOf = (d?: Day): State =>
  !d ? "new" : d.did.length || d.asked ? "known" : d.seen.length || d.wrote.length ? "underway" : "new";
/** The line that most of it was on. */
export function pathOf(d?: Day): string {
  const n: Record<string, number> = {};
  for (const x of [...(d?.did ?? []), ...(d?.did ?? []), ...(d?.seen ?? []), ...(d?.wrote ?? [])])
    if (x.path) n[x.path] = (n[x.path] ?? 0) + 1;
  return Object.entries(n).sort((a, b) => b[1] - a[1])[0]?.[0] ?? "none";
}
export const named = (at: number, how: "short" | "long" = "long") =>
  new Date(at).toLocaleDateString("en-GB", { weekday: how });

export type Entry = {
  key: string;
  /** Finished: it is drawn as a station of its line. */ done?: boolean;
  icon?: Component<any>;
  path?: string;
  verb: string;
  title: string;
  after?: string;
  note?: string;
  open: () => unknown;
};
const verbs: Record<Did["what"], string> = {
  read: "Read",
  solved: "Solved",
  again: "Built again",
  found: "Found the mistake in",
  known: "You know",
};
const did = (x: Did): Entry => ({
  key: x.what + x.ref,
  done: true,
  path: x.path,
  verb: x.kind === "video" ? "Watched" : verbs[x.what],
  title: x.title,
  note: x.by,
  open: () => {
    if (x.url) return openLink(x.url, x.title);
    if (x.kind === "hunt") return openHunt(x.ref);
    if (x.kind !== "lesson" && x.what !== "known") return openDoc(x.ref);
    const t = roadmap.topic(x.topic);
    if (x.what === "known" || !t) return go("/topic/" + (x.topic ?? x.ref));
    return openTopic(t, { thing: { kind: x.kind, ref: x.ref, title: x.title, by: x.by } });
  },
});
const looked: Partial<Record<Seen["kind"], [string, Component<any>]>> = {
  video: ["Watched", Play],
  pdf: ["Read in", FileText],
  lesson: ["Began", FileText],
  exercise: ["Worked on", PenLine],
  problem: ["Worked on", PenLine],
  walk: ["Walked", Footprints],
};
const seen = (x: Seen): Entry => {
  const [verb, icon] = looked[x.kind] ?? ["Studied", Globe];
  return {
    key: x.workspace + x.source,
    icon,
    path: x.path,
    verb,
    title: x.kind === "walk" ? x.title.replace(/^Around /, "around ") : x.title,
    note: place({ id: "", kind: x.kind, title: "", at: x.place }) || (x.kind === "video" ? x.by : host(x.url)) || x.by,
    open: async () => {
      if (x.open) await api.patch("/workspaces/" + x.workspace, { active: x.source });
      else if (x.url) return openLink(x.url, x.title);
      go("/w/" + x.workspace);
    },
  };
};
const wrote = (x: Wrote): Entry => {
  const names = x.files.map((f) => f.split("/").at(-1)!);
  return {
    key: "wrote" + x.workspace,
    icon: PenLine,
    path: x.path,
    verb: names.length ? "Wrote" : "Took",
    title: names.length ? names.slice(0, 3).join(", ") : "notes",
    after: names.length > 3 ? `and ${names.length - 3} more` : names.length && x.notes ? "and notes" : "",
    note: x.name,
    open: () => go("/w/" + x.workspace),
  };
};
/** Everything in a day, what was finished first. */
export const entries = (d: Day): Entry[] => [
  ...d.did.map(did),
  ...(d.asked
    ? [
        {
          key: "asked",
          icon: GalleryVerticalEnd,
          verb: "Answered",
          title: many(d.asked, "question"),
          note: d.kept === d.asked ? "All still known" : `${d.kept} still known`,
          open: () => go("/review"),
        },
      ]
    : []),
  ...d.seen.map(seen),
  ...d.wrote.map(wrote),
];
