// What every row of tabs does, whoever draws it.
import { on } from "svelte/events";
/** Arrow keys along the row. They only move: Enter or Space opens, so nothing loads on the way past. */
export const arrows = (list: HTMLElement) =>
  on(list, "keydown", (e) => {
    const tabs = [...list.querySelectorAll<HTMLElement>('[role="tab"]')];
    const i = tabs.indexOf(e.target as HTMLElement);
    const n = { ArrowLeft: i - 1, ArrowRight: i + 1, Home: 0, End: tabs.length - 1 }[e.key];
    if (i < 0 || n === undefined) return;
    e.preventDefault();
    tabs[(n + tabs.length) % tabs.length].focus();
  });
export const reveal = (list?: HTMLElement) =>
  list?.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: "nearest", inline: "nearest" });
/** The chosen tab stays in view when the row gets narrower. */
export const follow = (list: HTMLElement) => {
  const see = new ResizeObserver(() => reveal(list));
  see.observe(list);
  return () => see.disconnect();
};
