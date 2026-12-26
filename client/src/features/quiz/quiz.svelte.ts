// Questions about what one has just read or watched: what they are taken from, and how they went.
import { placeOf, type About, type Quiz, type QuizLine } from "../../../../shared/quiz";
import type { Source, Workspace } from "../../../../shared/types";
import { api } from "../../core/api";
import { desk, openLink } from "../../core/desk.svelte";
import { emit, on } from "../../core/events.svelte";
import { newest } from "../../core/newest";
import { go } from "../../core/router.svelte";
import { sights, type Scope } from "../../core/sights.svelte";
import { toast } from "../../core/toast.svelte";
import { asking } from "../ask/ask.svelte";

class Quizzes {
  /** What was asked in this workspace, the newest first. */
  lines = $state.raw<QuizLine[]>([]);
  private of = "";
  private timer = 0;
  private coming = Promise.resolve();
  /** The stretches of what is in front, the one at hand first. */
  scopes = $derived.by<Scope[]>(() => sights.get("reading")?.scopes?.() ?? []);
  /** Why there are none, for whoever asks to be asked. */
  none = () => {
    const kind = desk.ws && desk.source?.kind;
    if (!kind) return "Open something to read or watch first.";
    const said = sights.get("reading")?.none?.();
    if (said) return said;
    return ["site", "pdf", "lesson", "video", "walk"].includes(kind)
      ? "There is nothing to read here yet."
      : "This is about what you read or watch: open a page, a PDF or a video first.";
  };

  listen() {
    on("quiz", () => {
      clearTimeout(this.timer);
      if (this.of === desk.ws?.id) this.timer = window.setTimeout(() => void this.load(true), 250);
    });
  }
  /** Read when somebody wants to see it, and kept up to date from then on. */
  load(again = false) {
    const ws = desk.ws?.id;
    // What is on its way already is waited for: whoever is quizzed goes on with the questions there are.
    if (!ws || (this.of === ws && !again)) return this.coming;
    if (this.of !== ws) this.lines = [];
    this.of = ws;
    return (this.coming = this.ask());
  }
  private ask = newest(async () => {
    const ws = this.of;
    const lines = await api.get<QuizLine[]>("/quiz/" + ws).catch(() => null);
    if (lines && this.of === ws) this.lines = lines;
  });
  /** What was asked about a stretch. */
  about = (scope: string) => this.lines.find((l) => l.about.scope === scope);

  /** Questions about a stretch. Those that are waiting for an answer come first, then new ones about the same. */
  async start(s: Scope) {
    const from = desk.source;
    const ws = desk.ws?.id;
    if (!from || !ws || !(await asking.helped())) return;
    emit("hush"); // a video that plays waits
    await this.load();
    const had = this.about(s.id);
    if (had?.total) {
      if (had.done === had.total) await api.post(`/quiz/${ws}/${had.id}/more`);
      return void this.open(had);
    }
    const text = await s.text();
    if (!text || text.trim().length < 200)
      return void toast("There is too little text here to ask about. Choose a longer stretch.");
    this.open(await api.post<Quiz>("/quiz/" + ws, { about: aboutOf(s, from), text }));
  }
  open(q: Pick<Quiz, "id" | "about">) {
    // What was explained a moment ago would stand under the question, and leave it no room.
    if (asking.open) asking.hide();
    desk.add({ kind: "quiz", ref: q.id, title: q.about.title, by: q.about.of });
  }
}
export const quizzes = new Quizzes();

/** A stretch of something that is open, so that one finds the way back to it. */
export const aboutOf = (s: Scope, from: Source): About => ({
  title: s.title,
  of: from.title,
  kind: from.kind,
  ...(from.ref ? { ref: from.ref } : {}),
  ...(from.url ? { url: from.url } : {}),
  ...(s.at ? { at: s.at } : {}),
  scope: s.id,
});
/** The tab a stretch was taken from, if it is still open. */
export const sourceOf = (a: About) =>
  desk.sources.find((s) => s.kind === a.kind && (a.ref ? s.ref === a.ref : s.url === a.url)) ??
  (a.kind === "video" ? desk.sources.find((s) => s.kind === "video" && s.title === a.of) : undefined);
/** Back to what was asked about, at the place where it begins, or where something is explained. */
export function openAbout(a: About, at?: Record<string, unknown>): unknown {
  const s = sourceOf(a);
  if (s) {
    if (at) desk.patch(s.id, { at: { ...s.at, ...at } });
    desk.show(s.id);
    // A page on the web is not ours: it has to be told.
    return emit("place", { id: s.id, at });
  }
  desk.add({ kind: a.kind as any, title: a.of, ref: a.ref, url: a.url, at: at ?? a.at });
}
/** From anywhere, such as Review: to the workspace where it was asked, and to the place that explains it. */
export async function openFrom(a: About & { where?: string; workspace?: string }) {
  const p = placeOf(a.where);
  const at = p?.page !== undefined ? { printed: String(p.page) } : p ? { seconds: p.seconds } : undefined;
  const there = a.workspace && (await api.get<Workspace>("/workspaces/" + a.workspace).catch(() => null));
  if (!there) return void (a.url && (await openLink(a.url)));
  const here = desk.ws?.id === there.id;
  const come = new Promise<void>((done) => {
    const off = on("desk", ({ id }) => id === there.id && (off(), done()));
    if (here) (off(), done());
  });
  go("/w/" + there.id);
  await come;
  openAbout(a, at);
}
