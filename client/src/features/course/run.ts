/** A video while it plays, from where it was last without a leap. Whoever goes to the end at once has not watched it. */
export class Run {
  private from = 0;
  private last = 0;
  /** Whether it has come to its end by playing. The last words are thanks and a wave, so a little less is enough. */
  to(at: number, length: number) {
    if (at < this.last || at > this.last + 20) this.from = at;
    this.last = at;
    return length > 0 && at >= length * 0.96 && at - this.from >= Math.min(120, length * 0.1);
  }
}
type Spot = { page: number; y?: number };
const far = (a: Spot, b: Spot) => b.page + (b.y ?? 0) - a.page - (a.y ?? 0);
/** A book while it is read, from where that was without a leap. */
export class Pages {
  private from?: Spot;
  private last?: Spot;
  to(now: Spot) {
    if (!this.last || now.page < this.last.page - 1 || now.page > this.last.page + 2) this.from = now;
    this.last = now;
  }
  /** Whether this stretch was read up to its end. Whoever goes on where they stopped yesterday has read what is before that; whoever
   *  only looks at the end of it has not. */
  has(at: Spot, to: Spot) {
    if (!this.from || !this.last) return false;
    return far(this.from, to) >= Math.min(3, far(at, to) * 0.3) && far(at, this.last) > 0;
  }
}
