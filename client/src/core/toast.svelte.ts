// Short messages at the bottom of the window. Say what happened; offer the way back when there is one.
export type Toast = { id: number; text: string; kind: "plain" | "bad" | "ok"; action?: { label: string; run: () => void } };
export const toasts = $state<Toast[]>([]); let next = 1;
export function toast(text: string, o: { kind?: Toast["kind"]; action?: Toast["action"]; ms?: number } = {}) { const t: Toast = { id: next++, text, kind: o.kind || "plain", action: o.action }; toasts.push(t); if (toasts.length > 4) toasts.shift(); setTimeout(() => dismiss(t.id), o.ms ?? (o.action || o.kind === "bad" ? 8000 : 3500)); return t.id; }
export const dismiss = (id: number) => { const i = toasts.findIndex((t) => t.id === id); if (i >= 0) toasts.splice(i, 1); };
/** For promises nobody awaits: shows the error instead of losing it. */
export const fail = (e: any) => { if (e?.name === "AbortError") return; console.error(e); toast(e?.message || String(e), { kind: "bad" }); };
