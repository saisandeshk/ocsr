// Comparisons, in a tab of their own. The right side is the file itself: typing in it, or taking a change back, changes the file.
import type { Doc } from "./docs.svelte";
import { git } from "./git.svelte";
import { ide } from "./ide.svelte";

/** `left` is what the file is compared with; `right` replaces the file by another fixed text. */
export type Comparison = {
  path: string;
  /** What the file itself is called here, when it is not a later version of the left side. */ name?: string;
  left: { label: string; text: string };
  right?: { label: string; text: string };
  line?: number;
  /** The file waits for the owner to choose between the two. */
  settle?: boolean;
};
export const compareWith = (id: string, title: string, props: Comparison, focus?: boolean) =>
  ide.openView(id, { title, load: () => import("./views/Compare.svelte"), props, focus });
export const compareDisk = (d: Doc) =>
  compareWith("disk:" + d.path, `${d.path.split("/").pop()}: disk and here`, {
    path: d.path,
    left: { label: "On disk", text: d.clash!.text },
    line: 1,
    settle: true,
  });
export async function compareHead(path: string, line?: number, focus?: boolean) {
  const text = await git.committed(path);
  if (text !== null)
    compareWith(
      "head:" + path,
      `${path.split("/").pop()}: changes`,
      { path, left: { label: "Last commit", text }, line },
      focus,
    );
}
