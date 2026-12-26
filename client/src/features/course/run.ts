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
