// Talking to the server. Errors carry the server's own sentence, ready to show.
export class ApiError extends Error {
  status: number;
  /** What to type in a terminal, where only that helps. */ type?: string;
  constructor(status: number, message: string, type?: string) {
    super(message);
    this.status = status;
    this.type = type;
  }
}
/* Answers that came along with another one, before anybody has asked: see shared/next.ts. They are as true as any answer that is
   just on its way, so they count for a moment only, and not after the server has said that something of the kind has changed. */
/** The page starts when its scripts are here, which over a slow line is seconds after it was asked for. */
const began = performance.now();
const along = new Map<string, { answer: unknown; until: number }>();
export function bring(answers: Record<string, unknown> = {}) {
  const until = performance.now() + 15_000;
  for (const [path, answer] of Object.entries(answers)) along.set(path, { answer, until });
}
/** What the server announces makes them old. `about`: "files", "progress", "terminals" and so on, as in the addresses; "": all. */
export function age(about: string, workspace = "") {
  for (const path of along.keys()) {
    const words = path.split(/[/?]/);
    // The news of one "walk" is about "/walks".
    if (
      !about ||
      about === "content" ||
      words.includes(about) ||
      words.includes(about + "s") ||
      (workspace && words.includes(workspace))
    )
      along.delete(path);
  }
}
function brought(path: string) {
  const it = along.get(path);
  if (!it || it.until < performance.now()) return;
  // Two that ask in the same moment both get it. Whoever comes later asks because something may have changed. While the page starts,
  // a moment is longer: what stands in it comes one after the other, and what is not to be seen when there is nothing else to do.
  const now = performance.now();
  it.until = Math.min(it.until, now + (now - began < 5000 ? 1500 : 50));
  return structuredClone(it.answer);
}
/** How many questions are out just now. */
let out = 0;
export const asking = () => out;
/* What has been changed right before the page goes may arrive after the next one was asked for, and that one brings along how it was
   before. Then it asks anew. */
const LATE = "ocsr:late";
let changing = 0;
let leaving = false;
addEventListener("beforeunload", () => {
  leaving = true;
  if (changing) sessionStorage.setItem(LATE, "1");
});
async function call<T>(method: string, path: string, body?: unknown, init: RequestInit = {}): Promise<T> {
  if (method === "GET") {
    const had = brought(path);
    if (had !== undefined) return had as T;
  } else {
    const [, about, id] = path.split("/");
    // To write down what is open, or how large it is, changes nothing in the files.
    if (method === "PATCH" && about === "workspaces") along.delete("/workspaces");
    else age(about, about === "workspaces" ? id : "");
  }
  let r: Response;
  // To call a question off, the browser closes the connection that it went out on, and the next one has to open another, which takes a
  // way there and back. Whoever types into the search does that with every letter. So a small answer comes, and nobody looks at it.
  const { signal, ...rest } = init;
  const off =
    method === "GET" && signal
      ? new Promise<never>((_, no) => {
          signal.throwIfAborted();
          signal.addEventListener("abort", () => no(signal.reason), { once: true });
        })
      : null;
  try {
    const answer = fetch("/api" + path, {
      method,
      body:
        body instanceof Blob || body instanceof ArrayBuffer
          ? body
          : body === undefined
            ? undefined
            : JSON.stringify(body),
      ...(off ? rest : init),
    });
    const over = () => {
      out--;
      if (method !== "GET") changing--;
    };
    out++;
    if (method !== "GET") {
      changing++;
      if (leaving) sessionStorage.setItem(LATE, "1");
    }
    answer.then(over, over);
    r = await (off ? Promise.race([answer, off]) : answer);
  } catch (e: any) {
    if (e?.name === "AbortError") throw e;
    // The browser breaks off what is under way when the page goes. If it stays after all, it hears of it a little later.
    if (leaving) await new Promise((r) => setTimeout(r, 3000));
    // The app keeps the way to it open by itself (features/site/helper.svelte.ts says that it is one). In a browser that is the reader's.
    const mine = document.documentElement.dataset.app === undefined;
    throw new ApiError(
      0,
      `Your machine is not answering. ${mine ? "Is the tunnel to it up?" : "The app connects again as soon as it can."}`,
    );
  }
  if (r.ok) return (r.headers.get("content-type")?.includes("json") ? r.json() : r.text()) as Promise<T>;
  const said = await r.json().catch(() => null);
  throw new ApiError(r.status, said?.error || `The server answered ${r.status}.`, said?.type);
}
export const api = {
  get: <T = any>(path: string, init?: RequestInit) => call<T>("GET", path, undefined, init),
  post: <T = any>(path: string, body: unknown = {}, init?: RequestInit) => call<T>("POST", path, body, init),
  put: <T = any>(path: string, body: unknown, init?: RequestInit) => call<T>("PUT", path, body, init),
  patch: <T = any>(path: string, body: unknown, init?: RequestInit) => call<T>("PATCH", path, body, init),
  del: <T = any>(path: string, init?: RequestInit) => call<T>("DELETE", path, undefined, init),
};
export { enc } from "../../../shared/next";
if (!sessionStorage.getItem(LATE)) bring(JSON.parse(document.querySelector("#along")?.textContent || "{}"));
sessionStorage.removeItem(LATE);
