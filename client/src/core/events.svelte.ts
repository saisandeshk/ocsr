// What the server announces: files changed, a run finished, preferences moved. `on` returns a function that stops listening.
import { age } from "./api";
import { open, socket } from "./line";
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
  const listen = () => {
    const all = socket("/ws/events");
    all.onmessage = (e) => {
      const { name, data } = JSON.parse(e.data);
      age(name, name === "files" || name === "git" ? data.workspace : "");
      emit(name, data);
    };
  };
  open({
    up() {
      const back = link.tries > 0;
      link.up = true;
      link.tries = 0;
      listen();
      if (!back) return;
      age(""); // whoever asks now wants to know what they have missed
      emit("reconnected");
    },
    down(silent) {
      link.up = false;
      link.tries += silent ? 2 : 1; // after so long a silence there is no reason to wait and see before it is said
    },
  });
}
