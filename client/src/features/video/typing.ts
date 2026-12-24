// When a video waits for the reader's hands. Nothing here knows of clocks or players, so the rules can be tested alone.
//
//   one key                 nothing: it may have been a shortcut or a slip
//   a second key, soon      the video waits
//   the hands rest          it goes on, later after a long stretch of typing than after a short one
//   the reader presses play while typing: the video is theirs until they have stopped for a while

export type Hands = {
  first: number;
  last: number;
  keys: number;
  /** The reader wants the video and the typing at once. */ both: boolean;
};
export const hands = (): Hands => ({ first: -1e9, last: -1e9, keys: 0, both: false });

/** Counts a key. Says whether a playing video should wait now. */
export function key(h: Hands, now: number) {
  const gap = now - h.last;
  if (gap > 8000) h.both = false;
  if (gap > 1000) {
    h.first = now;
    h.keys = 0;
  }
  h.last = now;
  h.keys++;
  return h.keys > 1 && !h.both;
}
/** How long after the last key the video goes on. */
export const rest = (h: Hands) => Math.min(4000, 1200 + (h.last - h.first) / 4);
