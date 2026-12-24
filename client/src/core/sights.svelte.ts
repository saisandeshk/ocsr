// What is in front of the reader right now. Whatever is open says so here, and a question about it can take it along
// (features/ask). A sight is only asked for its text when a question is sent.
import { SvelteMap } from "svelte/reactivity";
import type { Part } from "../../../shared/ask";

export type Sight = {
  id: string;
  kind: Part["kind"];
  /** Sights are listed in this order: what is read first, then the code, then what happened. */ order: number;
  /** A short name, or nothing when there is nothing to see just now. */ title: () => string | null | undefined | false;
  get: () => string | null | undefined | Promise<string | null | undefined>;
  /** Questions this usually brings up. */ offers?: () => string[];
};
export const sights = new SvelteMap<string, Sight>();
/** Call it while the thing is in front; what it returns takes the sight away again. */
export function sight(s: Sight) {
  sights.set(s.id, s);
  return () => {
    if (sights.get(s.id) === s) sights.delete(s.id);
  };
}
