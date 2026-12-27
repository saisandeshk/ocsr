// Formulas that are wider than their line. One on a line of its own gets the room beside the text first, then smaller letters. Where this
// is not enough, it goes on in the next line, as in a book, after an equals sign or a plus. Only what cannot be broken, such as a large
// matrix, has to be moved sideways, and fades where there is more. A formula in a sentence may break where a line may break.

/** Smaller than this, and the exponents cannot be read. */
const LEAST = 0.8;
/** Formulas that were looked at, and for which width and size of the text. */
const fitted = new WeakSet<Element>();
const room = new WeakMap<Element, string>();

/** Fits the formulas that were not looked at yet (in an answer that is closed they have no width until it is opened), and all of them
 *  when the text has another width or size than before, or when their letters have come. Says whether there was anything to fit. */
export function fit(body: HTMLElement, again = false): boolean {
  const now = `${body.clientWidth} ${getComputedStyle(body).fontSize}`;
  again ||= room.get(body) !== now;
  room.set(body, now);
  const take = (what: string) => [...body.querySelectorAll<HTMLElement>(what)].filter((x) => again || !fitted.has(x));
  const blocks = take(".math-block");
  const words = take(".math");
  if (again) {
    for (const x of words) x.classList.remove("long");
    for (const x of blocks) {
      x.classList.remove("wide", "broken", "fades");
      x.style.removeProperty("--fit");
    }
  }
  const long = words.filter((x) => {
    const line = x.closest<HTMLElement>("p, li, td, th, div")!.clientWidth;
    if (line) fitted.add(x);
    return line && x.offsetWidth > line + 1;
  });
  const tight = blocks.filter((x) => {
    if (x.clientWidth) fitted.add(x);
    return x.scrollWidth > x.clientWidth + 1;
  });
  for (const x of long) x.classList.add("long");
  for (const x of tight) x.classList.add("wide");
  const over = (x: HTMLElement) => (x.scrollWidth > x.clientWidth + 1 ? x.clientWidth / x.scrollWidth : 1);
  const by = tight.map(over);
  // A hair less than what was measured: widths are rounded.
  tight.forEach((x, i) => {
    if (by[i] < LEAST) x.classList.add("broken");
    else if (by[i] < 1) x.style.setProperty("--fit", (by[i] - 0.004).toFixed(3));
  });
  const whole = tight.filter((x, i) => by[i] < LEAST && over(x) < 1);
  for (const x of whole) {
    x.classList.replace("broken", "fades");
    x.style.setProperty("--fit", String(LEAST));
  }
  return long.length + tight.length > 0;
}
