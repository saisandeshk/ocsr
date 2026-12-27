// The open workspace: what is on the reading side, how the panes are set, and keeping all of it saved.
import type { Source, View, Workspace } from "../../../shared/types";
import { api, ApiError, bring } from "./api";
import { emit, on } from "./events.svelte";
import { address } from "./link";
import { sourceViews } from "./registry";
import { ahead, go, moves } from "./router.svelte";
import { fail, toast } from "./toast.svelte";

/** What a place is kept under, for things that shared a tab. */
export const nameOf = (s: Pick<Source, "ref" | "url">) => s.ref ?? s.url ?? "";
class Desk {
  ws = $state<Workspace | null>(null);
  loading = $state("");
  sources = $derived(this.ws?.sources ?? []);
  source = $derived(this.sources.find((s) => s.id === this.ws?.active) ?? null);
  /** What is written about the thing in front, such as a video's description: the editor guesses the language by it. */
  said = $state("");
  private queue: Partial<Workspace> = {};
  private timer = 0;
  private away = 0;
  private sending: Promise<unknown> = Promise.resolve();
  private got?: { id: string; turn: number; ws: Promise<Workspace> };

  /** Asks for a workspace that is about to be opened, and for all that it will ask for. */
  fetch(id: string) {
    if (this.got?.id !== id || this.got.turn !== moves()) this.got = { id, turn: moves(), ws: this.ask(id) };
    return this.got.ws;
  }
  private async ask(id: string) {
    // What was changed in this one may be still on its way, and another does not wait for that.
    const written = this.flush();
    if (this.wrote === id) await written;
    const { along, ...w } = await api.get<Workspace & { along?: Record<string, unknown> }>(
      `/workspaces/${encodeURIComponent(id)}?along=${this.known.has(id) ? 2 : 1}`,
    );
    bring(along);
    this.known.add(id);
    return w as Workspace;
  }
  /** Those that this window has had open. */
  private known = new Set<string>();
  /** The one that something was written about last. */
  private wrote = "";
  /** The one that is open stays until the next is here, so that nothing flashes by in between. */
  async open(id: string) {
    if (this.ws?.id === id) return;
    this.loading = id;
    const here = moves();
    try {
      const w = await this.fetch(id);
      if (this.loading !== id) return;
      if (this.ws) emit("leaving");
      void this.flush(); // changed while the next one was on its way
      this.ws = w;
      this.came = "";
      this.color();
      emit("desk", { id });
    } catch (e) {
      if (moves() !== here) return; // whoever has gone somewhere else meanwhile stays there
      fail(e);
      go("/", { replace: true });
    } finally {
      this.got = undefined;
      if (this.loading === id) this.loading = "";
    }
  }
  /** A moment later, so that whatever leaves with it can still say where it was. */
  async close() {
    emit("leaving");
    await Promise.resolve();
    const sent = this.flush();
    this.ws = null;
    await sent;
  }
  color() {
    document.documentElement.dataset.path = this.ws?.path || "core";
  }

  /** Change fields of the workspace. They are written a moment later, together. */
  set(change: Partial<Workspace>) {
    if (!this.ws) return;
    if ("active" in change && change.active !== this.ws.active) this.came = "";
    Object.assign(this.ws, change);
    Object.assign(this.queue, change);
    clearTimeout(this.timer);
    this.timer = window.setTimeout(() => void this.flush(), 400);
  }
  /** Writes what has changed. While the server is away, or its disk is full, nothing is lost: it waits, and goes out when it can. */
  async flush(leaving = false) {
    clearTimeout(this.timer);
    const q = $state.snapshot(this.queue) as Partial<Workspace>;
    const id = this.ws?.id;
    if (!id || !Object.keys(q).length) return this.sending;
    this.queue = {};
    this.wrote = id;
    this.sending = api.patch("/workspaces/" + id, q, leaving ? { keepalive: true } : undefined).then(
      () => {
        this.away = 0;
      },
      (e) => {
        const full = e instanceof ApiError && e.status === 507;
        if (!full && (!(e instanceof ApiError) || e.status)) return fail(e);
        if (full && !this.away) fail(e); // said once
        if (this.ws?.id !== id) return;
        this.queue = { ...q, ...this.queue };
        clearTimeout(this.timer);
        this.timer = window.setTimeout(() => void this.flush(), Math.min(15_000, 500 * 2 ** this.away++));
      },
    );
    await this.sending;
  }
  size(name: string, fallback: number) {
    return this.ws?.sizes[name] ?? fallback;
  }
  resize(name: string, at: number) {
    if (this.ws) this.set({ sizes: { ...this.ws.sizes, [name]: at } });
  }

