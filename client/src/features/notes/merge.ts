// Putting two versions of the same notes together, so that nothing written on either side is lost.
import { ChangeSet } from "@codemirror/state";
import { diffLines, diffWordsWithSpace } from "diff";

type Hunk = { from: number; to: number; insert: string };
/** What turns one text into the other, as small changes. */
export function changes(a: string, b: string): Hunk[] {
  let from = 0;
  let end = 0;
  while (from < a.length && from < b.length && a[from] === b[from]) from++;
  while (end < a.length - from && end < b.length - from && a[a.length - 1 - end] === b[b.length - 1 - end]) end++;
  const out: Hunk[] = [];
  const cut = () => [a.slice(from, a.length - end), b.slice(from, b.length - end)];
  let [x, y] = cut();
  if (!x && !y) return out;
  if (!x || !y) return [{ from, to: from + x.length, insert: y }];
  // Whole words only: a letter two words happen to share would go with the one the other side took out.
  const word = /[\p{L}\p{N}\p{Cs}_]/u;
  while (from && word.test(a[from - 1])) from--;
  while (end && word.test(a[a.length - end])) end--;
  [x, y] = cut();
  let at = from;
  let open: Hunk | null = null;
  for (const p of x.length + y.length < 30_000 ? diffWordsWithSpace(x, y) : diffLines(x, y)) {
    if (!p.added && !p.removed) {
      at += p.value.length;
      open = null;
      continue;
    }
    if (!open) out.push((open = { from: at, to: at, insert: "" }));
    if (p.added) open.insert += p.value;
    else {
      at += p.value.length;
      open.to = at;
    }
  }
  return out;
}
/** The changes that bring `theirs` into `mine`, both made from `base`. Where both changed the same words, both stay. */
export function merge(base: string, mine: string, theirs: string): ChangeSet {
  const ours = changes(base, mine);
  const rest = changes(base, theirs).flatMap((h): Hunk[] => {
    const o = ours.find((o) => o.from === h.from && o.to === h.to);
    if (!o) return [h];
    // One of them is where the other was a moment ago: a save that did arrive, then more of the same.
    if (o.insert.startsWith(h.insert)) return [];
    if (h.insert.startsWith(o.insert)) return [{ from: h.to, to: h.to, insert: h.insert.slice(o.insert.length) }];
    // Both wrote on in the same place: two paragraphs, not one word. What was there before the first reading stays first.
    if (!base) return [{ ...h, insert: h.insert.trimEnd() + "\n\n" }];
    return [
      h.from === h.to && /^(\n|$)/.test(base.slice(h.to)) && !/\n$/.test(o.insert) && !h.insert.startsWith("\n")
        ? { ...h, insert: "\n\n" + h.insert }
        : h,
    ];
  });
  return ChangeSet.of(rest, base.length).map(ChangeSet.of(ours, base.length), !base);
}
