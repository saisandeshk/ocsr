// Short messages at the bottom of the window. Say what happened; offer the way back when there is one.
export type Toast = {
  id: number;
  text: string;
  kind: "plain" | "bad" | "ok";
  action?: { label: string; run: () => void };
  /** It tells of something that is going on, and goes when that is over: `change` or `dismiss` it. */ stay?: boolean;
  /** How much of that is done, from 0 to 1. */ share?: number;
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
  o: Partial<Pick<Toast, "kind" | "action" | "field" | "stay" | "share">> & { ms?: number } = {},
) {
  // Said again while it still stands there: the one message stays longer.
  const same = o.field || o.stay ? undefined : toasts.find((t) => t.text === text && !t.field && !t.stay);
  const { ms, ...how } = o;
  const t: Toast = { ...how, id: same?.id ?? next++, text, kind: o.kind || "plain" };
  if (same) Object.assign(same, t);
  else toasts.push(t);
  if (toasts.length > 4)
    toasts.splice(
      Math.max(
        0,
        toasts.findIndex((x) => !x.stay),
      ),
      1,
    );
  release(t.id, ms ?? (o.action || o.kind === "bad" ? 8000 : 3500));
  return t.id;
}
export function change(id: number, to: Partial<Pick<Toast, "text" | "share">>) {
  const t = toasts.find((x) => x.id === id);
  if (t) Object.assign(t, to);
}
/** A message stays while the pointer or the cursor is on it, and leaves a little after. */
export const hold = (id: number) => clearTimeout(timers.get(id));
export const release = (id: number, ms = 4000) => {
  hold(id);
  if (toasts.find((t) => t.id === id)?.stay) return;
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
/** The reader goes on to something else: what was said about the thing before has been read, and would only cover the next. What went
 *  wrong and what can be taken back stay as long as ever. */
export function passed() {
  for (const t of [...toasts])
    if (!t.stay && !t.field && t.kind !== "bad" && !/^(Undo|Take it back)$/.test(t.action?.label ?? "")) dismiss(t.id);
}
/** For promises nobody awaits: shows the error instead of losing it. */
export const fail = (e: any) => {
  if (e?.name === "AbortError") return;
  console.error(e);
  toast(e?.message || String(e), { kind: "bad" });
};
