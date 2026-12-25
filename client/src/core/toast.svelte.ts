// Short messages at the bottom of the window. Say what happened; offer the way back when there is one.
export type Toast = {
  id: number;
  text: string;
  kind: "plain" | "bad" | "ok";
  action?: { label: string; run: () => void };
  /** One line to add, if they want to. It never takes the focus by itself; `answer()` goes there. */ field?: {
    placeholder: string;
    keys?: string;
    save: (text: string) => void;
  };
};
export const toasts = $state<Toast[]>([]);
const timers = new Map<number, number>();
let next = 1;
export function toast(
  text: string,
  o: { kind?: Toast["kind"]; action?: Toast["action"]; field?: Toast["field"]; ms?: number } = {},
) {
  // Said again while it still stands there: the one message stays longer.
  const same = o.field ? undefined : toasts.find((t) => t.text === text && !t.field);
  const t: Toast = { id: same?.id ?? next++, text, kind: o.kind || "plain", action: o.action, field: o.field };
  if (same) Object.assign(same, t);
  else toasts.push(t);
  if (toasts.length > 4) toasts.shift();
  release(t.id, o.ms ?? (o.action || o.kind === "bad" ? 8000 : 3500));
  return t.id;
}
/** A message stays while the pointer or the cursor is on it, and leaves a little after. */
export const hold = (id: number) => clearTimeout(timers.get(id));
export const release = (id: number, ms = 4000) => {
  hold(id);
  timers.set(
    id,
    window.setTimeout(() => dismiss(id), ms),
  );
};
export const answer = () => document.querySelector<HTMLInputElement>(".toast input")?.focus();
export const dismiss = (id: number) => {
  hold(id);
  timers.delete(id);
  const i = toasts.findIndex((t) => t.id === id);
  if (i >= 0) toasts.splice(i, 1);
};
/** For promises nobody awaits: shows the error instead of losing it. */
export const fail = (e: any) => {
  if (e?.name === "AbortError") return;
  console.error(e);
  toast(e?.message || String(e), { kind: "bad" });
};
