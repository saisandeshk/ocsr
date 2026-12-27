// The roadmap, loaded once: lines, stations and what is in each. And what the reader has done with them.
import type { Atlas, Path, Route, Topic } from "../../../shared/types";
import { coursesOf } from "../../../shared/courses";
import { apply, standing, type Change, type Mark, type Marks, type Standing } from "../../../shared/progress";
import { api, type ApiError } from "./api";
import { desk } from "./desk.svelte";
import { on } from "./events.svelte";
import { fail, toast } from "./toast.svelte";

const AWAY = "The roadmap is fetched the first time ocsr runs, and appears here as soon as it has arrived.";
class Roadmap {
  atlas = $state.raw<Atlas | null>(null);
  error = $state("");
  /** Routes of one's own (server/modules/courses). They are there without the map too. */
  own = $state.raw<Route[] | null>(null);
  routes = $derived([...(this.own ?? []), ...(this.atlas?.routes ?? [])]);
  /** The courses of the material, as routes from their first lesson to their last. */
  courses = $derived(this.atlas ? coursesOf(this.atlas) : []);
  private lines = $derived(new Map(this.atlas?.paths.map((p) => [p.id, p])));
  private coming: Promise<void> | null = null;
  private asked = 0;
  /** Safe to call from every component that needs it. */
  load() {
    return Promise.all([this.map(), this.own || this.asked ? undefined : this.mine()]).then(() => {});
  }
  /** Reads one's own routes, at first and whenever a window has changed one. */
  async mine() {
    const n = ++this.asked;
    try {
      const { routes, broken } = await api.get<{ routes: Route[]; broken: { file: string; why: string }[] }>("/routes");
      if (n !== this.asked) return; // asked again meanwhile
      this.own = routes;
      for (const b of broken) toast(`${b.file} is not a route that can be read. ${b.why}`, { kind: "bad", ms: 12_000 });
    } catch (e) {
      if (n === this.asked) this.asked = 0;
      if ((e as ApiError).status) fail(e);
    }
  }
  /** One that has just been kept or deleted here, before the server tells everybody. */
  put(id: string, r?: Route) {
    const rest = (this.own ?? []).filter((x) => x.id !== id);
    this.own = r
      ? this.own?.some((x) => x.id === id)
        ? this.own.map((x) => (x.id === id ? r : x))
        : [r, ...rest]
      : rest;
  }
  private map() {
    return (this.coming ??= this.fetch().then(
      (a) => {
        if (a.paths.length) {
          this.atlas = a;
          this.error = "";
        } else this.missing(AWAY);
      },
      (e: ApiError) => this.missing(e.status === 404 ? AWAY : e.message),
    ));
  }
  /** By its version, so that the browser takes the one that it has. The version comes with the page. */
  private async fetch() {
    return api.get<Atlas>("/atlas?v=" + (await this.version()).v);
  }
  version() {
    return (this.newest ??= api.get<{ v: string }>("/atlas/version"));
  }
  private newest?: Promise<{ v: string }>;
  /** It arrived, or a newer one did. What is shown stays until then. */
  again() {
    this.coming = null;
    this.newest = undefined;
    return this.load();
  }
  private missing(why: string) {
    this.coming = null;
    this.newest = undefined;
    if (!this.atlas) this.error = why;
  }
  topic(id?: string): Topic | undefined {
    return id ? this.atlas?.topics[id] : undefined;
  }
  path(id?: string): Path | undefined {
    return id ? this.lines.get(id) : undefined;
  }
  /** The line a topic is drawn on; others may pass through it. */
  home(id: string): string {
    return this.topic(id)?.paths[0] ?? "none";
  }
}
export const roadmap = new Roadmap();

