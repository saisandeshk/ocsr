// Done by itself, where that is certain: a video that played up to its end, a PDF whose last page was reached. An exercise is done when
// its tests pass, as everywhere. All else the reader says.
import { finished } from "../../../../shared/progress";
import type { Source } from "../../../../shared/types";
import { mark, progress } from "../../core/atlas.svelte";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { here } from "../route/route.svelte";
import { reels } from "../video/reels.svelte";

/** What the thing in front is kept under, if it is on the route that this workspace has. */
const keyOf = (s: Source | null) => {
  const p = here.place;
  if (!p || !s || s.id !== desk.source?.id) return;
  return p.route.own ? here.link?.key : p.at.kind === "link" ? p.at.key : undefined;
};
const done = (key?: string) => {
  if (key && !finished(progress.marks[key])) mark(key, { read: true });
};

/** Since when a video runs without a leap: whoever jumps to the end has not watched it. */
export class Run {
  private from = 0;
  private last = 0;
  /** Whether it has come to its end by playing. The last words of a video are thanks and a wave, so a little less is enough. */
  to(at: number, length: number) {
    if (at < this.last || at > this.last + 20) this.from = at;
    this.last = at;
    return length > 0 && at >= length * 0.96 && at - this.from >= Math.min(120, length * 0.1);
  }
}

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
  on("last-page", ({ id }) => {
    if (desk.source?.id === id) done(keyOf(desk.source));
  });
}
