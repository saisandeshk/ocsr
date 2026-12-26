// Letters that are typed into a terminal far away, shown before it has answered. Every letter goes to the machine and comes back drawn
// by the shell, and at 200 milliseconds that is like writing with mittens. So what the shell will most likely do is worked out here.
//
// It must never show what is not so. Nothing is shown before the program has drawn a letter of this very line by itself, a moment ago:
// one that asks for a password never does. What is shown is fainter until it is confirmed, and lies above the screen, which stays as the
// program has left it. As soon as the program does anything else, or nothing though it has the letter, all of it goes.

/** The line with the cursor, as it is drawn: `y` counts from the first line there ever was. */
export type Now = { x: number; y: number; cols: number; at: (x: number) => string };
/** `n`: under which number it was sent. `there`: when the machine said that it has it. */
type Key = { key: string; at: number; n?: number; there?: number };
type Line = { x: number; cells: string[] };

const ERASE = "\x7f";
/** A letter that takes one cell. */
const letter = /^[\x20-\x7e\xa1-\u024f]$/;
/** Below this nobody sees a difference, and it would only flicker. */
const NEAR = 40;
/** The machine has the letter, and the program had so long to draw it. */
export const SLOW = 250;
/** After such a pause it may be another program that listens. */
const PAUSE = 1000;

export class Echo {
  /** Typed, and not drawn by the program yet. */
  private keys: Key[] = [];
  private from: Line & { y: number } = { x: 0, y: 0, cells: [] };
  /** The program has drawn a letter of this line. */
  private sure = false;
  /** Letters of this line that were typed here, and can be taken back. */
  private own = 0;
  /** Another key was pressed after them: what that does nobody knows. */
  private shut = false;
  /** How long an answer takes. */
  private away = 0;
  /** When a letter was typed or drawn here last. */
  private last = 0;

  private forget() {
    this.keys = [];
    this.sure = this.shut = false;
    this.own = 0;
  }
  /** The line as it will be after the first `n` keys. */
  private after(n: number): Line {
    const cells = [...this.from.cells];
    let { x } = this.from;
    for (const { key } of this.keys.slice(0, n))
      if (key === ERASE) cells[--x] = " ";
      else cells[x++] = key;
    return { x, cells };
  }
  typed(data: string, now: Now, at: number) {
    this.seen(now, at);
    if (this.shut) return;
    if (at - this.last > PAUSE && !this.keys.length) this.sure = false;
    this.last = at;
    if (!this.keys.length)
      this.from = { x: now.x, y: now.y, cells: Array.from({ length: now.cols }, (_, i) => now.at(i)) };
    const { x, cells } = this.after(this.keys.length);
    // In the middle of a line the rest of it would have to move, and at the end nobody knows how it goes on.
    const free = x < now.cols - 1 && cells.slice(x, x + 4).every((c) => c === " ");
    const known = data === ERASE ? this.own > 0 && x > 0 && free : letter.test(data) && free;
    if (!known) {
      if (this.keys.length) this.shut = true;
      else this.forget();
      return;
    }
    this.own += data === ERASE ? -1 : 1;
    this.keys.push({ key: data, at });
  }
  /** The key pressed last goes out under this number. */
  sent(n: number | void) {
    const last = this.keys.at(-1);
    if (last) last.n ??= n ?? undefined;
  }
  /** The machine has all keys up to this one. */
  arrived(n: number, at: number) {
    for (const k of this.keys) if (k.n && k.n <= n) k.there ??= at;
  }
  /** The screen has been drawn. */
  seen(now: Now, at: number) {
    if (!this.keys.length) {
      // It has moved by itself: this is another line, or another program.
      if (now.x !== this.from.x || now.y !== this.from.y) this.forget();
      this.from = { ...this.from, x: now.x, y: now.y };
      return;
    }
    const all = Array.from({ length: this.keys.length + 1 }, (_, n) => this.after(n));
    const xs = all.map((l) => l.x);
    const [first, last] = [Math.min(...xs), Math.max(...xs)];
    const like = (l: Line) =>
      now.y === this.from.y && now.x === l.x && l.cells.slice(first, last).every((c, i) => c === now.at(first + i));
    const n = all.findLastIndex(like);
    if (n < 0) return this.forget();
    const { there } = this.keys[0];
    if (!n) return void (there && at - there >= SLOW && this.forget());
    this.away = this.away ? this.away * 0.7 + (at - this.keys[n - 1].at) * 0.3 : at - this.keys[n - 1].at;
    this.sure = true;
    this.last = at;
    this.from = { ...all[n], y: now.y };
    this.keys = this.keys.slice(n);
    if (this.shut && !this.keys.length) this.forget();
  }
  /** What to draw above the line, from the cell `x` on, and where the cursor is then. */
  get shown(): { x: number; text: string; cursor: number } | null {
    if (!this.keys.length || !this.sure || this.away < NEAR) return null;
    const { x, cells } = this.after(this.keys.length);
    const first = Math.min(x, this.from.x);
    return { x: first, text: cells.slice(first, Math.max(x, this.from.x)).join(""), cursor: x };
  }
}
