/** For a box that opens while the keyboard is elsewhere. Svelte's `autofocus` works only when nothing has the focus. */
export const grab = (box: HTMLElement) => box.focus();
