// Letters that are typed into a terminal far away, shown before it has answered. Every letter goes to the machine and comes back drawn
// by the shell, and at 200 milliseconds that is like writing with mittens. So what the shell will most likely do is worked out here.
//
// It must never show what is not so, and a password least of all. So nothing is shown before the shell has drawn a letter of this very
// line, one that it got while it stood at its prompt (`prompt` in server/modules/run/tty.ts). From there no program can begin without
// another key, such as Enter, and with that it starts from the beginning. What is typed to a program is never shown ahead. What is shown
// is fainter until it is confirmed, and lies above the screen, which stays as the shell has left it. As soon as the shell does anything
// else, or nothing though it has the letter, all of it goes.

/** The line with the cursor, as it is drawn: `y` counts from the first line there ever was. */
export type Now = { x: number; y: number; cols: number; at: (x: number) => string };
/** `n`: under which number it was sent. `there`: when the machine said that it has it. `prompt`: the shell was at its prompt then. */
type Key = { key: string; at: number; n?: number; there?: number; prompt?: boolean };
type Line = { x: number; cells: string[] };

const ERASE = "\x7f";
/** A letter that takes one cell. */
const letter = /^[\x20-\x7e\xa1-\u024f]$/;
/** Below this nobody sees a difference, and it would only flicker. */
const NEAR = 40;
/** The machine has the letter, and the program had so long to draw it. */
export const SLOW = 250;
/** What is drawn comes right after the word that a key is there. */
export const SOON = 30;

export class Echo {
  /** Typed, and not drawn by the program yet. */
  private keys: Key[] = [];
  private from: Line & { y: number } = { x: 0, y: 0, cells: [] };
  /** A key of which nobody knows what it does (an arrow, Enter), and what was typed after it: it counts again once that is seen. */
  private odd: Key | null = null;
  private rest: Key[] = [];
  private newest?: Key;
  /** The shell has drawn a letter of this line, at its prompt. */
  private sure = false;
  /** Letters of this line that were typed here, and can be taken back. */
  private own = 0;
  /** How long an answer takes. */
  private away = 0;
  /** When the machine said last that it has a key. */
  private got = 0;

  /** The line as it will be after the first `n` keys. */
  private after(n: number): Line {
    const cells = [...this.from.cells];
    let { x } = this.from;
    for (const { key } of this.keys.slice(0, n))
      if (key === ERASE) cells[--x] = " ";
      else cells[x++] = key;
    return { x, cells };
  }
  /** The line after each of the keys, and between which cells they change it. */
  private course() {
    const all = Array.from({ length: this.keys.length + 1 }, (_, n) => this.after(n));
    const xs = all.map((l) => l.x);
    return { all, first: Math.min(...xs), last: Math.max(...xs) };
  }
  /** Adds a key, if it is known what the program does with it. */
  private add(k: Key, now: Now) {
    if (!this.keys.length)
      this.from = { x: now.x, y: now.y, cells: Array.from({ length: now.cols }, (_, i) => now.at(i)) };
    const { x, cells } = this.after(this.keys.length);
    // In the middle of a line the rest of it would have to move, and at the end nobody knows how it goes on.
    const free = x < now.cols - 1 && cells.slice(x, x + 4).every((c) => c === " ");
    if (!free || !(k.key === ERASE ? this.own > 0 && x > 0 : letter.test(k.key))) return false;
    this.own += k.key === ERASE ? -1 : 1;
    this.keys.push(k);
    return true;
  }
  private forget() {
    this.keys = [];
    this.sure = false;
    this.own = 0;
  }
  typed(data: string, now: Now, at: number) {
    this.seen(now, at);
    const k: Key = (this.newest = { key: data, at });
    if (this.odd && (letter.test(data) || data === ERASE)) return void this.rest.push(k);
    if (!this.odd && this.add(k, now)) return;
    this.odd = k;
    this.rest = [];
  }
  /** The key pressed last goes out under this number. */
  sent(n: number | void) {
    if (this.newest) this.newest.n = n ?? undefined;
  }
  /** The machine has all keys up to this one. */
  arrived(n: number, at: number, prompt: boolean) {
    this.got = at;
    for (const k of [...this.keys, ...this.rest, this.odd])
      if (k?.n && k.n <= n && !k.there) Object.assign(k, { there: at, prompt });
  }
  /** The screen has been drawn, or has not been for a while. */
  seen(now: Now, at: number) {
    this.compare(now, at);
    if (!this.odd?.there || at - this.got < SOON) return;
    // What the odd key did is on the screen by now, and so is what was typed since and has arrived.
    const { rest } = this;
    this.odd = null;
    this.rest = [];
    this.forget();
    this.from = { x: now.x, y: now.y, cells: [] };
    for (const k of rest)
      if (k.there) continue;
      else if (this.odd) this.rest.push(k);
      else if (!this.add(k, now)) this.odd = k;
  }
  private compare(now: Now, at: number) {
    if (!this.keys.length) {
      // It has moved by itself: this is another line, or another program.
      if (now.x !== this.from.x || now.y !== this.from.y) this.forget();
      this.from = { ...this.from, x: now.x, y: now.y };
      return;
    }
    const { all, first, last } = this.course();
    const like = (l: Line) =>
      now.y === this.from.y && now.x === l.x && l.cells.slice(first, last).every((c, i) => c === now.at(first + i));
    // Two letters that are taken back leave the line as it was before them. What the machine does not have yet cannot be drawn, and what
    // it has only just got may not be.
    const most = this.keys.filter((k) => k.there).length;
    const could = all.slice(0, most + 1);
    const n = at - this.got < SOON ? could.findIndex(like) : could.findLastIndex(like);
    const { there } = this.keys[0];
    if (n < 0 || (!n && there && at - there >= SLOW)) {
      // It is not as it was thought. What is on its way still comes.
      if (!this.odd) {
        this.rest = this.keys;
        this.odd = { key: "", at, there: at };
      }
      return this.forget();
    }
    if (!n) return;
    this.away = this.away ? this.away * 0.7 + (at - this.keys[n - 1].at) * 0.3 : at - this.keys[n - 1].at;
    this.sure ||= this.keys.slice(0, n).some((k) => k.prompt);
    this.from = { ...all[n], y: now.y };
    this.keys = this.keys.slice(n);
  }
  /** What to draw above the line, from the cell `x` on, and where the cursor is then. */
  get shown(): { x: number; text: string; cursor: number } | null {
    if (!this.keys.length || !this.sure || this.away < NEAR) return null;
    const { all, first, last } = this.course();
    const { x, cells } = all.at(-1)!;
    return { x: first, text: cells.slice(first, last).join(""), cursor: x };
  }
}
