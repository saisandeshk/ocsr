// A column of buttons that looks like a list is one for the keys as well: the arrows go up and down in it, and Home and End to its ends.
// With `press` a button is also pressed when the arrows come to it, as in a list of pages.
export const arrows =
  (press = false) =>
  (list: HTMLElement) => {
    const key = (e: KeyboardEvent) => {
      const all = [...list.querySelectorAll("button")];
      const at = all.indexOf(e.target as HTMLButtonElement);
      const to = { ArrowDown: at + 1, ArrowUp: at - 1, Home: 0, End: all.length - 1 }[e.key];
      if (at < 0 || to === undefined || e.altKey || e.ctrlKey || e.metaKey) return;
      e.preventDefault();
      const next = all[Math.max(0, Math.min(to, all.length - 1))];
      next.focus();
      if (press) next.click();
    };
    list.addEventListener("keydown", key);
    return () => list.removeEventListener("keydown", key);
  };
