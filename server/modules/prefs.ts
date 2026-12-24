// Preferences live with the desk, so every window and every laptop sees the same ones.
import type { App } from "../app.ts";
import { version } from "../config.ts";
export default function (app: App) {
  app.route("GET", "/api/prefs", () => app.store.get("prefs", "main") || {});
  app.route("PATCH", "/api/prefs", async (c) => {
    const next = { ...(app.store.get("prefs", "main") || {}), ...(await c.json()) };
    app.store.put("prefs", "main", next);
    app.emit("prefs", { prefs: next });
    return next;
  });
  app.route("GET", "/api/about", () => ({
    version,
    node: process.version,
    platform: process.platform,
    arch: process.arch,
  }));
}
