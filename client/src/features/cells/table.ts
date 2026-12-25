import type { Page } from "../../../../shared/cells";
import { api } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { ide } from "../../ide/ide.svelte";
import { front } from "./front.svelte";

/** Opens a table that lives in the session, beside the file. `of` is its name with "=" before it, or the name a result gave it. */
export function openTable(path: string, of: string, title: string) {
  const ws = desk.ws!.id;
  const q = `path=${encodeURIComponent(path)}&of=${encodeURIComponent(of)}`;
  ide.openView(`table:${path}:${of}`, {
    title,
    beside: true,
    focus: false,
    load: () => import("../../ide/views/Table.svelte"),
    props: {
      turn: () => front.bookAt(path)?.turns,
      page: (from: number, count: number) => api.get<Page>(`/cells/page/${ws}?${q}&from=${from}&count=${count}`),
    },
  });
}
