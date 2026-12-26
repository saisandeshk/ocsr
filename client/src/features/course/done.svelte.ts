// Done by itself, where that is certain: a video that played up to its end, a PDF whose last page was reached, a section of a book that
// was read up to where the next one begins. An exercise is done when its tests pass, as everywhere. All else the reader says.
import { finished } from "../../../../shared/progress";
import type { Source } from "../../../../shared/types";
import { mark, progress } from "../../core/atlas.svelte";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { here, reached, reading } from "../route/route.svelte";
import { reels } from "../video/reels.svelte";
import { Pages, Run } from "./run";

/** What the thing in front is kept under, if it is on the route that this workspace has. */
const keyOf = (s: Source | null) => {
  const p = here.place;
  if (!p || !s || s.id !== desk.source?.id) return;
  return p.route.own ? here.link?.key : p.at.kind === "link" ? p.at.key : undefined;
};
const done = (key?: string) => {
  if (key && !finished(progress.marks[key])) mark(key, { read: true });
};

export function listen() {
  const runs = new Map<string, Run>();
  $effect.root(() => {
    const reel = $derived(reels.list.find((r) => r.id === desk.source?.id));
    $effect(() => {
      const r = reel;
      if (!r?.playing) return;
      const key = keyOf(desk.source);
      if (!key) return;
      if (!runs.has(key)) runs.set(key, new Run());
      const { at, length } = r;
      if (runs.get(key)!.to(at, length)) queueMicrotask(() => done(key));
    });
  });
  const books = new Map<string, Pages>();
  $effect.root(() => {
    $effect(() => {
      const s = desk.source;
      const now = reading(s);
      if (!s?.ref || !now || !here.route?.own) return;
      if (!books.has(s.id)) books.set(s.id, new Pages());
      const run = books.get(s.id)!;
      run.to(now);
      const read = here.route.stages
        .flatMap((g) => g.steps.flatMap((x) => x.links ?? []))
        // Whoever sees the beginning of the next section in the lower half of the page has read this one.
        .filter(
          (l) =>
            l.ref === s.ref && l.at && l.to && reached({ page: now.page, y: now.y + 0.4 }, l.to) && run.has(l.at, l.to),
        );
      if (read.length) queueMicrotask(() => read.forEach((l) => done(l.key)));
    });
  });
  on("last-page", ({ id }) => {
    if (desk.source?.id === id) done(keyOf(desk.source));
  });
}