  private asked = $state("");
  /** The source that had its chance to take the keyboard, as long as it stays in front. */
  private came = "";
  /** Whether a source that has come to the front takes the keyboard: the reader has just opened it, or is not writing anywhere. */
  takes(id: string) {
    const asked = this.asked === id;
    if (asked) this.asked = "";
    // It asks again whenever something is noted about it, such as the place that is read. By then one may have gone to a button in it.
    const nobodys = this.came !== id || document.activeElement === document.body;
    this.came = id;
    return asked || (nobodys && this.free && this.ws?.side !== "code");
  }
  /** What is open on the reading side is to take the keyboard. */
  call() {
    this.asked = this.ws?.active ?? "";
  }
  /** Whether nobody is writing anywhere. */
  get free() {
    return !document.activeElement?.closest("input, textarea, [contenteditable], .ide, dialog, [popover]");
  }
  /** The reader is at work in this half. */
  at(side: "read" | "code") {
    if (this.ws && this.ws.side !== side) this.set({ side });
  }
  /** Open something on the reading side. If it is already open, its tab comes forward. */
  add(s: Omit<Source, "id"> & { id?: string }, o: { after?: string; quiet?: boolean } = {}) {
    if (!this.ws) return;
    const { take } = sourceViews.get(s.kind) ?? {};
    if (take) return void take(s);
    const same = this.sources.find((x) => x.kind === s.kind && (s.ref ? x.ref === s.ref : x.url === s.url));
    if (same) {
      if (s.at || s.step)
        this.patch(same.id, {
          ...(s.at ? { at: { ...same.at, ...s.at } } : {}),
          ...(s.step ? { step: s.step } : {}),
        });
      if (!o.quiet) {
        this.asked = same.id;
        this.show(same.id);
      }
      return same;
    }
    const n: Source = { ...s, id: s.id || crypto.randomUUID().slice(0, 8) };
    if (!o.quiet) this.asked = n.id;
    const list = [...this.sources];
    const i = list.findIndex((x) => x.id === (o.after ?? this.ws!.active));
    list.splice(i < 0 ? list.length : i + 1, 0, n);
    this.set({
      sources: list,
      // One that was begun without a name is about the first thing opened in it.
      ...(this.ws.name === "Untitled" && list.length === 1 ? { name: s.title } : {}),
      ...(o.quiet ? {} : { active: n.id, view: this.ws.view === "code" ? "both" : this.ws.view }),
    });
    return n;
  }
  /** The same tab, turned to something else: the next lesson, the next exercise. Turning back finds it where it was left, and
      where the reader was goes on the trail, so that Back leads to the very line. */
  turn(id: string, to: Omit<Source, "id">) {
    const from = this.sources.find((s) => s.id === id);
    if (!from || !this.ws) return;
    const left = { ...this.ws.left, ...(from.at ? { [nameOf(from)]: from.at } : {}) };
    const n: Source = {
      ...to,
      id: crypto.randomUUID().slice(0, 8),
      at: to.at ?? left[nameOf(to)],
      trail: to.trail ?? (from.ref ? [...(from.trail ?? []), { ref: from.ref, at: from.at }].slice(-40) : from.trail),
    };
    this.set({
      left,
      sources: this.sources.map((s) => (s.id === id ? n : s)),
      active: n.id,
      view: this.ws.view === "code" ? "both" : this.ws.view,
    });
    return n;
  }
  show(id: string) {
    if (this.ws) this.set({ active: id, view: this.ws.view === "code" ? "both" : this.ws.view });
  }
  /** `stood` is what stood in the title until the real one was known. A workspace that was named after it takes the real one too. */
  patch(id: string, change: Partial<Source>, stood?: string) {
    this.set({
      sources: this.sources.map((s) => (s.id === id ? { ...s, ...change } : s)),
      ...(change.title && stood && stood === this.ws?.name && this.sources.length === 1 ? { name: change.title } : {}),
    });
  }
  /** Remember a place inside a source (page, scroll, seconds) without disturbing anything else. */
  mark(id: string, at: Record<string, any>) {
    const s = this.sources.find((x) => x.id === id);
    if (s) this.patch(id, { at: { ...s.at, ...at } });
  }
  shut(id: string) {
    const i = this.sources.findIndex((s) => s.id === id);
    const gone = this.sources[i];
    if (!gone) return;
    const list = this.sources.filter((s) => s.id !== id);
    this.set({
      sources: list,
      active: this.ws!.active === id ? (list[Math.min(i, list.length - 1)]?.id ?? null) : this.ws!.active,
    });
    toast(`Closed ${gone.title}`, {
      action: {
        label: "Reopen",
        run: () => {
          const back = [...this.sources];
          back.splice(i, 0, gone);
          this.set({ sources: back, active: gone.id });
        },
      },
    });
  }
  move(id: string, to: number) {
    const list = this.sources.filter((s) => s.id !== id);
    const s = this.sources.find((x) => x.id === id);
    if (s) {
      list.splice(to, 0, s);
      this.set({ sources: list });
    }
  }
  setView(view: View) {
    this.set({ view });
  }
}
export const desk = new Desk();
ahead.set("w", (id) => desk.fetch(id));

