// Programs with one mistake: the one of today, and opening one where it belongs.
import type { Hunt, HuntPage, HuntToday } from "../../../../shared/hunts";
import { langName } from "../../../../shared/syntax";
import type { Topic, Workspace, WorkspaceCard } from "../../../../shared/types";
import { api, enc } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { go, route } from "../../core/router.svelte";
import { fail } from "../../core/toast.svelte";
import { openIn, openThing, openTopic, type Thing } from "../topic/topic";

export const thing = (h: Pick<Hunt, "id" | "title" | "lang">): Thing => ({
  kind: "hunt",
  ref: h.id,
  title: h.title,
  by: `Find the mistake, ${langName[h.lang]}`,
});
/** A hunt made out of this exercise, for whoever has solved it. */
export const huntOf = (ref: string) => api.get<Hunt | null>("/hunts/of/" + enc(ref));

/** Opens one beside the code: in the workspace that is open, where it was begun, at its station, or in the one that is for hunts. */
export async function openHunt(id: string, topic?: Topic) {
  try {
    const h = await api.get<HuntPage>("/hunt/" + enc(id));
    const t = thing(h);
    if (desk.ws) {
      openThing(t);
      if (route.view !== "w") go("/w/" + desk.ws.id);
      return;
    }
    if (h.other) return await openIn(h.other.workspace, t);
    if (topic) return await openTopic(topic, { thing: t });
    const own = (await api.get<WorkspaceCard[]>("/workspaces")).find(
      (w) => !w.topic && !w.route && w.sources.some((s) => s.kind === "hunt"),
    );
    if (own) return await openIn(own.id, t);
    const w = await api.post<Workspace>("/workspaces", {
      name: "Find the mistake",
      sources: [{ ...t, id: crypto.randomUUID().slice(0, 8) }],
    });
    go("/w/" + w.id);
  } catch (e) {
    fail(e);
  }
}

class Hunts {
  today = $state.raw<HuntToday>(null);
  load() {
    return api.get<HuntToday>("/hunts/today").then(
      (t) => void (this.today = t),
      () => {},
    );
  }
  listen() {
    on("progress", ({ marks }) => {
      if (Object.keys(marks).some((r) => r.startsWith("hunt/"))) void this.load();
    });
    on("content", (e) => !e.source && void this.load());
    on("reconnected", () => void this.load());
    requestIdleCallback(() => void this.load(), { timeout: 4000 });
    // A window that stays open for days still has the one of today.
    addEventListener("focus", () => void this.load());
  }
}
export const hunts = new Hunts();
