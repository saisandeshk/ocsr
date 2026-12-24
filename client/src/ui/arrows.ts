// Arrow keys along a row of tabs. They only move: Enter or Space opens, so nothing loads on the way past.
import { on } from "svelte/events";
export const arrows = (list: HTMLElement) =>
  on(list, "keydown", (e) => {
    const tabs = [...list.querySelectorAll<HTMLElement>('[role="tab"]')];
    const i = tabs.indexOf(e.target as HTMLElement);
    const n = { ArrowLeft: i - 1, ArrowRight: i + 1, Home: 0, End: tabs.length - 1 }[e.key];
    if (i < 0 || n === undefined) return;
    e.preventDefault();
    tabs[(n + tabs.length) % tabs.length].focus();
  });
