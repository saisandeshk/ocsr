// What the server announces: files changed, a run finished, preferences moved. `on` returns a function that stops listening.
import { socket } from "./api";
type Listener = (data: any) => void;
const listeners = new Map<string, Set<Listener>>();
export const link = $state({ up: false, tries: 0 });
export function on(name: string, f: Listener) {
  if (!listeners.has(name)) listeners.set(name, new Set());
  listeners.get(name)!.add(f);
  return () => void listeners.get(name)?.delete(f);
}
export const emit = (name: string, data: any = {}) => listeners.get(name)?.forEach((f) => f(data));
export function connect() {
  const ws = socket("/ws/events");
  ws.onopen = () => {
    const back = link.tries > 0;
    link.up = true;
    link.tries = 0;
    if (back) emit("reconnected");
  };
  ws.onmessage = (e) => {
    const { name, ...data } = JSON.parse(e.data);
    emit(name, data);
  };
  ws.onclose = () => {
    link.up = false;
    link.tries++;
    setTimeout(connect, Math.min(8000, 400 * 1.7 ** Math.min(link.tries, 8)));
  };
}
