import { ide } from "../../ide/ide.svelte";
/** Bytes at an address, or of a variable, in a tab beside the code. */
export const showMemory = (at: string, name: string) =>
  ide.openView("memory:" + at, {
    title: `Memory of ${name}`,
    beside: true,
    focus: false,
    load: () => import("./Memory.svelte"),
    props: { at, name },
  });
