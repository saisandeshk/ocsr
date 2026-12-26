// What the reader has done and the machine has to hear of, once, however long the line is gone: an answer in a review, a highlight.
// It is kept in this browser until the machine says that it has it, also when the window is closed meanwhile, and goes out in the
// order in which it was done. When only the answer was lost, the machine knows it by its name and does nothing twice (server/http.ts).
import { api, type ApiError } from "./api";
import { on } from "./events.svelte";
import { fail } from "./toast.svelte";

type Deed = { id: string; method: "post" | "put" | "patch" | "del"; path: string; body?: unknown };
const prefix = "ocsr:sure:";
/** Whoever holds the lock of this name is here, and sends its own. */
const mine = prefix + crypto.randomUUID();
const waits = new Map<string, { done: (r: any) => void; no: (e: unknown) => void }>();
let list: Deed[] = [];
let busy = false;
let held = false;

function keep() {
  try {
    if (list.length) localStorage.setItem(mine, JSON.stringify(list));
    else localStorage.removeItem(mine);
  } catch {} // without room it is sent all the same
}
function hold() {
  if (!held) void navigator.locks?.request(mine, () => new Promise(() => {}));
  held = true;
}
async function send() {
  if (busy) return;
  busy = true;
  for (let d = list[0]; d; d = list[0]) {
    const wait = waits.get(d.id);
    try {
      const once = { headers: { "x-ocsr-once": d.id }, keepalive: true };
      const said = await (d.method === "del" ? api.del(d.path, once) : api[d.method](d.path, d.body, once));
      wait?.done(said);
    } catch (e) {
      if (!(e as ApiError).status) break; // nobody has heard it
      if (wait) wait.no(e);
      else fail(e);
    }
    waits.delete(d.id);
    list.shift();
    keep();
  }
  busy = false;
  if (list.length) setTimeout(send, 3000);
}
/** Does it as soon as it can be done. The answer may take as long as the line is gone: show at once what will be. */
export function sure<T = any>(method: Deed["method"], path: string, body?: unknown): Promise<T> {
  hold();
  const id = crypto.randomUUID();
  list.push({ id, method, path, body });
  keep();
  const answer = new Promise<T>((done, no) => waits.set(id, { done, no }));
  void send();
  return answer;
}
/** What a window has left behind that was closed while the line was gone. */
export function listen() {
  on("reconnected", () => void send());
  for (const key of Object.keys(localStorage))
    if (key.startsWith(prefix))
      void navigator.locks?.request(key, { ifAvailable: true }, (lock) => {
        const left = lock && localStorage.getItem(key);
        if (!left) return;
        hold();
        list.push(...JSON.parse(left));
        keep();
        localStorage.removeItem(key);
        void send();
      });
}
