// From a result to the thing itself: beside the code when a workspace is open, in its topic's workspace otherwise.
import { BookOpenText, CircleDot, CodeXml, Hammer, Library, Quote } from "@lucide/svelte";
import type { Workspace } from "../../../../shared/types";
import type { Found, Passage, SearchAnswer } from "../../../../shared/search";
import { roadmap } from "../../core/atlas.svelte";
import { api, enc } from "../../core/api";
import { desk, openLink } from "../../core/desk.svelte";
import { go, route } from "../../core/router.svelte";
import type { Begun } from "../lesson/begin";
import { fetchDoc, thing } from "../lesson/docs";
import { openIn, openTopic } from "../topic/topic";

export const icons = {
  lesson: BookOpenText,
  exercise: Hammer,
  problem: CodeXml,
  word: Quote,
  topic: CircleDot,
  resource: Library,
} as const;
export const names = {
  lesson: "Lessons",
  word: "Words",
  exercise: "Exercises",
  problem: "Problems",
  topic: "Topics",
  resource: "Books, videos and sites",
} as const;
export const lineOf = (h: Pick<Found, "topics">) => {
  const t = h.topics[0];
  return t ? roadmap.home(t) : undefined;
};

/** Opens a document at a place in it. */
export async function openDoc(ref: string, anchor = "") {
  const d = await fetchDoc(ref);
  const s = thing(d, anchor ? { a: anchor, n: 0, f: 0, flash: true } : undefined);
  if (desk.ws) {
    desk.add(s);
    if (route.view !== "w") go("/w/" + desk.ws.id);
    return;
  }
  // What was begun is opened where it was begun: on a route, or at its station.
  const [there] = d.kind === "lesson" || d.notebook ? [] : await api.get<Begun[]>("/begun/" + enc(ref));
  if (there) return openIn(there.workspace, s);
  await roadmap.load();
  const t = d.topics.map((x) => roadmap.topic(x)).find((x) => x);
  if (t) return openTopic(t, { thing: s });
  const w = await api.post<Workspace>("/workspaces", {
    name: d.title,
    sources: [{ ...s, id: crypto.randomUUID().slice(0, 8) }],
  });
  go("/w/" + w.id);
}
export async function openHit(h: Found, p: Passage = h) {
  if (h.kind === "topic") return go("/topic/" + h.ref);
  if (h.kind === "resource") {
    if (desk.ws || !(await roadmap.load(), roadmap.topic(h.ref))) return void (await openLink(h.anchor));
    const t = roadmap.topic(h.ref)!;
    const r = t.resources.find((x) => x.url === h.anchor);
    return openTopic(t, r ? { thing: await (await import("../topic/topic")).resource(r) } : {});
  }
  return openDoc(h.ref, p.anchor);
}

let last = { key: "", answer: Promise.resolve<SearchAnswer>({ hits: [], ms: 0 }) };
/** Several places in the palette ask for the same words at once; the server hears it once. */
export function ask(
  q: string,
  o: { kind?: string; course?: string; limit?: number } = {},
  signal?: AbortSignal,
): Promise<SearchAnswer> {
  const key = JSON.stringify([q, o, desk.ws?.topic]);
  if (last.key === key) return last.answer;
  const answer = api.get<SearchAnswer>(
    `/search?q=${encodeURIComponent(q)}&topic=${desk.ws?.topic ?? ""}&kind=${o.kind ?? ""}&course=${o.course ?? ""}&limit=${o.limit ?? 40}`,
    { signal },
  );
  last = { key, answer };
  answer.catch(() => {
    if (last.key === key) last.key = "";
  });
  return answer;
}
