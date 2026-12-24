// What every module receives. A module is `export default (app: App) => { app.route(…); }`, listed in modules.ts.
import type { WebSocket } from "ws";
import type { Config } from "./config.ts";
import type { Handler, Http, SocketHandler } from "./http.ts";
import type { Store } from "./store.ts";

export class App {
  config: Config;
  http: Http;
  store: Store;
  /** Functions modules offer each other, e.g. `app.offer("workspaces", api)` and `app.use("workspaces")`. */
  private offers = new Map<string, any>();
  private clients = new Set<WebSocket>();
  private closers: (() => unknown)[] = [];

  constructor(config: Config, http: Http, store: Store) {
    this.config = config; this.http = http; this.store = store;
    http.socket("/ws/events", (ws) => { this.clients.add(ws); ws.on("close", () => this.clients.delete(ws)); });
  }
  route(method: "GET" | "POST" | "PUT" | "PATCH" | "DELETE", path: string, handle: Handler) { this.http.route(method, path, handle); }
  socket(path: string, handle: SocketHandler) { this.http.socket(path, handle); }
  /** Tells every open window that something happened. The client listens with `on("name", …)`. */
  emit(name: string, data: object = {}) { const m = JSON.stringify({ name, ...data }); for (const c of this.clients) if (c.readyState === 1) c.send(m); }
  get watched() { return this.clients.size > 0; }
  offer(name: string, api: unknown) { this.offers.set(name, api); }
  use<T = any>(name: string): T { const a = this.offers.get(name); if (!a) throw new Error(`The ${name} module is not loaded.`); return a; }
  /** Runs when the server stops: end child processes, close files. */
  onClose(f: () => unknown) { this.closers.push(f); }
  async close() { for (const f of this.closers.reverse()) try { await f(); } catch (e) { console.error(e); } }
  log(...what: unknown[]) { console.log(...what); }
}
