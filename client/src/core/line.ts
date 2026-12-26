// The one line of this window to the desk, and the voices on it (shared/voices.ts). `socket(path)` gives what behaves like a WebSocket
// of one's own, and costs no way there and back. The line is made anew by itself, as often as it takes.
import { type Control, type End, Voices } from "../../../shared/voices";

class Voice {
  readyState = 0;
  binaryType = "arraybuffer";
  onopen: ((e: unknown) => void) | null = null;
  onmessage: ((e: { data: string | ArrayBuffer }) => void) | null = null;
  onclose: ((e: { code: number; reason: string }) => void) | null = null;
  path: string;
  id = 0;
  constructor(path: string) {
    this.path = path;
  }
  send(data: string | ArrayBuffer | Uint8Array) {
    if (this.readyState === 1) all?.say(this.id, data);
  }
  close() {
    if (this.readyState > 1) return;
    if (this.readyState === 1) all?.end(this.id);
    this.over({ code: 1005, reason: "" });
  }
  over(e: End) {
    this.readyState = 3;
    here.delete(this);
    byId.delete(this.id);
    setTimeout(() => this.onclose?.(e));
  }
}

const here = new Set<Voice>();
const byId = new Map<number, Voice>();
/** Who has heard already that the line is gone. They wait until it is back, instead of asking again and again. */
const told = new Set<string>();
let real: WebSocket | null = null;
let all: Voices | null = null;
let count = 0;
let tries = 0;
let timer = 0;
let silence = 0;
let heard = 0;
/** What the desk does when the line comes and goes. */
let news = { up: () => {}, down: (_silent: boolean) => {} };

function begin(v: Voice) {
  v.id = ++count;
  byId.set(v.id, v);
  all!.tell({ open: v.id, path: v.path });
  v.readyState = 1;
  v.onopen?.({});
}
export function socket(path: string) {
  const v = new Voice(path);
  here.add(v);
  // Whoever has asked still has to say what they do when it opens.
  if (all) queueMicrotask(() => all && !v.readyState && begin(v));
  return v as unknown as WebSocket;
}
/** The server says something every ten seconds. Silence means that the line is gone, though nobody has told the browser: the laptop
 *  has slept, or the tunnel has lost its network. */
function listen(ms = 25_000) {
  clearTimeout(silence);
  silence = window.setTimeout(() => lose(true), ms);
}
function connect() {
  clearTimeout(timer);
  const ws = (real = new WebSocket(`ws://${location.host}/ws/all`));
  ws.binaryType = "arraybuffer";
  listen();
  ws.onopen = () => {
    listen();
    tries = 0;
    told.clear();
    all = new Voices(ws, (id, data, end) => {
      if (id) {
        const v = byId.get(id);
        if (end) v?.over(JSON.parse(String(data)));
        else v?.onmessage?.({ data: typeof data === "string" ? data : data.buffer });
      } else JSON.parse(String(data)); // { here: 1 }: that it was said is the answer
    });
    news.up();
    for (const v of [...here]) if (!v.readyState) begin(v);
  };
  ws.onmessage = (e) => {
    heard = Date.now();
    listen();
    all?.take(new Uint8Array(e.data));
  };
  ws.onclose = () => lose();
}
function lose(silent = false) {
  clearTimeout(silence);
  if (real) {
    real.onopen = real.onmessage = real.onclose = null;
    real.close();
  }
  real = all = null;
  timer = window.setTimeout(connect, Math.min(4000, 400 * 1.7 ** Math.min(tries++, 8)));
  news.down(silent);
  for (const v of [...here])
    if (v.readyState === 1 || !told.has(v.path)) {
      if (!v.readyState) told.add(v.path);
      v.over({ code: 1006, reason: "" });
    }
}
/** Something has changed: the window came to the front, the network is another one, the tunnel is up. Without a line it is tried now,
 *  and one that has been silent has to answer soon. */
export function nudge() {
  if (!real) connect();
  else if (all && Date.now() - heard > 11_000) {
    all.tell({ ask: 1 } satisfies Control);
    listen(4000);
  }
}
export function open(o: typeof news) {
  news = o;
  connect();
  addEventListener("online", nudge);
  addEventListener("focus", nudge);
  document.addEventListener("visibilitychange", () => document.hidden || nudge());
}
