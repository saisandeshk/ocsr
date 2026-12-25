// What the server announces: files changed, a run finished, preferences moved. `on` returns a function that stops listening.
import { socket } from "./api";
type Listener = (data: any) => void;
const listeners = new Map<string, Set<Listener>>();
/** The connection to the machine. `why` it is gone: only the app on the laptop knows (features/app). */
export const link = $state({ up: false, tries: 0, why: "" });
export function on(name: string, f: Listener) {
  if (!listeners.has(name)) listeners.set(name, new Set());
  listeners.get(name)!.add(f);
  return () => void listeners.get(name)?.delete(f);
}
export const emit = (name: string, data: any = {}) => listeners.get(name)?.forEach((f) => f(data));
export function connect() {
  const ws = socket("/ws/events");
  // The server says something every ten seconds. Silence means that the line is gone, though nobody has told the browser:
  // the laptop has slept, or the tunnel has lost its network.
  let quiet: number;
  const hear = () => {
    clearTimeout(quiet);
    quiet = window.setTimeout(() => {
      link.tries++;
      gone();
      ws.close();
    }, 25_000);
  };
  hear();
  ws.onopen = () => {
    hear();
    const back = link.tries > 0;
    link.up = true;
    link.tries = 0;
    if (back) emit("reconnected");
  };
  ws.onmessage = (e) => {
    hear();
    const { name, data } = JSON.parse(e.data);
    emit(name, data);
  };
  const gone = () => {
    clearTimeout(quiet);
    ws.onopen = ws.onmessage = ws.onclose = null;
    link.up = false;
    link.tries++;
    setTimeout(connect, Math.min(8000, 400 * 1.7 ** Math.min(link.tries, 8)));
  };
  ws.onclose = gone;
}
