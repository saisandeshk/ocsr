// Which files open as something other than text. Each view gets the file's `path` and `at`, when it last changed.
import type { Shows } from "./ide.svelte";
const kinds: [RegExp, Shows][] = [
  [/\.(png|jpe?g|gif|webp|avif|bmp|ico|p[pgb]m)$/i, { load: () => import("./views/Picture.svelte") }],
  [/\.svg$/i, { load: () => import("./views/Picture.svelte"), text: true, name: "Picture" }],
  [/\.(csv|tsv)$/i, { load: () => import("./views/Table.svelte"), text: true, name: "Table" }],
  [/\.pdf$/i, { load: () => import("./views/Paper.svelte") }],
];
/** For features: files of this kind open as that. */
export const registerView = (test: RegExp, shows: Shows) => void kinds.push([test, shows]);
export const viewOf = (path: string): Shows | null => kinds.find(([test]) => test.test(path))?.[1] ?? null;
/** For everything that turns out not to be text. */
export const bytesOf = (_path: string): Shows => ({ load: () => import("./views/Bytes.svelte") });
export const size = (n: number) =>
  n < 1024
    ? `${n} bytes`
    : n < 1 << 20
      ? `${(n / 1024).toFixed(n < 10240 ? 1 : 0)} KB`
      : `${(n / (1 << 20)).toFixed(n < 10 << 20 ? 1 : 0)} MB`;
