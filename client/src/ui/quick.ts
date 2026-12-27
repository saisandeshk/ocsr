// A page whose lines are reached by keys alone. Those with `data-quick` have a number in the margin, and Alt with it opens them. The
// arrows go from line to line (`data-walk`, or one with a number), out of the field and back into it, and PgUp and PgDn from one part of
// the page to the next.
const seen = (e: HTMLElement) => e.checkVisibility({ visibilityProperty: true });
/** The button of a line: the line itself, or the first one in it. */
const button = (e?: HTMLElement) => (e?.matches("button, a, input") ? e : e?.querySelector<HTMLElement>("button, a"));
const lines = (page: HTMLElement) =>
  [...page.querySelectorAll<HTMLElement>("[data-walk], button[data-quick], a[data-quick]")].filter(seen);
/** From the line that has the keyboard to the next one, or to the one before. Says whether there was one. */
export function step(page: HTMLElement, by: 1 | -1) {
  const all = lines(page);
  const to = all[all.indexOf(document.activeElement as HTMLElement) + by];
  to?.focus();
  return !!to;
}
/** To where the next part of the page begins, or the one before. */
function leap(page: HTMLElement, by: 1 | -1) {
  const all = lines(page);
  const part = (e?: Element | null) => e?.closest("section") ?? null;
  // Each part by its first line.
  const first = all.filter((e, i) => part(e) !== part(all[i - 1]) || !i);
  const at = all.indexOf(document.activeElement as HTMLElement);
  const to = by > 0 ? first.find((e) => all.indexOf(e) > at) : first.findLast((e) => all.indexOf(e) < at);
  to?.focus();
}
export const quick = () => (page: HTMLElement) => {
  page.classList.add("quick");
  const number = (e: KeyboardEvent) => {
    const n = e.altKey && !e.ctrlKey && !e.metaKey && !e.shiftKey && /^Digit([1-9])$/.exec(e.code)?.[1];
    if (!n || e.defaultPrevented || document.querySelector("dialog[open]")) return;
    const line = [...page.querySelectorAll<HTMLElement>("[data-quick]")].filter(seen)[+n - 1];
    if (!line) return;
    e.preventDefault();
    button(line)?.click();
  };
  const arrow = (e: KeyboardEvent) => {
    if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    const all = lines(page);
    const at = e.target as HTMLElement;
    const field = at.matches("input");
    // A field that has a list open under it keeps the arrows for that.
    if (!all.includes(at) || (field && at.ariaExpanded === "true")) return;
    if (e.key === "ArrowDown") step(page, 1);
    else if (e.key === "ArrowUp") step(page, -1);
    else if (e.key === "PageDown") leap(page, 1);
    else if (e.key === "PageUp") leap(page, -1);
    else if (e.key === "Home" && !field) all[0].focus();
    else if (e.key === "End" && !field) all.at(-1)!.focus();
    else return;
    e.preventDefault();
  };
  addEventListener("keydown", number);
  page.addEventListener("keydown", arrow);
  return () => {
    removeEventListener("keydown", number);
    page.removeEventListener("keydown", arrow);
  };
};
