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
/** So long somebody has to be with a page, on the average, to have read it. Whoever turns them faster is looking for something. */
const LEAST = 6000;
/** A book while it is read, from where that was without a leap, and the time that was spent on each page. */
export class Pages {
  private from?: Spot;
  private last?: Spot;
  private when = 0;
  private spent = new Map<number, number>();
  to(now: Spot, time = performance.now()) {
    if (this.last) {
      const { page } = this.last;
      this.spent.set(page, (this.spent.get(page) ?? 0) + Math.min(time - this.when, 300_000));
    }
    if (!this.last || now.page < this.last.page - 1 || now.page > this.last.page + 2) this.from = now;
    this.last = now;
    this.when = time;
  }
  /** Whether this stretch was read up to its end. Whoever goes on where they stopped yesterday has read what is before that; whoever
   *  only looks at the end of it has not. */
  has(at: Spot, to: Spot) {
    if (!this.from || !this.last || far(at, this.last) <= 0) return false;
    const read = Math.min(far(this.from, to), far(at, to));
    let time = 0;
    for (let n = at.page; n <= to.page; n++) time += this.spent.get(n) ?? 0;
    return read >= Math.min(3, far(at, to) * 0.3) && time >= read * LEAST;
  }
}
