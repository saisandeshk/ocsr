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
async function call<T>(method: string, path: string, body?: unknown, init: RequestInit = {}): Promise<T> {
  let r: Response;
  try {
    r = await fetch("/api" + path, {
      method,
      body:
        body instanceof Blob || body instanceof ArrayBuffer
          ? body
          : body === undefined
            ? undefined
            : JSON.stringify(body),
      ...init,
    });
  } catch (e: any) {
    if (e?.name === "AbortError") throw e;
    throw new ApiError(0, "The desk is not answering. Is the tunnel to your machine up?");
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
  del: <T = any>(path: string) => call<T>("DELETE", path),
};
export const socket = (path: string) => new WebSocket(`ws://${location.host}${path}`);
export const enc = (path: string) => path.split("/").map(encodeURIComponent).join("/");