/** Works out what a pasted address is. */
export async function identify(text: string): Promise<Omit<Source, "id"> | null> {
  const url = address(text);
  if (!url) return null;
  for (const v of [...sourceViews.values()].filter((v) => v.claim).sort((a, b) => (b.rank ?? 0) - (a.rank ?? 0))) {
    const s = await v.claim!(url);
    if (s) return { title: url.hostname.replace(/^www\./, ""), url: url.href, ...s, kind: v.kind };
  }
  return { kind: "site", title: url.hostname.replace(/^www\./, ""), url: url.href };
}
/** Those that were made a moment ago. */
const made = new Map<string, Promise<Workspace>>();
on("desk", () => made.clear());
/** A new workspace. Until its page has been fetched the one before still stands, and a second press on the same thing gets the workspace
 *  of the first. `again`: then whatever else belongs to its beginning is being done already. */
export async function make(o: { name: string; sources?: Omit<Source, "id">[] }) {
  const key = JSON.stringify(o);
  const had = made.get(key);
  const sources = o.sources?.map((s) => ({ ...s, id: crypto.randomUUID().slice(0, 8) }));
  const now = had ?? api.post<Workspace>("/workspaces", { ...o, sources });
  if (!had) {
    made.set(key, now);
    const forget = () => void (made.get(key) === now && made.delete(key));
    now.then(() => setTimeout(forget, 3000), forget);
  }
  return { id: (await now).id, again: !!had };
}
/** Opens an address in the current workspace, or starts a workspace around it. */
export async function openLink(text: string, name?: string) {
  const s = await identify(text);
  if (!s) return false;
  if (desk.ws) {
    desk.add(s);
    return true;
  }
  const take = sourceViews.get(s.kind)?.take;
  const w = await make({ name: name || s.title, sources: take ? [] : [s] });
  if (take && !w.again) {
    const off = on("desk", ({ id }) => {
      off();
      if (id === w.id) take(s);
    });
  }
  go("/w/" + w.id);
  return true;
}