export const progress = $state<{ marks: Marks }>({ marks: {} });
const standings = $derived.by(() => {
  const m = $state.snapshot(progress.marks) as Marks;
  const now = Date.now();
  return new Map(Object.values(roadmap.atlas?.topics ?? {}).map((t) => [t.id, standing(t, m, now)]));
});
const nothing: Standing = { state: "new", why: "Not started", read: 0, lessons: 0, made: 0, tasks: 0 };
export const standingOf = (id: string) => standings.get(id) ?? nothing;
/** Where the reader is: the topic opened last that is still underway. */
const last = $derived.by(() => {
  let id = "";
  let at = 0;
  for (const [t, s] of standings) {
    const o = progress.marks[t]?.opened ?? 0;
    if (s.state === "underway" && o > at) {
      id = t;
      at = o;
    }
  }
  return id;
});
export const latest = () => last;

// What the server says, with whatever is still on its way to it laid on top.
const take = (marks: Record<string, Mark | null>) => {
  for (const [ref, m] of Object.entries(marks)) {
    const now = queue[ref] ? apply(m ?? undefined, queue[ref]) : m;
    if (now) progress.marks[ref] = now;
    else delete progress.marks[ref];
  }
};
let queue: Record<string, Change> = {};
let timer = 0;
let coming: Promise<void> | null = null;
export const loadProgress = () =>
  (coming ??= api.get<{ marks: Marks }>("/progress").then(
    (r) => {
      progress.marks = r.marks;
    },
    (e) => {
      coming = null;
      fail(e);
    },
  ));

/** Shown at once, sent a moment later. Without a connection it is kept and tried again until it arrives. */
export function mark(ref: string, change: Change) {
  markAll({ [ref]: change });
}
export function markAll(changes: Record<string, Change>) {
  for (const [ref, c] of Object.entries(changes)) queue[ref] = { ...queue[ref], ...c };
  take(Object.fromEntries(Object.keys(changes).map((ref) => [ref, progress.marks[ref] ?? null])));
  clearTimeout(timer);
  timer = window.setTimeout(send, 250);
}
async function send() {
  const q = queue;
  queue = {};
  if (!Object.keys(q).length) return;
  try {
    // It arrives also when the page is closed right after.
    take((await api.patch<{ marks: Record<string, Mark | null> }>("/progress", q, { keepalive: true })).marks);
  } catch (e: any) {
    if (e.status) {
      fail(e);
      coming = null;
      void loadProgress();
    } else {
      for (const [ref, c] of Object.entries(q)) queue[ref] = { ...c, ...queue[ref] };
      clearTimeout(timer);
      timer = window.setTimeout(send, 3000);
    }
  }
}
// As the preferences do: what has just been marked goes out before the next page is asked for.
for (const gone of ["beforeunload", "pagehide"]) addEventListener(gone, () => void send());

export function listen() {
  void roadmap.version().catch(() => {}); // whoever needs the map says what is wrong
  on("progress", (e) => take(e.marks));
  // The course material came, or changed. With a `source` it only says how far one of them is.
  on("content", (e) => {
    if (!e.source) void roadmap.again();
  });
  on("routes", () => void roadmap.mine());
  on("reconnected", async () => {
    void roadmap.mine();
    await send();
    coming = null;
    void loadProgress();
    if (roadmap.error) void roadmap.load();
  });
  addEventListener("pagehide", () => void send());
  // Whatever comes to the front on the reading side has been opened, whoever put it there.
  const kinds = new Set(["lesson", "exercise", "problem"]);
  const front = $derived(desk.source && kinds.has(desk.source.kind) ? desk.source.ref : undefined);
  const topic = $derived(desk.ws?.topic);
  $effect.root(() => {
    // What stands beside a route is known only with the map: nobody else in its workspace may ask for it.
    $effect(() => {
      if (!desk.ws?.route) return;
      void roadmap.load();
      void loadProgress();
    });
    for (const ref of [() => front, () => topic])
      $effect(() => {
        const r = ref();
        if (r) queueMicrotask(() => mark(r, { opened: true }));
      });
  });
}
